"""Run with python -m scripts.check_rbac inside the development backend."""
import json
import os
import secrets
import socket
import threading
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import uvicorn
from sqlalchemy.engine import make_url


def main():
    url = make_url(os.environ["DB_URL"]).set(database="auth_migration_test")
    os.environ["DB_URL"] = url.render_as_string(hide_password=False)
    os.environ["SECRET_KEY"] = secrets.token_hex(32)
    from database import SessionLocal, engine
    from models.user_model import User, RefreshToken
    from models.rbac_model import Role
    from models.product_model import Product
    from routers.products import KEY, VERSION, STORE_IF_CURRENT
    from utils.sessions import redis_client
    from utils.jwt_handler import decode_token
    from main import app

    if engine.url.database != "auth_migration_test":
        raise RuntimeError("Use the test database only")
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(.05)

    def call(method, path, expected, token=None, data=None, cache=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        req = Request(base + path, json.dumps(data).encode() if data else None, headers, method=method)
        try:
            response = urlopen(req, timeout=10)
        except HTTPError as exc:
            response = exc
        with response:
            assert response.status == expected, (method, path, response.status, expected)
            if cache:
                assert response.headers.get("X-Cache") == cache
            return json.loads(response.read() or b"null")

    sku = secrets.token_hex(12)
    email = f"{sku}@example.com"
    login = {"email": email, "password": secrets.token_urlsafe(20)}
    client = redis_client()
    try:
        call("GET", "/products", 401)
        profile = call("POST", "/register", 201, data={**login, "full_name": "Test", "roles": ["admin"]})
        assert profile["roles"] == ["customer"]
        pair = call("POST", "/login", 200, data=login)
        token = pair["access_token"]
        session_key = "auth:session:" + decode_token(token)["sid"]
        call("GET", "/users/all", 403, token)
        assert client.ttl(session_key) > 0
        item = dict(sku=sku, slug=sku, name="Milk", price="32000.00", stock=50, cost_price="1.00")
        call("POST", "/products", 403, token, item)
        call("GET", "/products", 200, token)
        with SessionLocal() as db:
            user = db.query(User).filter_by(email=email).one()
            user.roles.append(db.query(Role).filter_by(name="staff").one())
            db.commit()
        created = call("POST", "/products", 201, token, item)
        assert "cost_price" not in created
        path = f"/products/{created['id']}"
        call("POST", "/products", 409, token, item)
        call("GET", "/products", 200, token, cache="MISS")
        assert 0 < client.ttl(KEY) <= 30
        call("GET", "/products", 200, token, cache="HIT")
        call("PATCH", path, 422, token, {"stock": -1})
        before = client.get(VERSION)
        call("PATCH", path, 200, token, {"stock": 45})
        client.eval(STORE_IF_CURRENT, 2, KEY, VERSION, before, "[]")
        assert not client.exists(KEY), "A stale reader repopulated the cache"
        rows = call("GET", "/products", 200, token, cache="MISS")
        assert any(row["sku"] == sku and row["stock"] == 45 for row in rows)
        call("DELETE", path, 403, token)
        with SessionLocal() as db:
            user = db.query(User).filter_by(email=email).one()
            user.roles.append(db.query(Role).filter_by(name="admin").one())
            db.commit()
        call("GET", "/users/all", 200, token)
        call("DELETE", path, 204, token)
        call("GET", path, 404, token)
        call("GET", "/products", 200, token, cache="MISS")
        time.sleep(31)
        call("GET", "/products", 200, token, cache="MISS")
        rotated = call("POST", "/token/refresh", 200, data={"refresh_token": pair["refresh_token"]})
        assert not client.exists(session_key)
        call("GET", "/users/me", 401, token)
        token = rotated["access_token"]
        call("GET", "/users/me", 200, token)
        call("POST", "/logout", 200, token, {"refresh_token": rotated["refresh_token"]})
        call("GET", "/users/me", 401, token)
        assert not client.exists("auth:session:" + decode_token(token)["sid"])
        print("PASS RBAC, products CRUD, cache, rotation and logout")
    finally:
        server.should_exit = True
        thread.join(5)
        with SessionLocal() as db:
            db.query(Product).filter_by(sku=sku).delete()
            user = db.query(User).filter_by(email=email).first()
            if user:
                db.query(RefreshToken).filter_by(user_id=user.id).delete()
                db.delete(user)
            db.commit()
        client.delete(KEY)


if __name__ == "__main__":
    main()
