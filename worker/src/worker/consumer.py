import asyncio

from worker.executor import execute


async def process_execution(execution_id: int):
    # À connecter au repository partagé.
    print(f"Processing execution {execution_id}")

    result = await execute("Demo execution")

    print(f"Result: {result}")


async def start_worker():
    while True:
        # Le consumer doit récupérer la tâche
        # depuis la queue et la traiter.
        await asyncio.sleep(1)
