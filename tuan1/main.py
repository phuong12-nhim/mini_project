import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
from routers import auth, logout, token, users

app = FastAPI(
    title="JWT Authentication API",
    description="Mini Project - Authentication with JWT",
    version="1.0.0"
)


# Tạo bảng database nếu chưa tồn tại
Base.metadata.create_all(bind=engine)

# Cấu hình CORS - Cross-Origin Resource Sharing- chia sẻ tài nguyên qua nguồn gốc khác nhau.
# là cơ chế bảo mật do trình duyệt web thực thi. Ví dụ fe đang chạy ở cổng 3000 và be chạy ở cổng 8000 nên trình duyệt coi là 2 origin khác nhau
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip().rstrip("/")
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
        if origin.strip() and origin.strip() != "*"
    ],
    allow_credentials=True, #cho phép gửi kèm thông tin xác thực như cookie hoặc header authorization.
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/ping")
def ping():
    return {"message": "pong from Docker"}


# Đăng ký router
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(token.router)
app.include_router(logout.router)
