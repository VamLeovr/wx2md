from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def isolate_clip_url_history(monkeypatch, tmp_path):
    monkeypatch.setenv("CLIP_URL_HISTORY_PATH", str(tmp_path / "history.jsonl"))
