# File này định nghĩa cấu trúc dữ liệu trả về sau khi đăng nhập
from pydantic import BaseModel

from schemas.user_schema import UserResponse


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class RefreshRequest(BaseModel):
    refresh_token: str
