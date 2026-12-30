from api.modules.executions.queue import enqueue_execution
from api.modules.executions.repo import ExecutionRepository


class ExecutionService:
    def __init__(self, repo: ExecutionRepository):
        self.repo = repo

    async def create_execution(
        self,
        agent_id: int,
        team_id: int,
        prompt: str,
        config_snapshot: dict,
    ):
        execution = await self.repo.create(
            {
                "agent_id": agent_id,
                "team_id": team_id,
                "prompt": prompt,
                "status": "pending",
                "config_snapshot": config_snapshot,
            }
        )

        await enqueue_execution(execution.id)

        return execution

    async def get_execution(self, execution_id: int):
        return await self.repo.get_by_id(execution_id)
