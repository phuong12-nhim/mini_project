from database import SessionLocal
from models.user_model import User

db = SessionLocal()

try:
    user = db.query(User).filter(
        User.email == "phuong@gmail.com"
    ).first()

    if user is None:
        print("User not found")
    else:
        user.role = "admin"
        db.commit()
        print("User promoted to admin")

finally:
    db.close()
