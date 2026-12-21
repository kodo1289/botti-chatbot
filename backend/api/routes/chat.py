from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Request
from sqlalchemy import select

from backend.api.deps import CurrentUser, Database
from backend.models import ChatSession, Message
from backend.schemas import MessageIn, MessageOut, ReplyOut, SessionOut
from backend.services.bot import get_reply

router = APIRouter(prefix="/chat", tags=["Чат"])


async def check_owner(session_id: int, user_id: int, db: Database):
    session = await db.get(ChatSession, session_id)
    if not session or session.user_id != user_id:
        raise HTTPException(404, "Сессия не найдена")


@router.post("/session", response_model=SessionOut, status_code=201)
async def create_session(user: CurrentUser, db: Database):
    session = ChatSession(user_id=user.id)
    db.add(session)
    await db.commit()
    return session


@router.post("/message", response_model=ReplyOut)
async def send_message(data: MessageIn, request: Request, user: CurrentUser, db: Database):
    await check_owner(data.session_id, user.id, db)
    reply = get_reply(data.text, request.app.state.rules)
    message = Message(session_id=data.session_id, sender="user", text=data.text)
    answer = Message(session_id=data.session_id, sender="bot", text=reply)
    db.add_all([message, answer])
    await db.commit()
    return {"user_message": message, "bot_message": answer}


@router.get("/history/{session_id}", response_model=list[MessageOut])
async def history(session_id: Annotated[int, Path(gt=0)], user: CurrentUser, db: Database):
    await check_owner(session_id, user.id, db)
    query = select(Message).where(Message.session_id == session_id).order_by(Message.id)
    return list(await db.scalars(query))
