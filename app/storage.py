from itertools import count
from threading import Lock

_id_seq = count(start=1)
_lock   = Lock()

tasks: dict[int, dict] = {}


def next_id() -> int:
    with _lock:
        return next(_id_seq)


def reset() -> None:
    """Только для тестов — сбрасывает хранилище."""
    global _id_seq
    tasks.clear()
    _id_seq = count(start=1)
