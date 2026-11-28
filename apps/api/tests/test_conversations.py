from __future__ import annotations

import subprocess
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from chakma_api.main import create_app
from chakma_api.routers.deps import get_provider_dep


class FakeStreamProvider:
    name = "ollama"
    model = "chakma-ai"

    async def complete(self, messages: list[dict[str, str]]) -> str:
        return "মুই গম"

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        for chunk in ["মুই ", "গম", "<end_of_turn>"]:
            yield chunk


@pytest.fixture()
def client() -> TestClient:
    app = create_app()
    with TestClient(app) as tc:
        yield tc


def test_conversations_crud_and_truncate(client: TestClient) -> None:
    assert client.get("/api/conversations").json() == []

    created = client.post("/api/conversations", json={"title": "First chat"})
    assert created.status_code == 201
    conv = created.json()
    conv_id = conv["id"]
    assert conv["title"] == "First chat"
    assert conv["messages"] == []

    listed = client.get("/api/conversations")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["message_count"] == 0

    renamed = client.patch(f"/api/conversations/{conv_id}", json={"title": "Renamed chat"})
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Renamed chat"

    client.app.dependency_overrides[get_provider_dep] = lambda: FakeStreamProvider()
    try:
        stream_res = client.post(
            "/api/chat/stream",
            json={"conversation_id": conv_id, "message": "Jujju!"},
        )
        assert stream_res.status_code == 200
        assert "event: done" in stream_res.text

        detail = client.get(f"/api/conversations/{conv_id}")
        assert detail.status_code == 200
        msgs = detail.json()["messages"]
        assert len(msgs) == 2
        assert msgs[0]["role"] == "user"
        assert msgs[0]["content"] == "Jujju!"
        assert msgs[1]["role"] == "assistant"
        assert msgs[1]["content"] == "মুই গম"
        assert msgs[1]["meta"]["provider"] == "ollama"
        assert isinstance(msgs[1]["meta"]["latency_ms"], int)

        # Regenerate flow: truncate assistant message and stream with skip_save_user=True
        trunc = client.post(
            f"/api/conversations/{conv_id}/truncate",
            json={"from_message_id": msgs[1]["id"]},
        )
        assert trunc.status_code == 200
        assert trunc.json()["deleted"] == 1

        regen_res = client.post(
            "/api/chat/stream",
            json={"conversation_id": conv_id, "message": "Jujju!", "skip_save_user": True},
        )
        assert regen_res.status_code == 200

        after_regen = client.get(f"/api/conversations/{conv_id}").json()["messages"]
        assert len(after_regen) == 2
        assert after_regen[0]["id"] == msgs[0]["id"]
    finally:
        client.app.dependency_overrides.clear()

    deleted = client.delete(f"/api/conversations/{conv_id}")
    assert deleted.status_code == 200
    assert deleted.json() == {"ok": True}

    missing = client.get(f"/api/conversations/{conv_id}")
    assert missing.status_code == 404


def test_feedback_persists_to_db_and_updates_stats(client: TestClient) -> None:
    before = client.get("/api/stats").json()["custom_feedback"]
    resp = client.post(
        "/api/feedback",
        json={
            "user_message": "Kene asos?",
            "original_reply": "Bhalo",
            "corrected_chakma": "মুই গম।",
            "english_meaning": "I am fine.",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["ok"] is True

    after = client.get("/api/stats").json()["custom_feedback"]
    assert after == before + 1


def test_alembic_upgrade_head(tmp_path: Path) -> None:
    api_dir = Path(__file__).resolve().parents[1]
    alembic_bin = Path(sys.executable).parent / "alembic"
    db_file = tmp_path / "alembic_test.db"
    env = {"PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin", "DATABASE_URL": f"sqlite+aiosqlite:///{db_file.as_posix()}"}
    proc = subprocess.run(
        [str(alembic_bin), "upgrade", "head"],
        check=False,
        cwd=str(api_dir),
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert db_file.exists()
