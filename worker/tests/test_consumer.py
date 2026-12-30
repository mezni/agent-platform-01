"""Tests for the worker connected to the shared local queue and database."""

import asyncio
from unittest.mock import AsyncMock

import pytest
from api.modules.executions.queue import enqueue_execution, execution_queue
from api.modules.executions.repo import ExecutionRepository
from worker.consumer import process_execution, start_worker

from worker import consumer


async def _create_execution(session_factory, prompt: str = "Say hello"):
    async with session_factory() as session:
        return await ExecutionRepository(session).create(
            {
                "agent_id": 1,
                "team_id": 1,
                "prompt": prompt,
                "status": "pending",
                "config_snapshot": {},
            }
        )


async def _get_execution(session_factory, execution_id: int):
    async with session_factory() as session:
        return await ExecutionRepository(session).get_by_id(execution_id)


async def test_process_execution_transitions_pending_running_completed(
    worker_db, monkeypatch
):
    """The worker marks the execution running before completing it."""
    execution = await _create_execution(worker_db)
    observed_statuses: list[str] = []

    async def fake_execute(prompt: str) -> str:
        current = await _get_execution(worker_db, execution.id)
        observed_statuses.append(current.status)
        return f"Done: {prompt}"

    monkeypatch.setattr(consumer, "execute", fake_execute)

    await process_execution(execution.id)

    assert observed_statuses == ["running"]
    final = await _get_execution(worker_db, execution.id)
    assert final.status == "completed"
    assert final.result == "Done: Say hello"


async def test_process_execution_marks_failed_on_error(worker_db, monkeypatch):
    """An executor error is recorded as a failed execution."""
    execution = await _create_execution(worker_db)
    monkeypatch.setattr(
        consumer, "execute", AsyncMock(side_effect=RuntimeError("boom"))
    )

    await process_execution(execution.id)

    final = await _get_execution(worker_db, execution.id)
    assert final.status == "failed"
    assert final.result == "boom"


async def test_process_execution_missing_id_returns_none(worker_db):
    """A deleted or unknown execution id is ignored safely."""
    assert await process_execution(999999) is None


async def test_start_worker_consumes_shared_queue_and_recovers_pending(worker_db):
    """The worker drains pending executions from the shared DB/queue."""
    execution = await _create_execution(worker_db)
    await enqueue_execution(execution.id)

    task = asyncio.create_task(start_worker())
    try:
        await asyncio.wait_for(execution_queue.join(), timeout=5)
    finally:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    final = await _get_execution(worker_db, execution.id)
    assert final.status == "completed"
    assert final.result == "Execution completed for: Say hello"
