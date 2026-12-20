from pydantic import BaseModel, EmailStr, ConfigDict, Field


# Dữ liệu client gửi khi đăng ký
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=100)


# Dữ liệu client gửi khi đăng nhập
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# Dữ liệu trả về cho client
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# Response đăng nhập (giai đoạn 2 chưa có JWT)
class LoginResponse(BaseModel):
    message: str
    user: UserResponse
