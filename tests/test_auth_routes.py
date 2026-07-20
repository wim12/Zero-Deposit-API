from app.models import Role

def test_register_creates_user(client):
    response = client.post(
        "/auth/register",
        json={"email": "testtest64@example.com", "password": "KingsLanding"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "testtest64@example.com"
    assert body["role"] == Role.user
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_duplicate_email_returns_409(client):
    client.post("/auth/register", json={"email": "testtest64@example.com", "password": "KingsLanding"})
    response = client.post("/auth/register", json={"email": "testtest64@example.com", "password": "Winterfell"})
    assert response.status_code == 409


def test_login_with_correct_credentials_returns_token(client):
    client.post("/auth/register", json={"email": "testtest64@example.com", "password": "KingsLanding"})
    response = client.post(
        "/auth/login",
        data={"username": "testtest64@example.com", "password": "KingsLanding"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"


def test_login_with_wrong_password_returns_401(client):
    client.post("/auth/register", json={"email": "testtest64@example.com", "password": "KingsLanding"})
    response = client.post(
        "/auth/login",
        data={"username": "testtest64@example.com", "password": "Pyke"},
    )
    assert response.status_code == 401


def test_login_with_unknown_email_returns_401(client):
    response = client.post(
        "/auth/login",
        data={"username": "fakeaegon@example.com", "password": "Sunspear"},
    )
    assert response.status_code == 401


