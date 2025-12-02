#!/usr/bin/env python3
"""
🤖 Головний файл для запуску Twitter-бота з покращеними функціями
"""
import asyncio
import logging
import sys
import os
from pathlib import Path

# Додаємо поточну папку до шляху для імпортів
sys.path.insert(0, str(Path(__file__).parent))

def setup_logging():
    """Налаштовує логування"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('bot.log', encoding='utf-8')
        ]
    )

async def main():
    """Головна функція запуску бота"""
    
    print("🤖 Запуск Twitter Bot з покращеними функціями...")
    print("=" * 50)
    
    # Налаштовуємо логування
    setup_logging()
    logger = logging.getLogger('MainBot')
    
    try:
        # Перевіряємо чи існує config.json
        if not os.path.exists('config.json'):
            print("❌ Файл config.json не знайдено!")
            print("📝 Створіть його з config.example.json та заповніть необхідні дані")
            print("⚡ Або запустіть: python quick_setup.py")
            return False
        
        # Імпортуємо необхідні модулі
        from telegram_bot.bot import start_bot
        from core.worker import TwitterWorker
        
        # Ініціалізуємо worker
        twitter_worker = TwitterWorker()
        
        logger.info("🚀 Starting Telegram bot...")
        print("🚀 Запуск Telegram бота...")
        print("📱 Бот готовий до роботи! Відправте /start в Telegram")
        print("🛑 Для зупинки натисніть Ctrl+C")
        
        # Запускаємо бота з worker
        await start_bot(twitter_worker)
        
    except ImportError as e:
        logger.error(f"Import error: {e}")
        print(f"❌ Помилка імпорту: {e}")
        print("📦 Можливо, не встановлені залежності. Запустіть: pip install -r requirements.txt")
        return False
        
    except Exception as e:
        logger.error(f"Bot error: {e}")
        print(f"❌ Помилка бота: {e}")
        return False
    
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Бот зупинено користувачем")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Критична помилка: {e}")
        sys.exit(1)