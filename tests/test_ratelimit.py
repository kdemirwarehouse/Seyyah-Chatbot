from datetime import date

from seyyah.ratelimit import DailyCap, RateLimiter


def test_rate_limiter_blocks_then_recovers():
    now = [0.0]
    rl = RateLimiter(limit=3, window=60, clock=lambda: now[0])
    assert [rl.allow("a") for _ in range(4)] == [True, True, True, False]
    assert rl.allow("b")  # başka anahtar etkilenmez
    assert 1 <= rl.retry_after("a") <= 61
    now[0] = 61
    assert rl.allow("a") and rl.retry_after("a") == 0


def test_daily_cap_resets_on_new_day():
    day = [date(2026, 1, 1)]
    cap = DailyCap(2, today=lambda: day[0])
    assert [cap.try_consume() for _ in range(3)] == [True, True, False]
    day[0] = date(2026, 1, 2)
    assert cap.try_consume() and cap.used == 1
