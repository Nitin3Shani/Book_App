import redis.asyncio as aioredis
from src.config import settings

JTI_EXPIRY = 3600
SESSION_EXPIRY = 30 * 24 * 60 * 60

token_blocklist = aioredis.from_url(settings.REDIS_URL)
RATE_LIMIT_SCRIPT = """
local retry_after = 0
local window_seconds = tonumber(ARGV[#KEYS + 1])

for i, key in ipairs(KEYS) do
    local count = redis.call("INCR", key)
    if count == 1 then
        redis.call("EXPIRE", key, window_seconds)
    end

    if count > tonumber(ARGV[i]) then
        local ttl = redis.call("TTL", key)
        if ttl <= 0 then
            ttl = window_seconds
        end
        if ttl > retry_after then
            retry_after = ttl
        end
    end
end

return retry_after
"""

async def add_jti_to_blocklist(jti: str, expires_in: int = JTI_EXPIRY) -> None:
    if expires_in <= 0:
        raise ValueError("Blocklist expiry must be positive.")
    await token_blocklist.set(
        name=jti,
        value="",
        ex=expires_in,
    )

async def token_in_blocklist(jti: str) -> bool:
    return await token_blocklist.exists(jti) == 1


async def consume_jti_once(jti: str, expires_in: int) -> bool:
    if expires_in <= 0:
        raise ValueError("Blocklist expiry must be positive.")
    return bool(
        await token_blocklist.set(
            name=jti,
            value="",
            ex=expires_in,
            nx=True,
        )
    )


async def revoke_session(session_id: str) -> None:
    await token_blocklist.set(
        name=f"revoked-session:{session_id}",
        value="",
        ex=SESSION_EXPIRY,
    )


async def session_is_revoked(session_id: str) -> bool:
    return await token_blocklist.exists(f"revoked-session:{session_id}") == 1


async def consume_rate_limit_buckets(
    buckets: list[tuple[str, int]],
    window_seconds: int,
) -> int:
    if window_seconds <= 0 or any(limit <= 0 for _, limit in buckets):
        raise ValueError("Rate limits and window duration must be positive.")
    if not buckets:
        return 0

    keys = [key for key, _ in buckets]
    limits = [str(limit) for _, limit in buckets]
    retry_after = await token_blocklist.eval(
        RATE_LIMIT_SCRIPT,
        len(keys),
        *keys,
        *limits,
        str(window_seconds),
    )
    return int(retry_after)