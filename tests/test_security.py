from .conftest import register_and_login, create_property

def test_sql_injection_in_search_treated_as_literal_string(client):
    headers = register_and_login(client)
    create_property(client, headers, address="1 Test St")

    malicious_injection = "'; DROP TABLE properties; --"
    response = client.get("/properties/search", params={"address": malicious_injection}, headers=headers)

    # Should just be a normal 200 with no matches, not a 500 or a broken DB.
    assert response.status_code == 200
    assert response.json() == []

    # Confirm the table wasn't actually dropped — original data is still there.
    follow_up = client.get("/properties/search", params={"address": "Test St"}, headers=headers)
    assert len(follow_up.json()) == 1


def test_sql_injection_in_login_treated_as_literal_string(client):
    response = client.post(
        "/auth/login",
        data={"username": "' OR '1'='1", "password": "' OR '1'='1"},
    )
    # Should be a clean auth failure, not a bypass or a server error.
    assert response.status_code == 401


# --- stored data returned as inert, not executed/transformed ---

def test_script_tag_in_address_stored_and_returned_literally(client):
    headers = register_and_login(client)
    payload_address = "<script>alert('xss')</script>"
    created = create_property(client, headers, address=payload_address)

    assert created.status_code == 201
    # The API's job is to store/return data as-is; escaping on render is a frontend concern.
    assert created.json()["address"] == payload_address


# --- authentication / authorization (consolidated from elsewhere for a clear security section) ---

def test_all_property_endpoints_reject_missing_token(client):
    assert client.get("/properties").status_code == 401
    assert client.get("/properties/search", params={"city": "x"}).status_code == 401
    assert client.get("/properties/1").status_code == 401
    assert client.post("/properties", json={"address": "x", "postcode": "x", "city": "x", "num_rooms": 1}).status_code == 401
    assert client.delete("/properties/1").status_code == 401


def test_password_never_appears_in_any_response(client):
    response = client.post("/auth/register", json={"email": "securitytest@example.com", "password": "Riverrun"})
    body_text = response.text
    assert "Riverrun" not in body_text
    assert "hashed_password" not in body_text