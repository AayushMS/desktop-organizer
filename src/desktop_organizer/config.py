import json
from pathlib import Path

DEFAULT_SNAP_ZONES = {
    "left": {"x": 0, "y": 0, "width": 0.5, "height": 1.0},
    "right": {"x": 0.5, "y": 0, "width": 0.5, "height": 1.0},
    "top-left": {"x": 0, "y": 0, "width": 0.5, "height": 0.5},
    "top-right": {"x": 0.5, "y": 0, "width": 0.5, "height": 0.5},
    "bottom-left": {"x": 0, "y": 0.5, "width": 0.5, "height": 0.5},
    "bottom-right": {"x": 0.5, "y": 0.5, "width": 0.5, "height": 0.5},
    "center": {"x": 0.15, "y": 0.1, "width": 0.7, "height": 0.8},
}

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "desktop-organizer"


class Config:
    def __init__(self, config_dir: Path | None = None):
        self._config_dir = config_dir or DEFAULT_CONFIG_DIR
        self._config_dir.mkdir(parents=True, exist_ok=True)
        self.profiles_dir.mkdir(parents=True, exist_ok=True)

        config_file = self._config_dir / "config.json"
        if config_file.exists():
            self._data = json.loads(config_file.read_text())
        else:
            self._data = {}
            config_file.write_text(json.dumps(self._default_data(), indent=2))

    def _default_data(self) -> dict:
        return {
            "snap_zones": DEFAULT_SNAP_ZONES,
            "app_launch_commands": {},
            "fuzzy_threshold": 60,
        }

    @property
    def snap_zones(self) -> dict:
        return self._data.get("snap_zones", DEFAULT_SNAP_ZONES)

    @property
    def fuzzy_threshold(self) -> int:
        return self._data.get("fuzzy_threshold", 60)

    @property
    def app_launch_commands(self) -> dict:
        return self._data.get("app_launch_commands", {})

    @property
    def profiles_dir(self) -> Path:
        return self._config_dir / "profiles"

    def get_launch_command(self, app_name: str) -> str | None:
        return self.app_launch_commands.get(app_name)
