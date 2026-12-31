def test_health_reports_ok(client):
    response = client.get("/api/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_answers_head_requests_from_uptime_monitors(client):
    response = client.head("/api/health/")

    assert response.status_code == 200


def test_health_only_allows_reading(client):
    response = client.post("/api/health/")

    assert response.status_code == 405
