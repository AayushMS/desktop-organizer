from __future__ import annotations

from rapidfuzz import fuzz
from desktop_organizer.bridge import Bridge


class TabManager:
    def __init__(self, bridge: Bridge, threshold: int = 60):
        self.bridge = bridge
        self.threshold = threshold

    def list(self) -> list[dict]:
        return self.bridge.run("list-tabs")

    def find(self, query: str) -> list[dict]:
        """Fuzzy search across all tab titles. Returns list of {tab, window_handle, window_title, tab_index}."""
        all_tabs = self.list()
        results = []

        for window in all_tabs:
            for i, tab in enumerate(window["tabs"]):
                score = fuzz.token_set_ratio(query.lower(), tab["title"].lower())
                if score >= self.threshold:
                    results.append({
                        "tab": tab,
                        "window_handle": window["handle"],
                        "window_title": window["windowTitle"],
                        "tab_index": i,
                        "score": score,
                    })

        results.sort(key=lambda x: -x["score"])
        return results

    def focus(self, query: str) -> dict:
        """Find and activate a tab by query. Returns the matched tab info."""
        results = self.find(query)
        if not results:
            raise ValueError(f"No tabs matching '{query}'")

        best = results[0]
        self.bridge.run(
            "focus-tab",
            WindowHandle=best["window_handle"],
            TabIndex=best["tab_index"],
        )
        return best
