# tests/conftest.py
import json
import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path


@pytest.fixture
def mock_bridge_result():
    """Factory fixture: returns a function that mocks bridge.run() to return given data."""
    def _make(return_data):
        mock = MagicMock()
        mock.return_value = return_data
        return mock
    return _make


@pytest.fixture
def sample_windows():
    """Sample window list as returned by bridge list-windows."""
    return [
        {
            "processName": "chrome",
            "title": "Claude - Google Chrome",
            "handle": 721696,
            "x": 0,
            "y": 0,
            "width": 1536,
            "height": 960,
            "state": "maximized",
        },
        {
            "processName": "Code",
            "title": "main.py - project [WSL: Ubuntu-24.04] - Visual Studio Code",
            "handle": 123456,
            "x": 0,
            "y": 0,
            "width": 768,
            "height": 960,
            "state": "normal",
        },
        {
            "processName": "Spotify",
            "title": "Spotify Premium",
            "handle": 789012,
            "x": 768,
            "y": 0,
            "width": 768,
            "height": 960,
            "state": "normal",
        },
    ]


@pytest.fixture
def sample_desktops():
    """Sample desktop list as returned by bridge list-desktops."""
    return [
        {
            "id": "{1622FC85-B507-4A9C-A02A-8AACD36D8E31}",
            "index": 0,
            "name": "Main",
            "windows": [721696, 123456],
        },
        {
            "id": "{3BB356CE-5E05-4054-B1FB-13F2926BD965}",
            "index": 1,
            "name": "Music",
            "windows": [789012],
        },
    ]


@pytest.fixture
def sample_tabs():
    """Sample tab list as returned by bridge list-tabs."""
    return [
        {
            "windowTitle": "Claude - Google Chrome",
            "handle": 721696,
            "tabs": [
                {"title": "Claude", "memoryUsage": "188 MB"},
                {"title": "GitHub - anthropics/claude-code", "memoryUsage": "126 MB"},
                {"title": "New Tab", "memoryUsage": ""},
            ],
        },
        {
            "windowTitle": "Islington College - Google Chrome",
            "handle": 654321,
            "tabs": [
                {"title": "Inbox (74) - Islington College Mail", "memoryUsage": "286 MB"},
            ],
        },
    ]


@pytest.fixture
def tmp_config_dir(tmp_path):
    """Temporary config directory for tests."""
    config_dir = tmp_path / ".config" / "desktop-organizer"
    config_dir.mkdir(parents=True)
    profiles_dir = config_dir / "profiles"
    profiles_dir.mkdir()
    return config_dir
