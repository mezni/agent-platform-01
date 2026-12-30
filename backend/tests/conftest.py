"""Shared fixtures for backend tests."""

import asyncio
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from api.core.database import Base, get_db
from api.main import app


@pytest.fixture(scope="function")
def db_file(tmp_path: Path) -> Path:
    """Path to a fresh SQLite database file for each test."""
    return tmp_path / "test.db"


@pytest.fixture(scope="function")
async def async_db_engine(db_file: Path):
    """Create a fresh async SQLAlchemy engine with tables for each test."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture(scope="function")
async def async_db_session(async_db_engine):
    """Create a fresh async database session for each test."""
    session_factory = async_sessionmaker(
        async_db_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        yield session


@pytest.fixture(scope="function")
def client(db_file: Path):
    """Create a FastAPI test client backed by a fresh database per test.

    Tables are created synchronously before the test so that the async engine
    used by the app can be used safely across TestClient's worker threads.
    """
    sync_engine = create_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(bind=sync_engine)
    sync_engine.dispose()

    async_engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", echo=False)
    session_factory = async_sessionmaker(
        async_engine, class_=AsyncSession, expire_on_commit=False
    )

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    yield TestClient(app)

    app.dependency_overrides.clear()
    asyncio.run(async_engine.dispose())


@pytest.fixture(scope="function")
def test_user_data():
    """Provide test user registration data."""
    return {
        "email": f"test{uuid.uuid4().hex[:6]}@example.com",
        "password": "password123",
    }


@pytest.fixture(scope="function")
def disabled_user_data():
    """Provide test disabled user data."""
    return {
        "email": f"disabled{uuid.uuid4().hex[:6]}@example.com",
        "password": "password123",
    }
