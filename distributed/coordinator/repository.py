"""Simple in-memory repository without Pydantic - works with plain dicts for Python 3.14"""
from typing import Dict, List, Optional
import time
import uuid


class InMemoryRepo:
    def __init__(self):
        self.agents: Dict[str, dict] = {}
        self.profiles: Dict[str, dict] = {}
        self.tasks: Dict[str, dict] = {}

    # === Agents ===
    def upsert_agent(self, node_id: str, host: str = None, port: int = None, 
                     capabilities: dict = None, cpu: float = 0.0, mem: float = 0.0,
                     active_tasks: int = 0, browser_instances: int = 0):
        """Create or update agent state"""
        if node_id in self.agents:
            # Update existing
            agent = self.agents[node_id]
            agent['last_heartbeat'] = time.time()
            if host is not None:
                agent['host'] = host
            if port is not None:
                agent['port'] = port
            if capabilities is not None:
                agent['capabilities'] = capabilities
            agent['cpu'] = cpu
            agent['mem'] = mem
            agent['active_tasks'] = active_tasks
            agent['browser_instances'] = browser_instances
        else:
            # Create new
            self.agents[node_id] = {
                'node_id': node_id,
                'host': host or '0.0.0.0',
                'port': port or 9000,
                'capabilities': capabilities or {},
                'last_heartbeat': time.time(),
                'cpu': cpu,
                'mem': mem,
                'active_tasks': active_tasks,
                'browser_instances': browser_instances
            }

    def list_agents(self) -> List[dict]:
        """Get all agents"""
        return list(self.agents.values())

    def get_agent(self, node_id: str) -> Optional[dict]:
        """Get specific agent"""
        return self.agents.get(node_id)

    # === Profiles ===
    def upsert_profile(self, profile_id: str, active: bool = True, 
                       authorized: bool = False, version: int = 0, 
                       owner_node: Optional[str] = None,
                       config: dict = None, fingerprint: dict = None,
                       device_fingerprint: dict = None):
        """Create or update profile metadata with full configuration"""
        if profile_id in self.profiles:
            stored = self.profiles[profile_id]
            if version > stored['version']:
                self.profiles[profile_id] = {
                    'profile_id': profile_id,
                    'active': active,
                    'authorized': authorized,
                    'version': version,
                    'owner_node': owner_node,
                    'config': config or stored.get('config', {}),
                    'fingerprint': fingerprint or stored.get('fingerprint', {}),
                    'device_fingerprint': device_fingerprint or stored.get('device_fingerprint', {})
                }
        else:
            self.profiles[profile_id] = {
                'profile_id': profile_id,
                'active': active,
                'authorized': authorized,
                'version': version,
                'owner_node': owner_node,
                'config': config or {},
                'fingerprint': fingerprint or {},
                'device_fingerprint': device_fingerprint or {}
            }

    def list_profiles(self) -> List[dict]:
        """Get all profiles"""
        return list(self.profiles.values())

    def get_profile(self, profile_id: str) -> Optional[dict]:
        """Get specific profile"""
        return self.profiles.get(profile_id)

    # === Tasks ===
    def add_task(self, task_type: str, target: str, count: int = 1,
                 comment_text: Optional[str] = None, priority: int = 5) -> str:
        """Create new task and return task_id"""
        task_id = str(uuid.uuid4())
        self.tasks[task_id] = {
            'id': task_id,
            'type': task_type,
            'target': target,
            'count': count,
            'comment_text': comment_text,
            'priority': priority,
            'status': 'pending',
            'assigned_profiles': [],
            'progress_ok': 0,
            'progress_fail': 0,
            'created_at': time.time(),
            'updated_at': time.time()
        }
        return task_id

    def list_tasks(self, status: Optional[str] = None) -> List[dict]:
        """Get all tasks, optionally filtered by status"""
        tasks = self.tasks.values()
        if status:
            tasks = [t for t in tasks if t['status'] == status]
        return sorted(tasks, key=lambda t: (-t['priority'], t['created_at']))

    def get_task(self, task_id: str) -> Optional[dict]:
        """Get specific task"""
        return self.tasks.get(task_id)

    def update_task_status(self, task_id: str, status: str, 
                          assigned_profiles: List[str] = None,
                          progress_ok: int = None, progress_fail: int = None):
        """Update task status and progress"""
        task = self.tasks.get(task_id)
        if task:
            task['status'] = status
            task['updated_at'] = time.time()
            if assigned_profiles is not None:
                task['assigned_profiles'] = assigned_profiles
            if progress_ok is not None:
                task['progress_ok'] = progress_ok
            if progress_fail is not None:
                task['progress_fail'] = progress_fail


# Global instance
repo = InMemoryRepo()
