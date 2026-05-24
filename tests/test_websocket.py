"""Задание 3 — тесты WebSocket-комнат."""
import pytest
from fastapi.testclient import TestClient

from app.main import app, room_manager

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_rooms():
    room_manager.reset()
    yield
    room_manager.reset()


# ── 1. Подключение с корректным username ──────────────────────────────
def test_connect_valid_username():
    with client.websocket_connect("/ws/rooms/python?username=alice") as ws:
        data = ws.receive_json()
        assert data["type"]     == "join"
        assert data["username"] == "alice"


# ── 2. Отправка и получение сообщения ────────────────────────────────
def test_send_and_receive_message():
    with client.websocket_connect("/ws/rooms/python?username=alice") as ws:
        ws.receive_json()  # join event
        ws.send_json({"type": "message", "text": "Привет!"})
        msg = ws.receive_json()
        assert msg["type"]     == "message"
        assert msg["text"]     == "Привет!"
        assert msg["username"] == "alice"
        assert msg["room_id"]  == "python"


# ── 3. Два клиента в одной комнате получают одно сообщение ───────────
def test_two_clients_same_room():
    with client.websocket_connect("/ws/rooms/chat?username=alice") as ws_a:
        ws_a.receive_json()  # alice join
        with client.websocket_connect("/ws/rooms/chat?username=bob") as ws_b:
            ws_a.receive_json()  # alice получает "bob joined"
            ws_b.receive_json()  # bob получает своё join
            ws_b.send_json({"type": "message", "text": "Всем привет"})
            msg_a = ws_a.receive_json()
            msg_b = ws_b.receive_json()
            assert msg_a["text"] == msg_b["text"] == "Всем привет"


# ── 4. Пользователи разных комнат не получают чужие сообщения ────────
def test_different_rooms_isolated():
    with client.websocket_connect("/ws/rooms/room1?username=alice") as ws_a:
        ws_a.receive_json()  # join
        with client.websocket_connect("/ws/rooms/room2?username=bob") as ws_b:
            ws_b.receive_json()  # join
            ws_b.send_json({"type": "message", "text": "Только для room2"})
            msg_b = ws_b.receive_json()
            assert msg_b["room_id"] == "room2"
            # alice в room1 не должна получить сообщение из room2
            users_room1 = client.get("/rooms/room1/users").json()["users"]
            assert "alice" in users_room1
            assert "bob"   not in users_room1


# ── 5. Слишком длинное сообщение возвращает error ─────────────────────
def test_long_message_returns_error():
    with client.websocket_connect("/ws/rooms/python?username=alice") as ws:
        ws.receive_json()  # join
        ws.send_json({"type": "message", "text": "x" * 301})
        err = ws.receive_json()
        assert err["type"]   == "error"
        assert "too long"    in err["detail"].lower()


# ── 6. После отключения пользователь исчезает из списка ──────────────
def test_user_removed_after_disconnect():
    with client.websocket_connect("/ws/rooms/python?username=alice"):
        pass  # контекст завершается → отключение
    resp = client.get("/rooms/python/users")
    assert "alice" not in resp.json()["users"]
