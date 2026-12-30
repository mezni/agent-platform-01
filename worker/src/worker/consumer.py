from api.modules.executions.queue import complete_execution, dequeue_execution

from worker.adapter import (
    mark_completed,
    mark_failed,
    mark_running,
    recover_pending_executions,
)
from worker.executor import execute


async def process_execution(execution_id: int):
    """Claim an execution, run it, and persist its terminal status."""
    execution = await mark_running(execution_id)
    if execution is None:
        return None

    try:
        result = await execute(execution.prompt)
    except Exception as exc:  # noqa: BLE001 - record any executor failure in the DB
        return await mark_failed(execution_id, str(exc))

    return await mark_completed(execution_id, result)


async def start_worker():
    """Consume the shared local queue until cancelled."""
    await recover_pending_executions()

    while True:
        execution_id = await dequeue_execution()
        try:
            await process_execution(execution_id)
        finally:
            complete_execution()
