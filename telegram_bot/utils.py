import json
from typing import Dict, List, Optional
import os
import random

def generate_random_user_agent():
    """Генерує рандомний user-agent"""
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/120.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ]
    return random.choice(user_agents)

def create_multiple_profiles(count: int, base_username: str = "@user", base_proxy: str = "http://user:pass@ip:port") -> List[str]:
    """Створює кілька профілів одразу"""
    created_profiles = []
    
    for i in range(count):
        profile_id = get_next_profile_id()
        username = f"{base_username}{profile_id}"
        user_agent = generate_random_user_agent()
        
        if add_profile(username, base_proxy, user_agent):
            created_profiles.append(f"prof_{profile_id}")
        else:
            print(f"Failed to create profile {i+1}")
    
    return created_profiles

def ensure_tasks_file():
    if not os.path.exists("tasks"):
        os.makedirs("tasks")
    if not os.path.exists("tasks/tasks.json"):
        with open("tasks/tasks.json", "w") as f:
            json.dump({"tasks": []}, f, indent=2)

def ensure_profiles_dir():
    if not os.path.exists("profiles"):
        os.makedirs("profiles")

def load_tasks() -> List[Dict]:
    ensure_tasks_file()
    with open("tasks/tasks.json", "r") as f:
        return json.load(f)["tasks"]

def save_task(task: Dict) -> bool:
    try:
        tasks = {"tasks": load_tasks()}
        tasks["tasks"].append(task)
        
        with open("tasks/tasks.json", "w") as f:
            json.dump(tasks, f, indent=2)
        print(f"Task saved: {task}")
        return True
    except Exception as e:
        print(f"Error saving task: {e}")
        return False

def update_task_status(task_id: int, status: str) -> bool:
    try:
        tasks = {"tasks": load_tasks()}
        for task in tasks["tasks"]:
            if task["task_id"] == task_id:
                task["status"] = status
                break
        
        with open("tasks/tasks.json", "w") as f:
            json.dump(tasks, f, indent=2)
        return True
    except Exception as e:
        print(f"Error updating task status: {e}")
        return False

def get_task_by_id(task_id: int) -> Optional[Dict]:
    tasks = load_tasks()
    return next((task for task in tasks if task["task_id"] == task_id), None)

def get_next_task_id() -> int:
    tasks = load_tasks()
    if not tasks:
        return 1
    return max(task["task_id"] for task in tasks) + 1

def get_task_stats() -> Dict:
    tasks = load_tasks()
    stats = {
        "total": len(tasks),
        "pending": 0,
        "completed": 0,
        "failed": 0,
        "stopped": 0
    }
    
    for task in tasks:
        status = task.get("status", "pending")
        stats[status] = stats.get(status, 0) + 1
    
    return stats

def get_next_profile_id() -> int:
    ensure_profiles_dir()
    existing_profiles = [d for d in os.listdir("profiles") if d.startswith("prof_")]
    
    if not existing_profiles:
        return 1
    
    profile_numbers = []
    for profile in existing_profiles:
        try:
            num = int(profile.replace("prof_", ""))
            profile_numbers.append(num)
        except ValueError:
            continue
    
    return max(profile_numbers) + 1 if profile_numbers else 1

def add_profile(username: str, proxy: str, user_agent: str) -> bool:
    try:
        ensure_profiles_dir()
        profile_id = get_next_profile_id()
        profile_name = f"prof_{profile_id}"
        profile_dir = os.path.join("profiles", profile_name)
        
        # Create profile directory
        os.makedirs(profile_dir, exist_ok=True)
        
        # Create config.json
        config = {
            "username": username,
            "proxy": proxy,
            "user_agent": user_agent,
            "active": True,
            "randomizer_enabled": True
        }
        
        with open(os.path.join(profile_dir, "config.json"), "w") as f:
            json.dump(config, f, indent=2)
        
        # Create session.json
        session = {
            "cookies": [],
            "origins": [],
            "timestamp": "2024-01-01T00:00:00Z"
        }
        
        with open(os.path.join(profile_dir, "session.json"), "w") as f:
            json.dump(session, f, indent=2)
        
        # Create log.json
        log = {
            "logs": [],
            "stats": {
                "total_tasks": 0,
                "successful": 0,
                "failed": 0
            }
        }
        
        with open(os.path.join(profile_dir, "log.json"), "w") as f:
            json.dump(log, f, indent=2)
        
        print(f"Profile created: {profile_name}")
        return True
        
    except Exception as e:
        print(f"Error creating profile: {e}")
        return False

