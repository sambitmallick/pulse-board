import app as app_module


def test_dashboard_renders():
    client = app_module.app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"pulse-board" in response.data
    assert b"api-gateway" in response.data


def test_api_status_reports_every_service():
    client = app_module.app.test_client()
    payload = client.get("/api/status").get_json()
    assert set(payload) == {"api-gateway", "worker-queue", "postgres-primary"}
    for entry in payload.values():
        assert set(entry) == {"up", "uptime"}
