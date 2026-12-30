"""Fixtures for worker tests using the shared local adapter."""

import pytest
from api.core import database
from api.core.database import Base
from api.modules.executions.queue import execution_queue
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from worker import adapter


def _drain_queue() -> None:
    while not execution_queue.empty():
        execution_queue.get_nowait()
        execution_queue.task_done()


@pytest.fixture
async def worker_db(tmp_path, monkeypatch):
    """Point the shared adapter's DB session factory at a fresh SQLite file."""
    db_file = tmp_path / "worker.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", echo=False)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    monkeypatch.setattr(database, "SessionLocal", session_factory)
    monkeypatch.setattr(adapter, "SessionLocal", session_factory)

    _drain_queue()
    yield session_factory
    _drain_queue()

    await engine.dispose()
