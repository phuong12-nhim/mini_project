import os

from dotenv import load_dotenv # để tải biến môi trường từ env
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

# 1. Lấy đường dẫn database từ biến môi trường
DATABASE_URL = os.getenv("DB_URL") or os.getenv(
    "DB_URI",
    "sqlite:///./auth.db"
)
# 2. Tạo engine: quản lý kết nối đến database
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)

# 3. Tạo Session: phiên làm việc để truy vấn và thao tác dữ liệu
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# 4. Base Model: lớp nền để khai báo các bảng database
Base = declarative_base()


# 5. Dependency lấy database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
#get_db() sử dụng yield để cung cấp session cho API. Sau khi API thực thi xong, session sẽ được đóng.
