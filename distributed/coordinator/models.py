from pydantic import BaseModel, Field
from typing import Dict
import time

class AgentState(BaseModel):
    node_id: str
    host: str
    port: int
    capabilities: Dict[str, int] = Field(default_factory=dict)
    last_heartbeat: float = Field(default_factory=lambda: time.time())
    cpu: float = 0.0
    mem: float = 0.0
    active_tasks: int = 0
    browser_instances: int = 0
