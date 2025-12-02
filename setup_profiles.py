#!/usr/bin/env python3
"""
👥 Скрипт для масового налаштування профілів Twitter
"""
import asyncio
import json
import os
import sys
import logging
from pathlib import Path

# Додаємо шлях для імпортів
sys.path.insert(0, str(Path(__file__).parent))

from telegram_bot.utils import add_profile, generate_random_user_agent, get_next_profile_id

def setup_logging():
    """Налаштовує логування"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def print_banner():
    """Виводить банер"""
    banner = """
👥 =============================================== 👥
         SETUP PROFILES - НАЛАШТУВАННЯ ПРОФІЛІВ
👥 =============================================== 👥

🎯 Можливості:
   📋 Створення профілів в масовому режимі
   🌐 Автоматичне призначення проксі
   🎲 Генерація унікальних User-Agent
   ⚙️ Налаштування параметрів профілів
    """
    print(banner)

def load_proxies():
    """Завантажує проксі з файлу"""
    proxies_file = "proxies.txt"
    proxies = []
    
    try:
        if os.path.exists(proxies_file):
            with open(proxies_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#'):
                    proxies.append(line)
            
            print(f"✅ Завантажено {len(proxies)} проксі з {proxies_file}")
        else:
            print(f"⚠️ Файл {proxies_file} не знайдено")
    
    except Exception as e:
        print(f"❌ Помилка завантаження проксі: {e}")
    
    return proxies

def create_multiple_profiles():
    """Створює кілька профілів інтерактивно"""
    
    print("\n📋 СТВОРЕННЯ ПРОФІЛІВ")
    print("=" * 30)
    
    # Завантажуємо проксі
    proxies = load_proxies()
    
    try:
        # Запитуємо кількість профілів
        count = int(input("👥 Кількість профілів для створення: ").strip())
        
        if count <= 0:
            print("❌ Кількість має бути більше 0")
            return False
        
        # Запитуємо базове ім'я
        base_username = input("👤 Базове ім'я користувача [@user]: ").strip() or "@user"
        if not base_username.startswith('@'):
            base_username = '@' + base_username
        
        # Створюємо профілі
        created_profiles = []
        
        for i in range(count):
            profile_id = get_next_profile_id()
            username = f"{base_username}{profile_id}"
            user_agent = generate_random_user_agent()
            
            # Вибираємо проксі
            if proxies:
                proxy = proxies[i % len(proxies)]  # Циклічно використовуємо проксі
            else:
                proxy = "http://user:pass@ip:port"  # Заглушка
                print(f"⚠️ Профіль {i+1}: використовується заглушка проксі")
            
            # Створюємо профіль
            success = add_profile(username, proxy, user_agent)
            
            if success:
                created_profiles.append(f"prof_{profile_id}")
                print(f"✅ Профіль {i+1}/{count}: prof_{profile_id} ({username})")
            else:
                print(f"❌ Профіль {i+1}/{count}: помилка створення")
        
        print(f"\n🎉 Успішно створено {len(created_profiles)} з {count} профілів")
        
        if created_profiles:
            print("\n📋 Створені профілі:")
            for profile in created_profiles:
                print(f"   - {profile}")
        
        return True
        
    except ValueError:
        print("❌ Невірна кількість. Введіть число.")
        return False
    except KeyboardInterrupt:
        print("\n⏹ Створення профілів перервано")
        return False
    except Exception as e:
        print(f"❌ Помилка: {e}")
        return False

def show_existing_profiles():
    """Показує існуючі профілі"""
    print("\n📋 ІСНУЮЧІ ПРОФІЛІ")
    print("=" * 25)
    
    profiles_dir = "profiles"
    
    if not os.path.exists(profiles_dir):
        print("❌ Папка profiles не існує")
        return
    
    profiles = []
    for item in os.listdir(profiles_dir):
        if item.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, item)):
            profiles.append(item)
    
    if not profiles:
        print("📭 Профілі не знайдені")
        return
    
    profiles.sort()
    
    print(f"👥 Знайдено {len(profiles)} профілів:")
    
    for profile in profiles:
        try:
            config_path = os.path.join(profiles_dir, profile, "config.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                username = config.get('username', 'Unknown')
                active = "🟢" if config.get('active', False) else "🔴"
                randomizer = "🎲" if config.get('randomizer_enabled', False) else "⚪"
                
                print(f"   {active} {randomizer} {profile}: {username}")
            else:
                print(f"   ❓ {profile}: config відсутній")
                
        except Exception as e:
            print(f"   ❌ {profile}: помилка читання ({e})")

def setup_menu():
    """Показує меню налаштувань"""
    while True:
        print("\n🎯 МЕНЮ НАЛАШТУВАННЯ ПРОФІЛІВ:")
        print("1. 👥 Створити нові профілі")
        print("2. 📋 Показати існуючі профілі")
        print("3. 🌐 Перевірити проксі")
        print("4. ❌ Вийти")
        
        try:
            choice = input("\n👆 Виберіть опцію (1-4): ").strip()
            
            if choice == "1":
                create_multiple_profiles()
            elif choice == "2":
                show_existing_profiles()
            elif choice == "3":
                check_proxies()
            elif choice == "4":
                print("👋 До побачення!")
                break
            else:
                print("❌ Невірний вибір. Спробуйте ще раз.")
                
        except KeyboardInterrupt:
            print("\n👋 До побачення!")
            break
        except Exception as e:
            print(f"❌ Помилка: {e}")

def check_proxies():
    """Перевіряє стан проксі"""
    print("\n🌐 ПЕРЕВІРКА ПРОКСІ")
    print("=" * 20)
    
    proxies = load_proxies()
    
    if not proxies:
        print("❌ Проксі не знайдені")
        return
    
    print(f"📊 Знайдено {len(proxies)} проксі:")
    
    for i, proxy in enumerate(proxies[:10], 1):  # Показуємо перші 10
        # Маскуємо чутливі дані
        masked_proxy = proxy
        if '@' in proxy:
            parts = proxy.split('@')
            if len(parts) == 2:
                masked_proxy = f"****:****@{parts[1]}"
        
        print(f"   {i}. {masked_proxy}")
    
    if len(proxies) > 10:
        print(f"   ... та ще {len(proxies) - 10} проксі")

def main():
    """Головна функція"""
    setup_logging()
    logger = logging.getLogger('SetupProfiles')
    
    print_banner()
    
    # Перевіряємо аргументи командного рядка
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "setup":
            logger.info("Starting profile setup")
            setup_menu()
        elif command == "create":
            # Швидке створення через аргументи
            if len(sys.argv) >= 3:
                try:
                    count = int(sys.argv[2])
                    base_username = sys.argv[3] if len(sys.argv) > 3 else "@user"
                    
                    print(f"🚀 Швидке створення {count} профілів з базовим іменем {base_username}")
                    
                    # Тут можна додати логіку швидкого створення
                    
                except ValueError:
                    print("❌ Невірний формат. Використання: python setup_profiles.py create <кількість> [базове_ім'я]")
            else:
                print("❌ Вкажіть кількість профілів. Використання: python setup_profiles.py create <кількість>")
        else:
            print(f"❌ Невідома команда: {command}")
            print("📋 Доступні команди: setup, create")
    else:
        # Інтерактивний режим
        setup_menu()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Програма перервана користувачем")
    except Exception as e:
        print(f"\n❌ Критична помилка: {e}")
        sys.exit(1)