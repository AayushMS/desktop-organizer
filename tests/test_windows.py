import pytest
from unittest.mock import MagicMock, patch
from desktop_organizer.windows import WindowManager


class TestWindowManager:
    def setup_method(self):
        self.bridge = MagicMock()
        self.screen_info = {
            "width": 1536,
            "height": 960,
            "workingWidth": 1536,
            "workingHeight": 920,
            "screens": [],
        }
        self.bridge.run.side_effect = self._bridge_dispatch
        self._bridge_returns = {
            "get-screen-info": self.screen_info,
        }

    def _bridge_dispatch(self, action, **kwargs):
        if action in self._bridge_returns:
            return self._bridge_returns[action]
        return {"success": True}

    def test_list_windows(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        result = wm.list()
        assert len(result) == 3
        assert result[0]["processName"] == "chrome"

    def test_snap_left(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("chrome", "left")
        move_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        assert len(move_call) >= 1
        kwargs = move_call[0][1]
        assert kwargs["X"] == 0
        assert kwargs["Y"] == 0
        assert kwargs["Width"] == 768
        assert kwargs["Height"] == 920

    def test_snap_right(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("chrome", "right")
        move_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        kwargs = move_call[0][1]
        assert kwargs["X"] == 768
        assert kwargs["Width"] == 768

    def test_snap_maximized(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("spotify", "maximized")
        show_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "show-window"]
        assert len(show_call) == 1
        assert show_call[0][1]["State"] == "maximize"

    def test_snap_minimized(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("spotify", "minimized")
        show_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "show-window"]
        assert len(show_call) == 1
        assert show_call[0][1]["State"] == "minimize"

    def test_move_window(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.move("spotify", 100, 200)
        move_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        assert len(move_call) == 1
        kwargs = move_call[0][1]
        assert kwargs["X"] == 100
        assert kwargs["Y"] == 200

    def test_resize_window(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.resize("spotify", 800, 600)
        move_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        assert len(move_call) == 1
        kwargs = move_call[0][1]
        assert kwargs["Width"] == 800
        assert kwargs["Height"] == 600

    def test_focus_window(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.focus("spotify")
        fg_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "set-foreground"]
        assert len(fg_call) == 1
        assert fg_call[0][1]["Handle"] == 789012

    def test_close_window(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.close("spotify")
        close_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "close-window"]
        assert len(close_call) == 1
        assert close_call[0][1]["Handle"] == 789012

    def test_snap_no_match_raises(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        with pytest.raises(ValueError, match="No windows matching"):
            wm.snap("nonexistent", "left")

    def test_snap_multiple_chrome_windows(self, sample_windows):
        sample_windows.append({
            "processName": "chrome",
            "title": "GitHub - Google Chrome",
            "handle": 999999,
            "x": 0, "y": 0, "width": 768, "height": 960,
            "state": "normal",
        })
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("chrome", "left")
        move_calls = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        assert len(move_calls) == 2
