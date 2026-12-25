import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "DB", tmp_path / "tapin-test.sqlite3")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    with TestClient(server.app) as test_client:
        yield test_client


def install_ai_mocks(monkeypatch):
    monkeypatch.setattr(server, "frames_from_video", lambda _path: [(0.0, "ZmFrZQ==")])

    class FakeOpenAI:
        def __init__(self, **_kwargs):
            self.responses = SimpleNamespace(
                create=lambda **_kwargs: SimpleNamespace(
                    output_text=json.dumps({
                        "analysis": "Work on positioning and timing.",
                        "markers": [{"seconds": 0, "note": "Review this position."}],
                    })
                )
            )

    monkeypatch.setattr(server, "OpenAI", FakeOpenAI)


def analyze(client, visitor):
    return client.post(
        "/api/analyze",
        headers={"X-TapIn-Visitor": visitor},
        data={
            "focus": "Positioning",
            "game_id": "halo-infinite",
            "coach_mode": "fundamentals",
            "focus_areas": "Movement and positioning",
        },
        files={"video": ("match.mp4", b"fake video bytes", "video/mp4")},
    )


def test_analysis_is_saved_and_returned_in_history(client, monkeypatch):
    install_ai_mocks(monkeypatch)
    visitor = "a2c7e981-62bb-4c1b-9a1a-234567890123"

    response = analyze(client, visitor)

    assert response.status_code == 200
    result = response.json()
    assert result["review_id"]
    assert result["remaining"] == 1

    history = client.get("/api/reviews", headers={"X-TapIn-Visitor": visitor})
    assert history.status_code == 200
    saved = history.json()["reviews"]
    assert len(saved) == 1
    assert saved[0]["review_id"] == result["review_id"]
    assert saved[0]["analysis"] == "Work on positioning and timing."
    assert saved[0]["markers"][0]["note"] == "Review this position."


def test_saved_reviews_are_isolated_by_visitor(client, monkeypatch):
    install_ai_mocks(monkeypatch)
    visitor = "b2c7e981-62bb-4c1b-9a1a-234567890123"
    other_visitor = "c2c7e981-62bb-4c1b-9a1a-234567890123"

    assert analyze(client, visitor).status_code == 200
    history = client.get("/api/reviews", headers={"X-TapIn-Visitor": other_visitor})

    assert history.status_code == 200
    assert history.json()["reviews"] == []


def test_two_clip_limit_is_enforced_and_both_reviews_are_saved(client, monkeypatch):
    install_ai_mocks(monkeypatch)
    visitor = "d2c7e981-62bb-4c1b-9a1a-234567890123"

    assert analyze(client, visitor).status_code == 200
    assert analyze(client, visitor).status_code == 200
    blocked = analyze(client, visitor)

    assert blocked.status_code == 403
    history = client.get("/api/reviews", headers={"X-TapIn-Visitor": visitor})
    assert len(history.json()["reviews"]) == 2


def test_disabled_game_is_rejected_before_upload_tempfile(client, monkeypatch):
    visitor = "e2c7e981-62bb-4c1b-9a1a-234567890123"

    def unexpected_tempfile(*_args, **_kwargs):
        pytest.fail("Unsupported game should be rejected before creating an upload file.")

    monkeypatch.setattr(server.tempfile, "NamedTemporaryFile", unexpected_tempfile)
    response = client.post(
        "/api/analyze",
        headers={"X-TapIn-Visitor": visitor},
        data={"game_id": "not-enabled", "coach_mode": "fundamentals"},
        files={"video": ("match.mp4", b"fake video bytes", "video/mp4")},
    )

    assert response.status_code == 422
