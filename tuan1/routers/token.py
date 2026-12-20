
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from jwt.exceptions import InvalidTokenError

from database import get_db
from models.user_model import User, RefreshToken
from schemas.token_schema import RefreshRequest, TokenResponse

from utils.token_hash import hash_token
from utils.jwt_handler import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_token_expiration
)

router = APIRouter(tags=["Token"])


@router.post("/token/refresh", response_model=TokenResponse)
def refresh_access_token(
    request: RefreshRequest,
    db: Session = Depends(get_db)
):
    old_token = request.refresh_token

    # 1. Xác thực chữ ký và thời hạn JWT
    try:
        payload = decode_token(old_token)

    except InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Refresh token không hợp lệ hoặc hết hạn"
        )

    # 2. Kiểm tra loại token
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=401,
            detail="Yêu cầu Refresh Token"
        )

    # 3. Lấy user_id từ payload
    user_id = payload.get("sub")

    if not isinstance(user_id, str) or not user_id.isdigit():
        raise HTTPException(
            status_code=401,
            detail="Token payload không hợp lệ"
        )

    # 4. Kiểm tra Refresh Token trong database
    old_token_hash = hash_token(old_token)

    stored_token = db.query(RefreshToken).filter(
        RefreshToken.token_hash == old_token_hash
    ).first()

    if stored_token is None or stored_token.revoked:
        raise HTTPException(
            status_code=401,
            detail="Refresh Token đã bị thu hồi hoặc không tồn tại"
        )

    # 5. Kiểm tra người dùng
    user = db.query(User).filter(
        User.id == int(user_id)
    ).first()

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="User không tồn tại hoặc đã bị vô hiệu hóa"
        )

    if stored_token.user_id != user.id:
        raise HTTPException(
            status_code=401,
            detail="Token user mismatch"
        )

    # 6. Tạo token mới
    token_data = {
        "sub": str(user.id)
    }

    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    # 7. Thu hồi token cũ và lưu token mới
    try:
        stored_token.revoked = True

        new_token_record = RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            expires_at=get_token_expiration(
                decode_token(refresh_token)
            )
        )

        db.add(new_token_record)
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Không thể tạo phiên đăng nhập mới"
        )

    # 8. Trả kết quả
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": user
    }
