"""Задание 1 — интеграционные тесты Tasks API."""
import pytest
from fastapi.testclient import TestClient

from app import storage
from app.main import app

client = TestClient(app)
USER_HDR  = {"X-User-Id": "10"}
OTHER_HDR = {"X-User-Id": "99"}


@pytest.fixture(autouse=True)
def reset():
    storage.reset()
    yield
    storage.reset()


def make_task(**kwargs):
    payload = {"title": "Test task", "priority": 3, **kwargs}
    return client.post("/tasks", json=payload, headers=USER_HDR)


# ── 1. Успешное создание ──────────────────────────────────────────────
def test_create_task_success():
    resp = make_task(title="Написать тесты", description="Важно", priority=4)
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"]    == "Написать тесты"
    assert data["owner_id"] == 10
    assert data["status"]   == "todo"


# ── 2. Ошибка 422: title короче 3 символов ───────────────────────────
def test_create_task_short_title():
    resp = client.post("/tasks", json={"title": "AB", "priority": 1}, headers=USER_HDR)
    assert resp.status_code == 422


# ── 3. Ошибка 401: нет заголовка X-User-Id ───────────────────────────
def test_create_task_no_auth():
    resp = client.post("/tasks", json={"title": "Задача", "priority": 1})
    assert resp.status_code == 401


# ── 4. Пользователь видит только свои задачи ─────────────────────────
def test_user_sees_only_own_tasks():
    make_task(title="Моя задача")
    client.post("/tasks", json={"title": "Чужая задача", "priority": 1}, headers=OTHER_HDR)
    resp = client.get("/tasks", headers=USER_HDR)
    assert resp.status_code == 200
    tasks = resp.json()
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Моя задача"


# ── 5. Фильтрация по status и min_priority ────────────────────────────
def test_filter_by_status():
    make_task(title="T1", status="todo",        priority=2)
    make_task(title="T2", status="in_progress", priority=3)
    resp = client.get("/tasks?status=todo", headers=USER_HDR)
    tasks = resp.json()
    assert all(t["status"] == "todo" for t in tasks)


def test_filter_by_min_priority():
    make_task(title="Low",  priority=1)
    make_task(title="High", priority=5)
    resp = client.get("/tasks?min_priority=4", headers=USER_HDR)
    tasks = resp.json()
    assert all(t["priority"] >= 4 for t in tasks)
    assert len(tasks) == 1


# ── 6. Успешное изменение статуса ────────────────────────────────────
def test_update_status():
    task_id = make_task().json()["id"]
    resp = client.patch(f"/tasks/{task_id}/status",
                        json={"status": "done"}, headers=USER_HDR)
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"


# ── 7. 404 при обращении к чужой / несуществующей задаче ─────────────
def test_get_other_user_task_returns_404():
    task_id = make_task().json()["id"]
    resp = client.get(f"/tasks/{task_id}", headers=OTHER_HDR)
    assert resp.status_code == 404


def test_get_nonexistent_task_returns_404():
    resp = client.get("/tasks/99999", headers=USER_HDR)
    assert resp.status_code == 404


# ── 8. Успешное удаление ─────────────────────────────────────────────
def test_delete_task():
    task_id = make_task().json()["id"]
    resp = client.delete(f"/tasks/{task_id}", headers=USER_HDR)
    assert resp.status_code == 204
    assert client.get(f"/tasks/{task_id}", headers=USER_HDR).status_code == 404
