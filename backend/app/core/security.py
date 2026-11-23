# Placeholder for security logic (JWT, Password hashing, Encryption etc)


def get_password_hash(password: str) -> str:
    return password + "hash"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return plain_password + "hash" == hashed_password
