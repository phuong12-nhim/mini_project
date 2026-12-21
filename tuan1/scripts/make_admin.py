import sys
from pathlib import Path

# Khi chạy trực tiếp, Python chỉ thêm scripts/ vào đường dẫn tìm module.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import SessionLocal
from models.user_model import User


def main():
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "admin@gmail.com").first()
        if user is None:
            print("User not found")
            return

        user.role = "admin"
        db.commit()
        print("User promoted to admin")


if __name__ == "__main__":
    main()
