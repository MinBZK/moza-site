"""Zet de scriptmap op sys.path zodat de modules importeerbaar zijn in tests."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(autouse=True)
def geen_echte_sleutelhanger(monkeypatch, tmp_path):
    monkeypatch.setenv("MOZA_WEEKLY_SLEUTELHANGER", str(tmp_path / "geen.keychain-db"))
