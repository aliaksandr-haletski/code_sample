from passlib.hash import django_pbkdf2_sha256 as handler


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return handler.verify(plain_password, hashed_password)
