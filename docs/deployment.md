# ZRXPLAY Security & Deployment

## Security
- Passwords hashed with Argon2id (`argon2-cffi`).
- JWT access tokens + rotating SHA-256 hashed refresh tokens in `user_sessions`.
- Cryptographically random guest tokens scoped to a single room and participant.
- Sliding-window rate limiting on login and 6-digit PIN join attempts.
- Strict DTO separation: Players never receive question text, option text, correct answers, or leaderboards.

## Deployment
- Configure `.env` from `.env.example` with PostgreSQL `DATABASE_URL` and strong `SECRET_KEY`.
- Run `alembic upgrade head`.
- Run `python scripts/bootstrap_admin.py` to provision the Super Admin.
- Start backend: `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- Build frontend: `npm run build` and serve `frontend/dist` behind HTTPS/reverse proxy with `/api` and `/ws` routed to FastAPI.
