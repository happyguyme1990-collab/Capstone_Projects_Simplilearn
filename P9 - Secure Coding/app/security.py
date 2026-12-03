from datetime import datetime, timedelta, timezone
import secrets

import jwt
from pwdlib import PasswordHash

from app.config import JWT_ACCESS_TOKEN_EXPIRE_MINUTES, JWT_ALGORITHM, JWT_SECRET_KEY

password_hash = PasswordHash.recommended()
_dummy_password_hash = password_hash.hash(secrets.token_urlsafe(32))


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str | None) -> bool:
    candidate = hashed or _dummy_password_hash
    try:
        return password_hash.verify(password, candidate) if hashed else _dummy_verify(password)
    except Exception:
        return False


def _dummy_verify(password: str) -> bool:
    try:
        password_hash.verify(password, _dummy_password_hash)
    except Exception:
        pass
    return False


def create_access_token(username: str) -> str:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": username, "iat": now, "exp": expires}, JWT_SECRET_KEY,
                      algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, object]:
    payload = jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["sub", "iat", "exp"]},
    )
    if not isinstance(payload.get("sub"), str) or not payload["sub"]:
        raise jwt.InvalidTokenError("Invalid token subject")
    return payload
