"In-memory Redis substitute used by tests so matching and location flows do not need a Redis server."

"""In-memory Redis test double supporting GEO, List, Set, String, and Hash operations."""

import math


def _haversine_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class InMemoryRedis:
    """Minimal Redis double matching redis-py commands used by RideSync."""

    def __init__(self):
        self.geo: dict[str, dict[str, tuple[float, float]]] = {}
        self.lists: dict[str, list[str]] = {}
        self.sets: dict[str, set[str]] = {}
        self.strings: dict[str, str] = {}
        self.hashes: dict[str, dict[str, str]] = {}

    def geoadd(self, name: str, values) -> int:
        lon, lat, member = float(values[0]), float(values[1]), str(values[2])
        bucket = self.geo.setdefault(name, {})
        existed = member in bucket
        bucket[member] = (lon, lat)
        return 0 if existed else 1

    def geosearch(self, name: str, *, longitude: float, latitude: float, radius: float, unit: str = "km", **_kwargs):
        bucket = self.geo.get(name, {})
        radius_km = radius / 1000.0 if unit == "m" else radius
        matches = []
        for member, (lon, lat) in bucket.items():
            if _haversine_km(longitude, latitude, lon, lat) <= radius_km:
                matches.append(member)
        return matches

    def zrem(self, name: str, *members: str) -> int:
        bucket = self.geo.get(name, {})
        removed = 0
        for member in members:
            if str(member) in bucket:
                del bucket[str(member)]
                removed += 1
        return removed

    def rpush(self, name: str, *values: str) -> int:
        lst = self.lists.setdefault(name, [])
        for val in values:
            lst.append(str(val))
        return len(lst)

    def lrange(self, name: str, start: int, end: int) -> list[str]:
        lst = self.lists.get(name, [])
        if end == -1:
            return lst[start:]
        return lst[start : end + 1]

    def lrem(self, name: str, count: int, value: str) -> int:
        lst = self.lists.get(name, [])
        target = str(value)
        removed = 0
        if count == 0:
            new_lst = [item for item in lst if item != target]
            removed = len(lst) - len(new_lst)
            self.lists[name] = new_lst
        return removed

    def sadd(self, name: str, *values: str) -> int:
        s = self.sets.setdefault(name, set())
        before = len(s)
        for val in values:
            s.add(str(val))
        return len(s) - before

    def smembers(self, name: str) -> set[str]:
        return set(self.sets.get(name, set()))

    def set(self, name: str, value: str) -> bool:
        self.strings[name] = str(value)
        return True

    def get(self, name: str) -> str | None:
        return self.strings.get(name)

    def hset(self, name: str, mapping: dict[str, str] | None = None) -> int:
        h = self.hashes.setdefault(name, {})
        added = 0
        for k, v in (mapping or {}).items():
            if k not in h:
                added += 1
            h[str(k)] = str(v)
        return added

    def hgetall(self, name: str) -> dict[str, str]:
        return dict(self.hashes.get(name, {}))

    def delete(self, *names: str) -> int:
        deleted = 0
        for name in names:
            for store in (self.geo, self.lists, self.sets, self.strings, self.hashes):
                if name in store:
                    del store[name]
                    deleted += 1
        return deleted
