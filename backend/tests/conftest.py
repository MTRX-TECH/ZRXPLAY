import os
import tempfile
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.avatars.service import seed_avatar_catalog
from app.database.base import Base
from app.database.models import User, UserProfile
from app.database.session import get_db
from app.main import create_app
from app.security.password import hash_password
from app.security.rate_limit import login_rate_limiter, pin_join_rate_limiter
from app.security.tokens import create_access_token


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    url = f"sqlite:///{path}"
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSession()
    seed_avatar_catalog(db)
    try:
        yield db
    finally:
        db.close()
        engine.dispose()
        if os.path.exists(path):
            os.remove(path)


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    login_rate_limiter.reset()
    pin_join_rate_limiter.reset()
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def super_admin_headers(db_session: Session) -> dict[str, str]:
    admin = User(
        email="superadmin@mtrxtech.com",
        password_hash=hash_password("AdminPass123!"),
        role="super_admin",
        status="active",
        email_verified=True,
    )
    db_session.add(admin)
    db_session.flush()
    db_session.add(UserProfile(user_id=admin.id, display_name="MTRX Admin", organization="MTRX TECH"))
    db_session.commit()
    token = create_access_token(str(admin.id), "super_admin")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def host_headers(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "host1@mtrxtech.com",
            "password": "HostPassword123!",
            "display_name": "Host One",
            "organization": "MTRX Academy",
        },
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def host2_headers(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "host2@mtrxtech.com",
            "password": "HostPassword123!",
            "display_name": "Host Two",
        },
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def published_quiz_id(client: TestClient, host_headers: dict[str, str]) -> str:
    q_res = client.post(
        "/api/v1/quizzes",
        headers=host_headers,
        json={"title": "Android & Cloud Basics", "subject": "Software Engineering"},
    )
    assert q_res.status_code == 201
    quiz_id = q_res.json()["id"]

    r1 = client.post(
        f"/api/v1/quizzes/{quiz_id}/questions",
        headers=host_headers,
        json={
            "question_type": "multiple_choice",
            "question_text": "Which language is primarily used to build Android applications?",
            "explanation": "Kotlin is officially supported for Android.",
            "timer_seconds": 20,
            "points": 1000,
            "options": [
                {"option_code": "A", "option_text": "Python", "is_correct": False},
                {"option_code": "B", "option_text": "Kotlin", "is_correct": True},
                {"option_code": "C", "option_text": "SQL", "is_correct": False},
                {"option_code": "D", "option_text": "HTML", "is_correct": False},
            ],
        },
    )
    assert r1.status_code == 201

    r2 = client.post(
        f"/api/v1/quizzes/{quiz_id}/questions",
        headers=host_headers,
        json={
            "question_type": "true_false",
            "question_text": "PostgreSQL supports ACID transactions.",
            "timer_seconds": 15,
            "points": 1000,
            "options": [
                {"option_code": "A", "option_text": "True", "is_correct": True},
                {"option_code": "B", "option_text": "False", "is_correct": False},
            ],
        },
    )
    assert r2.status_code == 201

    pub = client.post(f"/api/v1/quizzes/{quiz_id}/publish", headers=host_headers)
    assert pub.status_code == 200
    return quiz_id
