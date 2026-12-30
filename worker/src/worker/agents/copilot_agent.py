from copilot import CopilotClient


class CopilotAgent:
    def __init__(self):
        # mode="empty" keeps coding-agent tools disabled; permissions stay in the Gateway.
        self.client = CopilotClient(mode="empty")

    async def start(self):
        await self.client.start()

    async def execute(
        self,
        prompt: str,
        instructions: str,
        model: str = "auto",
    ) -> str:

        session = await self.client.create_session(
            model=model,
            system_message={
                "content": instructions,
            },
        )

        try:
            response = await session.send_and_wait(prompt)

            if not response or not response.data:
                raise RuntimeError("Empty Copilot response")

            return response.data.content or ""

        finally:
            await session.disconnect()

    async def stop(self):
        await self.client.stop()
