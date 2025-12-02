#!/usr/bin/env python3
"""
🧹 Скрипт для очищення застарілих даних браузера
"""
import os
import shutil
import sys
from pathlib import Path

def cleanup_browser_data(specific_profile=None, clean_cache_only=False):
    """
    Очищає дані браузера в профілях
    
    Args:
        specific_profile: Назва конкретного профілю для очищення (опціонально)
        clean_cache_only: Якщо True, очищає тільки кеш, зберігаючи сесії
    """
    
    print("🧹 ОЧИЩЕННЯ ДАНИХ БРАУЗЕРА")
    print("=" * 40)
    
    profiles_dir = "profiles"
    
    if not os.path.exists(profiles_dir):
        print("❌ Папка profiles не існує")
        return False
    
    cleaned_count = 0
    items_to_clean = []
    
    try:
        # Визначаємо що очищати
        if specific_profile:
            if specific_profile.startswith("prof_"):
                items_to_clean = [specific_profile]
            else:
                items_to_clean = [f"prof_{specific_profile}"]
        else:
            # Знаходимо всі профілі
            for item in os.listdir(profiles_dir):
                if item.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, item)):
                    items_to_clean.append(item)
        
        for item in items_to_clean:
            profile_path = os.path.join(profiles_dir, item)
            
            if not os.path.exists(profile_path):
                print(f"❌ Профіль {item} не існує")
                continue
                
            browser_data_path = os.path.join(profile_path, "browser_data")
            
            if os.path.exists(browser_data_path):
                try:
                    if clean_cache_only:
                        # Очищаємо тільки кеш, зберігаючи важливі дані
                        cache_folders = [
                            "Default/Cache", "Default/Code Cache", "Default/GPUCache",
                            "Default/Service Worker/CacheStorage", "Default/WebStorage",
                            "ShaderCache", "Default/DawnCache"
                        ]
                        
                        cleaned_items = 0
                        for cache_folder in cache_folders:
                            cache_path = os.path.join(browser_data_path, cache_folder)
                            if os.path.exists(cache_path):
                                shutil.rmtree(cache_path, ignore_errors=True)
                                cleaned_items += 1
                        
                        print(f"🗑️ Очищено кеш: {item} ({cleaned_items} елементів)")
                    else:
                        # Повне очищення
                        shutil.rmtree(browser_data_path)
                        # Створюємо нову папку
                        os.makedirs(browser_data_path, exist_ok=True)
                        print(f"✅ Повністю очищено: {item}/browser_data")
                    
                    cleaned_count += 1
                    
                except Exception as e:
                    print(f"❌ Помилка очищення {item}: {e}")
            else:
                print(f"ℹ️ {item}: browser_data не існує")
        
        if cleaned_count > 0:
            action_type = "кеш" if clean_cache_only else "повні дані"
            print(f"\n🎉 Очищено {action_type} для {cleaned_count} профілів")
            if not clean_cache_only:
                print("💡 При наступному запуску браузерів будуть створені нові чисті профілі")
        else:
            print("\n❌ Нічого не очищено")
        
        return cleaned_count > 0
        
    except Exception as e:
        print(f"❌ Критична помилка: {e}")
        return False

def cleanup_specific_profile(profile_name):
    """Очищає дані конкретного профілю"""
    
    print(f"🧹 ОЧИЩЕННЯ ПРОФІЛЮ: {profile_name}")
    print("=" * 40)
    
    profile_path = os.path.join("profiles", profile_name)
    browser_data_path = os.path.join(profile_path, "browser_data")
    
    if not os.path.exists(profile_path):
        print(f"❌ Профіль {profile_name} не існує")
        return False
    
    if not os.path.exists(browser_data_path):
        print(f"ℹ️ {profile_name}: browser_data не існує")
        return True
    
    try:
        shutil.rmtree(browser_data_path)
        print(f"✅ Очищено: {profile_name}/browser_data")
        print("💡 При наступному запуску буде створений новий чистий профіль")
        return True
        
    except Exception as e:
        print(f"❌ Помилка очищення {profile_name}: {e}")
        return False

