"""Run inside the backend container with docker-compose.yml."""
import os
from uuid import uuid4

from pymongo import MongoClient
from redis import Redis
from sqlalchemy import text

from database import engine

if engine.dialect.name != "mysql":
    raise RuntimeError("Expected MySQL. Check DB_URL in database.py")
with engine.connect() as conn:
    print("MySQL SELECT 1 =", conn.scalar(text("SELECT 1")))

with MongoClient(os.environ["MONGO_URL"], serverSelectionTimeoutMS=5000) as client:
    print("MongoDB ping =", client.auth.command("ping")["ok"])
    client.auth.list_collection_names()

with Redis.from_url(os.environ["REDIS_URL"], socket_timeout=5) as cache:
    key = f"health:{uuid4()}"
    cache.set(key, "ok", ex=30)
    if cache.get(key) != b"ok" or cache.ttl(key) <= 0:
        raise RuntimeError("Redis cache check failed")
    cache.delete(key)
    print("Redis SET/GET/TTL OK")
