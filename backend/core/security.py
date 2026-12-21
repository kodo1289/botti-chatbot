import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from backend.core import config  # Load project settings before reading the key.

passwords = PasswordHash.recommended()
SECRET = os.getenv("BOTTI_SECRET") or secrets.token_urlsafe(48)
if len(SECRET.encode()) < 32:
    raise ValueError("BOTTI_SECRET должен содержать минимум 32 байта")


def create_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=24)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET, algorithm="HS256")


def token_user_id(token: str) -> int:
    payload = jwt.decode(token, SECRET, algorithms=["HS256"], options={"require": ["sub", "exp"]})
    return int(payload["sub"])
