from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import get_db
from models.user_model import User, RefreshToken
from schemas.user_schema import (
    UserCreate,
    UserLogin,
    UserResponse,
    LoginResponse
)
from schemas.token_schema import TokenResponse

from utils.password_hash import hash_password, verify_password
from utils.jwt_handler import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_token_expiration
)
from utils.token_hash import hash_token

router = APIRouter(
    tags=["Authentication"]
)


# REGISTER
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    # 1. Kiểm tra email tồn tại
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email đã tồn tại đăng ký"
        )

    # 2. Hash password
    hashed_password = hash_password(
        user_data.password
    )

    # 3. Tạo user
    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name
    )

    # 4. Lưu database
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email đã tồn tại đăng ký"
        )

    # 5. Trả kết quả
    return new_user


@router.post(
    "/login",
    response_model=TokenResponse
)

@router.post(
    "/login",
    response_model=TokenResponse
)
def login(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    # 1. Tìm user
    user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    # 2. Kiểm tra email và password
    if (
        user is None
        or not verify_password(
            user_data.password,
            user.hashed_password
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Email và mật khẩu không đúng"
        )

    # 3. Kiểm tra tài khoản
    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Tài khoản không hoạt động"
        )

    # 4. Tạo payload
    token_data = {
        "sub": str(user.id)
    }

    # 5. Tạo Access Token
    access_token = create_access_token(token_data)

    # 6. Tạo Refresh Token
    refresh_token = create_refresh_token(token_data)

    # 7. Lưu hash Refresh Token vào database
    try:
        token_record = RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            expires_at=get_token_expiration(
                decode_token(refresh_token)
            )
        )

        db.add(token_record)
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not create login session"
        )

    # 8. Trả kết quả
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": user
    }
 