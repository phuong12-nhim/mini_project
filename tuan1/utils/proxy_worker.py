"""ASGI worker for FastAPI behind the /api/ reverse proxy."""
import logging

from uvicorn_worker import UvicornWorker


class AccessFilter(logging.Filter):
    def filter(self, record):
        # Uvicorn supplies (client, method, path, HTTP version, status).
        if isinstance(record.args, tuple) and len(record.args) == 5:
            client, method, path, version, status = record.args
            path = path.partition("?")[0]
            record.args = client, method, path, version, status
            if path == "/api/ping" and client.startswith("127.0.0.1:") and status == 200:
                return False
        return True


class ProxyWorker(UvicornWorker):
    CONFIG_KWARGS = {**UvicornWorker.CONFIG_KWARGS, "root_path": "/api"}

    def init_process(self):
        logging.getLogger("uvicorn.access").addFilter(AccessFilter())
        super().init_process()
