import pytest
from desktop_organizer.matcher import AppMatcher


class TestAppMatcher:
    def setup_method(self):
        self.windows = [
            {"processName": "chrome", "title": "Claude - Google Chrome", "handle": 100},
            {"processName": "chrome", "title": "Islington College - Google Chrome", "handle": 200},
            {"processName": "Code", "title": "main.py - project - Visual Studio Code", "handle": 300},
            {"processName": "Spotify", "title": "Spotify Premium", "handle": 400},
            {"processName": "WindowsTerminal", "title": "Ubuntu", "handle": 500},
            {"processName": "claude", "title": "Claude", "handle": 600},
        ]
        self.matcher = AppMatcher(self.windows, threshold=60)

    def test_exact_process_name_match(self):
        matches = self.matcher.match("chrome")
        assert len(matches) == 2
        assert all(w["processName"] == "chrome" for w in matches)

    def test_fuzzy_match_by_title(self):
        matches = self.matcher.match("spotify")
        assert len(matches) == 1
        assert matches[0]["handle"] == 400

    def test_fuzzy_match_vscode(self):
        matches = self.matcher.match("code")
        assert any(w["handle"] == 300 for w in matches)

    def test_match_with_title_filter(self):
        matches = self.matcher.match("chrome islington")
        assert len(matches) == 1
        assert matches[0]["handle"] == 200

    def test_match_with_title_filter_claude(self):
        matches = self.matcher.match("chrome claude")
        assert len(matches) == 1
        assert matches[0]["handle"] == 100

    def test_no_match_returns_empty(self):
        matches = self.matcher.match("nonexistent")
        assert matches == []

    def test_case_insensitive(self):
        matches = self.matcher.match("CHROME")
        assert len(matches) == 2

    def test_partial_match(self):
        matches = self.matcher.match("spot")
        assert len(matches) == 1
        assert matches[0]["handle"] == 400

    def test_terminal_match(self):
        matches = self.matcher.match("terminal")
        assert len(matches) == 1
        assert matches[0]["handle"] == 500

    def test_best_match_returns_single(self):
        match = self.matcher.best_match("spotify")
        assert match is not None
        assert match["handle"] == 400

    def test_best_match_returns_none_for_no_match(self):
        match = self.matcher.best_match("nonexistent")
        assert match is None
