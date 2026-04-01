from __future__ import annotations
import json
import pytest
from unittest.mock import MagicMock, patch
from click.testing import CliRunner
from desktop_organizer.cli import cli


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def mock_all():
    """Mock the Bridge so CLI tests don't call PowerShell."""
    sample_windows = [
        {"processName": "chrome", "title": "Google Chrome", "handle": 100, "x": 0, "y": 0, "width": 1536, "height": 960, "state": "maximized"},
        {"processName": "Spotify", "title": "Spotify Premium", "handle": 200, "x": 768, "y": 0, "width": 768, "height": 960, "state": "normal"},
    ]
    sample_desktops = [
        {"id": "{AAA}", "index": 0, "name": "Main", "windows": [100]},
        {"id": "{BBB}", "index": 1, "name": "", "windows": [200]},
    ]
    sample_tabs = [
        {"windowTitle": "Google Chrome", "handle": 100, "tabs": [
            {"title": "Claude", "memoryUsage": "188 MB"},
            {"title": "GitHub", "memoryUsage": "126 MB"},
        ]},
    ]
    screen_info = {"width": 1536, "height": 960, "workingWidth": 1536, "workingHeight": 920, "screens": []}

    def dispatch(action, **kwargs):
        returns = {
            "list-windows": sample_windows,
            "list-desktops": sample_desktops,
            "list-tabs": sample_tabs,
            "get-screen-info": screen_info,
        }
        return returns.get(action, {"success": True})

    with patch("desktop_organizer.cli.Bridge") as MockBridge:
        instance = MockBridge.return_value
        instance.run.side_effect = dispatch
        with patch("desktop_organizer.cli.Config") as MockConfig:
            config_instance = MockConfig.return_value
            config_instance.snap_zones = {
                "left": {"x": 0, "y": 0, "width": 0.5, "height": 1.0},
                "right": {"x": 0.5, "y": 0, "width": 0.5, "height": 1.0},
            }
            config_instance.fuzzy_threshold = 60
            config_instance.profiles_dir = None  # Will need to be set per-test if needed
            yield instance


class TestCLIList:
    def test_list_windows(self, runner, mock_all):
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "chrome" in result.output
        assert "Spotify" in result.output

    def test_list_json_output(self, runner, mock_all):
        result = runner.invoke(cli, ["list", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data) == 2


class TestCLISnap:
    def test_snap_left(self, runner, mock_all):
        result = runner.invoke(cli, ["snap", "chrome", "left"])
        assert result.exit_code == 0


class TestCLIDesktops:
    def test_desktops_list(self, runner, mock_all):
        result = runner.invoke(cli, ["desktops", "list"])
        assert result.exit_code == 0
        assert "Main" in result.output

    def test_desktops_rename(self, runner, mock_all):
        result = runner.invoke(cli, ["desktops", "rename", "0", "Work"])
        assert result.exit_code == 0


class TestCLITabs:
    def test_tabs_list(self, runner, mock_all):
        result = runner.invoke(cli, ["tabs", "list"])
        assert result.exit_code == 0
        assert "Claude" in result.output

    def test_tabs_find(self, runner, mock_all):
        result = runner.invoke(cli, ["tabs", "find", "claude"])
        assert result.exit_code == 0
        assert "Claude" in result.output


class TestCLISetup:
    def test_setup_installs_virtualdesktop(self, runner, mock_all):
        mock_all.run.side_effect = lambda action, **kw: {"success": True, "version": "1.0.0"} if action == "install-virtualdesktop" else {"success": True}
        result = runner.invoke(cli, ["setup"])
        assert result.exit_code == 0
        assert "VirtualDesktop" in result.output
