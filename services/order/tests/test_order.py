def test_health_reports_order(client):
    assert client.get("/health").json() == {"status": "ok", "service": "order"}
