"""
Cross-process integration tests for Redis governance backend.

These tests use a real Redis instance (not mocks) to verify:
- Atomic reservation across concurrent processes
- Persistent state survives process restarts
- Budget enforcement works across independent clients
- Runtime failures always fail closed
"""

import os
import time
import subprocess
import sys
import redis
import pytest
from api.main import RedisGovernanceState, _normalize_query


def _get_redis_url() -> str:
    """Get Redis URL from environment or use test default."""
    return os.environ.get("CAMPUSPULSE_REDIS_URL", "redis://localhost:6379/1")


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


def test_redis_governance_basic_persistence(redis_url):
    """Verify basic state persistence across operations."""
    state = RedisGovernanceState(redis_url)
    client_id = "test-client"
    query_key = "test-query"
    now = time.time()

    assert state.reserve_query(client_id, query_key, now) is True
    assert state.query_count(client_id, query_key, now) == 1
    assert state.total_query_count(client_id, now) == 1


def test_redis_governance_budget_enforcement(redis_url):
    """Verify budget enforcement blocks queries beyond limit."""
    os.environ["CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET"] = "3"
    try:
        state = RedisGovernanceState(redis_url)
        client_id = "budget-test-client"
        now = time.time()

        # First 3 queries should succeed.
        for i in range(3):
            result = state.reserve_query(client_id, f"query-{i}", now)
            assert result is True, f"Query {i} should succeed"

        # 4th query should be rejected (budget exhausted).
        result = state.reserve_query(client_id, "query-overflow", now)
        assert result is False, "4th query should be rejected"
    finally:
        os.environ.pop("CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET", None)


def test_redis_governance_per_query_budget(redis_url):
    """Verify per-query budget enforcement."""
    os.environ["CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET"] = "3"
    try:
        state = RedisGovernanceState(redis_url)
        client_id = "per-query-test"
        query_key = "same-query"
        now = time.time()

        # Same query 3 times should succeed.
        for i in range(3):
            result = state.reserve_query(client_id, query_key, now)
            assert result is True, f"Query {i} should succeed"

        # 4th same query should fail (per-query limit).
        result = state.reserve_query(client_id, query_key, now)
        assert result is False, "4th identical query should be rejected"
    finally:
        os.environ.pop("CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET", None)


def test_redis_governance_fingerprint_limit(redis_url):
    """Verify bounded fingerprint count prevents unbounded key growth."""
    state = RedisGovernanceState(redis_url)
    client_id = "fingerprint-test"
    now = time.time()

    max_fps = RedisGovernanceState.MAX_FINGERPRINTS_PER_CLIENT

    # Create max fingerprints.
    for i in range(max_fps):
        result = state.reserve_query(client_id, f"query-{i}", now)
        assert result is True, f"Query {i} should succeed"

    # Next query should fail due to fingerprint limit.
    result = state.reserve_query(client_id, "query-overflow", now)
    assert result is False, "Query beyond fingerprint limit should fail"


def test_redis_governance_rolling_window(redis_url):
    """Verify rolling window expiration."""
    os.environ["CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET"] = "2"
    os.environ["CAMPUSPULSE_GOVERNANCE_WINDOW_SECONDS"] = "60"
    try:
        state = RedisGovernanceState(redis_url)
        client_id = "window-test"
        now = time.time()

        # Use 2 queries.
        assert state.reserve_query(client_id, "q1", now) is True
        assert state.reserve_query(client_id, "q2", now) is True

        # 3rd should fail.
        assert state.reserve_query(client_id, "q3", now) is False

        # Simulate time passage (61 seconds later).
        future = now + 61

        # Old queries should be expired, new query should succeed.
        assert state.reserve_query(client_id, "q3", future) is True
    finally:
        os.environ.pop("CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET", None)
        os.environ.pop("CAMPUSPULSE_GOVERNANCE_WINDOW_SECONDS", None)


def test_cross_process_atomicity(redis_url):
    """Verify atomic reservation across independent processes.

    This test spawns multiple processes that concurrently attempt to reserve
    queries, verifying that the Lua script prevents race conditions.
    """
    os.environ["CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET"] = "10"
    try:
        # Create a script that processes will run.
        script = f'''
import sys
sys.path.insert(0, r"{os.getcwd()}")
import os
os.environ["CAMPUSPULSE_REDIS_URL"] = "{redis_url}"
from api.main import RedisGovernanceState
import time

state = RedisGovernanceState("{redis_url}")
client_id = "concurrent-client"
query_key = "concurrent-query"
now = time.time()

# Each process tries to reserve 3 queries.
results = []
for i in range(3):
    result = state.reserve_query(client_id, f"{{query_key}}-{{i}}", now)
    results.append(result)

# Print results for parent to collect.
print(",".join(str(r) for r in results))
'''
        # Write script to temp file.
        script_path = os.path.join(os.getcwd(), "test_concurrent_script.py")
        with open(script_path, "w") as f:
            f.write(script)

        try:
            # Spawn 5 concurrent processes, each trying to reserve 3 queries.
            # Total attempts: 15, budget: 10, so exactly 10 should succeed.
            procs = [
                subprocess.Popen(
                    [sys.executable, script_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                for _ in range(5)
            ]

            # Collect results.
            all_results = []
            for proc in procs:
                stdout, stderr = proc.communicate(timeout=10)
                if stdout:
                    results = stdout.decode().strip().split(",")
                    all_results.extend([r == "True" for r in results if r])

            # Exactly 10 should have succeeded.
            success_count = sum(all_results)
            assert success_count == 10, (
                f"Expected exactly 10 successes, got {success_count}. "
                f"Results: {all_results}"
            )
        finally:
            if os.path.exists(script_path):
                os.remove(script_path)
    finally:
        os.environ.pop("CAMPUSPULSE_GOVERNANCE_QUERY_BUDGET", None)


def test_redis_unavailable_fails_closed():
    """Verify that unavailable Redis causes reservation to fail (raise)."""
    # Use a Redis URL that doesn't exist.
    bad_url = "redis://localhost:9999/0"

    with pytest.raises(Exception):
        state = RedisGovernanceState(bad_url)
        now = time.time()
        state.reserve_query("test-client", "test-query", now)
