"""
Flask-compatible agent for Python 3.14
No Pydantic - pure dict-based communication
Runs Flask API to receive commands from coordinator
"""
import time
import requests
import psutil
import uuid
import os
import json
from typing import Dict
import threading
from flask import Flask, request, jsonify

NODE_ID = str(uuid.uuid4())
# Use the same coordinator URL as Admin Panel auto-start (localhost)
COORD_URL = "http://127.0.0.1:8080"
AGENT_PORT = 9000

# Flask app for receiving commands
app = Flask(__name__)
active_profiles = {}  # profile_id -> profile_data


# === API Endpoints для отримання команд ===

@app.route('/profile/setup', methods=['POST'])
def setup_profile():
    """Налаштувати профіль на цьому агенті"""
    data = request.get_json()
    profile_id = data.get('profile_id')
    
    if not profile_id:
        return jsonify({"error": "profile_id required"}), 400
    
    # Зберегти дані профілю
    active_profiles[profile_id] = {
        'profile_id': profile_id,
        'config': data.get('config', {}),
        'fingerprint': data.get('fingerprint', {}),
        'device_fingerprint': data.get('device_fingerprint', {}),
        'assigned_at': time.time(),
        'status': 'ready'
    }
    
    print(f"✅ Profile {profile_id} setup completed")
    return jsonify({"status": "ok", "profile_id": profile_id})


@app.route('/profile/start', methods=['POST'])
def start_profile():
    """Запустити браузер з профілем"""
    data = request.get_json()
    profile_id = data.get('profile_id')
    task = data.get('task', {})
    
    if profile_id not in active_profiles:
        return jsonify({"error": "profile not found"}), 404
    
    profile = active_profiles[profile_id]
    profile['status'] = 'running'
    profile['current_task'] = task
    
    print(f"🚀 Starting profile {profile_id} for task: {task.get('type', 'unknown')}")
    
    # TODO: Тут буде логіка запуску браузера з undetected_browser.py
    # Поки що просто симулюємо
    threading.Thread(target=simulate_task_execution, args=(profile_id, task), daemon=True).start()
    
    return jsonify({"status": "started", "profile_id": profile_id})


@app.route('/profile/stop', methods=['POST'])
def stop_profile():
    """Зупинити браузер профілю"""
    data = request.get_json()
    profile_id = data.get('profile_id')
    
    if profile_id in active_profiles:
        active_profiles[profile_id]['status'] = 'stopped'
        print(f"🛑 Profile {profile_id} stopped")
        return jsonify({"status": "stopped", "profile_id": profile_id})
    
    return jsonify({"error": "profile not found"}), 404


@app.route('/profile/remove', methods=['POST'])
def remove_profile():
    """Видалити профіль з агента"""
    data = request.get_json()
    profile_id = data.get('profile_id')
    
    if profile_id in active_profiles:
        del active_profiles[profile_id]
        print(f"🗑️ Profile {profile_id} removed")
        return jsonify({"status": "removed", "profile_id": profile_id})
    
    return jsonify({"error": "profile not found"}), 404


@app.route('/status', methods=['GET'])
def get_status():
    """Статус агента"""
    return jsonify({
        "node_id": NODE_ID,
        "active_profiles": len(active_profiles),
        "profiles": list(active_profiles.keys()),
        "cpu": psutil.cpu_percent(),
        "mem": psutil.virtual_memory().percent
    })


# === Helper functions ===

def simulate_task_execution(profile_id: str, task: dict):
    """Симуляція виконання завдання"""
    time.sleep(5)  # Симулюємо роботу
    
    if profile_id in active_profiles:
        active_profiles[profile_id]['status'] = 'completed'
        print(f"✅ Task completed for profile {profile_id}")


def register():
    """Register this agent with coordinator"""
    payload = {
        "node_id": NODE_ID,
        "host": "0.0.0.0",
        "port": AGENT_PORT,
        "capabilities": {
            "max_browsers": 3,
            "max_profiles": 10
        }
    }
    
    try:
        resp = requests.post(f"{COORD_URL}/agents/register", json=payload, timeout=5)
        resp.raise_for_status()
        print(f"✅ Agent {NODE_ID} registered")
    except Exception as e:
        print(f"❌ Registration failed: {e}")


def send_heartbeat():
    """Send periodic heartbeat with system metrics"""
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory().percent
    
    payload = {
        "node_id": NODE_ID,
        "cpu": cpu,
        "mem": mem,
        "active_tasks": len([p for p in active_profiles.values() if p.get('status') == 'running']),
        "browser_instances": len(active_profiles),
        "timestamp": time.time()
    }
    
    try:
        resp = requests.post(f"{COORD_URL}/agents/heartbeat", json=payload, timeout=5)
        resp.raise_for_status()
        print(f"💓 Heartbeat sent - CPU: {cpu:.1f}%, MEM: {mem:.1f}%, Profiles: {len(active_profiles)}")
    except Exception as e:
        print(f"❌ Heartbeat failed: {e}")


def heartbeat_loop():
    """Background thread for heartbeats"""
    while True:
        send_heartbeat()
        time.sleep(3)


def main():
    print(f"🚀 Starting agent {NODE_ID}")
    print(f"📡 Coordinator: {COORD_URL}")
    print(f"🌐 Agent API: http://0.0.0.0:{AGENT_PORT}")
    
    register()
    
    # Start heartbeat thread
    thread = threading.Thread(target=heartbeat_loop, daemon=True)
    thread.start()
    
    print("✅ Agent running with Flask API")
    
    # Start Flask API
    app.run(host='0.0.0.0', port=AGENT_PORT, debug=False)


if __name__ == '__main__':
    main()

