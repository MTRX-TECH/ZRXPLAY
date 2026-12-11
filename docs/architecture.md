# ZRXPLAY Architecture

ZRXPLAY is structured as a modular monolith:
- **Backend (`backend/app`):** FastAPI + SQLAlchemy 2.0 + Alembic + native FastAPI WebSockets.
- **Shared Game Engine (`backend/app/game_engine/core`):** Manages room lifecycle (`CREATED -> WAITING -> STARTING -> ACTIVE -> PAUSED -> COMPLETED -> EXPIRED`), immutable `QuizVersion` snapshots, server-authoritative timers, answer validation, speed scoring, and Host-only leaderboards.
- **Five Archetype Modules (`backend/app/game_engine/archetypes/*`):** Implement `BaseArchetypeEngine` for `luck_speed`, `sabotage`, `race`, `strategy_defense`, and `economy_idle`.
- **Frontend (`frontend/src`):** React + TypeScript + Vite + Tailwind CSS with separate layouts and routes for Public/Join, Host Studio/Live Control, Player Mobile View, and Super Admin Console.
