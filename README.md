# Autonomous Drone Mission Control

ArduPilot/PX4-based autonomous drone control system with AI integration for firefighting and surveillance missions.

![Drone Mission Demo](assets/demo.gif)

## Features

- **Autonomous Flight**: GPS waypoint navigation
- **AI Integration**: Real-time object detection and tracking
- **Fire Detection**: Thermal camera integration for fire spotting
- **Payload Release**: Precision fire extinguisher deployment
- **RTSP Streaming**: Live video feed for ground station
- **Failsafe**: Return-to-home and emergency landing

## Supported Platforms

| Flight Controller | Firmware | Status |
|-------------------|----------|--------|
| Pixhawk 4 | ArduPilot 4.4+ | Supported |
| Pixhawk 6C | ArduPilot 4.4+ | Supported |
| Cube Orange | ArduPilot 4.4+ | Supported |
| Holybro H743 | PX4 1.14+ | Supported |

## Hardware Requirements

### Minimum Setup
- Flight controller (Pixhawk/compatible)
- GPS module
- Telemetry radio
- Companion computer (NVIDIA Jetson)
- RGB camera

### AgniPakhi Configuration
- Hexacopter frame (Tarot 680 Pro)
- NVIDIA Jetson Orin Nano
- FLIR Lepton 3.5 thermal camera
- RGB camera (IMX219)
- Fire extinguisher ball release mechanism

## Installation

### Companion Computer (Jetson)

```bash
# Clone repository
git clone https://github.com/imnuman/drone-autonomous-mission.git
cd drone-autonomous-mission

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure MAVLink connection
cp configs/mavlink.yaml.example configs/mavlink.yaml
# Edit mavlink.yaml with your connection settings
```

### Ground Control Station

```bash
# Install QGroundControl (recommended)
sudo apt install ./QGroundControl.AppImage

# Or use Mission Planner on Windows
```

## Usage

### Basic Mission

```python
from drone_mission import DroneController

# Connect to drone
drone = DroneController(connection='serial:///dev/ttyTHS1:921600')

# Arm and takeoff
drone.arm()
drone.takeoff(altitude=10)  # meters

# Fly waypoint mission
drone.goto(lat=23.8103, lon=90.4125, alt=15)
drone.goto(lat=23.8105, lon=90.4127, alt=15)

# Return home
drone.rtl()
```

### Fire Detection Mission

```python
from drone_mission import FireMission
from drone_mission.ai import ThermalFireDetector

# Initialize fire detector
detector = ThermalFireDetector(
    model='models/fire_yolov8n.engine',
    thermal_device='/dev/video1'
)

# Initialize mission
mission = FireMission(
    connection='serial:///dev/ttyTHS1:921600',
    detector=detector
)

# Define search area
search_area = [
    (23.8100, 90.4120),
    (23.8110, 90.4120),
    (23.8110, 90.4130),
    (23.8100, 90.4130)
]

# Execute fire patrol
mission.patrol(
    waypoints=search_area,
    altitude=20,
    on_fire_detected=drop_extinguisher
)

def drop_extinguisher(detection):
    mission.drop_payload(detection.position)
```

### CLI Commands

```bash
# Check connection
python -m drone_mission status

# Arm drone
python -m drone_mission arm

# Takeoff
python -m drone_mission takeoff --altitude 10

# Execute mission file
python -m drone_mission mission --file missions/fire_patrol.yaml

# Start fire detection
python -m drone_mission detect --thermal

# Return to launch
python -m drone_mission rtl
```

## Mission Planning

### YAML Mission Format

```yaml
# missions/fire_patrol.yaml
mission:
  name: "Fire Patrol"
  type: "patrol"
  altitude: 20  # meters
  speed: 5      # m/s

waypoints:
  - lat: 23.8100
    lon: 90.4120
    action: "start_detection"

  - lat: 23.8110
    lon: 90.4120
    action: "continue"

  - lat: 23.8110
    lon: 90.4130
    action: "continue"

  - lat: 23.8100
    lon: 90.4130
    action: "continue"

  - lat: 23.8100
    lon: 90.4120
    action: "stop_detection"

on_detection:
  action: "hover_and_drop"
  confirm: true
  payload_count: 4
```

### Flight Modes

| Mode | Description |
|------|-------------|
| GUIDED | GPS waypoint navigation |
| AUTO | Follow pre-planned mission |
| LOITER | Hold position |
| RTL | Return to launch |
| LAND | Controlled landing |

## AI Integration

### Thermal Fire Detection

```python
from drone_mission.ai import ThermalFireDetector

detector = ThermalFireDetector(
    model='models/fire_thermal.engine',
    threshold_temp=150,  # Celsius
    confidence=0.7
)

# Process frame
detections = detector.detect(thermal_frame, rgb_frame)

for d in detections:
    print(f"Fire at {d.gps_position}, temp={d.temperature}C")
```

### Object Tracking

```python
from drone_mission.ai import ObjectTracker

tracker = ObjectTracker(
    model='models/yolov8n.engine',
    track_class='person'
)

# Track target
tracker.start(callback=on_target_move)

def on_target_move(position):
    drone.follow(position, offset=5)  # 5m offset
```

