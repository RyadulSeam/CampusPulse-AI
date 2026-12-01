"""
Cross-process integration tests for Redis rate limiting backend (Phase C1).

These tests use a real Redis instance (not mocks) to verify:
- Atomic sliding-window rate limiting across concurrent processes
- Persistent state survives process restarts
- Budget enforcement works across independent clients
- Retry-After header is set on rejection
- Runtime failures always fail closed
"""

import os
import time
import subprocess
import sys
import redis
import pytest
from api.main import RedisRateLimiter


def _get_redis_url() -> str:
    """Get Redis URL from environment or use test default."""
    return os.environ.get("CAMPUSPULSE_REDIS_URL", "redis://localhost:6379/2")


def _redis_available(url: str) -> bool:
    """Check if Redis is available at the given URL."""
    try:
        r = redis.from_url(url, decode_responses=True)
        r.ping()
        return True
    except Exception:
        return False


@pytest.fixture
def redis_url():
    """Provide Redis URL and skip tests if Redis unavailable."""
    url = _get_redis_url()
    if not _redis_available(url):
        pytest.skip(f"Redis not available at {url}")
    r = redis.from_url(url, decode_responses=True)
    r.flushdb()
    yield url
    r.flushdb()


def test_redis_rate_limit_basic_sliding_window(redis_url):
    """Verify basic sliding window acceptance and rejection."""
    os.environ["CAMPUSPULSE_RATE_LIMIT_MAX"] = "3"
    os.environ["CAMPUSPULSE_RATE_LIMIT_WINDOW"] = "60"
    try:
        limiter = RedisRateLimiter(redis_url)
        client_id = "test-client"
        now = time.time()

        # First 3 requests should succeed.
        for i in range(3):
            accepted, retry_after = limiter.check_limit(client_id, now)
            assert accepted is True, f"Request {i} should succeed"
            assert retry_after is None

        # 4th request should be rejected with a retry_after.
        accepted, retry_after = limiter.check_limit(client_id, now)
        assert accepted is False, "4th request should be rejected"
        assert retry_after is not None and retry_after > 0
    finally:
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_MAX", None)
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_WINDOW", None)


def test_redis_rate_limit_client_isolation(redis_url):
    """Verify rate limits are per-client, not global."""
    os.environ["CAMPUSPULSE_RATE_LIMIT_MAX"] = "2"
    os.environ["CAMPUSPULSE_RATE_LIMIT_WINDOW"] = "60"
    try:
        limiter = RedisRateLimiter(redis_url)
        now = time.time()

        # Client A uses up its budget.
        assert limiter.check_limit("client-a", now) == (True, None)
        assert limiter.check_limit("client-a", now) == (True, None)
        assert limiter.check_limit("client-a", now)[0] is False

        # Client B should still be able to make requests.
        assert limiter.check_limit("client-b", now) == (True, None)
    finally:
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_MAX", None)
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_WINDOW", None)


def test_redis_rate_limit_rolling_window_expiration(redis_url):
    """Verify that expired window entries free capacity."""
    os.environ["CAMPUSPULSE_RATE_LIMIT_MAX"] = "2"
    os.environ["CAMPUSPULSE_RATE_LIMIT_WINDOW"] = "60"
    try:
        limiter = RedisRateLimiter(redis_url)
        client_id = "window-test"
        now = time.time()

        # Use up the budget.
        assert limiter.check_limit(client_id, now)[0] is True
        assert limiter.check_limit(client_id, now)[0] is True
        assert limiter.check_limit(client_id, now)[0] is False

        # Simulate time passage (61 seconds later) — old entries expire.
        future = now + 61
        assert limiter.check_limit(client_id, future)[0] is True
    finally:
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_MAX", None)
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_WINDOW", None)


def test_redis_rate_limit_cross_process_atomicity(redis_url):
    """Verify atomic rate limiting across independent processes.

    Multiple processes concurrently reserve slots; the Lua script prevents
    race conditions so exactly `max_requests` succeed in total.
    """
    os.environ["CAMPUSPULSE_RATE_LIMIT_MAX"] = "10"
    os.environ["CAMPUSPULSE_RATE_LIMIT_WINDOW"] = "60"
    try:
        script = f'''
import sys
sys.path.insert(0, r"{os.getcwd()}")
import os
os.environ["CAMPUSPULSE_REDIS_URL"] = "{redis_url}"
from api.main import RedisRateLimiter
import time

limiter = RedisRateLimiter("{redis_url}")
# All processes hammer the SAME client ID so they compete for the same budget.
client_id = "concurrent-client"
now = time.time()

# Each process tries to reserve 3 requests.
results = []
for i in range(3):
    accepted, _ = limiter.check_limit(client_id, now)
    results.append(accepted)

# Print results for parent to collect.
print(",".join("1" if r else "0" for r in results))
'''
        script_path = os.path.join(os.getcwd(), "test_concurrent_rate_limit.py")
        with open(script_path, "w") as f:
            f.write(script)

        try:
            procs = [
                subprocess.Popen(
                    [sys.executable, script_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                for _ in range(5)
            ]

            all_results = []
            for proc in procs:
                stdout, stderr = proc.communicate(timeout=10)
                if stdout:
                    results = stdout.decode().strip().split(",")
                    all_results.extend([r == "1" for r in results if r])

            success_count = sum(all_results)
            # Budget is 10; exactly 10 should succeed (atomicity prevents >10).
            assert success_count == 10, (
                f"Expected exactly 10 successes, got {success_count}. "
                f"Results: {all_results}"
            )
        finally:
            if os.path.exists(script_path):
                os.remove(script_path)
    finally:
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_MAX", None)
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_WINDOW", None)


def test_redis_rate_limit_persists_across_instances(redis_url):
    """Verify state persists across separate limiter instances."""
    os.environ["CAMPUSPULSE_RATE_LIMIT_MAX"] = "2"
    os.environ["CAMPUSPULSE_RATE_LIMIT_WINDOW"] = "60"
    try:
        now = time.time()
        limiter1 = RedisRateLimiter(redis_url)
        assert limiter1.check_limit("persist-client", now)[0] is True
        assert limiter1.check_limit("persist-client", now)[0] is True
        assert limiter1.check_limit("persist-client", now)[0] is False

        # A new instance must see the same state.
        limiter2 = RedisRateLimiter(redis_url)
        assert limiter2.check_limit("persist-client", now)[0] is False
    finally:
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_MAX", None)
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_WINDOW", None)


def test_redis_unavailable_fails_closed():
    """Verify that unavailable Redis causes check_limit to raise."""
    bad_url = "redis://localhost:9999/0"

    with pytest.raises(Exception):
        limiter = RedisRateLimiter(bad_url)
        now = time.time()
        limiter.check_limit("test-client", now)


def test_retry_after_is_positive_when_rejected(redis_url):
    """Verify retry_after is set and positive when budget exhausted."""
    os.environ["CAMPUSPULSE_RATE_LIMIT_MAX"] = "1"
    os.environ["CAMPUSPULSE_RATE_LIMIT_WINDOW"] = "60"
    try:
        limiter = RedisRateLimiter(redis_url)
        now = time.time()
        assert limiter.check_limit("retry-client", now)[0] is True
        accepted, retry_after = limiter.check_limit("retry-client", now)
        assert accepted is False
        assert retry_after is not None
        assert retry_after > 0
        assert retry_after <= 60
    finally:
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_MAX", None)
        os.environ.pop("CAMPUSPULSE_RATE_LIMIT_WINDOW", None)
