from fastapi import FastAPI
from database import Base, engine
from models.user_model import User
from routers import auth, users,token,logout

app = FastAPI(
    title="JWT Authentication API",
    description="Mini Project - Authentication with JWT",
    version="1.0.0"
)


# Tạo bảng database nếu chưa tồn tại
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="JWT Authentication API",
    description="Mini Project - Authentication with JWT",
    version="1.0.0"
)


@app.get("/ping")
def ping():
    return {"message": "pong"}


# Đăng ký router
app.include_router(auth.router)
#test admin
app.include_router(users.router)
#test token
app.include_router(token.router)
#đăng xuất
app.include_router(logout.router)

