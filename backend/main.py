import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import FileResponse
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models import User, ChatSession, Message
from backend.schemas import Credentials, Token, SessionOut, MessageIn, MessageOut, ReplyOut

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('botti')
app = FastAPI(title='Ботти — чат-бот')
passwords = PasswordHash.recommended()
security = HTTPBearer(auto_error=False)
SECRET = os.environ.get('BOTTI_SECRET', 'local-study-only-change-this-secret')
ROOT = Path(__file__).resolve().parent.parent

@app.middleware('http')
async def log_requests(request, call_next):
    try:
        response = await call_next(request)
        logger.info('%s %s %s', request.method, request.url.path, response.status_code)
        return response
    except Exception:
        logger.exception('Ошибка обработки запроса %s', request.url.path)
        raise

async def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(security), db: AsyncSession = Depends(get_db)) -> User:
    error = HTTPException(status_code=401, detail='Необходимо войти')
    if not credentials:
        raise error
    try:
        payload = jwt.decode(credentials.credentials, SECRET, algorithms=['HS256'])
        user_id = int(payload['sub'])
    except (jwt.PyJWTError, KeyError, ValueError, TypeError):
        raise error
    user = await db.get(User, user_id)
    if not user:
        raise error
    return user

@app.post('/auth/register', status_code=201)
async def register(data: Credentials, db: AsyncSession = Depends(get_db)) -> dict:
    user = User(username=data.username.strip(), password_hash=passwords.hash(data.password))
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail='Такой логин уже занят')
    return {'message': 'Пользователь зарегистрирован'}

@app.post('/auth/login', response_model=Token)
async def login(data: Credentials, db: AsyncSession = Depends(get_db)) -> Token:
    user = await db.scalar(select(User).where(User.username == data.username.strip()))
    if not user or not passwords.verify(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail='Неверный логин или пароль')
    token = jwt.encode({'sub': str(user.id), 'exp': datetime.now(timezone.utc) + timedelta(hours=24)}, SECRET, algorithm='HS256')
    return Token(access_token=token)

async def owned_session(session_id: int, user: User, db: AsyncSession) -> ChatSession:
    session = await db.get(ChatSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail='Сессия не найдена')
    return session

@app.post('/chat/session', response_model=SessionOut, status_code=201)
async def create_session(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> ChatSession:
    session = ChatSession(user_id=user.id)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session

@app.post('/chat/message', response_model=ReplyOut)
async def send_message(data: MessageIn, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> ReplyOut:
    await owned_session(data.session_id, user, db)
    with (ROOT / 'answers.json').open(encoding='utf-8') as file:
        answers = json.load(file)
    text = data.text.lower()
    reply = next((item['reply'] for item in answers if any(key in text for key in item['keys'])), 'Извини, я пока не знаю ответа на это. Спроси «что ты можешь?», чтобы увидеть список тем!')
    message = Message(session_id=data.session_id, sender='user', text=data.text)
    answer = Message(session_id=data.session_id, sender='bot', text=reply)
    db.add_all([message, answer])
    await db.commit()
    await db.refresh(message)
    await db.refresh(answer)
    return ReplyOut(user_message=MessageOut.model_validate(message), bot_message=MessageOut.model_validate(answer))

@app.get('/chat/history/{session_id}', response_model=list[MessageOut])
async def history(session_id: int, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> list[Message]:
    if session_id <= 0:
        raise HTTPException(status_code=422, detail='Некорректный номер сессии')
    await owned_session(session_id, user, db)
    result = await db.scalars(select(Message).where(Message.session_id == session_id).order_by(Message.id))
    return list(result)

@app.get('/', include_in_schema=False)
async def index():
    return FileResponse(ROOT / 'frontend' / 'index.html')

@app.get('/{filename}', include_in_schema=False)
async def frontend_file(filename: str):
    if filename not in {'style.css', 'script.js', 'api.js'}:
        raise HTTPException(status_code=404, detail='Файл не найден')
    return FileResponse(ROOT / 'frontend' / filename)
