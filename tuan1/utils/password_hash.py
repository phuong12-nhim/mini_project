from pwdlib import PasswordHash

# Khởi tạo Argon2
password_hash = PasswordHash.recommended()


# Hash password
def hash_password(password: str) -> str:
    return password_hash.hash(password)


# Kiểm tra password
def verify_password(
    plain_password: str, #pw user nhập
    hashed_password: str #pw đã hash trong db
) -> bool:
    return password_hash.verify(
        plain_password,
        hashed_password
    )
