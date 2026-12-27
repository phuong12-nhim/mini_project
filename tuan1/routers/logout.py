from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from database import get_db
from models.user_model import User, RefreshToken

from dependencies.auth_dependency import get_current_user

from schemas.token_schema import RefreshRequest

from utils.token_hash import hash_token
from utils.sessions import deny_access
from utils.jwt_handler import decode_token

from jwt.exceptions import InvalidTokenError


router = APIRouter(tags=["Authentication"])


@router.post("/logout")
def logout(
    request: RefreshRequest,
    http_request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Nhận Refresh Token
    refresh_token = request.refresh_token

    # 2. Xác minh JWT
    try:
        payload = decode_token(refresh_token)

    except InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token"
        )

    # 3. Kiểm tra loại token
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=401,
            detail="Refresh token required"
        )

    # 4. Kiểm tra chủ sở hữu
    if payload.get("sub") != str(current_user.id):
        raise HTTPException(
            status_code=403,
            detail="Token does not belong to current user"
        )

    # 5. Tìm token trong database
    access = http_request.state.access_claims
    if access["sid"] != hash_token(refresh_token):
        raise HTTPException(status_code=403, detail="Session mismatch")

    stored_token = db.query(RefreshToken).filter(
        RefreshToken.token_hash == hash_token(refresh_token),
        RefreshToken.user_id == current_user.id
    ).with_for_update().first()

    if stored_token is None or stored_token.revoked:
        raise HTTPException(
            status_code=401,
            detail="Token already revoked or not found"
        )

    # 6. Thu hồi token
    stored_token.revoked = True
    db.commit()
    deny_access(access)

    return {
        "message": "Logout successful"
    }
