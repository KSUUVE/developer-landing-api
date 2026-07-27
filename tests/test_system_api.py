def test_metrics_can_be_protected(client):
    client.app.state.settings.metrics_api_key = "secret"

    assert client.get("/api/metrics").status_code == 401
    response = client.get("/api/metrics", headers={"X-Metrics-Key": "secret"})
    assert response.status_code == 200
    assert "total_requests" in response.json()


def test_landing_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Обсудим задачу" in response.text


def test_openapi_contains_all_api_routes(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/api/contact", "/api/health", "/api/metrics"} <= set(paths)
