"""Browser authentication behind Nginx. Bearer clients retain the original routes."""
import os
import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session

from database import get_db
from models.user_model import RefreshToken
from routers import auth, token
from schemas.token_schema import RefreshRequest
from schemas.user_schema import UserCreate, UserLogin
from utils.jwt_handler import decode_token
from utils.sessions import deny_access, forget_session
from utils.token_hash import hash_token

PATHS = {"access_token": "/api", "refresh_token": "/api/auth"}


def browser_only(request: Request):
    # Nginx overwrites X-Forwarded-Proto and passes the original Host.
    scheme = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("host", "")
    local = os.getenv("ALLOW_HTTP_LOCAL") == "1" and host in ("localhost", "127.0.0.1")
    if scheme != "https" and not (local and scheme == "http"):
        raise HTTPException(403, "HTTPS required")
    if (request.headers.get("origin") != f"{scheme}://{host}"
            or request.headers.get("x-auth-request") != "1"):
        raise HTTPException(403, "Invalid request origin")
    request.state.secure = scheme == "https"


router = APIRouter(prefix="/auth", tags=["Browser"], dependencies=[Depends(browser_only)])


def session_response(request, pair=None, status=204):
    if pair:
        user = pair["user"]
        response = JSONResponse({"email": user.email, "full_name": user.full_name})
    else:
        response = Response(status_code=status)
    response.headers["Cache-Control"] = "no-store"
    for name, path in PATHS.items():
        value = pair[name] if pair else ""
        ttl = max(0, decode_token(value)["exp"] - int(time.time())) if value else 0
        # Remove cookies left by the previous Next.js handler.
        response.delete_cookie(name, path="/ui/auth", httponly=True, secure=request.state.secure)
        response.set_cookie(name, value, max_age=ttl, path=path, httponly=True,
                            secure=request.state.secure, samesite="lax")
    return response


@router.post("/register", status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    auth.register(data, db)
    return Response(status_code=201)


@router.post("/login")
def login(request: Request, data: UserLogin, db: Session = Depends(get_db)):
    return session_response(request, auth.login(data, db))


@router.post("/refresh")
def refresh(request: Request, db: Session = Depends(get_db)):
    raw = request.cookies.get("refresh_token")
    if not raw:
        return Response(status_code=401)
    try:
        pair = token.refresh_access_token(RefreshRequest(refresh_token=raw), db)
    except HTTPException as exc:
        if exc.status_code != 401:
            raise
        # A concurrent rotation may already have set fresh cookies in another tab.
        return Response(status_code=401)
    return session_response(request, pair)


@router.post("/logout", status_code=204)
def logout(request: Request, db: Session = Depends(get_db)):
    # Revoke by exact hash even if the access cookie has already expired.
    raw = request.cookies.get("refresh_token")
    access = request.cookies.get("access_token")
    claims = None
    if access:
        try:
            payload = decode_token(access)
            if payload.get("type") == "access" and payload.get("sid"):
                claims = payload
        except InvalidTokenError:
            pass
    sid = hash_token(raw) if raw else None
    if claims and sid and claims["sid"] != sid:
        raise HTTPException(403, "Session mismatch")
    if claims:
        sid = claims["sid"]
    if sid:
        db.query(RefreshToken).filter(RefreshToken.token_hash == sid).update(
            {RefreshToken.revoked: True}, synchronize_session=False
        )
        db.commit()
    if claims:
        deny_access(claims)
    elif sid:
        forget_session(sid)
    return session_response(request)
