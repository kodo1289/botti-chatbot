from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def migration_config(tmp_path, monkeypatch):
    url = f"sqlite+aiosqlite:///{(tmp_path / 'test.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("BOTTI_LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setenv("BOTTI_SECRET", "test-only-" * 5)
    return Config(str(ROOT / "alembic.ini"))


@pytest.fixture
def client(migration_config):
    command.upgrade(migration_config, "head")
    from backend.core.config import database_url
    from backend.database import enable_foreign_keys, get_db
    from backend.main import app
    from sqlalchemy import event

    engine = create_async_engine(database_url(), poolclass=NullPool)
    event.listen(engine.sync_engine, "connect", enable_foreign_keys)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def test_db():
        async with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(app) as http:
            yield http
    finally:
        app.dependency_overrides.pop(get_db)


@pytest.fixture
def login(client):
    def create_user(email="student@example.com"):
        data = {"email": email, "password": "password123"}
        assert client.post("/auth/register", json=data).status_code == 201
        response = client.post("/auth/login", json=data)
        assert response.status_code == 200
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    return create_user
