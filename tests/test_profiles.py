import json
import pytest
from unittest.mock import MagicMock
from pathlib import Path
from desktop_organizer.profiles import ProfileManager


class TestProfileManager:
    def setup_method(self):
        self.bridge = MagicMock()
        self.sample_windows = [
            {"processName": "Code", "title": "Visual Studio Code", "handle": 100, "x": 0, "y": 0, "width": 1536, "height": 960, "state": "maximized"},
            {"processName": "chrome", "title": "Google Chrome", "handle": 200, "x": 0, "y": 0, "width": 768, "height": 960, "state": "normal"},
            {"processName": "Spotify", "title": "Spotify Premium", "handle": 300, "x": 768, "y": 0, "width": 768, "height": 960, "state": "normal"},
        ]
        self.sample_desktops = [
            {"id": "{AAA}", "index": 0, "name": "Code", "windows": [100, 200]},
            {"id": "{BBB}", "index": 1, "name": "Music", "windows": [300]},
        ]
        self._bridge_returns = {
            "list-windows": self.sample_windows,
            "list-desktops": self.sample_desktops,
            "get-screen-info": {"width": 1536, "height": 960, "workingWidth": 1536, "workingHeight": 920, "screens": []},
        }
        self.bridge.run.side_effect = lambda action, **kw: self._bridge_returns.get(action, {"success": True})

    def test_save_creates_profile_file(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        pm.save("coding")
        profile_file = tmp_config_dir / "profiles" / "coding.json"
        assert profile_file.exists()
        data = json.loads(profile_file.read_text())
        assert data["name"] == "coding"
        assert len(data["desktops"]) == 2
        assert len(data["windows"]) == 3

    def test_save_captures_desktop_names(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        pm.save("coding")
        data = json.loads((tmp_config_dir / "profiles" / "coding.json").read_text())
        assert data["desktops"][0]["name"] == "Code"
        assert data["desktops"][1]["name"] == "Music"

    def test_save_captures_window_state(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        pm.save("coding")
        data = json.loads((tmp_config_dir / "profiles" / "coding.json").read_text())
        code_win = next(w for w in data["windows"] if w["app"] == "Code")
        assert code_win["state"] == "maximized"

    def test_list_profiles(self, tmp_config_dir):
        profiles_dir = tmp_config_dir / "profiles"
        (profiles_dir / "coding.json").write_text(json.dumps({"name": "coding", "desktops": [], "windows": []}))
        (profiles_dir / "meeting.json").write_text(json.dumps({"name": "meeting", "desktops": [], "windows": []}))
        pm = ProfileManager(self.bridge, profiles_dir=profiles_dir)
        names = pm.list()
        assert sorted(names) == ["coding", "meeting"]

    def test_list_empty(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        assert pm.list() == []

    def test_delete_profile(self, tmp_config_dir):
        profiles_dir = tmp_config_dir / "profiles"
        (profiles_dir / "coding.json").write_text(json.dumps({"name": "coding"}))
        pm = ProfileManager(self.bridge, profiles_dir=profiles_dir)
        pm.delete("coding")
        assert not (profiles_dir / "coding.json").exists()

    def test_delete_nonexistent_raises(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        with pytest.raises(ValueError, match="No profile named"):
            pm.delete("nonexistent")

    def test_load_returns_profile_data(self, tmp_config_dir):
        profiles_dir = tmp_config_dir / "profiles"
        profile_data = {
            "name": "coding",
            "desktops": [{"index": 0, "name": "Code"}],
            "windows": [
                {"app": "Code", "title_match": "Visual Studio Code", "desktop": 0, "state": "maximized", "x": 0, "y": 0, "width": 1536, "height": 960},
            ],
        }
        (profiles_dir / "coding.json").write_text(json.dumps(profile_data))
        pm = ProfileManager(self.bridge, profiles_dir=profiles_dir)
        result = pm.load("coding")
        assert result["name"] == "coding"

    def test_load_nonexistent_raises(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        with pytest.raises(ValueError, match="No profile named"):
            pm.load("nonexistent")

    def test_suggest_with_coding_apps(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        suggestion = pm.suggest()
        assert isinstance(suggestion, dict)
        assert "name" in suggestion
        assert "apps" in suggestion

    def test_load_renames_desktops(self, tmp_config_dir):
        profiles_dir = tmp_config_dir / "profiles"
        profile_data = {
            "name": "coding",
            "desktops": [{"index": 0, "name": "Work"}, {"index": 1, "name": "Fun"}],
            "windows": [],
        }
        (profiles_dir / "coding.json").write_text(json.dumps(profile_data))
        pm = ProfileManager(self.bridge, profiles_dir=profiles_dir)
        pm.load("coding")
        rename_calls = [c for c in self.bridge.run.call_args_list if c[0][0] == "rename-desktop"]
        assert len(rename_calls) == 2
        assert rename_calls[0][1]["Name"] == "Work"
        assert rename_calls[1][1]["Name"] == "Fun"
