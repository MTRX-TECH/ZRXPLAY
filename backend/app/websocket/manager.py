import asyncio
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


class RoomConnectionManager:
    """Manages isolated Host and Player WebSocket subscriptions per game room."""

    def __init__(self) -> None:
        self._host_conns: dict[str, set[WebSocket]] = defaultdict(set)
        self._player_conns: dict[str, dict[str, WebSocket]] = defaultdict(dict)
        self._seq: dict[str, int] = defaultdict(int)
        self._lock = asyncio.Lock()

    def _next_envelope(self, room_id: str, event: str, data: dict[str, Any]) -> dict[str, Any]:
        self._seq[room_id] += 1
        return {
            "event": event,
            "seq": self._seq[room_id],
            "server_time": datetime.now(timezone.utc).isoformat(),
            "data": data,
        }

    async def connect_host(self, room_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._host_conns[room_id].add(websocket)

    async def disconnect_host(self, room_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            self._host_conns[room_id].discard(websocket)

    async def connect_player(
        self, room_id: str, participant_id: str, websocket: WebSocket
    ) -> None:
        await websocket.accept()
        async with self._lock:
            self._player_conns[room_id][participant_id] = websocket

    async def disconnect_player(self, room_id: str, participant_id: str) -> None:
        async with self._lock:
            self._player_conns[room_id].pop(participant_id, None)

    async def broadcast_host(self, room_id: str, event: str, data: dict[str, Any]) -> None:
        envelope = self._next_envelope(room_id, event, data)
        async with self._lock:
            targets = list(self._host_conns.get(room_id, set()))
        for ws in targets:
            try:
                await ws.send_json(envelope)
            except Exception:
                await self.disconnect_host(room_id, ws)

    async def broadcast_players(self, room_id: str, event: str, data: dict[str, Any]) -> None:
        envelope = self._next_envelope(room_id, event, data)
        async with self._lock:
            items = list(self._player_conns.get(room_id, {}).items())
        for pid, ws in items:
            try:
                await ws.send_json(envelope)
            except Exception:
                await self.disconnect_player(room_id, pid)

    async def send_to_player(
        self, room_id: str, participant_id: str, event: str, data: dict[str, Any]
    ) -> None:
        envelope = self._next_envelope(room_id, event, data)
        async with self._lock:
            ws = self._player_conns.get(room_id, {}).get(participant_id)
        if ws:
            try:
                await ws.send_json(envelope)
            except Exception:
                await self.disconnect_player(room_id, participant_id)


ws_manager = RoomConnectionManager()
