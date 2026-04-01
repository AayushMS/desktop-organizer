from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from desktop_organizer.bridge import Bridge
from desktop_organizer.matcher import AppMatcher

APP_CATEGORIES = {
    "coding": ["Code", "WindowsTerminal", "cmd", "powershell", "idea", "pycharm", "webstorm"],
    "browsing": ["chrome", "msedge", "firefox"],
    "communication": ["Teams", "Slack", "Discord", "Zoom"],
    "media": ["Spotify", "vlc", "mpv"],
    "office": ["WINWORD", "EXCEL", "POWERPNT", "OUTLOOK"],
    "design": ["figma", "Photoshop", "Illustrator"],
}


class ProfileManager:
    def __init__(self, bridge: Bridge, profiles_dir: Path | None = None, threshold: int = 60):
        self.bridge = bridge
        self.profiles_dir = profiles_dir or (Path.home() / ".config" / "desktop-organizer" / "profiles")
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        self.threshold = threshold

    def save(self, name: str) -> dict:
        windows = self.bridge.run("list-windows")
        desktops = self.bridge.run("list-desktops")

        profile = {
            "name": name,
            "created": datetime.now(timezone.utc).isoformat(),
            "desktops": [
                {"index": d["index"], "name": d["name"]}
                for d in desktops
            ],
            "windows": [
                {
                    "app": w["processName"],
                    "title_match": w["title"],
                    "desktop": self._find_window_desktop(w["handle"], desktops),
                    "state": w["state"],
                    "x": w["x"],
                    "y": w["y"],
                    "width": w["width"],
                    "height": w["height"],
                }
                for w in windows
            ],
        }

        profile_file = self.profiles_dir / f"{name}.json"
        profile_file.write_text(json.dumps(profile, indent=2))
        return profile

    def _find_window_desktop(self, handle: int, desktops: list[dict]) -> int:
        for d in desktops:
            if handle in d.get("windows", []):
                return d["index"]
        return 0

    def load(self, name: str) -> dict:
        profile_file = self.profiles_dir / f"{name}.json"
        if not profile_file.exists():
            raise ValueError(f"No profile named '{name}'")

        profile = json.loads(profile_file.read_text())

        for d in profile.get("desktops", []):
            if d.get("name"):
                self.bridge.run("rename-desktop", Index=d["index"], Name=d["name"])

        current_windows = self.bridge.run("list-windows")
        matcher = AppMatcher(current_windows, threshold=self.threshold)
        missing_apps = []

        for pw in profile.get("windows", []):
            match = matcher.best_match(pw["app"])
            if not match:
                missing_apps.append(pw["app"])
                continue

            if "desktop" in pw:
                self.bridge.run("move-to-desktop", Handle=match["handle"], DesktopIndex=pw["desktop"])

            if pw.get("state") == "maximized":
                self.bridge.run("show-window", Handle=match["handle"], State="maximize")
            elif pw.get("state") == "minimized":
                self.bridge.run("show-window", Handle=match["handle"], State="minimize")
            else:
                self.bridge.run(
                    "move-window",
                    Handle=match["handle"],
                    X=pw.get("x", 0),
                    Y=pw.get("y", 0),
                    Width=pw.get("width", 800),
                    Height=pw.get("height", 600),
                )

        profile["missing_apps"] = missing_apps
        return profile

    def list(self) -> list[str]:
        return sorted([f.stem for f in self.profiles_dir.glob("*.json")])

    def delete(self, name: str) -> None:
        profile_file = self.profiles_dir / f"{name}.json"
        if not profile_file.exists():
            raise ValueError(f"No profile named '{name}'")
        profile_file.unlink()

    def suggest(self) -> dict:
        windows = self.bridge.run("list-windows")
        app_names = [w["processName"].lower() for w in windows]

        category_counts = {}
        for category, apps in APP_CATEGORIES.items():
            count = sum(1 for a in app_names if any(a == app.lower() for app in apps))
            if count > 0:
                category_counts[category] = count

        if category_counts:
            dominant = max(category_counts, key=category_counts.get)
        else:
            dominant = "general"

        return {
            "name": dominant,
            "apps": [w["processName"] for w in windows],
            "categories": category_counts,
        }
