from datetime import date

from app.cache import TTLCache
from app.rate_limit import DailyCap, RateLimiter


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


def test_blocks_over_limit_and_reports_wait():
    clock = Clock()
    limiter = RateLimiter(2, 60, clock)
    assert limiter.hit("a") is None
    clock.now = 10
    assert limiter.hit("a") is None
    clock.now = 20
    assert limiter.hit("a") == 40


def test_window_slides():
    clock = Clock()
    limiter = RateLimiter(2, 60, clock)
    limiter.hit("a")
    clock.now = 30
    limiter.hit("a")
    clock.now = 60  # only the first hit has expired
    assert limiter.hit("a") is None
    assert limiter.hit("a") == 30


def test_keys_are_independent_and_blocked_hits_do_not_extend_the_block():
    clock = Clock()
    limiter = RateLimiter(1, 60, clock)
    limiter.hit("a")
    clock.now = 59
    assert limiter.hit("a") == 1
    assert limiter.hit("b") is None
    clock.now = 60
    assert limiter.hit("a") is None


def test_idle_keys_are_forgotten():
    clock = Clock()
    limiter = RateLimiter(1, 60, clock)
    for i in range(100):
        limiter.hit(str(i))
    clock.now = 61
    limiter.hit("new")
    assert set(limiter._hits) == {"new"}


def test_daily_cap_resets_next_day():
    day = [date(2026, 1, 1)]
    cap = DailyCap(1, lambda: day[0])
    assert cap.try_acquire()
    assert not cap.try_acquire()
    day[0] = date(2026, 1, 2)
    assert cap.try_acquire()


def test_cache_expiry_and_lru_eviction():
    clock = Clock()
    cache = TTLCache(2, 10, clock)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.get("a")
    cache.set("c", 3)
    assert (cache.get("a"), cache.get("b"), cache.get("c")) == (1, None, 3)
    clock.now = 10
    assert cache.get("a") is None
