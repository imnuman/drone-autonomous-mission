# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**drone-autonomous-mission** is a Python package for autonomous drone control using the MAVLink protocol. It provides a command-line interface and programmatic API for controlling ArduPilot/PX4-based drones, supporting operations like arming, takeoff, landing, waypoint navigation, and return-to-launch (RTL).

This is part of the **AgniPakhi** firefighter drone project - an autonomous thermal-imaging UAV for fire detection and monitoring.

## Development Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the CLI
python -m drone_mission <command> [options]

# Available commands
python -m drone_mission status              # Check connection and drone status
python -m drone_mission arm                 # Arm the drone
python -m drone_mission disarm              # Disarm the drone
python -m drone_mission takeoff --alt 10    # Take off to altitude (meters)
python -m drone_mission land                # Land at current position
python -m drone_mission rtl                 # Return to launch point

# Run tests (when available)
pytest tests/
```

## Architecture

### Directory Structure

```
drone-autonomous-mission/
├── drone_mission/
│   ├── __init__.py       # Package init
│   ├── __main__.py       # CLI entry point
│   └── controller.py     # Main DroneController class (534 lines)
├── config/
│   └── mission.yaml      # Mission configuration
├── requirements.txt      # Python dependencies
└── README.md
```

### Key Components

**DroneController** (`drone_mission/controller.py`)
- Main class for drone communication and control
- Uses pymavlink for MAVLink protocol
- Handles connection, arming, flight modes, navigation

### Core Methods

| Method | Description |
|--------|-------------|
| `connect(connection_string)` | Connect to drone via serial/UDP/TCP |
| `arm()` | Arm motors (requires safety checks) |
| `disarm()` | Disarm motors |
| `takeoff(altitude)` | Take off to specified altitude in meters |
| `land()` | Land at current position |
| `rtl()` | Return to launch point |
| `goto(lat, lon, alt)` | Navigate to GPS coordinates |
| `set_mode(mode)` | Set flight mode (GUIDED, AUTO, LOITER, etc.) |
| `get_telemetry()` | Get current position, attitude, battery |

## Dependencies

- **pymavlink** - MAVLink protocol implementation
- **mavproxy** - MAVLink proxy/router (for SITL)
- **numpy** - Numerical operations
- **pyyaml** - Configuration file parsing
- **opencv-python** - Image processing (for fire detection)
- **pyproj** - Coordinate transformations

## Connection Strings

```python
# Serial connection (USB)
"--connect /dev/ttyUSB0,115200"

# SITL simulation (localhost)
"--connect udp:127.0.0.1:14550"

# TCP connection
"--connect tcp:192.168.1.100:5760"

# UDP broadcast
"--connect udpin:0.0.0.0:14550"
```

## Flight Modes

| Mode | Description |
|------|-------------|
| GUIDED | Manual control via MAVLink commands |
| AUTO | Follow pre-loaded mission waypoints |
| LOITER | Hold position (GPS required) |
| RTL | Return to launch point |
| LAND | Descend and land |
| STABILIZE | Manual stick control |

## Safety Considerations

- Always test in simulation (SITL) before real flights
- Ensure GPS lock before autonomous operations
- Check battery voltage before arming
- Have manual override capability ready
- Follow local drone regulations

## Simulation Setup

### ArduPilot SITL

```bash
# Install ArduPilot SITL
cd ~
git clone https://github.com/ArduPilot/ardupilot.git
cd ardupilot
git submodule update --init --recursive
./Tools/environment_install/install-prereqs-ubuntu.sh -y

# Run SITL (Copter)
cd ArduCopter
sim_vehicle.py -w

# Connect from another terminal
python -m drone_mission status --connect udp:127.0.0.1:14550
```

### Gazebo Simulation (with ROS2)

```bash
# With ROS2 Humble installed
ros2 launch ardupilot_gazebo iris_runway.launch.py
```

## Configuration

Mission parameters in `config/mission.yaml`:

```yaml
connection:
  type: udp
  address: 127.0.0.1
  port: 14550

takeoff:
  default_altitude: 10  # meters
  climb_rate: 2.0       # m/s

navigation:
  groundspeed: 5.0      # m/s
  acceptance_radius: 2  # meters

safety:
  min_battery: 20       # percent
  max_altitude: 120     # meters
  geofence_radius: 500  # meters
```

## Code Style

- Python 3.8+ required
- Use type hints for function signatures
- Follow PEP 8 conventions
- Docstrings for public methods
- Error handling with specific exceptions

## Integration with AgniPakhi

This module is designed to work with:
- **fire-detection-yolo** - YOLOv8-based fire detection
- **jetson-object-detection** - Edge inference on NVIDIA Jetson

Typical workflow:
1. Drone controller handles autonomous flight
2. Camera feed processed by fire detection model
3. Detections trigger alerts and GPS logging
4. Drone can autonomously investigate hotspots

## Author

Al Numan - ProjectX
Lead AI Engineer
