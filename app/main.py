import os
from typing import Optional

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect

from app.routers import admin, tasks, users

app = FastAPI(title="KR5 API")

app.include_router(tasks.router)
app.include_router(users.router)
app.include_router(admin.router)


# ── Задание 2: /health ────────────────────────────────────────────────
@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "env": os.getenv("APP_ENV", "local")}


# ── Задание 3: WebSocket-комнаты ──────────────────────────────────────
class RoomManager:
    def __init__(self):
        # room_id → {username: WebSocket}
        self.rooms: dict[str, dict[str, WebSocket]] = {}

    async def connect(self, room_id: str, username: str, ws: WebSocket):
        await ws.accept()
        self.rooms.setdefault(room_id, {})[username] = ws
        await self.broadcast(room_id, {"type": "join", "username": username})

    async def disconnect(self, room_id: str, username: str):
        if room_id in self.rooms:
            self.rooms[room_id].pop(username, None)
            if not self.rooms[room_id]:
                del self.rooms[room_id]

    async def broadcast(self, room_id: str, payload: dict):
        for ws in list(self.rooms.get(room_id, {}).values()):
            try:
                await ws.send_json(payload)
            except Exception:
                pass

    def get_users(self, room_id: str) -> list[str]:
        return list(self.rooms.get(room_id, {}).keys())

    def reset(self):
        self.rooms.clear()


room_manager = RoomManager()


@app.websocket("/ws/rooms/{room_id}")
async def websocket_room(
    websocket: WebSocket,
    room_id:   str,
    username:  Optional[str] = Query(default=None),
):
    if not username or not username.strip():
        await websocket.close(code=1008)
        return

    await room_manager.connect(room_id, username, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "message":
                text = data.get("text", "")
                if len(text) > 300:
                    await websocket.send_json(
                        {"type": "error", "detail": "Message is too long"}
                    )
                else:
                    await room_manager.broadcast(room_id, {
                        "type":     "message",
                        "room_id":  room_id,
                        "username": username,
                        "text":     text,
                    })
    except WebSocketDisconnect:
        await room_manager.disconnect(room_id, username)


@app.get("/rooms/{room_id}/users", tags=["rooms"])
def get_room_users(room_id: str):
    return {"room_id": room_id, "users": room_manager.get_users(room_id)}
