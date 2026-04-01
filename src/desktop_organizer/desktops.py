from desktop_organizer.bridge import Bridge
from desktop_organizer.matcher import AppMatcher


class DesktopManager:
    def __init__(self, bridge: Bridge, threshold: int = 60):
        self.bridge = bridge
        self.threshold = threshold

    def list(self) -> list[dict]:
        return self.bridge.run("list-desktops")

    def _resolve_desktop_index(self, name_or_index) -> int:
        if isinstance(name_or_index, int):
            return name_or_index
        desktops = self.list()
        for d in desktops:
            if d["name"].lower() == str(name_or_index).lower():
                return d["index"]
        raise ValueError(f"No desktop named '{name_or_index}'")

    def rename(self, name_or_index, new_name: str) -> dict:
        index = self._resolve_desktop_index(name_or_index)
        return self.bridge.run("rename-desktop", Index=index, Name=new_name)

    def create(self, name: str = "") -> dict:
        return self.bridge.run("create-desktop", Name=name)

    def switch(self, name_or_index) -> dict:
        index = self._resolve_desktop_index(name_or_index)
        return self.bridge.run("switch-desktop", Index=index)

    def move_window(self, app_query: str, desktop_name_or_index) -> dict:
        if isinstance(desktop_name_or_index, int):
            target_index = desktop_name_or_index
        else:
            target_index = self._resolve_desktop_index(desktop_name_or_index)

        desktops = self.list()
        while target_index >= len(desktops):
            self.bridge.run("create-desktop", Name="")
            desktops = self.list()

        windows = self.bridge.run("list-windows")
        matcher = AppMatcher(windows, threshold=self.threshold)
        match = matcher.best_match(app_query)
        if not match:
            raise ValueError(f"No windows matching '{app_query}'")

        return self.bridge.run("move-to-desktop", Handle=match["handle"], DesktopIndex=target_index)
