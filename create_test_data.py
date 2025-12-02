#!/usr/bin/env python3
"""
🧪 Створення тестових даних для UI
"""

import os
import json

def create_test_config():
    """Створює тестовий config.json"""
    if os.path.exists("config.json"):
        print("✅ config.json вже існує")
        return
    
    config = {
        "telegram_token": "YOUR_BOT_TOKEN_HERE",
        "owner_id": 123456789,
        "headless": False,
        "default_delay": 5,
        "max_concurrent_tasks": 3,
        "proxy_rotation_enabled": True,
        "proxy_rotation_on_failure": True,
        "proxy_max_failures": 3,
        "proxy_test_timeout": 10
    }
    
    with open("config.json", 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print("✅ Створено config.json")

def create_test_proxies():
    """Створює тестовий файл проксі"""
    if os.path.exists("proxies.txt"):
        print("✅ proxies.txt вже існує")
        return
    
    # Тестові проксі (не робочі, для демонстрації)
    test_proxies = [
        "# Тестові проксі (замініть на реальні)",
        "1.2.3.4:8080:username:password",
        "5.6.7.8:3128:user:pass", 
        "9.10.11.12:1080",
        "13.14.15.16:8888:test:test",
        "17.18.19.20:9999"
    ]
    
    with open("proxies.txt", 'w') as f:
        f.write('\n'.join(test_proxies))
    
    print("✅ Створено proxies.txt з тестовими даними")

def create_test_profiles():
    """Створює тестові профілі"""
    profiles_dir = "profiles"
    os.makedirs(profiles_dir, exist_ok=True)
    
    for i in range(1, 4):  # Створюємо 3 тестові профілі
        profile_name = f"prof_{i}"
        profile_path = os.path.join(profiles_dir, profile_name)
        os.makedirs(profile_path, exist_ok=True)
        
        # Створюємо config.json для профілю
        config_path = os.path.join(profile_path, "config.json")
        if not os.path.exists(config_path):
            profile_config = {
                "enabled": i <= 2,  # Перші 2 активні
                "username": f"test_user_{i}",
                "password": "test_password",
                "proxy": None,
                "authorized": i == 1,  # Тільки перший авторизований
                "created_at": "2024-01-01T00:00:00Z",
                "user_agent": "",
                "screen_resolution": "1920x1080"
            }
            
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(profile_config, f, indent=2, ensure_ascii=False)
        
        # Створюємо порожній лог
        log_path = os.path.join(profile_path, "log.json")
        if not os.path.exists(log_path):
            with open(log_path, 'w', encoding='utf-8') as f:
                json.dump([], f)
        
        # Створюємо папку browser_data
        browser_data_path = os.path.join(profile_path, "browser_data")
        os.makedirs(browser_data_path, exist_ok=True)
    
    print(f"✅ Створено 3 тестові профілі в {profiles_dir}/")

def create_test_tasks():
    """Створює тестові завдання"""
    tasks_dir = "tasks"
    os.makedirs(tasks_dir, exist_ok=True)
    
    tasks_file = os.path.join(tasks_dir, "tasks.json")
    if os.path.exists(tasks_file):
        print("✅ tasks.json вже існує")
        return
    
    test_tasks = {
        "tasks": [
            {
                "task_id": "task_001",
                "action_type": "like",
                "target": "https://twitter.com/elonmusk/status/1234567890",
                "count": 5,
                "status": "pending",
                "created_at": "2024-01-01T10:00:00Z",
                "completed": 0,
                "errors": 0,
                "profiles": ["prof_1", "prof_2"],
                "comment_text": "",
                "delay_min": 5,
                "delay_max": 15
            },
            {
                "task_id": "task_002", 
                "action_type": "follow",
                "target": "@elonmusk",
                "count": 2,
                "status": "completed",
                "created_at": "2024-01-01T09:00:00Z",
                "completed": 2,
                "errors": 0,
                "profiles": ["prof_1"],
                "comment_text": "",
                "delay_min": 10,
                "delay_max": 20
            }
        ]
    }
    
    with open(tasks_file, 'w', encoding='utf-8') as f:
        json.dump(test_tasks, f, indent=2, ensure_ascii=False)
    
    print("✅ Створено tasks.json з тестовими завданнями")

def main():
    """Створює всі тестові дані"""
    print("🧪 СТВОРЕННЯ ТЕСТОВИХ ДАНИХ ДЛЯ UI")
    print("=" * 40)
    
    create_test_config()
    create_test_proxies()
    create_test_profiles()
    create_test_tasks()
    
    print("\n🎉 Тестові дані створено!")
    print("\n📝 Що створено:")
    print("• config.json - основна конфігурація")
    print("• proxies.txt - список тестових проксі")
    print("• profiles/ - 3 тестові профілі")
    print("• tasks/tasks.json - тестові завдання")
    
    print("\n🚀 Тепер можна запускати UI:")
    print("python launcher.py")

if __name__ == "__main__":
    main()