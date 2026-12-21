from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from backend.api.deps import Database
from backend.api.routes import auth, chat
from backend.core.config import ROOT
from backend.core.logging_config import log_requests, logger, setup_logging
from backend.database import engine
from backend.services.bot import load_rules


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    app.state.rules = load_rules()
    logger.info("Ботти запущен")
    try:
        yield
    finally:
        await engine.dispose()
        logger.info("Ботти остановлен")


app = FastAPI(title="Ботти — чат-бот", lifespan=lifespan)
app.middleware("http")(log_requests)
app.include_router(auth.router)
app.include_router(chat.router)


@app.get("/health", tags=["Сервис"])
async def health(db: Database):
    await db.execute(text("SELECT email FROM users LIMIT 0"))
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
