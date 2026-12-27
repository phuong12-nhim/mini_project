import sys
from pathlib import Path

# Khi chạy trực tiếp, Python chỉ thêm scripts/ vào đường dẫn tìm module.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import SessionLocal
from models.user_model import User
from models.rbac_model import Role


def main():
    with SessionLocal() as db:
        if len(sys.argv) != 2:
            raise SystemExit("Usage: python -m scripts.make_admin EMAIL")
        user = db.query(User).filter(User.email == sys.argv[1]).first()
        if user is None:
            raise SystemExit("User not found")

        admin = db.query(Role).filter_by(name="admin").one()
        if admin not in user.roles:
            user.roles.append(admin)
        user.role = "admin"  # Compatibility with 0003
        db.commit()
        print("User promoted to admin")


if __name__ == "__main__":
    main()
