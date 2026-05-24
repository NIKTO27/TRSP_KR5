"""Задание 4 — тесты зависимостей и маршрутизации."""
import pytest
from fastapi.testclient import TestClient

from app import storage
from app.main import app

client    = TestClient(app)
USER_HDR  = {"X-User-Id": "10",  "X-User-Role": "user"}
ADMIN_HDR = {"X-User-Id": "1",   "X-User-Role": "admin"}
OTHER_HDR = {"X-User-Id": "99",  "X-User-Role": "user"}


@pytest.fixture(autouse=True)
def reset():
    storage.reset()
    yield
    storage.reset()


def make_task(headers=None, **kwargs):
    headers = headers or USER_HDR
    payload = {"title": "Task", "priority": 3, **kwargs}
    return client.post("/tasks", json=payload, headers=headers)


# ── /users/me ─────────────────────────────────────────────────────────
def test_users_me_returns_current_user():
    resp = client.get("/users/me", headers=USER_HDR)
    assert resp.status_code == 200
    assert resp.json()["id"]   == 10
    assert resp.json()["role"] == "user"


def test_users_me_without_header_returns_401():
    resp = client.get("/users/me")
    assert resp.status_code == 401


# ── /admin/stats ──────────────────────────────────────────────────────
def test_admin_stats_regular_user_gets_403():
    resp = client.get("/admin/stats", headers=USER_HDR)
    assert resp.status_code == 403


def test_admin_stats_returns_correct_data():
    make_task(title="Task 1", status="todo")
    make_task(title="Task 2", status="todo")
    make_task(title="Task 3", status="done")
    resp = client.get("/admin/stats", headers=ADMIN_HDR)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_tasks"]          == 3
    assert data["by_status"]["todo"]    == 2
    assert data["by_status"]["done"]    == 1
    assert data["by_status"]["in_progress"] == 0


# ── Обычный пользователь не может удалить чужую задачу ───────────────
def test_user_cannot_delete_others_task():
    task_id = make_task().json()["id"]
    resp = client.delete(f"/tasks/{task_id}", headers=OTHER_HDR)
    assert resp.status_code == 404


# ── Администратор удаляет чужую задачу через /admin/tasks ─────────────
def test_admin_can_delete_any_task():
    task_id = make_task().json()["id"]
    resp = client.delete(f"/admin/tasks/{task_id}", headers=ADMIN_HDR)
    assert resp.status_code == 204
    # Задача действительно удалена
    assert client.get(f"/tasks/{task_id}", headers=USER_HDR).status_code == 404


# ── /health ───────────────────────────────────────────────────────────
def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


# ── Swagger теги (проверяем через openapi.json) ───────────────────────
def test_swagger_tags_present():
    schema = client.get("/openapi.json").json()
    tags   = {t["name"] for t in schema.get("tags", [])}
    # Маршруты сгруппированы по тегам через APIRouter(tags=[...])
    all_tags = set()
    for path_data in schema["paths"].values():
        for op in path_data.values():
            all_tags.update(op.get("tags", []))
    assert "tasks" in all_tags
    assert "users" in all_tags
    assert "admin" in all_tags