def get_profiles() -> List[Dict]:
    ensure_profiles_dir()
    profiles = []
    
    for profile_dir in os.listdir("profiles"):
        if profile_dir.startswith("prof_"):
            config_path = os.path.join("profiles", profile_dir, "config.json")
            
            if os.path.exists(config_path):
                try:
                    with open(config_path, "r") as f:
                        config = json.load(f)
                    
                    profiles.append({
                        "name": profile_dir,
                        "username": config.get("username", "@unknown"),
                        "active": config.get("active", False),
                        "proxy": config.get("proxy", "No proxy"),
                        "randomizer_enabled": config.get("randomizer_enabled", True)
                    })
                except Exception as e:
                    print(f"Error loading profile {profile_dir}: {e}")
    
    return profiles

def toggle_profile_status(profile_name: str) -> bool:
    """Змінює статус профілю (active/inactive)"""
    try:
        config_path = os.path.join("profiles", profile_name, "config.json")
        
        if not os.path.exists(config_path):
            print(f"Profile {profile_name} not found")
            return False
        
        # Завантажуємо поточну конфігурацію
        with open(config_path, "r") as f:
            config = json.load(f)
        
        # Змінюємо статус
        current_status = config.get("active", False)
        config["active"] = not current_status
        
        # Зберігаємо оновлену конфігурацію
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)
        
        new_status = "active" if config["active"] else "inactive"
        print(f"Profile {profile_name} status changed to: {new_status}")
        return True
        
    except Exception as e:
        print(f"Error toggling profile status: {e}")
        return False

def delete_profile(profile_name: str) -> bool:
    try:
        profile_path = os.path.join("profiles", profile_name)
        
        if not os.path.exists(profile_path):
            return False
        
        # Remove all files in profile directory
        for file in os.listdir(profile_path):
            file_path = os.path.join(profile_path, file)
            if os.path.isfile(file_path):
                os.remove(file_path)
        
        # Remove profile directory
        os.rmdir(profile_path)
        
        print(f"Profile deleted: {profile_name}")
        return True
        
    except Exception as e:
        print(f"Error deleting profile: {e}")
        return False

def clear_profile_browser_data(profile_name: str) -> bool:
    """Очистити дані браузера для профілю"""
    try:
        profile_path = os.path.join("profiles", profile_name)
        browser_data_dir = os.path.join(profile_path, "browser_data")
        
        if os.path.exists(browser_data_dir):
            import shutil
            shutil.rmtree(browser_data_dir)
            print(f"Browser data cleared for profile: {profile_name}")
            return True
        else:
            print(f"No browser data found for profile: {profile_name}")
            return True
            
    except Exception as e:
        print(f"Error clearing browser data for profile {profile_name}: {e}")
        return False

def get_profile_browser_data_size(profile_name: str) -> int:
    """Отримати розмір даних браузера для профілю в байтах"""
    try:
        profile_path = os.path.join("profiles", profile_name)
        browser_data_dir = os.path.join(profile_path, "browser_data")
        
        if not os.path.exists(browser_data_dir):
            return 0
            
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(browser_data_dir):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                total_size += os.path.getsize(filepath)
        
        return total_size
        
    except Exception as e:
        print(f"Error getting browser data size for profile {profile_name}: {e}")
        return 0

