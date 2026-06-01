"""SQLite database setup using SQLModel.

The database file lives next to the backend by default but can be overridden
with the HELLOGPU_DB_PATH env var (used by the test suite to isolate state).
"""
from __future__ import annotations

import os
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

_DEFAULT_DB = Path(__file__).resolve().parent.parent / "hellogpu.db"
DB_PATH = os.environ.get("HELLOGPU_DB_PATH", str(_DEFAULT_DB))

# check_same_thread=False so the SQLite connection can be shared across
# FastAPI's threadpool workers. echo can be toggled with HELLOGPU_SQL_ECHO.
engine = create_engine(
    f"sqlite:///{DB_PATH}",
    echo=os.environ.get("HELLOGPU_SQL_ECHO") == "1",
    connect_args={"check_same_thread": False},
)


def init_db() -> None:
    """Create all tables. Safe to call repeatedly."""
    # Import models so SQLModel.metadata is populated before create_all.
    from . import models  # noqa: F401

    SQLModel.metadata.create_all(engine)


def get_session() -> Session:
    """FastAPI dependency that yields a database session."""
    with Session(engine) as session:
        yield session
