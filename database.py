from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# 1. Đường dẫn database
DATABASE_URL = "sqlite:///./auth.db" #database sẽ được tạo tại thư mục hiện tại của dự án

# 2. Tạo engine: quản lý kết nối đến database
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} # check_same_thread cho phép SQLite được sử dụng trong môi trường đa luồng của FastAPI.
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