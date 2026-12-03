import threading
import time
from typing import Any, Callable, Optional, TypeVar

from app.core.config import settings

T = TypeVar("T")


class PublicMarketplaceCache:
    """Thread-safe in-process TTL cache for anonymous public marketplace read models.

    Private/user-specific data must never be stored in this cache. Any catalog,
    listing, inventory, reservation, or order mutation bumps the global generation
    counter via ``invalidate()`` so readers immediately see fresh database state.
    """

    def __init__(self, max_entries: int = 512) -> None:
        self._lock = threading.RLock()
        self._max_entries = max_entries
        self._version = 1
        self._entries: dict[str, tuple[float, int, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        if settings.ENVIRONMENT == "test":
            return None
        now = time.monotonic()
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            expires_at, version, value = entry
            if version != self._version or expires_at <= now:
                self._entries.pop(key, None)
                return None
            return value

    def set(self, key: str, value: Any, *, ttl_seconds: float) -> Any:
        if settings.ENVIRONMENT == "test" or ttl_seconds <= 0:
            return value
        expires_at = time.monotonic() + ttl_seconds
        with self._lock:
            if len(self._entries) >= self._max_entries:
                self._prune_locked()
            self._entries[key] = (expires_at, self._version, value)
        return value

    def get_or_load(self, key: str, *, ttl_seconds: float, loader: Callable[[], T]) -> T:
        if settings.ENVIRONMENT == "test" or ttl_seconds <= 0:
            return loader()
        cached = self.get(key)
        if cached is not None:
            return cached
        with self._lock:
            # Double-check after acquiring lock to avoid thundering-herd DB stamps
            cached = self.get(key)
            if cached is not None:
                return cached
            version_before = self._version
        loaded = loader()
        with self._lock:
            if self._version == version_before:
                self._entries[key] = (
                    time.monotonic() + ttl_seconds,
                    self._version,
                    loaded,
                )
                if len(self._entries) > self._max_entries:
                    self._prune_locked()
        return loaded

    def invalidate(self) -> int:
        with self._lock:
            self._version += 1
            self._entries.clear()
            return self._version

    def _prune_locked(self) -> None:
        now = time.monotonic()
        expired_keys = [
            k for k, (exp, ver, _) in self._entries.items() if ver != self._version or exp <= now
        ]
        for k in expired_keys:
            self._entries.pop(k, None)
        while len(self._entries) >= self._max_entries:
            oldest_key = next(iter(self._entries))
            self._entries.pop(oldest_key, None)


marketplace_cache = PublicMarketplaceCache()


def invalidate_marketplace_cache() -> None:
    """Invalidate cached anonymous public marketplace data after catalog/inventory mutations."""
    marketplace_cache.invalidate()
