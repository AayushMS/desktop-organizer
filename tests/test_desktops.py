import pytest
from unittest.mock import MagicMock
from desktop_organizer.desktops import DesktopManager


class TestDesktopManager:
    def setup_method(self):
        self.bridge = MagicMock()
        self.sample_windows = [
            {"processName": "chrome", "title": "Google Chrome", "handle": 100, "x": 0, "y": 0, "width": 768, "height": 960, "state": "normal"},
            {"processName": "Spotify", "title": "Spotify Premium", "handle": 200, "x": 0, "y": 0, "width": 768, "height": 960, "state": "normal"},
        ]
        self.sample_desktops = [
            {"id": "{AAA}", "index": 0, "name": "Main", "windows": [100]},
            {"id": "{BBB}", "index": 1, "name": "", "windows": [200]},
        ]
        self._bridge_returns = {
            "list-desktops": self.sample_desktops,
            "list-windows": self.sample_windows,
        }
        self.bridge.run.side_effect = self._dispatch

    def _dispatch(self, action, **kwargs):
        if action in self._bridge_returns:
            return self._bridge_returns[action]
        return {"success": True}

    def test_list_desktops(self):
        dm = DesktopManager(self.bridge)
        result = dm.list()
        assert len(result) == 2
        assert result[0]["name"] == "Main"

    def test_rename_desktop_by_index(self):
        dm = DesktopManager(self.bridge)
        dm.rename(0, "Work")
        self.bridge.run.assert_any_call("rename-desktop", Index=0, Name="Work")

    def test_rename_desktop_by_name(self):
        dm = DesktopManager(self.bridge)
        dm.rename("Main", "Work")
        self.bridge.run.assert_any_call("rename-desktop", Index=0, Name="Work")

    def test_rename_unknown_name_raises(self):
        dm = DesktopManager(self.bridge)
        with pytest.raises(ValueError, match="No desktop named"):
            dm.rename("Nonexistent", "Work")

    def test_create_desktop(self):
        dm = DesktopManager(self.bridge)
        dm.create("New Desktop")
        self.bridge.run.assert_any_call("create-desktop", Name="New Desktop")

    def test_switch_desktop_by_index(self):
        dm = DesktopManager(self.bridge)
        dm.switch(1)
        self.bridge.run.assert_any_call("switch-desktop", Index=1)

    def test_switch_desktop_by_name(self):
        dm = DesktopManager(self.bridge)
        dm.switch("Main")
        self.bridge.run.assert_any_call("switch-desktop", Index=0)

    def test_move_window_to_desktop(self):
        dm = DesktopManager(self.bridge)
        dm.move_window("chrome", 1)
        self.bridge.run.assert_any_call("move-to-desktop", Handle=100, DesktopIndex=1)

    def test_move_window_to_desktop_by_name(self):
        dm = DesktopManager(self.bridge)
        dm.move_window("chrome", "Main")
        self.bridge.run.assert_any_call("move-to-desktop", Handle=100, DesktopIndex=0)

    def test_move_creates_desktop_if_needed(self):
        dm = DesktopManager(self.bridge)
        dm.move_window("chrome", 5)
        create_calls = [c for c in self.bridge.run.call_args_list if c[0][0] == "create-desktop"]
        assert len(create_calls) > 0
