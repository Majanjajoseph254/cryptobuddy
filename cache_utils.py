"""Simple file-based TTL cache for market data.

Uses `shelve` for persistence with a small wrapper storing timestamped entries.
Not intended for high concurrency or production use — just a helpful local cache.
"""
import shelve
import time
import threading
from typing import Optional

_CACHE_FILE = "cryptobuddy_cache.db"
_LOCK = threading.Lock()

class MarketCache:
    @staticmethod
    def get(key: str, max_age_seconds: int = 300) -> Optional[dict]:
        now = time.time()
        with _LOCK, shelve.open(_CACHE_FILE) as db:
            entry = db.get(key)
            if not entry:
                return None
            ts, value = entry.get('ts'), entry.get('value')
            if now - ts > max_age_seconds:
                # stale
                try:
                    del db[key]
                except Exception:
                    pass
                return None
            return value

    @staticmethod
    def set(key: str, value: dict) -> None:
        with _LOCK, shelve.open(_CACHE_FILE) as db:
            db[key] = {"ts": time.time(), "value": value}

    @staticmethod
    def clear():
        with _LOCK, shelve.open(_CACHE_FILE) as db:
            db.clear()
