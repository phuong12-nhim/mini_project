"""Check browser cookies over local HTTP and HTTPS with a disposable account."""
import argparse
import json
import secrets
import ssl
from http.client import HTTPConnection, HTTPSConnection
from http.cookies import SimpleCookie

PATHS = {"access_token": "/api", "refresh_token": "/api/auth"}
HTTPS_PORT = 443


def call(path, status, data=None, cookies=None, bearer=None, secure=True,
         origin=None, csrf=True):
    if secure:
        connection = HTTPSConnection("127.0.0.1", HTTPS_PORT, timeout=30,
                                     context=ssl._create_unverified_context())
    else:
        connection = HTTPConnection("127.0.0.1", 80, timeout=30)
    host = f"localhost:{HTTPS_PORT}" if secure and HTTPS_PORT != 443 else "localhost"
    headers = {"Host": host, "Content-Type": "application/json",
               "Origin": origin or ("https://" if secure else "http://") + host}
    if csrf:
        headers["X-Auth-Request"] = "1"
    if cookies:
        headers["Cookie"] = "; ".join(
            f"{name}={value}" for name, value in cookies.items()
            if path.startswith(PATHS[name] + "/")
        )
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    try:
        connection.request("GET" if data is None else "POST", path,
                           json.dumps(data) if data is not None else None, headers)
        response = connection.getresponse()
        body = response.read()
        print("HTTPS" if secure else "HTTP", path, response.status)
        assert response.status == status
        if status == 200 and path.startswith("/api/auth/"):
            assert set(json.loads(body)) == {"email", "full_name"}
        result = {}
        for line in response.headers.get_all("Set-Cookie", []):
            for name, cookie in SimpleCookie(line).items():
                if cookie["path"] == "/ui/auth" and cookie["max-age"] == "0":
                    continue
                assert cookie["httponly"] and bool(cookie["secure"]) == secure
                assert cookie["samesite"].lower() == "lax" and cookie["path"] == PATHS[name]
                if path.endswith("/logout"):
                    assert cookie["max-age"] == "0"
                else:
                    assert int(cookie["max-age"]) > 0
                result[name] = cookie.value
        if path.endswith("/logout") and status == 204:
            assert result == {"access_token": "", "refresh_token": ""}
        return result
    finally:
        connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prod-local", action="store_true", help="Only test local HTTPS on port 18443")
    args = parser.parse_args()
    if args.prod_local:
        HTTPS_PORT = 18443
    data = {"email": "session-" + secrets.token_hex(10) + "@example.com",
            "password": secrets.token_hex(16)}
    call("/api/auth/login", 403, data, origin="https://blocked.invalid")
    call("/api/auth/login", 403, data, csrf=False)
    call("/api/auth/register", 201, dict(data, full_name="Session Test"))
    for https in ((True,) if args.prod_local else (False, True)):
        first = call("/api/auth/login", 200, data, secure=https)
        assert set(first) == set(PATHS)
        call("/api/users/me", 200, cookies=first, secure=https)
        refresh = {"refresh_token": first["refresh_token"]}
        call("/api/users/me", 401, cookies=refresh, secure=https)
        second = call("/api/auth/refresh", 200, {}, refresh, secure=https)
        assert second["refresh_token"] != first["refresh_token"]
        call("/api/auth/refresh", 401, {}, first, secure=https)
        call("/api/users/me", 401, bearer=first["access_token"], secure=https)
        call("/api/users/me", 200, bearer=second["access_token"], secure=https)
        call("/api/auth/logout", 403, {}, second, secure=https, csrf=False)
        call("/api/auth/logout", 204, {}, second, secure=https)
        call("/api/users/me", 401, cookies=second, secure=https)
        call("/api/token/refresh", 401, {"refresh_token": second["refresh_token"]}, secure=https)
    print("Session checks OK")
