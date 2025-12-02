import time
import uuid
from typing import List, Optional

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from .repository import repo
from .task_assigner import pick_agent_for_task
from . import models
from distributed.shared.schemas import (
    AgentRegisterRequest,
    AgentHeartbeat,
    ProfileMeta,
    TaskCreate,
    TaskRecord,
    WSMessage,
)

app = FastAPI(title="Coordinator")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sockets: List[WebSocket] = []

async def broadcast(msg: WSMessage):
    dead = []
    for ws in sockets:
        try:
            await ws.send_json(msg.dict())
        except Exception:
            dead.append(ws)
    for d in dead:
        try:
            sockets.remove(d)
        except ValueError:
            pass

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    sockets.append(ws)
    try:
        while True:
            await ws.receive_text()
    except Exception:
        pass
    finally:
        try:
            sockets.remove(ws)
        except ValueError:
            pass

@app.post("/agents/register")
async def register_agent(payload: AgentRegisterRequest):
    state = models.AgentState(
        node_id=payload.node_id,
        host=payload.host,
        port=payload.port,
        capacity=payload.capacity,
        last_heartbeat=time.time(),
        cpu=0.0,
        mem=0.0,
        active_tasks=0,
        completed_tasks=0,
        failed_tasks=0,
    )
    repo.upsert_agent(state)
    await broadcast(WSMessage(type="agent.register", payload=state.dict()))
    return {"ok": True}

@app.post("/agents/heartbeat")
async def agent_heartbeat(payload: AgentHeartbeat):
    state = repo.get_agent(payload.node_id)
    if not state:
        state = models.AgentState(
            node_id=payload.node_id,
            host=payload.host,
            port=payload.port,
            capacity=payload.capacity,
            last_heartbeat=time.time(),
            cpu=payload.cpu,
            mem=payload.mem,
            active_tasks=payload.active_tasks,
            completed_tasks=0,
            failed_tasks=0,
        )
    else:
        state.last_heartbeat = time.time()
        state.cpu = payload.cpu
        state.mem = payload.mem
        state.active_tasks = payload.active_tasks
    repo.upsert_agent(state)
    return {"ok": True}

@app.get("/agents")
async def list_agents():
    return [a.dict() for a in repo.get_agents()]

@app.post("/profiles/upsert")
async def upsert_profile(meta: ProfileMeta):
    repo.upsert_profile(meta)
    await broadcast(WSMessage(type="profile.upsert", payload=meta.dict()))
    return {"ok": True}

@app.get("/profiles")
async def list_profiles():
    return [p.dict() for p in repo.list_profiles()]

@app.post("/tasks/create")
async def create_task(payload: TaskCreate):
    task = TaskRecord(
        id=str(uuid.uuid4()),
        profile_id=payload.profile_id,
        type=payload.type,
        params=payload.params or {},
        priority=payload.priority or 0,
        status="pending",
        created_by=payload.created_by,
        created_at=time.time(),
        updated_at=time.time(),
        assigned_agent=None,
    )
    repo.add_task(task)
    await broadcast(WSMessage(type="task.create", payload=task.dict()))
    return task.dict()

@app.get("/tasks")
async def list_tasks():
    return [t.dict() for t in repo.list_tasks()]

@app.post("/tasks/assign/{task_id}")
async def assign_task(task_id: str):
    task = repo.get_task(task_id)
    if not task:
        return {"ok": False, "error": "task_not_found"}
    agent = pick_agent_for_task(task)
    if not agent:
        return {"ok": False, "error": "no_available_agents"}
    task.assigned_agent = agent.node_id
    repo.update_task_status(task.id, "assigned")
    await broadcast(WSMessage(type="task.assign", payload=task.dict()))
    return {"ok": True, "agent": agent.node_id}

# Запуск через: uvicorn distributed.coordinator.main:app --reload --port 8080
