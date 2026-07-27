def test_contact_success_uses_ai_fallback(client, valid_contact):
    response = client.post("/api/contact", json=valid_contact)

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["ai"]["source"] == "fallback"
    assert response.headers["X-Request-ID"] == body["request_id"]


def test_invalid_email_returns_422(client, valid_contact):
    valid_contact["email"] = "not-an-email"
    response = client.post("/api/contact", json=valid_contact)

    assert response.status_code == 422
    assert response.json()["error"] == "Validation failed"


def test_malformed_json_returns_400(client):
    response = client.post(
        "/api/contact",
        content='{"name":',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 400
    assert response.json()["error"] == "Malformed JSON"


def test_wrong_content_type_returns_400(client):
    response = client.post("/api/contact", content="name=Ivan")
    assert response.status_code == 400
    assert response.json()["error"] == "Content-Type must be application/json"


def test_blank_name_returns_422(client, valid_contact):
    valid_contact["name"] = "   "
    assert client.post("/api/contact", json=valid_contact).status_code == 422


def test_long_comment_returns_422(client, valid_contact):
    valid_contact["comment"] = "x" * 3001
    assert client.post("/api/contact", json=valid_contact).status_code == 422


def test_rate_limit_returns_429(client, valid_contact):
    for _ in range(5):
        assert client.post("/api/contact", json=valid_contact).status_code == 201

    response = client.post("/api/contact", json=valid_contact)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_unexpected_error_uses_global_handler(client, valid_contact):
    class BrokenService:
        async def submit(self, *args, **kwargs):
            raise RuntimeError("secret internal message")

    client.app.state.contact_service = BrokenService()
    response = client.post("/api/contact", json=valid_contact)
    assert response.status_code == 500
    assert response.json()["error"] == "Internal server error"
    assert "secret internal message" not in response.text
