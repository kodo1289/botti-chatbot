import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from backend.database import get_db
from backend.main import app
from backend.models import Base

@pytest.fixture
def client(tmp_path):
    import asyncio
    engine = create_async_engine(f'sqlite+aiosqlite:///{(tmp_path / "test.db").as_posix()}')
    async def setup():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
    asyncio.run(setup())
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async def override():
        async with sessions() as db:
            yield db
    app.dependency_overrides[get_db] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())

def login(client, name='student'):
    data = {'username': name, 'password': 'password123'}
    assert client.post('/auth/register', json=data).status_code == 201
    token = client.post('/auth/login', json=data).json()['access_token']
    return {'Authorization': f'Bearer {token}'}

def test_create_session(client):
    headers = login(client)
    response = client.post('/chat/session', headers=headers)
    assert response.status_code == 201
    assert response.json()['id'] > 0

def test_message_and_history(client):
    headers = login(client)
    session_id = client.post('/chat/session', headers=headers).json()['id']
    response = client.post('/chat/message', headers=headers, json={'session_id': session_id, 'text': 'Как тебя зовут?'})
    assert response.status_code == 200
    assert 'Ботти' in response.json()['bot_message']['text']
    history = client.get(f'/chat/history/{session_id}', headers=headers).json()
    assert [item['sender'] for item in history] == ['user', 'bot']
    assert history[0]['text'] == 'Как тебя зовут?'

def test_security_and_validation(client):
    first = login(client)
    session_id = client.post('/chat/session', headers=first).json()['id']
    second = login(client, 'another')
    assert client.get(f'/chat/history/{session_id}', headers=second).status_code == 404
    assert client.get(f'/chat/history/{session_id}').status_code == 401
    assert client.post('/chat/message', headers=first, json={'session_id': session_id, 'text': '  '}).status_code == 422
    assert client.get('/chat/history/99999', headers=first).status_code == 404
