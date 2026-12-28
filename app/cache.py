"""Small in-memory LRU cache with expiry."""

import hashlib
import time
from collections import OrderedDict
from collections.abc import Callable

from pydantic import BaseModel


def request_key(request: BaseModel) -> str:
    # Hashing means visitors' text is not kept as a cache key.
    return hashlib.sha256(request.model_dump_json().encode()).hexdigest()


class TTLCache[V]:
    def __init__(self, max_size: int, ttl_s: float, clock: Callable[[], float] = time.monotonic):
        self._max_size = max_size
        self._ttl = ttl_s
        self._clock = clock
        self._items: OrderedDict[str, tuple[float, V]] = OrderedDict()

    def get(self, key: str) -> V | None:
        item = self._items.get(key)
        if item is None:
            return None
        expires, value = item
        if self._clock() >= expires:
            del self._items[key]
            return None
        self._items.move_to_end(key)
        return value

    def set(self, key: str, value: V) -> None:
        self._items[key] = (self._clock() + self._ttl, value)
        self._items.move_to_end(key)
        while len(self._items) > self._max_size:
            self._items.popitem(last=False)
