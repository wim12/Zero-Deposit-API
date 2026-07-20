# tests/conftest.py
import psycopg2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.db import Base, get_db
from app.main import app

TEST_DB_URL = settings.test_database_url

def ensure_test_db_exists():
    conn = psycopg2.connect("postgresql://postgres:postgres@localhost:5432/postgres")
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = 'zero_deposit_test'")
    if not cur.fetchone():
        cur.execute("CREATE DATABASE zero_deposit_test")
    cur.close()
    conn.close()


ensure_test_db_exists()


@pytest.fixture()
def client():
    engine = create_engine(TEST_DB_URL)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)

    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.clear()

@pytest.fixture()
def db_session():
    engine = create_engine(TEST_DB_URL)
    TestingSession = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)

def register_and_login(client, email="testtest64@example.com", password="KingsLanding"):
    client.post("/auth/register", json={"email": email, "password": password})
    login = client.post("/auth/login", data={"username": email, "password": password})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def create_property(client, headers, **overrides):
    payload = {
        "address": "1 Pembroke Street",
        "postcode": "SA72 6TH",
        "city": "Pembroke Dock",
        "num_rooms": 3,
    }
    payload.update(overrides)
    return client.post("/properties", json=payload, headers=headers)