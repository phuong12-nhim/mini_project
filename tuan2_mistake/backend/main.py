import logging
import os

from fastapi import FastAPI
from database import (
    check_mongodb,
    check_mysql,
    check_redis,
    redis_client
)

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

app = FastAPI(title="DevOps Lab API", root_path=os.getenv("ROOT_PATH", ""))

@app.get("/")
def root():
    return {
        "message": "Hello World"
    }

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "backend"
    }

@app.get("/services")
def services():
    result = {"backend": "healthy"}

    checks = {
        "mysql": check_mysql,
        "mongodb": check_mongodb,
        "redis": check_redis
    }

    for name, check in checks.items():
        try:
            check()
            result[name] = "healthy"

        except Exception:
            logger.exception(
                "Service check failed: %s", name
            )

            result[name] = "offline"

    return result

@app.post("/counter")
def counter():
    visits = redis_client.incr("visits")

    return {"visits": visits}