def show_browser_data_info():
    """Показує інформацію про дані браузера"""
    
    print("📊 ІНФОРМАЦІЯ ПРО ДАНІ БРАУЗЕРА")
    print("=" * 40)
    
    profiles_dir = "profiles"
    
    if not os.path.exists(profiles_dir):
        print("❌ Папка profiles не існує")
        return
    
    total_size = 0
    profiles_with_data = 0
    
    for item in os.listdir(profiles_dir):
        if item.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, item)):
            profile_path = os.path.join(profiles_dir, item)
            browser_data_path = os.path.join(profile_path, "browser_data")
            
            if os.path.exists(browser_data_path):
                try:
                    # Розраховуємо розмір папки
                    size = get_folder_size(browser_data_path)
                    total_size += size
                    profiles_with_data += 1
                    
                    size_mb = size / (1024 * 1024)
                    print(f"📁 {item}: {size_mb:.1f} MB")
                    
                except Exception as e:
                    print(f"❌ {item}: помилка розрахунку розміру ({e})")
            else:
                print(f"⚪ {item}: немає даних браузера")
    
    total_size_mb = total_size / (1024 * 1024)
    print(f"\n📊 Загальна статистика:")
    print(f"   Профілів з даними: {profiles_with_data}")
    print(f"   Загальний розмір: {total_size_mb:.1f} MB")

def get_folder_size(folder_path):
    """Розраховує розмір папки"""
    total_size = 0
    try:
        for dirpath, dirnames, filenames in os.walk(folder_path):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                if os.path.exists(filepath):
                    total_size += os.path.getsize(filepath)
    except Exception:
        pass
    return total_size

def main():
    """Головна функція"""
    
    print("🧹 УПРАВЛІННЯ ДАНИМИ БРАУЗЕРА")
    print("=" * 35)
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "clean":
            if len(sys.argv) > 2:
                # Очищення конкретного профілю
                profile_name = sys.argv[2]
                cleanup_specific_profile(profile_name)
            else:
                # Очищення всіх профілів
                confirm = input("⚠️ Ви впевнені що хочете очистити ВСІ дані браузера? (yes/no): ")
                if confirm.lower() in ['yes', 'y', 'так', 'да']:
                    cleanup_browser_data()
                else:
                    print("❌ Операція скасована")
        
        elif command == "info":
            show_browser_data_info()
        
        else:
            print(f"❌ Невідома команда: {command}")
            print("📋 Доступні команди:")
            print("   python cleanup_browser_data.py clean - очистити всі профілі")
            print("   python cleanup_browser_data.py clean prof_1 - очистити конкретний профіль")
            print("   python cleanup_browser_data.py info - показати інформацію")
    
    else:
        # Інтерактивний режим
        while True:
            print("\n🎯 МЕНЮ:")
            print("1. 📊 Показати інформацію про дані браузера")
            print("2. 🧹 Очистити всі дані браузера")
            print("3. 🎯 Очистити конкретний профіль")
            print("4. ❌ Вийти")
            
            try:
                choice = input("\n👆 Виберіть опцію (1-4): ").strip()
                
                if choice == "1":
                    show_browser_data_info()
                
                elif choice == "2":
                    confirm = input("⚠️ Ви впевнені що хочете очистити ВСІ дані браузера? (yes/no): ")
                    if confirm.lower() in ['yes', 'y', 'так', 'да']:
                        cleanup_browser_data()
                    else:
                        print("❌ Операція скасована")
                
                elif choice == "3":
                    profile_name = input("👤 Введіть назву профілю (напр. prof_1): ").strip()
                    if profile_name:
                        cleanup_specific_profile(profile_name)
                    else:
                        print("❌ Назва профілю не може бути порожньою")
                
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

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Програма перервана користувачем")
    except Exception as e:
        print(f"\n❌ Критична помилка: {e}")
        sys.exit(1)