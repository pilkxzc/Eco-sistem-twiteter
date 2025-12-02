import asyncio
import json
import time
import uuid
from typing import Optional

import psutil
import httpx

from distributed.shared.schemas import AgentRegisterRequest, AgentHeartbeat

COORD_URL = "http://127.0.0.1:8080"
NODE_ID = str(uuid.uuid4())
HOST = "127.0.0.1"
PORT = 9000  # reserved for future agent-local API
CAPACITY = 2

async def register():
    async with httpx.AsyncClient(timeout=5) as client:
        payload = AgentRegisterRequest(node_id=NODE_ID, host=HOST, port=PORT, capacity=CAPACITY)
        await client.post(f"{COORD_URL}/agents/register", json=payload.dict())

async def heartbeat_loop():
    async with httpx.AsyncClient(timeout=5) as client:
        while True:
            cpu = psutil.cpu_percent(interval=None)
            mem = psutil.virtual_memory().percent
            payload = AgentHeartbeat(
                node_id=NODE_ID,
                host=HOST,
                port=PORT,
                capacity=CAPACITY,
                cpu=cpu,
                mem=mem,
                active_tasks=0,
            )
            try:
                await client.post(f"{COORD_URL}/agents/heartbeat", json=payload.dict())
            except Exception:
                pass
            await asyncio.sleep(3)

async def main():
    await register()
    await heartbeat_loop()

if __name__ == "__main__":
    asyncio.run(main())