## Payload System

### Fire Extinguisher Release

```python
from drone_mission.payload import PayloadRelease

payload = PayloadRelease(
    servo_pin=12,
    num_slots=4
)

# Check payload
print(f"Payloads remaining: {payload.remaining}")

# Release single payload
payload.release(slot=0)

# Release at GPS position
payload.release_at(lat=23.8105, lon=90.4125)
```

### Servo Configuration

```yaml
# configs/payload.yaml
payload:
  type: "servo_release"
  servo_pin: 12
  slots: 4

  release_angle: 90    # degrees
  hold_angle: 0        # degrees
  release_time: 1.0    # seconds
```

## Safety Features

### Geofence

```yaml
# configs/geofence.yaml
geofence:
  enabled: true
  action: "rtl"  # rtl, land, or brake

  # Circular geofence
  circle:
    center:
      lat: 23.8103
      lon: 90.4125
    radius: 500  # meters

  # Altitude limits
  altitude:
    min: 5
    max: 120
```

### Failsafe Actions

| Trigger | Default Action |
|---------|----------------|
| Low battery (<20%) | RTL |
| Signal loss (>30s) | RTL |
| GPS loss | Land |
| Geofence breach | RTL |
| Companion offline | Continue mission |

## Project Structure

```
drone-autonomous-mission/
├── configs/
│   ├── mavlink.yaml        # MAVLink connection
│   ├── payload.yaml        # Payload configuration
│   ├── geofence.yaml       # Safety limits
│   └── camera.yaml         # Camera settings
├── missions/
│   ├── fire_patrol.yaml    # Example missions
│   └── survey.yaml
├── models/
│   ├── fire_yolov8n.engine # Fire detection model
│   └── fire_thermal.engine # Thermal model
├── drone_mission/
│   ├── __init__.py
│   ├── controller.py       # Main controller
│   ├── mission.py          # Mission execution
│   ├── ai/
│   │   ├── detector.py     # Object detection
│   │   └── thermal.py      # Thermal processing
│   ├── payload/
│   │   └── release.py      # Payload control
│   └── telemetry/
│       └── stream.py       # Video streaming
├── tools/
│   ├── calibrate_camera.py
│   └── test_servo.py
├── requirements.txt
└── README.md
```

## API Reference

### DroneController

```python
class DroneController:
    def __init__(
        self,
        connection: str,     # MAVLink connection string
        baudrate: int = 921600
    ):
        ...

    def connect(self) -> bool:
        """Establish connection to flight controller."""

    def arm(self) -> bool:
        """Arm motors."""

    def disarm(self) -> bool:
        """Disarm motors."""

    def takeoff(self, altitude: float) -> bool:
        """Take off to specified altitude."""

    def land(self) -> bool:
        """Land at current position."""

    def rtl(self) -> bool:
        """Return to launch position."""

    def goto(
        self,
        lat: float,
        lon: float,
        alt: float,
        speed: float = 5.0
    ) -> bool:
        """Fly to GPS coordinate."""

    def get_position(self) -> Tuple[float, float, float]:
        """Get current GPS position (lat, lon, alt)."""

    def get_battery(self) -> Dict:
        """Get battery status."""

    def get_attitude(self) -> Dict:
        """Get attitude (roll, pitch, yaw)."""
```

## Telemetry & Monitoring

### Video Streaming

```bash
# Start RTSP server
python -m drone_mission stream --port 8554

# View stream
vlc rtsp://drone-ip:8554/camera
```

### MAVLink Telemetry

```python
from drone_mission.telemetry import TelemetryLogger

logger = TelemetryLogger(output_dir='logs/')

# Log all telemetry
logger.start()

# Get live data
print(logger.get_latest())
```

## Troubleshooting

### Common Issues

**Cannot connect to flight controller**
```bash
# Check serial port
ls /dev/tty*

# Test MAVLink connection
python -m drone_mission test-connection --port /dev/ttyTHS1
```

**GPS not acquiring fix**
```bash
# Check GPS status
python -m drone_mission gps-status

# Wait for 3D fix before flying
```

**Camera not detected**
```bash
# List video devices
v4l2-ctl --list-devices

# Test camera
gst-launch-1.0 v4l2src device=/dev/video0 ! autovideosink
```

## Legal & Safety

- Always follow local drone regulations
- Obtain necessary permits for commercial/research flights
- Never fly over people or restricted areas
- Maintain visual line of sight (unless certified for BVLOS)
- Check weather conditions before flight

## Contributing

Contributions welcome! Focus areas:
- Additional flight controller support
- Advanced mission types
- Improved AI detection
- Swarm coordination

## License

MIT License - see [LICENSE](LICENSE)

## Acknowledgments

- [ArduPilot](https://ardupilot.org/)
- [PX4](https://px4.io/)
- [MAVLink](https://mavlink.io/)
- [DroneKit](https://dronekit.io/)

## Contact

- **Author**: Al Numan
- **Email**: admin@numanab.com
- **Project**: [ProjectX - AgniPakhi](https://projectxbd.com)

---

*Part of the AgniPakhi (অগ্নিপাখি) AI firefighter drone project - Autonomous disaster response for Bangladesh.*
