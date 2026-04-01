import json
import pytest
from pathlib import Path
from desktop_organizer.config import Config, DEFAULT_SNAP_ZONES


class TestConfig:
    def test_default_config_has_snap_zones(self):
        config = Config.__new__(Config)
        config._data = {}
        config._config_dir = Path("/tmp/fake")
        zones = config.snap_zones
        assert "left" in zones
        assert "right" in zones
        assert zones["left"]["width"] == 0.5

    def test_load_creates_default_if_missing(self, tmp_config_dir):
        config = Config(config_dir=tmp_config_dir)
        assert config.snap_zones == DEFAULT_SNAP_ZONES
        assert config.fuzzy_threshold == 60
        assert (tmp_config_dir / "config.json").exists()

    def test_load_reads_existing_config(self, tmp_config_dir):
        config_file = tmp_config_dir / "config.json"
        config_file.write_text(json.dumps({
            "fuzzy_threshold": 80,
            "app_launch_commands": {"chrome": "start chrome"},
        }))
        config = Config(config_dir=tmp_config_dir)
        assert config.fuzzy_threshold == 80
        assert config.app_launch_commands == {"chrome": "start chrome"}
        assert config.snap_zones == DEFAULT_SNAP_ZONES

    def test_profiles_dir(self, tmp_config_dir):
        config = Config(config_dir=tmp_config_dir)
        assert config.profiles_dir == tmp_config_dir / "profiles"
        assert config.profiles_dir.exists()

    def test_get_launch_command(self, tmp_config_dir):
        config_file = tmp_config_dir / "config.json"
        config_file.write_text(json.dumps({
            "app_launch_commands": {"chrome": "start chrome", "spotify": "start spotify:"},
        }))
        config = Config(config_dir=tmp_config_dir)
        assert config.get_launch_command("chrome") == "start chrome"
        assert config.get_launch_command("unknown") is None

    def test_snap_zone_values(self):
        assert DEFAULT_SNAP_ZONES["left"] == {"x": 0, "y": 0, "width": 0.5, "height": 1.0}
        assert DEFAULT_SNAP_ZONES["right"] == {"x": 0.5, "y": 0, "width": 0.5, "height": 1.0}
        assert DEFAULT_SNAP_ZONES["top-left"] == {"x": 0, "y": 0, "width": 0.5, "height": 0.5}
        assert DEFAULT_SNAP_ZONES["top-right"] == {"x": 0.5, "y": 0, "width": 0.5, "height": 0.5}
        assert DEFAULT_SNAP_ZONES["bottom-left"] == {"x": 0, "y": 0.5, "width": 0.5, "height": 0.5}
        assert DEFAULT_SNAP_ZONES["bottom-right"] == {"x": 0.5, "y": 0.5, "width": 0.5, "height": 0.5}
        assert DEFAULT_SNAP_ZONES["center"] == {"x": 0.15, "y": 0.1, "width": 0.7, "height": 0.8}
