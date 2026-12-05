from datetime import datetime


def test_health_reports_server_and_database(client):
    response = client.get("/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["version"] == "0.1.0"
    # ISO 8601 with offset, as the app's decoder expects
    parsed = datetime.fromisoformat(body["server_time"])
    assert parsed.tzinfo is not None


def test_cors_allows_the_desktop_app(client):
    response = client.get("/v1/health", headers={"Origin": "http://tauri.localhost"})
    assert response.headers.get("access-control-allow-origin") == "http://tauri.localhost"


def test_unknown_route_returns_json_detail(client):
    response = client.get("/v1/nope")
    assert response.status_code == 404
    assert "detail" in response.json()


def test_migrations_created_version_table(client):
    from sqlalchemy import inspect

    engine = client.app.state.engine
    assert "alembic_version" in inspect(engine).get_table_names()
