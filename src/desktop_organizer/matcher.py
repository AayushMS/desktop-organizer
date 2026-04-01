from rapidfuzz import fuzz, process


class AppMatcher:
    def __init__(self, windows: list[dict], threshold: int = 60):
        self.windows = windows
        self.threshold = threshold

    def match(self, query: str) -> list[dict]:
        """Match windows by query. Supports 'app_name' or 'app_name title_substring'."""
        query = query.strip()
        parts = query.split(maxsplit=1)
        app_query = parts[0]
        title_filter = parts[1] if len(parts) > 1 else None

        # First try: exact process name match (case-insensitive)
        exact = [w for w in self.windows if w["processName"].lower() == app_query.lower()]

        if not exact:
            # Fuzzy match against process name and title
            candidates = {}
            for w in self.windows:
                name_score = fuzz.partial_ratio(app_query.lower(), w["processName"].lower())
                title_score = fuzz.partial_ratio(app_query.lower(), w["title"].lower())
                best_score = max(name_score, title_score)
                if best_score >= self.threshold:
                    handle = w["handle"]
                    if handle not in candidates or candidates[handle][1] < best_score:
                        candidates[handle] = (w, best_score)

            exact = [w for w, _score in sorted(candidates.values(), key=lambda x: -x[1])]

        if title_filter and exact:
            filtered = [
                w for w in exact
                if fuzz.partial_ratio(title_filter.lower(), w["title"].lower()) >= self.threshold
            ]
            return filtered

        return exact

    def best_match(self, query: str) -> dict | None:
        """Return the single best matching window, or None."""
        matches = self.match(query)
        return matches[0] if matches else None
