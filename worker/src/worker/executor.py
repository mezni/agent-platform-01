from worker.agents.copilot_agent import CopilotAgent


class ExecutionExecutor:
    def __init__(self):
        self.agent = CopilotAgent()

    async def start(self):
        await self.agent.start()

    async def execute(self, execution: dict) -> str:

        config = execution["config_snapshot"]

        return await self.agent.execute(
            prompt=execution["prompt"],
            instructions=config["instructions"],
            model=config.get("model", "auto"),
        )

    async def stop(self):
        await self.agent.stop()
