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
import sys
from typing import Dict
import threading
from flask import Flask, request, jsonify

# Додати шлях до проекту для імпорту core модулів
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(os.path.dirname(AGENT_DIR))
sys.path.insert(0, PROJECT_DIR)

# Файл для збереження налаштувань
SETTINGS_FILE = os.path.join(AGENT_DIR, "agent_settings.json")

def load_settings():
    """Завантажити збережені налаштування"""
    default_settings = {
        "coord_url": "http://127.0.0.1:8080",
        "agent_port": 9000,
        "node_id": str(uuid.uuid4())
    }
    
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                settings = json.load(f)
                print(f"✅ Settings loaded from {SETTINGS_FILE}")
                # Зберегти node_id якщо він вже був
                if "node_id" not in settings:
                    settings["node_id"] = default_settings["node_id"]
                return settings
        except Exception as e:
            print(f"⚠️ Failed to load settings: {e}")
    
    return default_settings

def save_settings(settings):
    """Зберегти налаштування"""
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
        print(f"💾 Settings saved to {SETTINGS_FILE}")
    except Exception as e:
        print(f"⚠️ Failed to save settings: {e}")

# Завантажити налаштування
settings = load_settings()
NODE_ID = settings["node_id"]
COORD_URL = settings["coord_url"]
AGENT_PORT = settings["agent_port"]

# Зберегти налаштування (на випадок якщо це перший запуск)
save_settings(settings)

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
    
    # Перевірити чи браузер вже запущений
    if profile.get('status') == 'running' and profile.get('driver'):
        return jsonify({"status": "already_running", "profile_id": profile_id})
    
    profile['status'] = 'starting'
    profile['current_task'] = task
    
    print(f"🚀 Starting browser for profile {profile_id}")
    
    # Запустити браузер в окремому потоці
    threading.Thread(target=launch_browser_for_profile, args=(profile_id, task), daemon=True).start()
    
    return jsonify({"status": "started", "profile_id": profile_id})


@app.route('/profile/stop', methods=['POST'])
def stop_profile():
    """Зупинити браузер профілю"""
    data = request.get_json()
    profile_id = data.get('profile_id')
    
    if profile_id in active_profiles:
        profile = active_profiles[profile_id]
        
        # Закрити контекст якщо він відкритий (Playwright persistent context)
        if profile.get('context'):
            try:
                profile['context'].close()
                print(f"🛑 Browser closed for {profile_id}")
            except:
                pass
            profile['context'] = None
            profile['page'] = None
        
        # Закрити browser якщо є (legacy)
        if profile.get('browser'):
            try:
                profile['browser'].close()
            except:
                pass
            profile['browser'] = None
        
        # Зупинити Playwright
        if profile.get('playwright'):
            try:
                profile['playwright'].stop()
            except:
                pass
            profile['playwright'] = None
        
        profile['status'] = 'stopped'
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
        "mem": psutil.virtual_memory().percent,
        "coord_url": COORD_URL
    })


@app.route('/settings', methods=['GET'])
def get_settings():
    """Отримати поточні налаштування"""
    return jsonify({
        "node_id": NODE_ID,
        "coord_url": COORD_URL,
        "agent_port": AGENT_PORT
    })


@app.route('/settings/coordinator', methods=['POST'])
def update_coordinator():
    """Оновити URL координатора"""
    global COORD_URL, settings
    
    data = request.get_json()
    new_url = data.get('coord_url')
    
    if not new_url:
        return jsonify({"error": "coord_url required"}), 400
    
    COORD_URL = new_url
    settings['coord_url'] = new_url
    save_settings(settings)
    
    print(f"🔄 Coordinator URL updated to: {COORD_URL}")
    
    # Спробувати перереєструватися на новому координаторі
    try:
        register()
        return jsonify({"status": "ok", "coord_url": COORD_URL, "registered": True})
    except Exception as e:
        return jsonify({"status": "ok", "coord_url": COORD_URL, "registered": False, "error": str(e)})


# === Helper functions ===

