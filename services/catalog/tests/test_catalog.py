from app.routes import router


def test_health_reports_catalog(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "catalog"}


def test_router_uses_restaurants_prefix():
    assert router.prefix == "/restaurants"
    assert router.routes == []
