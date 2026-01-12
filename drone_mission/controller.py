"""
Drone Mission Controller
========================
ArduPilot/PX4 drone control for autonomous missions.

Author: Al Numan
Project: AgniPakhi - ProjectX
"""

import time
import logging
from typing import Dict, Tuple, Optional, Callable, List
from dataclasses import dataclass
from enum import Enum
import threading

logger = logging.getLogger(__name__)


class FlightMode(Enum):
    """Supported flight modes."""
    STABILIZE = "STABILIZE"
    ALT_HOLD = "ALT_HOLD"
    LOITER = "LOITER"
    GUIDED = "GUIDED"
    AUTO = "AUTO"
    RTL = "RTL"
    LAND = "LAND"


@dataclass
class Position:
    """GPS position."""
    lat: float
    lon: float
    alt: float  # meters above home

    def distance_to(self, other: 'Position') -> float:
        """Calculate distance to another position (meters)."""
        import math
        R = 6371000  # Earth radius in meters

        lat1 = math.radians(self.lat)
        lat2 = math.radians(other.lat)
        dlat = math.radians(other.lat - self.lat)
        dlon = math.radians(other.lon - self.lon)

        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

        horizontal = R * c
        vertical = abs(other.alt - self.alt)

        return math.sqrt(horizontal**2 + vertical**2)


@dataclass
class Attitude:
    """Vehicle attitude."""
    roll: float   # degrees
    pitch: float  # degrees
    yaw: float    # degrees (heading)


@dataclass
class Battery:
    """Battery status."""
    voltage: float      # volts
    current: float      # amps
    remaining: float    # percentage


