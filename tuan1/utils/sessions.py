"""Issue token pairs and invalidate access immediately on session revocation."""
import json
import logging
import os
import time
from functools import lru_cache

from redis import Redis
from redis.exceptions import RedisError

from utils.jwt_handler import create_access_token, create_refresh_token
from utils.token_hash import hash_token


def issue_pair(user_id):
    claims = {"sub": str(user_id)}
    refresh = create_refresh_token(claims)
    # Bind the access token to the exact refresh record without a DB migration.
    access = create_access_token({**claims, "sid": hash_token(refresh)})
    return access, refresh


@lru_cache
def redis_client():
    url = os.getenv("REDIS_URL")
    if url:
        return Redis.from_url(url, socket_connect_timeout=1, socket_timeout=1)


def denied(jti):
    client = redis_client()
    try:
        return bool(client and client.exists(f"auth:revoked:{jti}"))
    except RedisError:
        logging.warning("Redis unavailable, checking the session in SQL")
        return False


def cached_session_id(payload):
    client = redis_client()
    if client:
        try:
            raw = client.get(f"auth:session:{payload['sid']}")
            if raw:
                sub, jti, session_id = json.loads(raw)
                if (sub, jti) == (payload["sub"], payload["jti"]) and isinstance(session_id, int):
                    return session_id
        except (RedisError, ValueError, TypeError):
            logging.warning("Session cache unavailable")
    return None


def cache_session(payload, session_id):
    client = redis_client()
    if client:
        try:
            value = json.dumps([payload["sub"], payload["jti"], session_id])
            client.set(f"auth:session:{payload['sid']}", value, exat=payload["exp"])
        except RedisError:
            logging.warning("Session cache write failed")


def forget_session(sid):
    client = redis_client()
    if client and sid:
        try:
            client.delete(f"auth:session:{sid}")
        except RedisError:
            logging.warning("Session eviction failed, revocation committed in SQL")


def deny_access(payload):
    forget_session(payload["sid"])
    ttl = int(payload["exp"]) - int(time.time())
    client = redis_client()
    if client and ttl > 0:
        try:
            client.set(f"auth:revoked:{payload['jti']}", "1", ex=ttl)
        except RedisError:
            logging.warning("Redis unavailable, revocation committed in SQL")
