import redis.asyncio as aioredis
from .config import settings

_pool = aioredis.ConnectionPool(
    host=settings.redis_hostname,
    port=settings.redis_port,
    decode_responses=True,
    max_connections=50,
    socket_connect_timeout=1.0,
    socket_timeout=1.0,
)

redis_client = aioredis.Redis(connection_pool=_pool)


async def cache_get(key: str) -> str | None:
    try:
        return await redis_client.get(key)
    except Exception:
        return None


async def cache_set(key: str, value: str, ttl: int) -> None:
    try:
        await redis_client.setex(key, ttl, value)
    except Exception:
        pass


async def close_redis() -> None:
    try:
        await redis_client.aclose()
        await _pool.disconnect()
    except Exception:
        pass
