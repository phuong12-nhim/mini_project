
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from jwt.exceptions import InvalidTokenError

from database import get_db
from models.user_model import User, RefreshToken
from utils.sessions import denied, cached_session_id, cache_session
from models.rbac_model import Permission, Role
from utils.jwt_handler import decode_token


# Nhận Bearer Token từ Header
security = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    # 1. Kiểm tra có gửi token không
    token = credentials.credentials if credentials else None
    if not request.headers.get("authorization") and request.method in ("GET", "HEAD"):
        token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        # 2. Giải mã JWT
        payload = decode_token(token)

        # 3. Kiểm tra loại token
        if payload.get("type") != "access":
            raise HTTPException(
                status_code=401,
                detail="Invalid token type"
            )

        # 4. Lấy user ID
        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid token payload"
            )

        if not isinstance(user_id, str) or not user_id.isdigit():
            raise HTTPException(
                status_code=401,
                detail="Invalid token payload"
            )

    except InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # 5. Tìm user trong database
    sid = payload.get("sid")
    jti = payload.get("jti")
    if not sid or not jti or denied(jti):
        raise HTTPException(status_code=401, detail="Session expired or revoked")

    # Check the durable revocation flag even if Redis is empty or unavailable.
    cached_id = cached_session_id(payload)
    query = db.query(User, RefreshToken.id).join(RefreshToken, RefreshToken.user_id == User.id).filter(
        User.id == int(user_id),
        RefreshToken.token_hash == sid,
        RefreshToken.revoked.is_(False),
    )
    row = query.filter(RefreshToken.id == cached_id).first() if cached_id else None
    if row is None:
        row = query.first()
    if row is None:
        raise HTTPException(status_code=401, detail="Session expired or revoked")
    user, session_id = row

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Account is inactive"
        )

    # 6. Trả về user hiện tại
    request.state.access_claims = payload
    if cached_id != session_id:
        cache_session(payload, session_id)
    return user


def require_permission(code: str):
    def check(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
        allowed = db.query(Permission.id).select_from(User).join(User.roles).join(
            Role.permissions
        ).filter(User.id == current_user.id, Permission.code == code).first()
        if allowed is None:
            raise HTTPException(403, "Permission denied")
        return current_user
    return check
