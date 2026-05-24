"""Глобальные фикстуры для всех тестов KR_5."""
import pytest

from app import storage
from app.main import room_manager


@pytest.fixture(autouse=True)
def reset_state():
    """Сбрасывает хранилище и комнаты перед каждым тестом."""
    storage.reset()
    room_manager.reset()
    yield
    storage.reset()
    room_manager.reset()
