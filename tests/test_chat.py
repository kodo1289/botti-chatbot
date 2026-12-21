import pytest


def test_create_session(client, login):
    response = client.post("/chat/session", headers=login())
    assert response.status_code == 201
    assert response.json()["id"] > 0


def test_message_and_history(client, login):
    headers = login()
    sid = client.post("/chat/session", headers=headers).json()["id"]
    data = {"session_id": sid, "text": "  Как тебя зовут?  "}
    response = client.post("/chat/message", headers=headers, json=data)
    assert response.status_code == 200
    assert "Ботти" in response.json()["bot_message"]["text"]
    history = client.get(f"/chat/history/{sid}", headers=headers).json()
    assert [m["sender"] for m in history] == ["user", "bot"]
    assert history[0]["text"] == "Как тебя зовут?"
    assert history[1] == response.json()["bot_message"]


def test_private_session(client, login):
    owner = login()
    sid = client.post("/chat/session", headers=owner).json()["id"]
    other = login("other@example.com")
    path = f"/chat/history/{sid}"
    assert client.get(path, headers=other).status_code == 404
    data = {"session_id": sid, "text": "Привет"}
    assert client.post("/chat/message", headers=other, json=data).status_code == 404
    assert client.get(path, headers=owner).json() == []
    assert client.get("/chat/history/99999", headers=owner).status_code == 404


def test_requires_auth(client):
    assert client.post("/chat/session").status_code == 401
    assert client.get("/chat/history/1").status_code == 401
    assert client.get("/chat/history/1", headers={"Authorization": "Bearer invalid"}).status_code == 401


@pytest.mark.parametrize("text", ["", "  ", "x" * 501])
def test_message_length(client, login, text):
    headers = login()
    data = {"session_id": 1, "text": text}
    assert client.post("/chat/message", headers=headers, json=data).status_code == 422
