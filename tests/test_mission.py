"""
Tests for Drone Autonomous Mission planner.
Run with: pytest tests/ -v
"""

import pytest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestConfiguration:
    """Test configuration."""

    def test_requirements_exists(self):
        assert (Path(__file__).parent.parent / "requirements.txt").exists()

    def test_has_mavlink_dependency(self):
        with open(Path(__file__).parent.parent / "requirements.txt") as f:
            content = f.read().lower()
        assert "pymavlink" in content or "dronekit" in content or "mavsdk" in content


class TestMissionPlanning:
    """Test mission planning."""

    def test_missions_directory_exists(self):
        assert (Path(__file__).parent.parent / "data" / "missions").exists()

    def test_logs_directory_exists(self):
        assert (Path(__file__).parent.parent / "logs").exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
