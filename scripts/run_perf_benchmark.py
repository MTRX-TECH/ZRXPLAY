"""Progressive multiplayer load benchmark for ZRXPLAY (3, 10, 25, 50, 100 players)."""
import asyncio
import math
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import websockets

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
PYTHON = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"


def percentile(vals: list[float], pct: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, math.ceil((pct / 100.0) * len(s)) - 1))
    return round(s[idx], 2)


async def run_tier(base_url: str, ws_base: str, player_count: int) -> dict:
    async with httpx.AsyncClient(base_url=base_url, timeout=30.0) as client:
        # 1. Host register & create quiz + room
        email = f"perf_{player_count}_{int(time.time()*1000)}@mtrxtech.com"
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": "PerfPassword123!", "display_name": "PerfHost"},
        )
        assert reg.status_code == 201, reg.text
        host_token = reg.json()["access_token"]
        h_headers = {"Authorization": f"Bearer {host_token}"}

        quiz = (
            await client.post(
                "/api/v1/quizzes",
                headers=h_headers,
                json={"title": f"Perf Quiz {player_count}", "subject": "LoadTest"},
            )
        ).json()
        qid = quiz["id"]
        await client.post(
            f"/api/v1/quizzes/{qid}/questions",
            headers=h_headers,
            json={
                "question_type": "multiple_choice",
                "question_text": "Benchmark Q1?",
                "timer_seconds": 30,
                "points": 1000,
                "options": [
                    {"option_code": "A", "option_text": "One", "is_correct": False},
                    {"option_code": "B", "option_text": "Two", "is_correct": True},
                    {"option_code": "C", "option_text": "Three", "is_correct": False},
                    {"option_code": "D", "option_text": "Four", "is_correct": False},
                ],
            },
        )
        await client.post(f"/api/v1/quizzes/{qid}/publish", headers=h_headers)

        room = (
            await client.post(
                "/api/v1/rooms",
                headers=h_headers,
                json={"quiz_id": qid, "archetype": "luck_speed", "max_players": 200},
            )
        ).json()
        room_id = room["id"]
        pin = room["pin_code"]

        # 2. Concurrent Player Joins
        join_latencies: list[float] = []
        join_errors = 0
        guest_tokens: list[str] = []

        async def _join(idx: int):
            nonlocal join_errors
            t0 = time.perf_counter()
            try:
                r = await client.post(
                    "/api/v1/guest/join",
                    json={"pin_code": pin, "display_name": f"Player_{idx}"},
                )
                join_latencies.append((time.perf_counter() - t0) * 1000.0)
                if r.status_code == 201:
                    guest_tokens.append(r.json()["guest_token"])
                else:
                    join_errors += 1
            except Exception:
                join_errors += 1

        await asyncio.gather(*[_join(i) for i in range(player_count)])

        # 3. Connect Host + Player WebSockets & Start Game
        ws_delivery_latencies: list[float] = []
        ws_errors = 0

        async with websockets.connect(f"{ws_base}/ws/rooms/{room_id}?token={host_token}") as ws_host:
            await ws_host.recv()  # host.connected

            player_sockets = []
            for tok in guest_tokens:
                try:
                    ws = await websockets.connect(
                        f"{ws_base}/ws/rooms/{room_id}?guest_token={tok}"
                    )
                    await ws.recv()  # player.connected
                    player_sockets.append(ws)
                except Exception:
                    ws_errors += 1

            t_start = time.perf_counter()
            start_res = await client.post(f"/api/v1/rooms/{room_id}/start", headers=h_headers)
            assert start_res.status_code == 200

            # Measure WS question delivery to all connected players
            async def _recv_q(ws):
                try:
                    await asyncio.wait_for(ws.recv(), timeout=5.0)  # game.started
                    await asyncio.wait_for(ws.recv(), timeout=5.0)  # question.player_view
                    ws_delivery_latencies.append((time.perf_counter() - t_start) * 1000.0)
                except Exception:
                    pass

            await asyncio.gather(*[_recv_q(ws) for ws in player_sockets])

            # 4. Simultaneous Answer Submissions
            ans_latencies: list[float] = []
            ans_errors = 0

            async def _answer(idx: int, tok: str):
                nonlocal ans_errors
                t0 = time.perf_counter()
                try:
                    r = await client.post(
                        "/api/v1/guest/answer",
                        headers={"X-Guest-Token": tok},
                        json={"option_code": "B", "idempotency_key": f"perf-{room_id}-{idx}"},
                    )
                    ans_latencies.append((time.perf_counter() - t0) * 1000.0)
                    if r.status_code != 200:
                        ans_errors += 1
                except Exception:
                    ans_errors += 1

            await asyncio.gather(*[_answer(i, tok) for i, tok in enumerate(guest_tokens)])

            # 5. End Room & Verify No Lost Answers
            end_res = await client.post(f"/api/v1/rooms/{room_id}/end", headers=h_headers)
            assert end_res.status_code == 200
            lb_count = len(end_res.json()["leaderboard"])

            for ws in player_sockets:
                await ws.close()

        return {
            "players": player_count,
            "joined": len(guest_tokens),
            "join_errors": join_errors,
            "join_p50_ms": percentile(join_latencies, 50),
            "join_p95_ms": percentile(join_latencies, 95),
            "ws_connected": len(player_sockets),
            "ws_errors": ws_errors,
            "ws_q_delivery_p95_ms": percentile(ws_delivery_latencies, 95),
            "ans_accepted": player_count - ans_errors,
            "ans_errors": ans_errors,
            "ans_p50_ms": percentile(ans_latencies, 50),
            "ans_p95_ms": percentile(ans_latencies, 95),
            "ans_p99_ms": percentile(ans_latencies, 99),
            "leaderboard_entries": lb_count,
        }


async def main():
    fd, db_path = tempfile.mkstemp(suffix="_perf.db")
    os.close(fd)
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db_path}"
    env["APP_ENV"] = "test"

    port = 8765
    proc = subprocess.Popen(
        [str(PYTHON), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    base_url = f"http://127.0.0.1:{port}"
    ws_base = f"ws://127.0.0.1:{port}"

    try:
        # Wait for server
        async with httpx.AsyncClient(base_url=base_url) as c:
            for _ in range(30):
                try:
                    r = await c.get("/health")
                    if r.status_code == 200:
                        break
                except Exception:
                    await asyncio.sleep(0.25)

        for tier in [3, 10, 25, 50, 100]:
            res = await run_tier(base_url, ws_base, tier)
            print(res, flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        await asyncio.sleep(0.3)
        for suffix in ("", "-wal", "-shm"):
            p = f"{db_path}{suffix}"
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


if __name__ == "__main__":
    asyncio.run(main())
