import asyncio
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

from app.services.metrics import metrics_collector

_SEND_TIMEOUT_SECONDS = 2.0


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
        metrics_collector.record_ws_connect()

    async def disconnect_host(self, room_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            if websocket in self._host_conns.get(room_id, set()):
                self._host_conns[room_id].discard(websocket)
                metrics_collector.record_ws_disconnect()

    async def connect_player(
        self, room_id: str, participant_id: str, websocket: WebSocket
    ) -> None:
        await websocket.accept()
        async with self._lock:
            existing = self._player_conns[room_id].get(participant_id)
            self._player_conns[room_id][participant_id] = websocket
        metrics_collector.record_ws_connect(is_reconnect=(existing is not None))

    async def disconnect_player(self, room_id: str, participant_id: str) -> None:
        async with self._lock:
            removed = self._player_conns.get(room_id, {}).pop(participant_id, None)
        if removed is not None:
            metrics_collector.record_ws_disconnect()

    async def _safe_send(self, ws: WebSocket, envelope: dict[str, Any]) -> bool:
        try:
            await asyncio.wait_for(ws.send_json(envelope), timeout=_SEND_TIMEOUT_SECONDS)
            return True
        except Exception:
            return False

    async def broadcast_host(self, room_id: str, event: str, data: dict[str, Any]) -> None:
        t0 = time.perf_counter()
        envelope = self._next_envelope(room_id, event, data)
        async with self._lock:
            targets = list(self._host_conns.get(room_id, set()))
        if not targets:
            return
        results = await asyncio.gather(
            *[self._safe_send(ws, envelope) for ws in targets], return_exceptions=True
        )
        for ws, ok in zip(targets, results):
            if ok is not True:
                await self.disconnect_host(room_id, ws)
        metrics_collector.record_ws_broadcast((time.perf_counter() - t0) * 1000.0, len(targets))

    async def broadcast_players(self, room_id: str, event: str, data: dict[str, Any]) -> None:
        t0 = time.perf_counter()
        envelope = self._next_envelope(room_id, event, data)
        async with self._lock:
            items = list(self._player_conns.get(room_id, {}).items())
        if not items:
            return
        results = await asyncio.gather(
            *[self._safe_send(ws, envelope) for _, ws in items], return_exceptions=True
        )
        for (pid, _), ok in zip(items, results):
            if ok is not True:
                await self.disconnect_player(room_id, pid)
        metrics_collector.record_ws_broadcast((time.perf_counter() - t0) * 1000.0, len(items))

    async def send_to_player(
        self, room_id: str, participant_id: str, event: str, data: dict[str, Any]
    ) -> None:
        t0 = time.perf_counter()
        envelope = self._next_envelope(room_id, event, data)
        async with self._lock:
            ws = self._player_conns.get(room_id, {}).get(participant_id)
        if ws:
            ok = await self._safe_send(ws, envelope)
            if not ok:
                await self.disconnect_player(room_id, participant_id)
            metrics_collector.record_ws_broadcast((time.perf_counter() - t0) * 1000.0, 1)


ws_manager = RoomConnectionManager()
