from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from chakma_api.core.config import get_settings


@pytest.fixture(autouse=True)
def _isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    db_file = tmp_path / "test_chakma.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file.as_posix()}")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
