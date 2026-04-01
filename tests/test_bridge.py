import json
import pytest
from unittest.mock import patch, MagicMock
from desktop_organizer.bridge import Bridge, BridgeError


class TestBridge:
    def test_run_returns_parsed_json(self):
        bridge = Bridge()
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = b'[{"processName": "chrome", "title": "Test"}]'
        mock_result.stderr = b""

        with patch("subprocess.run", return_value=mock_result) as mock_run:
            result = bridge.run("list-windows")
            assert result == [{"processName": "chrome", "title": "Test"}]
            mock_run.assert_called_once()
            args = mock_run.call_args[0][0]
            assert any("bridge.ps1" in str(a) for a in args)
            assert "-Action" in args
            assert "list-windows" in args

    def test_run_with_kwargs_passes_params(self):
        bridge = Bridge()
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = b'{"success": true}'
        mock_result.stderr = b""

        with patch("subprocess.run", return_value=mock_result) as mock_run:
            result = bridge.run("move-window", Handle=12345, X=0, Y=0, Width=768, Height=960)
            assert result == {"success": True}
            args = mock_run.call_args[0][0]
            assert "-Handle" in args
            assert "12345" in args

    def test_run_raises_on_error_json(self):
        bridge = Bridge()
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = b'{"error": "Handle is required"}'
        mock_result.stderr = b""

        with patch("subprocess.run", return_value=mock_result):
            with pytest.raises(BridgeError, match="Handle is required"):
                bridge.run("move-window")

    def test_run_raises_on_non_json_error(self):
        bridge = Bridge()
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = b""
        mock_result.stderr = b"Some PowerShell error"

        with patch("subprocess.run", return_value=mock_result):
            with pytest.raises(BridgeError, match="Some PowerShell error"):
                bridge.run("bad-action")

    def test_bridge_finds_script_path(self):
        bridge = Bridge()
        assert bridge.script_path.endswith("bridge.ps1")

    def test_run_raises_on_timeout(self):
        bridge = Bridge()
        import subprocess
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 30)):
            with pytest.raises(BridgeError, match="timed out"):
                bridge.run("list-windows")
