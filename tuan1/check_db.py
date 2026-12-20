
from database import SessionLocal
from models.user_model import User

db = SessionLocal()

try:
    users = db.query(User).all()

    for user in users:
        print("ID:", user.id)
        print("Email:", user.email)
        print("Password Hash:", user.hashed_password)

        # Kiểm tra password gốc
        if user.hashed_password == "123456789":
            print("CANH BAO: Password dang luu dang van ban goc!")
        elif user.hashed_password.startswith("$argon2id$"):
            print("OK: Password da duoc hash bang Argon2")

        print("-" * 50)

finally:
    db.close()
