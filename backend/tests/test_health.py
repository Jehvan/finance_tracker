"""/api/health: the public keep-alive target for an uptime pinger."""
import psycopg2


def test_health_is_public_and_reveals_nothing(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json() == {"ok": True}
    assert "Set-Cookie" not in res.headers


def test_health_answers_head_for_pingers(client):
    res = client.head("/api/health")
    assert res.status_code == 200 and res.data == b""


def test_health_reports_db_outage_as_503_without_details(client, app_module, monkeypatch):
    def broken_db():
        raise psycopg2.OperationalError("connection refused: secret-host:5432")

    monkeypatch.setattr(app_module, "get_db", broken_db)
    res = client.get("/api/health")
    assert res.status_code == 503
    assert res.get_json() == {"ok": False}
    assert b"secret-host" not in res.data


def test_health_is_read_only(client):
    assert client.post("/api/health").status_code == 405
