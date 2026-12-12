from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.admin.router import router as admin_router
from app.auth.router import router as auth_router
from app.avatars.router import router as avatars_router
from app.avatars.service import seed_avatar_catalog
from app.config.settings import get_settings
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.players.router import router as players_router
from app.quizzes.router import router as quizzes_router
from app.rooms.router import router as rooms_router
from app.security.headers import SecurityHeadersMiddleware
from app.services.bootstrap import bootstrap_super_admin
from app.services.metrics import ObservabilityMiddleware
from app.users.router import router as users_router
from app.websocket.router import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.APP_ENV != "production":
        Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        bootstrap_super_admin(db)
        seed_avatar_catalog(db)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ZRXPLAY API",
        description="Real-time multiplayer quiz gaming platform by MTRX TECH",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(ObservabilityMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "product": "ZRXPLAY", "owner": "MTRX TECH"}

    api_prefix = "/api/v1"
    app.include_router(auth_router, prefix=api_prefix)
    app.include_router(users_router, prefix=api_prefix)
    app.include_router(quizzes_router, prefix=api_prefix)
    app.include_router(rooms_router, prefix=api_prefix)
    app.include_router(players_router, prefix=api_prefix)
    app.include_router(avatars_router, prefix=api_prefix)
    app.include_router(admin_router, prefix=api_prefix)
    app.include_router(ws_router)

    return app


app = create_app()
