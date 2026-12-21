from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.security import token_user_id
from backend.database import get_db
from backend.models import User

Database = Annotated[AsyncSession, Depends(get_db)]
bearer = HTTPBearer(auto_error=False)


async def current_user(
    db: Database, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)
) -> User:
    error = HTTPException(401, "Необходимо войти", headers={"WWW-Authenticate": "Bearer"})
    if not credentials:
        raise error
    try:
        user_id = token_user_id(credentials.credentials)
    except (jwt.PyJWTError, ValueError, TypeError):
        raise error from None
    user = await db.get(User, user_id)
    if user is None:
        raise error
    return user


CurrentUser = Annotated[User, Depends(current_user)]