def launch_browser_for_profile(profile_id: str, task: dict):
    """Запустити браузер для профілю (Playwright)"""
    browser = None
    playwright = None
    try:
        from playwright.sync_api import sync_playwright
        
        profile = active_profiles.get(profile_id)
        if not profile:
            print(f"❌ Profile {profile_id} not found")
            return
        
        # Створити локальну теку для профілю на агенті
        profiles_dir = os.path.join(PROJECT_DIR, "profiles")
        profile_path = os.path.join(profiles_dir, profile_id)
        
        # Створити теку якщо не існує
        os.makedirs(profile_path, exist_ok=True)
        
        # Зберегти конфігурацію
        config = profile.get('config', {})
        fingerprint = profile.get('fingerprint', {})
        device_fp = profile.get('device_fingerprint', {})
        
        config_file = os.path.join(profile_path, "config.json")
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        
        fp_file = os.path.join(profile_path, "fingerprint.json")
        with open(fp_file, "w", encoding="utf-8") as f:
            json.dump(fingerprint, f, indent=2)
        
        device_file = os.path.join(profile_path, "device_fingerprint.json")
        with open(device_file, "w", encoding="utf-8") as f:
            json.dump(device_fp, f, indent=2)
        
        print(f"📁 Profile files created at {profile_path}")
        
        # Browser data directory
        browser_data_dir = os.path.join(profile_path, "browser_data")
        os.makedirs(browser_data_dir, exist_ok=True)
        
        # Підготувати proxy конфігурацію
        proxy_config = None
        proxy = config.get('proxy')
        if proxy:
            # Playwright підтримує proxy з автентифікацією "з коробки"
            # Визначити протокол
            protocol = proxy.get('protocol', 'http')  # http, https, socks5
            host = proxy['host']
            port = proxy['port']
            
            # Видалити protocol:// якщо є в host
            if '://' in host:
                parts = host.split('://')
                protocol = parts[0]
                host = parts[1]
            
            # Playwright ВИМАГАЄ protocol:// в server URL
            if '://' not in protocol:
                proxy_url = f"{protocol}://{host}:{port}"
            else:
                proxy_url = f"{host}:{port}"
            
            proxy_config = {
                "server": proxy_url
            }
            # Додати username/password якщо є
            if proxy.get('username') and proxy.get('password'):
                proxy_config["username"] = proxy['username']
                proxy_config["password"] = proxy['password']
                print(f"🔐 Proxy auth: {proxy['username']}@{host}:{port}")
            else:
                print(f"🔌 Proxy: {proxy_url} (no auth)")
        
        print(f"🚀 Launching Chromium for {profile_id}...")
        
        # Запустити Playwright
        playwright = sync_playwright().start()
        
        # Параметри запуску
        launch_args = {
            "headless": False,
            "args": [
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-blink-features=AutomationControlled"
            ]
        }
        
        # Додати proxy якщо є
        if proxy_config:
            launch_args["proxy"] = proxy_config
            print(f"🔌 Using proxy: {proxy_config['server']}")
            
            if 'username' in proxy_config:
                print(f"🔑 Proxy auth: {proxy_config['username']}")
        
        # ВАЖЛИВО: Використовуємо persistent context замість launch+new_context
        try:
            context = playwright.chromium.launch_persistent_context(
                browser_data_dir,
                headless=False,
                proxy=proxy_config if proxy_config else None,
                user_agent=fingerprint.get('user_agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'),
                viewport=fingerprint.get('viewport', {"width": 1920, "height": 1080}),
                locale=fingerprint.get('locale', 'en-US'),
                timezone_id=fingerprint.get('timezone', 'America/New_York'),
                args=[
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-blink-features=AutomationControlled"
                ]
            )
            
            # Встановити default timeout для навігації (30 секунд)
            context.set_default_navigation_timeout(30000)
            # Timeout для всіх операцій
            context.set_default_timeout(30000)
            
            # Браузер вже запущений з контекстом
            browser = None
            
        except Exception as e:
            print(f"❌ Failed to launch persistent context: {e}")
            raise
        
        # Відкрити сторінку
        page = context.pages[0] if context.pages else context.new_page()
        
        # Видалити webdriver property
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        
        # Зберегти context та page в профілі
        profile['context'] = context
        profile['page'] = page
        profile['playwright'] = playwright
        profile['status'] = 'running'
        
        print(f"✅ Browser opened for {profile_id}")
        
        # Якщо є proxy, протестувати його
        if proxy_config:
            print(f"🧪 Testing proxy connection...")
            try:
                # Відкрити порожню сторінку або цільову (якщо вказано в task)
                target_url = task.get('target', 'https://httpbin.org/ip')
                # Збільшений timeout для повільних proxy
                page.goto(target_url, timeout=60000, wait_until="domcontentloaded")
                print(f"✅ Proxy working! Loaded: {target_url}")
                
            except Exception as e:
                print(f"⚠️ Proxy test failed: {e}")
                print(f"💡 Browser will stay open - check proxy credentials")
                page.goto("about:blank")
        else:
            # Відкрити порожню сторінку або цільову (якщо вказано в task)
            target_url = task.get('target', 'about:blank')
            page.goto(target_url)
        
        print(f"👁️ Monitoring browser state for {profile_id}...")
        
        # Моніторинг стану браузера
        while True:
            try:
                # Перевірити чи браузер ще живий
                page.url
                time.sleep(2)
            except Exception as e:
                print(f"🔴 Browser closed/crashed for {profile_id}: {type(e).__name__}")
                if profile_id in active_profiles:
                    active_profiles[profile_id]['status'] = 'stopped'
                    active_profiles[profile_id]['browser'] = None
                    active_profiles[profile_id]['page'] = None
                    active_profiles[profile_id]['playwright'] = None
                    active_profiles[profile_id]['error'] = f"Browser closed: {type(e).__name__}"
                break
        
        # Браузер залишається відкритим
        # Агент може отримати команду /profile/stop для закриття
        
    except KeyboardInterrupt:
        print(f"⚠️ Browser monitoring stopped for {profile_id}")
        
    except Exception as e:
        print(f"❌ Failed to launch browser for {profile_id}: {e}")
        import traceback
        print("📋 Full error traceback:")
        traceback.print_exc()
        if profile_id in active_profiles:
            active_profiles[profile_id]['status'] = 'error'
            active_profiles[profile_id]['error'] = str(e)
    
    finally:
        # Cleanup
        if context:
            try:
                context.close()
                print(f"🛑 Browser cleanup completed for {profile_id}")
            except:
                pass
        
        if browser:
            try:
                browser.close()
            except:
                pass
        
        if playwright:
            try:
                playwright.stop()
            except:
                pass


def simulate_task_execution(profile_id: str, task: dict):
    """Симуляція виконання завдання (застаріло, використовуйте launch_browser_for_profile)"""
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

