from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import time

class AgentRegisterRequest(BaseModel):
    node_id: str
    host: str
    port: int
    capabilities: Dict[str, int] = Field(default_factory=dict)

class AgentHeartbeat(BaseModel):
    node_id: str
    cpu: float
    mem: float
    active_tasks: int
    browser_instances: int
    timestamp: float = Field(default_factory=lambda: time.time())

class ProfileMeta(BaseModel):
    profile_id: str
    active: bool = True
    authorized: bool = False
    version: int = 0
    owner_node: Optional[str] = None

class TaskCreate(BaseModel):
    type: str
    target: str
    count: int = 1
    comment_text: Optional[str] = None
    priority: int = 5

class TaskRecord(BaseModel):
    id: str
    type: str
    target: str
    count: int
    comment_text: Optional[str]
    priority: int
    status: str = "pending"  # pending | assigned | running | completed | failed
    assigned_profiles: List[str] = Field(default_factory=list)
    progress_ok: int = 0
    progress_fail: int = 0
    created_at: float = Field(default_factory=lambda: time.time())
    updated_at: float = Field(default_factory=lambda: time.time())

class TaskAssignment(BaseModel):
    task_id: str
    profile_id: str
    node_id: str

class WSMessage(BaseModel):
    event: str
    payload: Dict
