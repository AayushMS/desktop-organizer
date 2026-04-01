import pytest
from unittest.mock import MagicMock
from desktop_organizer.tabs import TabManager


class TestTabManager:
    def setup_method(self):
        self.bridge = MagicMock()
        self.sample_tabs = [
            {
                "windowTitle": "Claude - Google Chrome",
                "handle": 100,
                "tabs": [
                    {"title": "Claude", "memoryUsage": "188 MB"},
                    {"title": "GitHub - anthropics/claude-code", "memoryUsage": "126 MB"},
                    {"title": "New Tab", "memoryUsage": ""},
                ],
            },
            {
                "windowTitle": "Islington College - Google Chrome",
                "handle": 200,
                "tabs": [
                    {"title": "Inbox (74) - Islington College Mail", "memoryUsage": "286 MB"},
                    {"title": "Classrooms - mySecondTeacher", "memoryUsage": "100 MB"},
                ],
            },
        ]
        self.bridge.run.return_value = self.sample_tabs

    def test_list_returns_all_tabs(self):
        tm = TabManager(self.bridge)
        result = tm.list()
        assert len(result) == 2
        assert len(result[0]["tabs"]) == 3
        assert len(result[1]["tabs"]) == 2

    def test_find_by_title(self):
        tm = TabManager(self.bridge)
        results = tm.find("claude")
        assert len(results) == 1
        assert results[0]["tab"]["title"] == "Claude"
        assert results[0]["window_handle"] == 100

    def test_find_github(self):
        tm = TabManager(self.bridge)
        results = tm.find("github")
        assert len(results) == 1
        assert "anthropics" in results[0]["tab"]["title"]

    def test_find_multiple_results(self):
        tm = TabManager(self.bridge)
        results = tm.find("islington")
        assert len(results) >= 1

    def test_find_no_results(self):
        tm = TabManager(self.bridge)
        results = tm.find("nonexistent_xyz_12345")
        assert results == []

    def test_find_case_insensitive(self):
        tm = TabManager(self.bridge)
        results = tm.find("CLAUDE")
        assert len(results) == 1

    def test_focus_tab(self):
        tm = TabManager(self.bridge)
        self.bridge.run.side_effect = [self.sample_tabs, {"success": True}]
        tm.focus("github")
        calls = self.bridge.run.call_args_list
        assert calls[1][0][0] == "focus-tab"
        assert calls[1][1]["WindowHandle"] == 100
        assert calls[1][1]["TabIndex"] == 1

    def test_focus_no_match_raises(self):
        tm = TabManager(self.bridge)
        self.bridge.run.side_effect = [self.sample_tabs]
        with pytest.raises(ValueError, match="No tabs matching"):
            tm.focus("nonexistent_xyz_12345")