class DroneController:
    """
    Autonomous drone controller.

    Provides high-level commands for ArduPilot/PX4 drones
    via MAVLink protocol.

    Example:
        drone = DroneController('serial:///dev/ttyTHS1:921600')
        drone.arm()
        drone.takeoff(10)
        drone.goto(lat=23.8103, lon=90.4125, alt=15)
        drone.rtl()
    """

    def __init__(
        self,
        connection: str,
        baudrate: int = 921600,
        timeout: float = 30.0
    ):
        """
        Initialize drone controller.

        Args:
            connection: MAVLink connection string
                - Serial: 'serial:///dev/ttyTHS1:921600'
                - UDP: 'udp:localhost:14550'
                - TCP: 'tcp:localhost:5760'
            baudrate: Serial baudrate
            timeout: Connection timeout (seconds)
        """
        self.connection_string = connection
        self.baudrate = baudrate
        self.timeout = timeout

        self._vehicle = None
        self._connected = False
        self._armed = False
        self._mode = FlightMode.STABILIZE

        # Telemetry
        self._position = Position(0, 0, 0)
        self._attitude = Attitude(0, 0, 0)
        self._battery = Battery(0, 0, 0)
        self._home_position = None

        # Callbacks
        self._telemetry_callbacks = []

        # Connect
        self.connect()

    def connect(self) -> bool:
        """
        Establish MAVLink connection.

        Returns:
            True if connected successfully
        """
        try:
            from pymavlink import mavutil

            logger.info(f"Connecting to {self.connection_string}")

            # Parse connection string
            if self.connection_string.startswith('serial://'):
                port = self.connection_string.replace('serial://', '')
                if ':' in port:
                    port, baud = port.rsplit(':', 1)
                    self.baudrate = int(baud)
                self._vehicle = mavutil.mavlink_connection(port, baud=self.baudrate)
            else:
                self._vehicle = mavutil.mavlink_connection(self.connection_string)

            # Wait for heartbeat
            logger.info("Waiting for heartbeat...")
            self._vehicle.wait_heartbeat(timeout=self.timeout)

            self._connected = True
            logger.info(f"Connected (system {self._vehicle.target_system})")

            # Start telemetry thread
            self._start_telemetry()

            return True

        except Exception as e:
            logger.error(f"Connection failed: {e}")
            return False

    def _start_telemetry(self):
        """Start telemetry update thread."""
        def telemetry_loop():
            while self._connected:
                try:
                    msg = self._vehicle.recv_match(blocking=True, timeout=1)
                    if msg:
                        self._process_message(msg)
                except Exception as e:
                    logger.debug(f"Telemetry error: {e}")

        thread = threading.Thread(target=telemetry_loop, daemon=True)
        thread.start()

    def _process_message(self, msg):
        """Process incoming MAVLink message."""
        msg_type = msg.get_type()

        if msg_type == 'GLOBAL_POSITION_INT':
            self._position = Position(
                lat=msg.lat / 1e7,
                lon=msg.lon / 1e7,
                alt=msg.relative_alt / 1000
            )

        elif msg_type == 'ATTITUDE':
            import math
            self._attitude = Attitude(
                roll=math.degrees(msg.roll),
                pitch=math.degrees(msg.pitch),
                yaw=math.degrees(msg.yaw)
            )

        elif msg_type == 'SYS_STATUS':
            self._battery = Battery(
                voltage=msg.voltage_battery / 1000,
                current=msg.current_battery / 100,
                remaining=msg.battery_remaining
            )

        elif msg_type == 'HEARTBEAT':
            from pymavlink import mavutil
            self._armed = msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED

        # Call registered callbacks
        for callback in self._telemetry_callbacks:
            try:
                callback(msg_type, msg)
            except Exception as e:
                logger.error(f"Callback error: {e}")

    def arm(self, force: bool = False) -> bool:
        """
        Arm the drone motors.

        Args:
            force: Force arm even if pre-arm checks fail

        Returns:
            True if armed successfully
        """
        if not self._connected:
            logger.error("Not connected")
            return False

        from pymavlink import mavutil

        logger.info("Arming motors...")

        # Set to GUIDED mode first
        self.set_mode(FlightMode.GUIDED)

        # Send arm command
        self._vehicle.mav.command_long_send(
            self._vehicle.target_system,
            self._vehicle.target_component,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0,  # confirmation
            1,  # arm
            21196 if force else 0,  # force arm magic number
            0, 0, 0, 0, 0
        )

        # Wait for arm
        start = time.time()
        while time.time() - start < 10:
            if self._armed:
                logger.info("Motors armed")
                return True
            time.sleep(0.1)

        logger.error("Arm timeout")
        return False

    def disarm(self, force: bool = False) -> bool:
        """Disarm the drone motors."""
        if not self._connected:
            return False

        from pymavlink import mavutil

        logger.info("Disarming motors...")

        self._vehicle.mav.command_long_send(
            self._vehicle.target_system,
            self._vehicle.target_component,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0,
            0,  # disarm
            21196 if force else 0,
            0, 0, 0, 0, 0
        )

        # Wait for disarm
        start = time.time()
        while time.time() - start < 10:
            if not self._armed:
                logger.info("Motors disarmed")
                return True
            time.sleep(0.1)

        return False

    def takeoff(self, altitude: float) -> bool:
        """
        Take off to specified altitude.

        Args:
            altitude: Target altitude in meters

        Returns:
            True if takeoff successful
        """
        if not self._armed:
            logger.error("Not armed")
            return False

        from pymavlink import mavutil

        logger.info(f"Taking off to {altitude}m")

        # Set home position
        self._home_position = Position(
            self._position.lat,
            self._position.lon,
            0
        )

        # Send takeoff command
        self._vehicle.mav.command_long_send(
            self._vehicle.target_system,
            self._vehicle.target_component,
            mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
            0,
            0, 0, 0, 0,
            0, 0,
            altitude
        )

        # Wait for altitude
        target_alt = altitude * 0.95  # 95% of target
        start = time.time()

        while time.time() - start < 60:
            if self._position.alt >= target_alt:
                logger.info(f"Reached {self._position.alt:.1f}m")
                return True
            time.sleep(0.5)

        logger.warning(f"Takeoff timeout at {self._position.alt:.1f}m")
        return False

    def land(self) -> bool:
        """Land at current position."""
        logger.info("Landing...")
        return self.set_mode(FlightMode.LAND)

    def rtl(self) -> bool:
        """Return to launch position."""
        logger.info("Returning to launch...")
        return self.set_mode(FlightMode.RTL)

    def goto(
        self,
        lat: float,
        lon: float,
        alt: float,
        speed: float = 5.0,
        wait: bool = True
    ) -> bool:
        """
        Fly to GPS coordinate.

        Args:
            lat: Latitude (degrees)
            lon: Longitude (degrees)
            alt: Altitude (meters above home)
            speed: Ground speed (m/s)
            wait: Wait until reached

        Returns:
            True if reached target
        """
        if not self._armed:
            logger.error("Not armed")
            return False

        from pymavlink import mavutil

        logger.info(f"Going to ({lat:.6f}, {lon:.6f}, {alt:.1f}m)")

        # Ensure GUIDED mode
        self.set_mode(FlightMode.GUIDED)

        # Set speed
        self._vehicle.mav.command_long_send(
            self._vehicle.target_system,
            self._vehicle.target_component,
            mavutil.mavlink.MAV_CMD_DO_CHANGE_SPEED,
            0,
            0,  # ground speed
            speed,
            -1,  # no throttle change
            0, 0, 0, 0
        )

        # Send position target
        self._vehicle.mav.set_position_target_global_int_send(
            0,  # timestamp
            self._vehicle.target_system,
            self._vehicle.target_component,
            mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
            0b0000111111111000,  # position only
            int(lat * 1e7),
            int(lon * 1e7),
            alt,
            0, 0, 0,  # velocity
            0, 0, 0,  # acceleration
            0, 0      # yaw
        )

        if not wait:
            return True

        # Wait for arrival
        target = Position(lat, lon, alt)
        start = time.time()

        while time.time() - start < 120:
            dist = self._position.distance_to(target)
            if dist < 2.0:  # 2 meter threshold
                logger.info("Waypoint reached")
                return True
            time.sleep(0.5)

        logger.warning(f"Goto timeout, distance={dist:.1f}m")
        return False

    def set_mode(self, mode: FlightMode) -> bool:
        """
        Set flight mode.

        Args:
            mode: Target flight mode

        Returns:
            True if mode changed
        """
        from pymavlink import mavutil

        mode_mapping = {
            FlightMode.STABILIZE: 0,
            FlightMode.ALT_HOLD: 2,
            FlightMode.LOITER: 5,
            FlightMode.GUIDED: 4,
            FlightMode.AUTO: 3,
            FlightMode.RTL: 6,
            FlightMode.LAND: 9
        }

        mode_id = mode_mapping.get(mode, 0)

        self._vehicle.mav.set_mode_send(
            self._vehicle.target_system,
            mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
            mode_id
        )

        self._mode = mode
        logger.info(f"Mode set to {mode.value}")
        return True

    def get_position(self) -> Tuple[float, float, float]:
        """Get current GPS position."""
        return (self._position.lat, self._position.lon, self._position.alt)

    def get_attitude(self) -> Dict:
        """Get current attitude."""
        return {
            'roll': self._attitude.roll,
            'pitch': self._attitude.pitch,
            'yaw': self._attitude.yaw
        }

    def get_battery(self) -> Dict:
        """Get battery status."""
        return {
            'voltage': self._battery.voltage,
            'current': self._battery.current,
            'remaining': self._battery.remaining
        }

    def is_armed(self) -> bool:
        """Check if motors are armed."""
        return self._armed

    def is_connected(self) -> bool:
        """Check if connected."""
        return self._connected

    def register_callback(self, callback: Callable):
        """Register telemetry callback."""
        self._telemetry_callbacks.append(callback)

    def disconnect(self):
        """Disconnect from drone."""
        self._connected = False
        if self._vehicle:
            self._vehicle.close()
        logger.info("Disconnected")


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Drone Controller")
    parser.add_argument('command', choices=['status', 'arm', 'disarm', 'takeoff', 'land', 'rtl'])
    parser.add_argument('--connection', default='serial:///dev/ttyTHS1:921600')
    parser.add_argument('--altitude', type=float, default=10)

    args = parser.parse_args()

    drone = DroneController(args.connection)

    if args.command == 'status':
        pos = drone.get_position()
        bat = drone.get_battery()
        print(f"Position: {pos}")
        print(f"Battery: {bat['remaining']}% ({bat['voltage']:.1f}V)")
        print(f"Armed: {drone.is_armed()}")

    elif args.command == 'arm':
        drone.arm()

    elif args.command == 'disarm':
        drone.disarm()

    elif args.command == 'takeoff':
        drone.arm()
        drone.takeoff(args.altitude)

    elif args.command == 'land':
        drone.land()

    elif args.command == 'rtl':
        drone.rtl()


if __name__ == '__main__':
    main()
