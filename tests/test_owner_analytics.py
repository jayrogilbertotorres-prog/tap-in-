import sqlite3
from uuid import uuid4, UUID
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from owner_analytics import install

SECRET = "test-only-secret-not-for-production"

@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv("TAPIN_ADMIN_PASSWORD", SECRET)
    db_path = tmp_path / "test.sqlite3"
    with sqlite3.connect(db_path) as db:
        db.execute("CREATE TABLE reviews(visitor TEXT PRIMARY KEY, count INTEGER)")
        db.execute("CREATE TABLE coaching_reviews(review_id TEXT PRIMARY KEY)")
    (tmp_path / "admin.html").write_text("Owner dashboard")
    def visitor_id(value):
        try:
            return str(UUID(value))
        except (ValueError, TypeError):
            raise HTTPException(400, "Invalid ID")
    def build():
        app = FastAPI()
        install(app, lambda: sqlite3.connect(db_path, timeout=30), visitor_id, tmp_path)
        return TestClient(app, base_url="https://testserver")
    return build, db_path

def test_owner_auth(setup, monkeypatch):
    client = setup[0]()
    for route in ("/admin", "/api/admin/stats"):
        assert client.get(route).status_code == 401
        assert client.get(route, auth=("owner", "wrong")).status_code == 401
        assert client.get(route, auth=("other", SECRET)).status_code == 401
        response = client.get(route, auth=("owner", SECRET))
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
    monkeypatch.setenv("TAPIN_ADMIN_PASSWORD", "short")
    assert client.get("/admin").status_code == 503
    monkeypatch.delenv("TAPIN_ADMIN_PASSWORD")
    assert client.get("/api/admin/stats").status_code == 503

def test_http_rejected(setup):
    client = setup[0]()
    assert client.get("http://testserver/admin").status_code == 403
    assert client.get("http://testserver/api/admin/stats").status_code == 403

def test_visits_persist(setup):
    build, path = setup
    client = build()
    assert client.post("/api/visit").status_code == 422
    assert client.post("/api/visit", headers={"X-TapIn-Visitor": "bad"}).status_code == 400
    a, b = str(uuid4()), str(uuid4())
    for visitor in (a, a, b):
        assert client.post("/api/visit", headers={"X-TapIn-Visitor": visitor}).status_code == 204
    data = build().get("/api/admin/stats", auth=("owner", SECRET)).json()
    assert data["unique_browsers"] == 2
    assert data["page_loads"] == 3
    assert data["registered_users"] is None
    with sqlite3.connect(path) as db:
        assert a not in [row[0] for row in db.execute("SELECT visitor FROM visitor_days")]

def test_concurrent_visits(setup):
    client = setup[0]()
    headers = {"X-TapIn-Visitor": str(uuid4())}
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda _: client.post("/api/visit", headers=headers).status_code, range(20)))
    assert results == [204] * 20
    data = client.get("/api/admin/stats", auth=("owner", SECRET)).json()
    assert data["page_loads"] == 20
    assert data["unique_browsers"] == 1

def test_throttling(setup):
    client = setup[0]()
    headers = {"X-TapIn-Visitor": str(uuid4())}
    for _ in range(120):
        assert client.post("/api/visit", headers=headers).status_code == 204
    assert client.post("/api/visit", headers=headers).status_code == 429

def test_retention_and_security_headers(setup):
    build, path = setup
    client = build()
    visitor = str(uuid4())
    assert client.post("/api/visit", headers={"X-TapIn-Visitor": visitor}).status_code == 204
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO visitor_days VALUES ('expired', date('now','-91 days'), 9, datetime('now','-91 days'))")
        db.execute("INSERT INTO visitor_days VALUES ('retained', date('now','-90 days'), 2, datetime('now','-90 days'))")
    response = client.get("/admin", auth=("owner", SECRET))
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    data = client.get("/api/admin/stats", auth=("owner", SECRET)).json()
    assert data["unique_browsers"] == 2
    assert data["page_loads"] == 3
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM visitor_days WHERE visitor='expired'").fetchone()[0] == 0

def test_empty_stats_and_review_totals(setup):
    build, path = setup
    client = build()
    auth = ("owner", SECRET)
    data = client.get("/api/admin/stats", auth=auth).json()
    for key in ("unique_browsers", "page_loads", "today_browsers_utc", "recent_browsers", "completed_reviews", "saved_reviews"):
        assert data[key] == 0
    assert data["daily"] == []
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO reviews VALUES ('a', 3), ('b', 2)")
        db.execute("INSERT INTO coaching_reviews VALUES ('one'), ('two')")
    data = client.get("/api/admin/stats", auth=auth).json()
    assert data["completed_reviews"] == 5
    assert data["saved_reviews"] == 2
    assert data["registered_users"] is None
