from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from backend.api.deps import Database
from backend.core.security import create_token, passwords
from backend.models import User
from backend.schemas import Credentials, LegacyLogin, Token

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/register", status_code=201)
async def register(data: Credentials, db: Database):
    password_hash = await run_in_threadpool(passwords.hash, data.password)
    db.add(User(email=data.email, password_hash=password_hash))
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Этот email уже зарегистрирован") from None
    return {"message": "Пользователь зарегистрирован"}


@router.post("/login")
async def login(data: Credentials | LegacyLogin, db: Database) -> Token:
    if isinstance(data, Credentials):
        query = select(User).where(User.email == data.email)
    else:
        query = select(User).where(User.username == data.username, User.email.is_(None))
    user = await db.scalar(query)
    if not user or not await run_in_threadpool(passwords.verify, data.password, user.password_hash):
        raise HTTPException(401, "Неверные данные для входа")
    return Token(access_token=create_token(user.id))
