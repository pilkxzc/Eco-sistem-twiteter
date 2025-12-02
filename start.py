#!/usr/bin/env python3
"""
🚀 Автоматичний запуск системи Twitter-бота з покращеними функціями
"""
import asyncio
import json
import os
import sys
import logging
import subprocess
import shutil
from pathlib import Path

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('startup.log', encoding='utf-8')
    ]
)

logger = logging.getLogger('SystemStarter')

class SystemStarter:
    """Клас для автоматичного запуску всієї системи"""
    
    def __init__(self):
        self.root_dir = Path(__file__).parent
        self.config_file = self.root_dir / "config.json"
        self.config_example = self.root_dir / "config.example.json"
        self.proxies_file = self.root_dir / "proxies.txt"
        
    def print_banner(self):
        """Виводить банер системи"""
        banner = """
🚀 =============================================== 🚀
   TWITTER BOT ANTI-CAPTCHA SYSTEM STARTER
🚀 =============================================== 🚀

✨ Функції системи:
   🛡️  Розширена анти-детекція браузера
   🤖 Автоматичний обхід капчі
   🔄 Розумні повторні спроби
   ⏱️  Інтелектуальне обмеження швидкості
   💾 Покращене управління сесіями
   🌐 Автоматична ротація проксі

📖 Детальна документація: ANTI_CAPTCHA_GUIDE.md
        """
        print(banner)
        logger.info("System starter initialized")
    
    def check_python_version(self):
        """Перевіряє версію Python"""
        logger.info("Checking Python version...")
        version = sys.version_info
        
        if version.major < 3 or (version.major == 3 and version.minor < 8):
            logger.error(f"❌ Python 3.8+ required, but found {version.major}.{version.minor}")
            print(f"❌ Потрібен Python 3.8+, але знайдено {version.major}.{version.minor}")
            return False
        
        logger.info(f"✅ Python version: {version.major}.{version.minor}.{version.micro}")
        print(f"✅ Python version: {version.major}.{version.minor}.{version.micro}")
        return True
    
    def install_dependencies(self):
        """Встановлює залежності"""
        logger.info("Installing dependencies...")
        print("📦 Встановлення залежностей...")
        
        try:
            # Встановлюємо пакети
            result = subprocess.run([
                sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
            ], capture_output=True, text=True, cwd=self.root_dir)
            
            if result.returncode != 0:
                logger.error(f"Failed to install dependencies: {result.stderr}")
                print(f"❌ Помилка встановлення залежностей: {result.stderr}")
                return False
            
            # Встановлюємо браузери Playwright
            logger.info("Installing Playwright browsers...")
            print("🌐 Встановлення браузерів Playwright...")
            
            result = subprocess.run([
                sys.executable, "-m", "playwright", "install", "chromium"
            ], capture_output=True, text=True, cwd=self.root_dir)
            
            if result.returncode != 0:
                logger.warning(f"Playwright install warning: {result.stderr}")
                print(f"⚠️ Попередження Playwright: {result.stderr}")
            
            logger.info("✅ Dependencies installed successfully")
            print("✅ Залежності успішно встановлені")
            return True
            
        except Exception as e:
            logger.error(f"Error installing dependencies: {e}")
            print(f"❌ Помилка встановлення: {e}")
            return False
    
    def setup_config(self):
        """Налаштовує конфігурацію"""
        logger.info("Setting up configuration...")
        print("⚙️ Налаштування конфігурації...")
        
        # Перевіряємо чи існує config.json
        if self.config_file.exists():
            logger.info("✅ config.json already exists")
            print("✅ config.json вже існує")
            
            # Перевіряємо валідність
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                # Перевіряємо обов'язкові поля
                required_fields = ['telegram_token', 'owner_id']
                missing_fields = [field for field in required_fields if not config.get(field)]
                
                if missing_fields:
                    print(f"⚠️ Відсутні обов'язкові поля в config.json: {missing_fields}")
                    print("📝 Будь ласка, заповніть їх вручну")
                    return True
                
                logger.info("✅ Configuration is valid")
                print("✅ Конфігурація валідна")
                return True
                
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in config.json: {e}")
                print(f"❌ Невалідний JSON в config.json: {e}")
                return False
        
        # Створюємо config.json з прикладу
        if self.config_example.exists():
            try:
                shutil.copy2(self.config_example, self.config_file)
                logger.info("✅ Created config.json from example")
                print("✅ Створено config.json з прикладу")
                print("📝 Будь ласка, відредагуйте config.json і вставте свої дані:")
                print("   - telegram_token: ваш токен бота")
                print("   - owner_id: ваш Telegram ID")
                print("   - captcha API ключі (опціонально)")
                return True
            except Exception as e:
                logger.error(f"Error copying config: {e}")
                print(f"❌ Помилка копіювання конфігу: {e}")
                return False
        else:
            logger.error("config.example.json not found")
            print("❌ config.example.json не знайдено")
            return False
    
    def setup_proxies(self):
        """Налаштовує проксі"""
        logger.info("Setting up proxies...")
        print("🌐 Налаштування проксі...")
        
        if self.proxies_file.exists():
            # Перевіряємо чи файл не порожній
            with open(self.proxies_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            if content and not content.startswith('#'):
                logger.info("✅ proxies.txt exists and has content")
                print("✅ proxies.txt існує і містить дані")
                return True
        
        # Створюємо приклад файлу проксі
        proxy_example = """# Приклад файлу проксі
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
        
        try:
            with open(self.proxies_file, 'w', encoding='utf-8') as f:
                f.write(proxy_example)
            
            logger.info("✅ Created proxies.txt example")
            print("✅ Створено приклад proxies.txt")
            print("📝 Будь ласка, додайте свої проксі в proxies.txt")
            return True
            
        except Exception as e:
            logger.error(f"Error creating proxies.txt: {e}")
            print(f"❌ Помилка створення proxies.txt: {e}")
            return False
    
    def create_profiles_structure(self):
        """Створює структуру папок для профілів"""
        logger.info("Creating profiles structure...")
        print("👥 Створення структури профілів...")
        
        profiles_dir = self.root_dir / "profiles"
        tasks_dir = self.root_dir / "tasks"
        
        try:
            # Створюємо папки
            profiles_dir.mkdir(exist_ok=True)
            tasks_dir.mkdir(exist_ok=True)
            
            # Створюємо tasks.json якщо не існує
            tasks_file = tasks_dir / "tasks.json"
            if not tasks_file.exists():
                with open(tasks_file, 'w', encoding='utf-8') as f:
                    json.dump({"tasks": []}, f, indent=2, ensure_ascii=False)
            
            logger.info("✅ Directory structure created")
            print("✅ Структура папок створена")
            return True
            
        except Exception as e:
            logger.error(f"Error creating directories: {e}")
            print(f"❌ Помилка створення папок: {e}")
            return False
    
    def run_tests(self):
        """Запускає тести системи"""
        logger.info("Running system tests...")
        print("🧪 Запуск тестів системи...")
        
        try:
            result = subprocess.run([
                sys.executable, "test_improvements.py"
            ], capture_output=True, text=True, cwd=self.root_dir)
            
            if result.returncode == 0:
                logger.info("✅ All tests passed")
                print("✅ Всі тести пройшли успішно")
                return True
            else:
                logger.error(f"Tests failed: {result.stderr}")
                print(f"❌ Тести провалилися: {result.stderr}")
                print("📋 Детальний вивід:")
                print(result.stdout)
                return False
                
        except Exception as e:
            logger.error(f"Error running tests: {e}")
            print(f"❌ Помилка запуску тестів: {e}")
            return False
    
    def show_startup_menu(self):
        """Показує меню запуску"""
        print("\n🎯 МЕНЮ ЗАПУСКУ:")
        print("1. 🤖 Запустити головний бот (main.py)")
        print("2. 🎲 Запустити randomizer бот (telegram_bot/randomizer_bot.py)")
        print("3. 👥 Налаштування профілів (setup_profiles.py)")
        print("4. 🧪 Запустити тести (test_improvements.py)")
        print("5. 📊 Перевірити стан системи")
        print("6. ❌ Вийти")
        
        while True:
            try:
                choice = input("\n👆 Виберіть опцію (1-6): ").strip()
                
                if choice == "1":
                    self.start_main_bot()
                elif choice == "2":
                    self.start_randomizer_bot()
                elif choice == "3":
                    self.start_setup_profiles()
                elif choice == "4":
                    self.run_tests()
                elif choice == "5":
                    self.check_system_status()
                elif choice == "6":
                    print("👋 До побачення!")
                    break
                else:
                    print("❌ Невірний вибір. Спробуйте ще раз.")
                    
                input("\n⏎ Натисніть Enter щоб продовжити...")
                
            except KeyboardInterrupt:
                print("\n👋 До побачення!")
                break
            except Exception as e:
                print(f"❌ Помилка: {e}")
    
    def start_main_bot(self):
        """Запускає головний бот"""
        print("🤖 Запуск головного бота...")
        print("📱 Після запуску відправте /start вашому боту в Telegram")
        print("🛑 Для зупинки натисніть Ctrl+C")
        try:
            subprocess.run([sys.executable, "main.py"], cwd=self.root_dir)
        except KeyboardInterrupt:
            print("\n⏹ Бот зупинено")
        except Exception as e:
            print(f"❌ Помилка запуску: {e}")
    
    def start_randomizer_bot(self):
        """Запускає randomizer бот"""
        print("🎲 Запуск randomizer бота...")
        try:
            subprocess.run([sys.executable, "telegram_bot/randomizer_bot.py"], cwd=self.root_dir)
        except KeyboardInterrupt:
            print("\n⏹ Randomizer бот зупинено")
        except Exception as e:
            print(f"❌ Помилка запуску: {e}")
    
    def start_setup_profiles(self):
        """Запускає налаштування профілів"""
        print("👥 Налаштування профілів...")
        try:
            subprocess.run([sys.executable, "setup_profiles.py", "setup"], cwd=self.root_dir)
        except KeyboardInterrupt:
            print("\n⏹ Налаштування зупинено")
        except Exception as e:
            print(f"❌ Помилка запуску: {e}")
    
    def check_system_status(self):
        """Перевіряє стан системи"""
        print("📊 Перевірка стану системи...")
        
        # Перевіряємо файли
        files_to_check = [
            ("config.json", "Конфігурація"),
            ("proxies.txt", "Проксі"),
            ("profiles/", "Папка профілів"),
            ("tasks/tasks.json", "Файл завдань")
        ]
        
        for file_path, description in files_to_check:
            full_path = self.root_dir / file_path
            if full_path.exists():
                print(f"✅ {description}: {file_path}")
            else:
                print(f"❌ {description}: {file_path} (відсутній)")
        
        # Перевіряємо залежності
        print("\n📦 Перевірка залежностей:")
        dependencies = ["aiogram", "playwright", "aiohttp", "requests"]
        
        for dep in dependencies:
            try:
                __import__(dep)
                print(f"✅ {dep}")
            except ImportError:
                print(f"❌ {dep} (не встановлено)")
        
        # Показуємо статистику
        try:
            profiles_dir = self.root_dir / "profiles"
            if profiles_dir.exists():
                profile_count = len([p for p in profiles_dir.iterdir() if p.is_dir() and p.name.startswith("prof_")])
                print(f"\n👥 Кількість профілів: {profile_count}")
        except Exception:
            pass
    
    async def run(self):
        """Головна функція запуску"""
        self.print_banner()
        
        # Перевіряємо Python версію
        if not self.check_python_version():
            return False
        
        # Встановлюємо залежності
        if not self.install_dependencies():
            print("❌ Не вдалося встановити залежності")
            return False
        
        # Налаштовуємо конфігурацію
        if not self.setup_config():
            print("❌ Не вдалося налаштувати конфігурацію")
            return False
        
        # Налаштовуємо проксі
        if not self.setup_proxies():
            print("❌ Не вдалося налаштувати проксі")
            return False
        
        # Створюємо структуру
        if not self.create_profiles_structure():
            print("❌ Не вдалося створити структуру папок")
            return False
        
        # Запускаємо тести
        if not self.run_tests():
            print("⚠️ Деякі тести провалилися, але система може працювати")
        
        print("\n🎉 СИСТЕМА ГОТОВА ДО РОБОТИ!")
        print("📖 Детальна документація: ANTI_CAPTCHA_GUIDE.md")
        
        # Показуємо меню
        self.show_startup_menu()
        
        return True

def main():
    """Точка входу"""
    try:
        starter = SystemStarter()
        return asyncio.run(starter.run())
    except KeyboardInterrupt:
        print("\n👋 Запуск перервано користувачем")
        return False
    except Exception as e:
        print(f"❌ Критична помилка: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)