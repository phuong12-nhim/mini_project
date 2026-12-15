
from database import SessionLocal
from models.user_model import RefreshToken

db = SessionLocal()

try:
    tokens = db.query(RefreshToken).all()

    print("=== REFRESH TOKEN DATABASE ===")

    for token in tokens:
        print(
            f"ID: {token.id} | "
            f"User ID: {token.user_id} | "
            f"Revoked: {token.revoked} | "
            f"Expires: {token.expires_at} | "
            f"Hash: {token.token_hash[:12]}..."
        )

finally:
    db.close()
