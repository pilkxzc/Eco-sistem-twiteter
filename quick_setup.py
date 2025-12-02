#!/usr/bin/env python3
"""
⚡ Швидке налаштування системи для нових користувачів
"""
import json
import os
import sys
from pathlib import Path

def quick_setup():
    """Швидке налаштування основних компонентів"""
    
    print("⚡ ШВИДКЕ НАЛАШТУВАННЯ СИСТЕМИ")
    print("=" * 40)
    
    root_dir = Path(__file__).parent
    
    # 1. Створення config.json
    config_file = root_dir / "config.json"
    config_example = root_dir / "config.example.json"
    
    if not config_file.exists() and config_example.exists():
        print("\n1️⃣ Створення config.json...")
        
        # Читаємо приклад
        with open(config_example, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # Запитуємо основні дані у користувача
        print("\n📝 Введіть основні налаштування:")
        
        telegram_token = input("🤖 Telegram Bot Token: ").strip()
        if telegram_token:
            config["telegram_token"] = telegram_token
        
        try:
            owner_id = int(input("👤 Ваш Telegram ID: ").strip())
            config["owner_id"] = owner_id
        except ValueError:
            print("⚠️ Невірний ID, залишаю приклад")
        
        headless = input("🖥️ Запускати браузер в headless режимі? (y/n) [y]: ").strip().lower()
        if headless in ['n', 'no', 'ні']:
            config["headless"] = False
        
        # Запитуємо про сервіси капчі
        print("\n🤖 Налаштування сервісів капчі (опціонально):")
        captcha_key = input("🔑 2captcha API ключ (Enter для пропуску): ").strip()
        if captcha_key:
            config["captcha_2captcha_api_key"] = captcha_key
        
        # Зберігаємо конфіг
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        print("✅ config.json створено!")
    
    # 2. Створення proxies.txt
    proxies_file = root_dir / "proxies.txt"
    
    if not proxies_file.exists():
        print("\n2️⃣ Створення proxies.txt...")
        
        proxy_content = """# Файл проксі для системи
# Формати які підтримуються:
# http://username:password@ip:port
# ip:port:username:password  
# ip:port

# Приклади:
# http://user:pass@123.456.789.012:8080
# 123.456.789.012:8080:user:pass
# 123.456.789.012:8080

# Додайте свої проксі нижче:
"""
        
        with open(proxies_file, 'w', encoding='utf-8') as f:
            f.write(proxy_content)
        
        print("✅ proxies.txt створено!")
        print("📝 Додайте свої проксі в файл proxies.txt")
    
    # 3. Створення структури папок
    print("\n3️⃣ Створення папок...")
    
    directories = [
        "profiles",
        "tasks"
    ]
    
    for dir_name in directories:
        dir_path = root_dir / dir_name
        dir_path.mkdir(exist_ok=True)
        print(f"✅ Папка {dir_name}/ створена")
    
    # Створюємо tasks.json
    tasks_file = root_dir / "tasks" / "tasks.json"
    if not tasks_file.exists():
        with open(tasks_file, 'w', encoding='utf-8') as f:
            json.dump({"tasks": []}, f, indent=2, ensure_ascii=False)
        print("✅ tasks/tasks.json створено")
    
    # 4. Показуємо наступні кроки
    print("\n🎯 НАСТУПНІ КРОКИ:")
    print("=" * 40)
    
    print("1. 📝 Відредагуйте config.json (додайте справжні дані)")
    print("2. 🌐 Додайте проксі в proxies.txt")
    print("3. 👥 Створіть профілі через бот або setup_profiles.py")
    print("4. 🚀 Запустіть систему командою: python start.py")
    
    print("\n📖 Детальна документація: ANTI_CAPTCHA_GUIDE.md")
    print("🧪 Тестування системи: python test_improvements.py")
    
    print("\n✅ Швидке налаштування завершено!")

if __name__ == "__main__":
    try:
        quick_setup()
    except KeyboardInterrupt:
        print("\n👋 Налаштування перервано")
    except Exception as e:
        print(f"\n❌ Помилка: {e}")
        sys.exit(1)