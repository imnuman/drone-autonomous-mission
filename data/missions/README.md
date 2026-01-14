# Mission Files

Store mission plans here in QGroundControl format (.plan) or MAVLink waypoint format.

## Example Mission

```json
{
  "mission": {
    "items": [
      {"type": "takeoff", "altitude": 10},
      {"type": "waypoint", "lat": 23.8103, "lon": 90.4125, "alt": 30},
      {"type": "waypoint", "lat": 23.8110, "lon": 90.4130, "alt": 30},
      {"type": "rtl"}
    ]
  }
}
```
