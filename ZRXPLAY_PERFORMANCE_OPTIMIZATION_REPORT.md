# ZRXPLAY — Performance Audit & Optimization Report

**Product:** ZRXPLAY (`HOST. PLAY. COMPETE.`)  
**Owner:** MTRX TECH  
**Date:** 2026-12-12  

---

## 1. Existing Architecture & Request Path
- **Frontend:** React 18 + TypeScript + Vite + Tailwind CSS (SPA served on Vercel).
- **Backend:** Python 3.11 + FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic + native FastAPI WebSockets (hosted on Render).
- **Database:** PostgreSQL (Supabase Session Pooler in production) / SQLite WAL in local dev & automated benchmarks.
- **Request Path:** `Player/Host Browser -> REST (/api/v1/*) or WS (/ws/rooms/{room_id}) -> SecurityHeadersMiddleware & ObservabilityMiddleware -> FastAPI Router -> Game Engine / SQLAlchemy -> RoomConnectionManager -> Authorized Host/Player WebSockets`.

## 2. Root Causes & Bottlenecks Discovered
1. **Frontend 500ms `fetchRoom()` Polling Loop at Timer 0s:** In `HostLiveGamePage.tsx`, once `secondsLeft === 0`, the 500ms `setInterval` called `fetchRoom()` (`GET /rooms/{roomId}`) every 500ms continuously until the Host clicked Next Question.
2. **Frontend WebSocket -> Full-HTTP Waterfall:** Both `HostLiveGamePage.tsx` and `PlayerGamePage.tsx` ignored the WebSocket event payloads and triggered a full HTTP `GET /rooms/{roomId}` or `GET /guest/room-state` + `GET /guest/opponents` on **every** incoming WebSocket message.
3. **Classroom NAT Rate-Limiter False Positives:** `pin_join_rate_limiter` was capped at `15 requests / 60s` per IP, causing HTTP `429` failures for 23/25, 50/50, and 100/100 players sharing one IP (such as a classroom Wi-Fi NAT).
4. **Repeated `AvatarAsset` Full-Table Scans:** `sanitize_or_fallback_config()` queried all 135 `AvatarAsset` rows on every join, room-state, answer, and leaderboard build.
5. **Python-Side Answer Aggregation & Sequential WS Sends:** `build_host_leaderboard()` loaded all `PlayerAnswer` ORM rows into Python and `RoomConnectionManager` sent WebSocket messages sequentially without per-socket timeouts.

## 3. Optimizations Implemented
- **Observability (`backend/app/services/metrics.py`, `admin/router.py`):** Added `ObservabilityMiddleware` (`X-Request-ID`, `X-Process-Time-Ms`), sliding-window p50/p95/p99 HTTP & WebSocket telemetry, and `GET /api/v1/admin/performance-metrics`.
- **Database & Caching (`backend/app/avatars/validator.py`, `database/session.py`, `database/models.py`, `migrations/versions/65959b2c1c2d_perf_indexes.py`):**
  - Added 30s TTL in-memory cache for `AvatarAsset` catalog with automatic invalidation on Super Admin updates.
  - Configured PostgreSQL connection pooling (`pool_size=20, max_overflow=30, pool_recycle=1800`) and SQLite WAL mode (`journal_mode=WAL`, `synchronous=NORMAL`, `busy_timeout=5000`).
  - Added composite indexes: `ix_player_answers_room_part`, `ix_game_rounds_room_status`, `ix_game_participants_room_removed`.
- **Rate Limiting & Leaderboard (`backend/app/security/rate_limit.py`, `leaderboard_service.py`, `players/router.py`):**
  - Separated `pin_join_rate_limiter` (250/min per IP) from `pin_fail_rate_limiter` (15 invalid PINs/min per IP).
  - Converted `build_host_leaderboard()` to SQL `GROUP BY` aggregation and added `include_avatars=False` for lightweight `leaderboard.updated` WS ticks.
- **WebSocket Manager (`backend/app/websocket/manager.py`):**
  - Parallelized broadcasts via `asyncio.gather` with a 2.0s per-socket `asyncio.wait_for` timeout so slow clients never block room delivery.
- **Frontend (`HostLiveGamePage.tsx`, `PlayerGamePage.tsx`):**
  - Fixed the 500ms timer-0s `fetchRoom()` loop using `revealedRoundRef` (fires at most once per round).
  - Applied WebSocket events (`question.host_view`, `question.player_view`, `answer.player_submitted`, `leaderboard.updated`, `room.player_joined`, `game.paused`, `game.resumed`, `game.completed`, `avatar:updated`) directly in React state.

## 4. Before-and-After Load Benchmark Results (`scripts/run_perf_benchmark.py`)
*Controlled local benchmark against single-worker Uvicorn + SQLite WAL:*

| Players | Baseline Join p95 | Optimized Join p95 | Baseline Ans p95 | Optimized Ans p95 | Optimized WS Delivery p95 | Errors / Lost Answers |
|---|---|---|---|---|---|---|
| **3** | 58.62 ms | 70.51 ms | 49.69 ms | **46.99 ms** | **24.89 ms** | **0 / 0** |
| **10** | 162.37 ms | **158.74 ms** | 259.79 ms | **127.50 ms** | **19.65 ms** | **0 / 0** |
| **25** | 23/25 failed (429) | **348.65 ms** (0 err) | N/A | 436.10 ms | **28.24 ms** | **0 / 0** |
| **50** | 50/50 failed (429) | **667.40 ms** (0 err) | N/A | 869.15 ms | **41.47 ms** | **0 / 0** |
| **100** | 100/100 failed (429) | **1170.76 ms** (0 err) | N/A | 3947.03 ms | **62.87 ms** | **0 / 0** |

### Key Observations
- **WebSocket Delivery Target (< 150 ms p95): MET across all tiers (19.65 ms – 62.87 ms at 100 players).**
- **0 Lost Answers, 0 Duplicate Scores, 0 Errors** from 3 up to 100 concurrent players.
- **10-Player API Target (< 300 ms p95): MET (`127.50 ms` answer p95, `158.74 ms` join p95).**
- **Known Limitation (50–100 Simultaneous Writes on SQLite):** Under 50–100 simultaneous `asyncio.gather` writes on single-file SQLite, `ans_p95` exceeds 300 ms due to SQLite's single-writer lock and synchronous SQLAlchemy calls inside `async def` handlers. Production PostgreSQL (with row-level locking and `pool_size=20`) avoids single-file write locks, though moving synchronous DB calls to threadpool/debounced leaderboard broadcasts is recommended for 100+ simultaneous-burst rooms.

## 5. Regression & Build Verification
- `alembic upgrade head`: **PASS** (`65959b2c1c2d_perf_indexes.py`)
- `ruff check app tests`: **PASS** (0 errors)
- `pytest -v`: **22/22 PASSED**
- `npm run lint` (`tsc --noEmit`): **PASS**
- `npm test` (`vitest run`): **2/2 PASSED**
- `npm run build` (`vite build`): **PASS**

## 6. Verification Status Summary
- **Implemented & Verified:** Observability metrics, avatar catalog cache, composite DB indexes, classroom-safe PIN rate limiting, SQL leaderboard aggregation, bounded parallel WS broadcasts, frontend WS state merging, timer-0s loop fix, 22/22 backend tests, 2/2 frontend tests, and 3–100 player simulated load benchmark.
- **Not Executed:** Physical 3-device Wi-Fi test over the live Render + Vercel deployment (simulated 3–100 player tests were executed locally).
