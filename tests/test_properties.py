
def test_protected_route_without_token_returns_401(client):
    response = client.get("/properties")
    assert response.status_code == 401


def test_protected_route_with_valid_token_succeeds(client):
    client.post("/auth/register", json={"email": "testtest64@example.com", "password": "KingsLanding"})
    login = client.post(
        "/auth/login",
        data={"username": "testtest64@example.com", "password": "KingsLanding"},
    )
    token = login.json()["access_token"]

    response = client.get("/properties", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200


def test_protected_route_with_garbage_token_returns_401(client):
    response = client.get("/properties", headers={"Authorization": "Bearer faketoken"})
    assert response.status_code == 401

# tests/test_properties.py — add these alongside the existing protected-route tests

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


# --- get_property ---

def test_get_property_returns_correct_data(client):
    headers = register_and_login(client)
    created = create_property(client, headers)
    property_id = created.json()["id"]

    response = client.get(f"/properties/{property_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["postcode"] == "SA72 6TH"


def test_get_nonexistent_property_returns_404(client):
    headers = register_and_login(client)
    response = client.get("/properties/999", headers=headers)
    assert response.status_code == 404


def test_get_property_with_non_integer_id_returns_422(client):
    headers = register_and_login(client)
    response = client.get("/properties/not-a-number", headers=headers)
    assert response.status_code == 422


# --- search_properties ---

def test_search_by_city_returns_match(client):
    headers = register_and_login(client)
    create_property(client, headers, city="Cardiff")
    create_property(client, headers, city="Swansea")

    response = client.get("/properties/search", params={"city": "cardiff"}, headers=headers)
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["city"] == "Cardiff"


def test_search_is_case_insensitive_partial_match(client):
    headers = register_and_login(client)
    create_property(client, headers, address="42 Milford Haven Road")

    response = client.get("/properties/search", params={"address": "milford"}, headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_search_with_multiple_params_uses_and_logic(client):
    headers = register_and_login(client)
    create_property(client, headers, city="Cardiff", postcode="CF10 1AA")
    create_property(client, headers, city="Cardiff", postcode="CF11 9ZZ")

    response = client.get(
        "/properties/search",
        params={"city": "Cardiff", "postcode": "CF10"},
        headers=headers,
    )
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["postcode"] == "CF10 1AA"


def test_search_with_no_params_returns_400(client):
    headers = register_and_login(client)
    response = client.get("/properties/search", headers=headers)
    assert response.status_code == 400


def test_search_with_no_matches_returns_empty_list(client):
    headers = register_and_login(client)
    create_property(client, headers, city="Cardiff")

    response = client.get("/properties/search", params={"city": "Aberystwyth"}, headers=headers)
    assert response.status_code == 200
    assert response.json() == []

def test_delete_property_by_creator_succeeds(client):
    headers = register_and_login(client)
    created = create_property(client, headers)
    property_id = created.json()["id"]

    response = client.delete(f"/properties/{property_id}", headers=headers)
    assert response.status_code == 204

    follow_up = client.get(f"/properties/{property_id}", headers=headers)
    assert follow_up.status_code == 404


def test_delete_property_by_non_creator_returns_403(client):
    owner_headers = register_and_login(client, email="owner@example.com")
    created = create_property(client, owner_headers)
    property_id = created.json()["id"]

    other_headers = register_and_login(client, email="other@example.com")
    response = client.delete(f"/properties/{property_id}", headers=other_headers)
    assert response.status_code == 403


def test_delete_nonexistent_property_returns_404(client):
    headers = register_and_login(client)
    response = client.delete("/properties/999", headers=headers)
    assert response.status_code == 404