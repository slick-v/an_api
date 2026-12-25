# rate_limit.py - blocks repeated wrong passwords, using Redis
import hashlib
import logging
import math
import os

from fastapi import HTTPException
from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

MAX_TRIES = 5
WINDOW_SECONDS = 300  # 5 minutes

logger = logging.getLogger("uvicorn.error")


def connect(url: str) -> Redis:
    # Short timeouts and no retries: if Redis is down, logins must not hang
    return Redis.from_url(url, socket_connect_timeout=1, socket_timeout=1,
                          retry=Retry(NoBackoff(), 0))


REDIS_URL = os.getenv("REDIS_URL")
redis_client = connect(REDIS_URL) if REDIS_URL else None
if redis_client is None:
    logger.warning("REDIS_URL is not set: login rate limiting is OFF")


def _key(email: str) -> str:
    # Hashed, so Redis never stores email addresses
    return "login:" + hashlib.sha256(email.strip().lower().encode()).hexdigest()


def check_login_limit(email: str):
    """Count this try. Raises 429 if there were too many in the last 5 minutes."""
    if redis_client is None:
        return
    key = _key(email)
    try:
        with redis_client.pipeline() as pipe:  # all three commands run as one step
            pipe.set(key, 0, ex=WINDOW_SECONDS, nx=True)  # start the counter if it's new
            pipe.incr(key)
            pipe.ttl(key)
            _, tries, seconds_left = pipe.execute()
    except RedisError as exc:
        logger.error("Redis error, login limit skipped: %s", exc)
        return  # Redis is down: still let people log in

    if tries > MAX_TRIES:
        minutes = max(1, math.ceil(seconds_left / 60))
        raise HTTPException(
            status_code=429,
            detail=f"Too many login tries. Try again in {minutes} min.",
            headers={"Retry-After": str(max(1, seconds_left))},
        )


def clear_login_limit(email: str):
    """Correct password: forget the earlier tries."""
    if redis_client is None:
        return
    try:
        redis_client.delete(_key(email))
    except RedisError as exc:
        logger.error("Redis error, login limit not cleared: %s", exc)