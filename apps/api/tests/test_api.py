from __future__ import annotations

from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from chakma_api.main import create_app
from chakma_api.routers.deps import get_provider_dep


class FakeProvider:
    name = "ollama"
    model = "chakma-ai"

    async def complete(self, messages: list[dict[str, str]]) -> str:
        return "model\n<start_of_turn>model\nমুই গম<end_of_turn>"

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        for chunk in ["মুই ", "<start_of_turn>", "গম", "<end_of_turn>"]:
            yield chunk


@pytest.fixture()
def client() -> TestClient:
    app = create_app()
    with TestClient(app) as tc:
        yield tc


def test_health_and_stats(client: TestClient) -> None:
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json() == {"ok": True}

    s = client.get("/api/stats")
    assert s.status_code == 200
    data = s.json()
    assert "corpus_rows" in data
    assert "train_samples" in data


def test_transliterate_endpoint(client: TestClient) -> None:
    resp = client.post("/api/transliterate", json={"text": "mui khuji."})
    assert resp.status_code == 200
    data = resp.json()
    assert data["detected_script"] == "latin"
    assert data["roman"] == "mui khuji."
    assert data["bangla"]
    assert data["chakma"]


def test_dataset_endpoint_and_negative_limit_clamp(client: TestClient) -> None:
    resp = client.get("/api/dataset?q=flower&limit=5")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] > 0
    assert len(data["rows"]) <= 5
    assert "ccp" in data["rows"][0]

    clamped = client.get("/api/dataset?limit=-5")
    assert clamped.status_code == 200
    assert len(clamped.json()["rows"]) == 1


def test_config_endpoint(client: TestClient) -> None:
    fake_status = {"running": True, "models": ["chakma-ai:latest"], "has_chakma_model": True}
    with patch("chakma_api.routers.config._fetch_ollama_status", AsyncMock(return_value=fake_status)):
        resp = client.get("/api/config")
    assert resp.status_code == 200
    data = resp.json()
    assert "ollama" in data["providers"]
    assert data["ollama"]["has_chakma_model"] is True


def test_chat_endpoint_returns_clean_reply(client: TestClient) -> None:
    client.app.dependency_overrides[get_provider_dep] = lambda: FakeProvider()
    try:
        resp = client.post("/api/chat", json={"message": "Hello, how are you?"})
        assert resp.status_code == 200
        data = resp.json()
        assert "error" not in data
        assert data["reply"]["primary"] == "মুই গম"
    finally:
        client.app.dependency_overrides.clear()


def test_chat_stream_endpoint_emits_sse_events(client: TestClient) -> None:
    client.app.dependency_overrides[get_provider_dep] = lambda: FakeProvider()
    try:
        resp = client.post("/api/chat/stream", json={"message": "Jujju!"})
        assert resp.status_code == 200
        body = resp.text
        assert "event: meta" in body
        assert "event: delta" in body
        assert "event: done" in body
        assert "<end_of_turn>" not in body
        assert "<start_of_turn>" not in body
    finally:
        client.app.dependency_overrides.clear()


def test_admin_rebuild_requires_token(client: TestClient) -> None:
    resp = client.post("/api/admin/rebuild-training")
    assert resp.status_code == 403
