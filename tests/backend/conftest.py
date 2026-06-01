"""Pytest fixtures: isolated SQLite DB + FastAPI TestClient.

We set HELLOGPU_DB_PATH to a temp file at *collection time* (before importing
the app) so the SQLModel engine binds to a throwaway database. The app/models
are imported exactly once; each test gets a clean slate by dropping and
recreating all tables (reloading the models module would re-register the
SQLModel tables and raise "Table already defined").
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

# --- bind to a temp DB before any app import ---
BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

_TMP = tempfile.mkdtemp(prefix="hellogpu_test_")
os.environ["HELLOGPU_DB_PATH"] = str(Path(_TMP) / "test.db")

from sqlmodel import SQLModel  # noqa: E402
from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def app_client():
    from fastapi.testclient import TestClient

    # fresh tables for every test
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    with TestClient(app) as client:
        yield client


@pytest.fixture()
def sample_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "sample_data"
