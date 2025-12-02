"""
Flask-based coordinator for Python 3.14 compatibility
No Pydantic/FastAPI - pure Flask with JSON
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import time
import threading
import sys
import os
from typing import Dict, List

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from distributed.coordinator.repository import InMemoryRepo
from distributed.coordinator.task_assigner import pick_agent_for_task

app = Flask(__name__)
CORS(app)

repo = InMemoryRepo()
broadcast_clients = []  # WebSocket alternative: long-polling or SSE


# === Agent Endpoints ===

@app.route('/agents/register', methods=['POST'])
def register_agent():
    data = request.get_json()
    node_id = data.get('node_id')
    host = data.get('host')
    port = data.get('port')
    capabilities = data.get('capabilities', {})
    
    repo.upsert_agent(
        node_id=node_id,
        host=host,
        port=port,
        capabilities=capabilities,
        cpu=0.0,
        mem=0.0,
        active_tasks=0,
        browser_instances=0
    )
    
    return jsonify({"status": "ok", "node_id": node_id})


@app.route('/agents/heartbeat', methods=['POST'])
def heartbeat():
    data = request.get_json()
    node_id = data.get('node_id')
    
    repo.upsert_agent(
        node_id=node_id,
        cpu=data.get('cpu', 0.0),
        mem=data.get('mem', 0.0),
        active_tasks=data.get('active_tasks', 0),
        browser_instances=data.get('browser_instances', 0)
    )
    
    return jsonify({"status": "ok"})


@app.route('/agents', methods=['GET'])
def list_agents():
    agents = repo.list_agents()
    return jsonify(agents)


# === Profile Endpoints ===

@app.route('/profiles', methods=['GET'])
def list_profiles():
    profiles = repo.list_profiles()
    return jsonify(profiles)


@app.route('/profiles/sync', methods=['POST'])
def sync_profile():
    data = request.get_json()
    profile_id = data.get('profile_id')
    active = data.get('active', True)
    authorized = data.get('authorized', False)
    version = data.get('version', 0)
    owner_node = data.get('owner_node')
    
    repo.upsert_profile(
        profile_id=profile_id,
        active=active,
        authorized=authorized,
        version=version,
        owner_node=owner_node
    )
    
    return jsonify({"status": "ok", "profile_id": profile_id})


@app.route('/profiles/create', methods=['POST'])
def create_profile():
    """Створити новий профіль з повними налаштуваннями"""
    data = request.get_json()
    profile_id = data.get('profile_id')
    
    if not profile_id:
        return jsonify({"error": "profile_id required"}), 400
    
    # Зберегти профіль з усіма метаданими
    repo.upsert_profile(
        profile_id=profile_id,
        active=data.get('active', True),
        authorized=data.get('authorized', False),
        version=data.get('version', 1),
        owner_node=data.get('owner_node'),
        config=data.get('config', {}),
        fingerprint=data.get('fingerprint', {}),
        device_fingerprint=data.get('device_fingerprint', {})
    )
    
    return jsonify({"status": "ok", "profile_id": profile_id})


@app.route('/profiles/update', methods=['POST'])
def update_profile():
    """Оновити існуючий профіль"""
    data = request.get_json()
    profile_id = data.get('profile_id')
    
    if not profile_id:
        return jsonify({"error": "profile_id required"}), 400
    
    repo.upsert_profile(
        profile_id=profile_id,
        active=data.get('active', True),
        authorized=data.get('authorized', False),
        version=data.get('version', 1),
        owner_node=data.get('owner_node'),
        config=data.get('config', {}),
        fingerprint=data.get('fingerprint', {}),
        device_fingerprint=data.get('device_fingerprint', {})
    )
    
    return jsonify({"status": "ok", "profile_id": profile_id, "version": data.get('version', 1)})


@app.route('/profiles/<profile_id>', methods=['DELETE'])
def delete_profile(profile_id):
    """Видалити профіль"""
    if profile_id not in repo.profiles:
        return jsonify({"error": "profile not found"}), 404
    
    profile = repo.profiles[profile_id]
    
    # Перевірити чи профіль не призначений агенту
    if profile.get('owner_node'):
        return jsonify({"error": "profile is assigned to agent, cannot delete"}), 400
    
    del repo.profiles[profile_id]
    repo.save_to_disk()
    
    return jsonify({"status": "ok", "deleted": profile_id})


# === Task Endpoints ===

@app.route('/tasks', methods=['GET'])
def list_tasks():
    status_filter = request.args.get('status')
    tasks = repo.list_tasks(status=status_filter)
    return jsonify(tasks)


@app.route('/tasks/create', methods=['POST'])
def create_task():
    data = request.get_json()
    task_type = data.get('type')
    target = data.get('target')
    count = data.get('count', 1)
    comment_text = data.get('comment_text')
    priority = data.get('priority', 5)
    
    task_id = repo.add_task(
        task_type=task_type,
        target=target,
        count=count,
        comment_text=comment_text,
        priority=priority
    )
    
    return jsonify({"status": "ok", "task_id": task_id})


@app.route('/tasks/assign/<task_id>', methods=['POST'])
def assign_task(task_id):
    agents = repo.list_agents()
    profiles = repo.list_profiles()
    
    agent = pick_agent_for_task(agents)
    if not agent:
        return jsonify({"error": "no available agents"}), 503
    
    available_profiles = [p for p in profiles if p['active'] and not p['owner_node']]
    if not available_profiles:
        return jsonify({"error": "no available profiles"}), 503
    
    profile = available_profiles[0]
    profile_id = profile['profile_id']
    node_id = agent['node_id']
    
    # Update profile owner
    repo.upsert_profile(
        profile_id=profile_id,
        active=profile['active'],
        authorized=profile['authorized'],
        version=profile['version'] + 1,
        owner_node=node_id
    )
    
    # Update task
    task = repo.get_task(task_id)
    if task:
        repo.update_task_status(
            task_id=task_id,
            status='assigned',
            assigned_profiles=[profile_id],
            progress_ok=task['progress_ok'],
            progress_fail=task['progress_fail']
        )
    
    return jsonify({
        "status": "ok",
        "task_id": task_id,
        "profile_id": profile_id,
        "node_id": node_id
    })


@app.route('/tasks/update/<task_id>', methods=['POST'])
def update_task(task_id):
    data = request.get_json()
    status = data.get('status')
    progress_ok = data.get('progress_ok', 0)
    progress_fail = data.get('progress_fail', 0)
    assigned_profiles = data.get('assigned_profiles', [])
    
    repo.update_task_status(
        task_id=task_id,
        status=status,
        assigned_profiles=assigned_profiles,
        progress_ok=progress_ok,
        progress_fail=progress_fail
    )
    
    return jsonify({"status": "ok"})


# === Health Check ===

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "ok",
        "agents": len(repo.list_agents()),
        "profiles": len(repo.list_profiles()),
        "tasks": len(repo.list_tasks())
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
