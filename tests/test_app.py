import os
import secrets
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

#Тесты

def _ensure_env():
    os.environ.setdefault("DATABASE_URL", "sqlite:///./data/test.db")
    os.environ.setdefault("JWT_SECRET", secrets.token_urlsafe(24))
    os.environ.setdefault("JWT_ALGO", "HS256")
    os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    os.environ.setdefault("ADMIN_USERNAME", "admin_user")
    os.environ.setdefault("ADMIN_PASSWORD", secrets.token_urlsafe(12))


_ensure_env()

from app.main import app  
from app.database import Base, engine  


def reset_db():
    Path("data").mkdir(parents=True, exist_ok=True)
    db_file = Path("data/test.db")
    if db_file.exists():
        db_file.unlink()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture
def client():
    reset_db()
    with TestClient(app) as c:
        yield c


def login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_register_login_me(client: TestClient):
    res = client.post("/auth/register", json={"username": "u1", "password": "pass1"})
    assert res.status_code == 200
    assert res.json()["role"] == "staff"

    token = login(client, "u1", "pass1")
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "u1"


def test_staff_reports_isolated(client: TestClient):
    client.post("/auth/register", json={"username": "u2", "password": "pass2"})
    token = login(client, "u2", "pass2")

    res = client.post(
        "/reports",
        json={"category": "cat", "message": "hello"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["message"] == "hello"

    res_list = client.get("/reports", headers={"Authorization": f"Bearer {token}"})
    assert res_list.status_code == 200
    data = res_list.json()
    assert len(data) == 1
    assert data[0]["user_id"] == body["user_id"]


def test_admin_sees_all(client: TestClient):
    client.post("/auth/register", json={"username": "u3", "password": "pass3"})
    staff_token = login(client, "u3", "pass3")
    client.post(
        "/reports",
        json={"category": "staff", "message": "staff report"},
        headers={"Authorization": f"Bearer {staff_token}"},
    )

    admin_token = login(client, os.environ["ADMIN_USERNAME"], os.environ["ADMIN_PASSWORD"])
    client.post(
        "/reports",
        json={"category": "admin", "message": "admin report"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    res = client.get("/reports", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    names = [r["category"] for r in res.json()]
    assert "staff" in names and "admin" in names


def test_report_empty_message_rejected(client: TestClient):
    client.post("/auth/register", json={"username": "u4", "password": "pass4"})
    token = login(client, "u4", "pass4")
    res = client.post(
        "/reports",
        json={"category": "bad", "message": " "},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 422