def assign_proxies_to_profiles():
    """Автоматично призначає проксі з файлу proxies.txt до всіх профілів"""
    try:
        # Читаємо проксі
        proxies_path = "proxies.txt"
        if not os.path.exists(proxies_path):
            return False, "Файл proxies.txt не знайдено"
        
        with open(proxies_path, "r", encoding="utf-8") as f:
            proxies = [line.strip() for line in f if line.strip()]
        
        if not proxies:
            return False, "Файл proxies.txt порожній"
        
        # Отримуємо всі профілі
        profiles_dir = "profiles"
        if not os.path.exists(profiles_dir):
            return False, "Директорія profiles не знайдена"
        
        profile_dirs = [d for d in os.listdir(profiles_dir) if d.startswith("prof_")]
        profile_dirs.sort()
        
        if not profile_dirs:
            return False, "Профілі не знайдено"
        
        assigned_count = 0
        for i, profile_name in enumerate(profile_dirs):
            config_path = os.path.join(profiles_dir, profile_name, "config.json")
            if not os.path.exists(config_path):
                continue
            
            # Читаємо конфігурацію
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            
            # Перевіряємо чи вже є проксі
            if config.get("proxy") and config["proxy"] != "http://user:pass@ip:port":
                continue
            
            # Призначаємо проксі
            proxy_idx = i % len(proxies)
            proxy_line = proxies[proxy_idx]
            
            # Парсимо проксі
            parts = proxy_line.split(":")
            if len(parts) == 4:
                ip, port, user, pwd = parts
                proxy_url = f"http://{user}:{pwd}@{ip}:{port}"
            else:
                proxy_url = proxy_line
            
            # Оновлюємо конфігурацію
            config["proxy"] = proxy_url
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            assigned_count += 1
        
        return True, f"Призначено проксі для {assigned_count} профілів"
        
    except Exception as e:
        return False, f"Помилка при призначенні проксі: {str(e)}"

def check_profile_auth_status(profile_name):
    """Перевіряє статус авторизації профілю"""
    try:
        profile_path = os.path.join("profiles", profile_name)
        session_path = os.path.join(profile_path, "session.json")
        
        if not os.path.exists(session_path):
            return False, "Сесія не знайдена"
        
        with open(session_path, "r", encoding="utf-8") as f:
            session_data = json.load(f)
        
        # Перевіряємо наявність cookies
        if not session_data.get("cookies"):
            return False, "Cookies відсутні"
        
        # Перевіряємо наявність auth_token
        auth_token = None
        for cookie in session_data["cookies"]:
            if cookie.get("name") == "auth_token":
                auth_token = cookie.get("value")
                break
        
        if not auth_token:
            return False, "Auth token відсутній"
        
        return True, "Авторизований"
        
    except Exception as e:
        return False, f"Помилка перевірки: {str(e)}"

def get_proxy_info(profile_name):
    """Отримує інформацію про проксі профілю"""
    try:
        config_path = os.path.join("profiles", profile_name, "config.json")
        if not os.path.exists(config_path):
            return None
        
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        
        proxy = config.get("proxy", "")
        if not proxy or proxy == "http://user:pass@ip:port":
            return None
        
        # Парсимо проксі для відображення
        if "@" in proxy:
            auth_part = proxy.split("@")[0]
            host_part = proxy.split("@")[1]
            if "http://" in auth_part:
                auth_part = auth_part.replace("http://", "")
            
            user_pass = auth_part.split(":")
            if len(user_pass) == 2:
                user, password = user_pass
                return {
                    "user": user,
                    "password": password,
                    "host": host_part,
                    "full_url": proxy
                }
        
        return {"full_url": proxy}
        
    except Exception as e:
        return None

def test_proxy_connection(proxy_url):
    """Тестує з'єднання з проксі"""
    try:
        import requests
        from urllib.parse import urlparse
        
        # Парсимо проксі URL
        if "@" in proxy_url:
            auth_part = proxy_url.split("@")[0]
            host_part = proxy_url.split("@")[1]
            if "http://" in auth_part:
                auth_part = auth_part.replace("http://", "")
            
            user_pass = auth_part.split(":")
            if len(user_pass) == 2:
                user, password = user_pass
                proxy_dict = {
                    "http": f"http://{user}:{password}@{host_part}",
                    "https": f"http://{user}:{password}@{host_part}"
                }
            else:
                proxy_dict = {
                    "http": proxy_url,
                    "https": proxy_url
                }
        else:
            proxy_dict = {
                "http": proxy_url,
                "https": proxy_url
            }
        
        # Тестуємо з'єднання
        response = requests.get("http://httpbin.org/ip", proxies=proxy_dict, timeout=10)
        if response.status_code == 200:
            return True, "Проксі працює"
        else:
            return False, f"Помилка HTTP: {response.status_code}"
            
    except Exception as e:
        return False, f"Помилка з'єднання: {str(e)}"

