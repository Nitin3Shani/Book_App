from unittest.mock import AsyncMock

import pytest

from src.db import redis_client


@pytest.mark.anyio
async def test_consume_rate_limit_buckets_runs_atomic_redis_script(
    anyio_backend, monkeypatch
):
    execute_script = AsyncMock(return_value=42)
    monkeypatch.setattr(redis_client.token_blocklist, "eval", execute_script)

    retry_after = await redis_client.consume_rate_limit_buckets(
        [("login:email:hashed", 5), ("login:ip:hashed", 30)],
        900,
    )

    assert retry_after == 42
    execute_script.assert_awaited_once_with(
        redis_client.RATE_LIMIT_SCRIPT,
        2,
        "login:email:hashed",
        "login:ip:hashed",
        "5",
        "30",
        "900",
    )


@pytest.mark.anyio
async def test_consume_rate_limit_buckets_rejects_nonpositive_limits(anyio_backend):
    with pytest.raises(ValueError, match="must be positive"):
        await redis_client.consume_rate_limit_buckets([("login", 0)], 900)
