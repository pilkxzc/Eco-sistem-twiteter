"""Task assignment logic without Pydantic"""
from typing import List, Optional
import time


def pick_agent_for_task(agents: List[dict]) -> Optional[dict]:
    """
    Pick best agent for a task based on load and capacity.
    Returns agent dict or None if no suitable agent found.
    """
    if not agents:
        return None
    
    # Filter healthy agents (heartbeat within last 30 seconds)
    now = time.time()
    healthy = [a for a in agents if (now - a.get('last_heartbeat', 0)) < 30]
    
    if not healthy:
        return None
    
    # Sort by load: (active_tasks, -max_browsers)
    def load_key(agent: dict):
        active = agent.get('active_tasks', 0)
        capacity = agent.get('capabilities', {}).get('max_browsers', 1)
        return (active, -capacity)
    
    healthy.sort(key=load_key)
    
    # Pick agent with lowest load that has capacity
    for agent in healthy:
        active = agent.get('active_tasks', 0)
        capacity = agent.get('capabilities', {}).get('max_browsers', 1)
        if active < capacity:
            return agent
    
    return None