ADMINS_FILE = "admins.json"

def get_admins():
    if not os.path.exists(ADMINS_FILE):
        return []
    with open(ADMINS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except Exception:
            return []

def add_admin(user_id):
    admins = get_admins()
    if user_id not in admins:
        admins.append(user_id)
        with open(ADMINS_FILE, "w", encoding="utf-8") as f:
            json.dump(admins, f, indent=2)
        return True
    return False

def remove_admin(user_id):
    admins = get_admins()
    if user_id in admins:
        admins.remove(user_id)
        with open(ADMINS_FILE, "w", encoding="utf-8") as f:
            json.dump(admins, f, indent=2)
        return True
    return False

def get_randomizer_enabled_profiles() -> List[str]:
    """Отримує список профілів, які увімкнені для рандомізатора"""
    profiles = get_profiles()
    enabled_profiles = []
    
    for profile in profiles:
        config_path = os.path.join("profiles", profile["name"], "config.json")
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
            
            # Перевіряємо чи профіль активний і увімкнений для рандомізатора
            if config.get("active", False) and config.get("randomizer_enabled", True):
                enabled_profiles.append(profile["name"])
        except Exception as e:
            print(f"Error checking randomizer status for {profile['name']}: {e}")
    
    return enabled_profiles

def toggle_profile_randomizer(profile_name: str) -> bool:
    """Перемикає налаштування рандомізатора для профілю"""
    try:
        config_path = os.path.join("profiles", profile_name, "config.json")
        
        if not os.path.exists(config_path):
            return False
        
        with open(config_path, "r") as f:
            config = json.load(f)
        
        # Перемикаємо налаштування
        current_status = config.get("randomizer_enabled", True)
        config["randomizer_enabled"] = not current_status
        
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)
        
        return True
    except Exception as e:
        print(f"Error toggling randomizer for {profile_name}: {e}")
        return False

def set_profile_randomizer(profile_name: str, enabled: bool) -> bool:
    """Встановлює налаштування рандомізатора для профілю"""
    try:
        config_path = os.path.join("profiles", profile_name, "config.json")
        
        if not os.path.exists(config_path):
            return False
        
        with open(config_path, "r") as f:
            config = json.load(f)
        
        config["randomizer_enabled"] = enabled
        
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)
        
        return True
    except Exception as e:
        print(f"Error setting randomizer for {profile_name}: {e}")
        return False

def get_randomizer_stats() -> Dict:
    """Отримує статистику по рандомізатору"""
    profiles = get_profiles()
    total_profiles = len(profiles)
    enabled_profiles = len(get_randomizer_enabled_profiles())
    
    return {
        "total_profiles": total_profiles,
        "enabled_for_randomizer": enabled_profiles,
        "disabled_for_randomizer": total_profiles - enabled_profiles
    }

def enable_all_profiles_randomizer() -> int:
    """Увімкнути рандомізатор для всіх профілів"""
    profiles = get_profiles()
    enabled_count = 0
    
    for profile in profiles:
        if set_profile_randomizer(profile["name"], True):
            enabled_count += 1
    
    return enabled_count

def disable_all_profiles_randomizer() -> int:
    """Вимкнути рандомізатор для всіх профілів"""
    profiles = get_profiles()
    disabled_count = 0
    
    for profile in profiles:
        if set_profile_randomizer(profile["name"], False):
            disabled_count += 1
    
    return disabled_count

RANDOMIZER_SETTINGS_FILE = "randomizer_settings.json"

def get_randomizer_percent() -> int:
    if not os.path.exists(RANDOMIZER_SETTINGS_FILE):
        return 100  # За замовчуванням 100%
    try:
        with open(RANDOMIZER_SETTINGS_FILE, "r") as f:
            data = json.load(f)
        return int(data.get("percent", 100))
    except Exception:
        return 100

def set_randomizer_percent(percent: int) -> bool:
    try:
        with open(RANDOMIZER_SETTINGS_FILE, "w") as f:
            json.dump({"percent": percent}, f, indent=2)
        return True
    except Exception:
        return False
