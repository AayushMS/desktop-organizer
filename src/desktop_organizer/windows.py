from __future__ import annotations

from desktop_organizer.bridge import Bridge
from desktop_organizer.config import Config, DEFAULT_SNAP_ZONES
from desktop_organizer.matcher import AppMatcher


class WindowManager:
    def __init__(self, bridge: Bridge, config: Config | None = None):
        self.bridge = bridge
        self.config = config
        self._screen_info = None

    @property
    def screen_info(self) -> dict:
        if self._screen_info is None:
            self._screen_info = self.bridge.run("get-screen-info")
        return self._screen_info

    def list(self) -> list[dict]:
        return self.bridge.run("list-windows")

    def _match(self, query: str) -> list[dict]:
        windows = self.list()
        threshold = self.config.fuzzy_threshold if self.config else 60
        matcher = AppMatcher(windows, threshold=threshold)
        matches = matcher.match(query)
        if not matches:
            raise ValueError(f"No windows matching '{query}'")
        return matches

    def snap(self, query: str, position: str) -> list[dict]:
        matches = self._match(query)
        snap_zones = self.config.snap_zones if self.config else DEFAULT_SNAP_ZONES

        if position == "maximized":
            for w in matches:
                self.bridge.run("show-window", Handle=w["handle"], State="maximize")
            return matches

        if position == "minimized":
            for w in matches:
                self.bridge.run("show-window", Handle=w["handle"], State="minimize")
            return matches

        zone = snap_zones.get(position)
        if not zone:
            raise ValueError(f"Unknown snap position '{position}'. Options: {', '.join(snap_zones.keys())}, maximized, minimized")

        sw = self.screen_info["workingWidth"]
        sh = self.screen_info["workingHeight"]
        x = int(zone["x"] * sw)
        y = int(zone["y"] * sh)
        width = int(zone["width"] * sw)
        height = int(zone["height"] * sh)

        for w in matches:
            self.bridge.run("move-window", Handle=w["handle"], X=x, Y=y, Width=width, Height=height)
        return matches

    def move(self, query: str, x: int, y: int) -> list[dict]:
        matches = self._match(query)
        for w in matches:
            self.bridge.run(
                "move-window",
                Handle=w["handle"],
                X=x,
                Y=y,
                Width=w["width"],
                Height=w["height"],
            )
        return matches

    def resize(self, query: str, width: int, height: int) -> list[dict]:
        matches = self._match(query)
        for w in matches:
            self.bridge.run(
                "move-window",
                Handle=w["handle"],
                X=w["x"],
                Y=w["y"],
                Width=width,
                Height=height,
            )
        return matches

    def focus(self, query: str) -> dict:
        matches = self._match(query)
        w = matches[0]
        self.bridge.run("set-foreground", Handle=w["handle"])
        return w

    def close(self, query: str) -> list[dict]:
        matches = self._match(query)
        for w in matches:
            self.bridge.run("close-window", Handle=w["handle"])
        return matches
