from aiogram import Bot, Dispatcher, types
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
import json
import os
import asyncio
from .utils import save_task, get_next_task_id, add_profile, get_profiles, get_admins, add_admin, remove_admin, get_randomizer_enabled_profiles, toggle_profile_randomizer, get_randomizer_stats, enable_all_profiles_randomizer, disable_all_profiles_randomizer
import re
from aiogram.contrib.fsm_storage.memory import MemoryStorage

with open("config.json", "r") as f:
    config = json.load(f)

bot = Bot(token=config["telegram_token"])
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

# Store worker instance
twitter_worker = None

OWNER_ID = config["owner_id"]

def is_admin(user_id):
    return user_id == OWNER_ID or user_id in get_admins()

@dp.message_handler(commands=['help'])
async def cmd_help(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    help_text = """📋 **Список команд та кнопок бота:**

**Основні команди:**
• `/start` — Головне меню
• `/help` — Цей список команд
• `/addadmin <user_id>` — Додати адміністратора
• `/removeadmin <user_id>` — Видалити адміністратора
• `/admins` — Список адміністраторів

**Кнопки головного меню:**

📋 **Управління завданнями:**
• Tasks — Переглянути завдання
• Add Task — Додати завдання
• Run — Запустити виконання
• Stop — Зупинити виконання

👥 **Управління профілями:**
• Profiles — Переглянути профілі
• Add Profile — Додати профіль
• Увімкнути/Вимкнути всі — Масове управління
• Відкрити браузери — Для авторизації

🌐 **Проксі та авторизація:**
• Призначити проксі — Автоматично з proxies.txt
• Перевірити авторизацію — Статус всіх профілів
• Тест проксі — Перевірка працездатності
• Статистика проксі — Детальна статистика

🎲 **Рандомізатор:**
• Управління рандомізатором — Налаштування профілів
• Статистика рандомізатора — Статистика

📊 **Системні дії:**
• Stats — Загальна статистика
• Створити профілі — Масове створення

🌐 **GitHub репозиторій:**
https://github.com/gerberaa/X/blob/main/README.md"""
    
    await message.reply(help_text, parse_mode="Markdown")

@dp.message_handler(lambda m: m.text and ("допомога" in m.text.lower() or "help" in m.text.lower()))
async def menu_help(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    # Використовуємо той самий текст, що і для команди /help
    help_text = """📋 **Список команд та кнопок бота:**

**Основні команди:**
• `/start` — Головне меню
• `/help` — Цей список команд
• `/addadmin <user_id>` — Додати адміністратора
• `/removeadmin <user_id>` — Видалити адміністратора
• `/admins` — Список адміністраторів

**Кнопки головного меню:**

📋 **Управління завданнями:**
• Tasks — Переглянути завдання
• Add Task — Додати завдання
• Run — Запустити виконання
• Stop — Зупинити виконання

👥 **Управління профілями:**
• Profiles — Переглянути профілі
• Add Profile — Додати профіль
• Увімкнути/Вимкнути всі — Масове управління
• Відкрити браузери — Для авторизації

🌐 **Проксі та авторизація:**
• Призначити проксі — Автоматично з proxies.txt
• Перевірити авторизацію — Статус всіх профілів
• Тест проксі — Перевірка працездатності
• Статистика проксі — Детальна статистика

🎲 **Рандомізатор:**
• Управління рандомізатором — Налаштування профілів
• Статистика рандомізатора — Статистика

📊 **Системні дії:**
• Stats — Загальна статистика
• Створити профілі — Масове створення

🌐 **GitHub репозиторій:**
https://github.com/gerberaa/X/blob/main/README.md"""
    await message.reply(help_text, parse_mode="Markdown")

@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    # Отримуємо поточний стан браузера для динамічних кнопок
    browser_visible = get_browser_visibility_status()
    show_btn = "👁️ Показати браузер" if not browser_visible else "👁️ Браузер видимий"
    hide_btn = "🙈 Приховати браузер" if browser_visible else "🙈 Браузер прихований"
    
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            # === УПРАВЛІННЯ ТАСКАМИ ===
            [KeyboardButton(text="📋 Tasks"), KeyboardButton(text="➕ Add Task")],
            [KeyboardButton(text="🚀 Run"), KeyboardButton(text="⏹ Stop")],
            
            # === УПРАВЛІННЯ ПРОФІЛЯМИ ===
            [KeyboardButton(text="👥 Profiles"), KeyboardButton(text="➕ Add Profile")],
            [KeyboardButton(text="✅ Увімкнути всі"), KeyboardButton(text="❌ Вимкнути всі")],
            [KeyboardButton(text="🖥 Відкрити всі браузери"), KeyboardButton(text="🖥 Відкрити конкретні")],
            
            # === СИСТЕМНІ ДІЇ ===
            [KeyboardButton(text="📊 Stats"), KeyboardButton(text="🔄 Створити профілі")],
            [KeyboardButton(text=show_btn), KeyboardButton(text=hide_btn)],
            [KeyboardButton(text="🧹 Очистити browser data"), KeyboardButton(text="🔍 Device Fingerprints")],
            [KeyboardButton(text="🔒 Undetected Mode"), KeyboardButton(text="🎭 Режим браузера")],
            
            # === ПРОКСІ ТА АВТОРИЗАЦІЯ ===
            [KeyboardButton(text="🌐 Призначити проксі"), KeyboardButton(text="🔐 Перевірити авторизацію")],
            [KeyboardButton(text="🧪 Тест проксі"), KeyboardButton(text="📊 Статистика проксі")],
            
            # === РАНДОМІЗАТОР ===
            [KeyboardButton(text="🎲 Управління рандомізатором"), KeyboardButton(text="📊 Статистика рандомізатора")],
            
            # === ДОПОМОГА ===
            [KeyboardButton(text="ℹ️ Допомога")]
        ],
        resize_keyboard=True
    )
    
    # Додаємо інформацію про поточний стан браузера до привітання
    browser_status = "👁️ ВИДИМИЙ" if browser_visible else "🙈 HEADLESS"
    welcome_msg = f"🤖 **Welcome to Twitter Farm Manager!**\n\n"
    welcome_msg += f"🖥️ Браузер: {browser_status}\n"
    welcome_msg += f"📱 Використовуйте кнопки нижче для управління системою"
    
    await message.reply(welcome_msg, reply_markup=keyboard, parse_mode="Markdown")

@dp.message_handler(lambda m: m.text and "Tasks" in m.text)
async def cmd_tasks(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    with open("tasks/tasks.json", "r", encoding="utf-8") as f:
        tasks = json.load(f)
    
    if not tasks["tasks"]:
        return await message.reply("No tasks found.")
    
    response = "📋 Current tasks:\n\n"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    # --- Кнопки для кожного таска ---
    for task in tasks["tasks"]:
        status_emoji = {
            "pending": "⏳",
            "completed": "✅",
            "failed": "❌",
            "stopped": "⏹"
        }.get(task["status"], "❓")
        
        response += f"{status_emoji} ID: {task['task_id']}\n"
        response += f"Type: {task['type']}\n"
        response += f"Target: {task['target_url']}\n"
        response += f"Status: {task['status']}\n\n"
        # Кнопки для таска: деталі + видалити
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(text=f"ℹ️ Деталі", callback_data=f"task_info_{task['task_id']}"),
            InlineKeyboardButton(text=f"🗑 Видалити", callback_data=f"delete_task_{task['task_id']}")
        ])
    # --- Роздільник ---
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="────────────", callback_data="noop")
    ])
    # --- Масові дії ---
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🧹 Очистити всі таски", callback_data="clear_all_tasks"),
        InlineKeyboardButton(text="🔄 Оновити", callback_data="refresh_tasks")
    ])
    await message.reply(response, reply_markup=keyboard)

@dp.callback_query_handler(lambda c: c.data == "noop")
async def noop_callback(callback: types.CallbackQuery):
    await callback.answer("", show_alert=False)

@dp.callback_query_handler(lambda c: c.data == "refresh_tasks")
async def refresh_tasks_callback(callback: types.CallbackQuery):
    # Просто повторно викликаємо cmd_tasks
    await cmd_tasks(callback.message)

@dp.message(F.text.contains("Profiles"))
async def cmd_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    profiles = get_profiles()
    
    if not profiles:
        return await message.reply("No profiles found.")
    
    # Створюємо inline кнопки для кожного профілю
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    # Helper to build profile info string
    def build_profile_info(profile):
        status = "✅ Active" if profile["active"] else "❌ Inactive"
        from .utils import get_profile_browser_data_size
        browser_data_size = get_profile_browser_data_size(profile["name"])
        if browser_data_size > 0:
            size_mb = browser_data_size / (1024 * 1024)
            browser_status = f"🖥 Browser data: {size_mb:.1f}MB"
        else:
            browser_status = "🖥 No browser data"
        randomizer_status = "🎲 Увімкнено" if profile.get("randomizer_enabled", True) else "🎲 Вимкнено"
        return (
            f"📁 {profile['name']}\n"
            f"Username: {profile['username']}\n"
            f"Status: {status}\n"
            f"{browser_status}\n"
            f"{randomizer_status}\n\n"
        )
    
    # Split profiles into chunks of 40
    chunk_size = 40
    profile_chunks = [profiles[i:i+chunk_size] for i in range(0, len(profiles), chunk_size)]
    
    for chunk_idx, chunk in enumerate(profile_chunks):
        response = "👥 Profiles:\n\n"
        for profile in chunk:
            response += build_profile_info(profile)
            # Only build keyboard for the first chunk
            if chunk_idx == 0:
                row = []
                row.append(InlineKeyboardButton(
                    text=f"🖥 {profile['name']}", 
                    callback_data=f"open_profile_{profile['name']}"
                ))
                if profile["active"]:
                    row.append(InlineKeyboardButton(
                        text="❌ Вимкнути", 
                        callback_data=f"toggle_profile_{profile['name']}"
                    ))
                else:
                    row.append(InlineKeyboardButton(
                        text="✅ Увімкнути", 
                        callback_data=f"toggle_profile_{profile['name']}"
                    ))
                keyboard.inline_keyboard.append(row)
                keyboard.inline_keyboard.append([
                    InlineKeyboardButton(
                        text=f"🗑 Видалити {profile['name']}", 
                        callback_data=f"delete_profile_{profile['name']}"
                    )
                ])
        # Only attach keyboard to the first message
        if chunk_idx == 0:
            await message.reply(response, reply_markup=keyboard)
        else:
            await message.reply(response)

@dp.message(F.text.contains("Add Task"))
async def cmd_add_task(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❤️ Like", callback_data="add_like")],
        [InlineKeyboardButton(text="👥 Follow", callback_data="add_follow")],
        [InlineKeyboardButton(text="👁️ Visit", callback_data="add_visit")],
        [InlineKeyboardButton(text="💬 Comment", callback_data="add_comment")],
        [InlineKeyboardButton(text="🔄 Retweet", callback_data="add_retweet")]
    ])
    
    await message.reply("Select task type:", reply_markup=keyboard)

@dp.message(F.text.contains("Add Profile"))
async def cmd_add_profile(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await message.reply("To add a profile, send the following information in this format:\n\n"
                       "Username: @username\n"
                       "Proxy: http://user:pass@ip:port\n"
                       "User-Agent: Mozilla/5.0...\n\n"
                       "Or just send 'skip' to use defaults.")

@dp.message(F.text.startswith("Username:"))
async def process_profile_info(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    
    # Store profile info for processing
    dp.profile_info = message.text
    await message.reply("Profile info received. Creating profile...")
    
    # Parse profile info and create profile
    lines = message.text.split('\n')
    profile_data = {}
    
    for line in lines:
        if ':' in line:
            key, value = line.split(':', 1)
            profile_data[key.strip().lower()] = value.strip()
    
    username = profile_data.get('username', '@default_user')
    proxy = profile_data.get('proxy', 'http://user:pass@ip:port')
    user_agent = profile_data.get('user-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    if add_profile(username, proxy, user_agent):
        await message.reply(f"✅ Profile created successfully!\nUsername: {username}")
    else:
        await message.reply("❌ Failed to create profile!")

@dp.callback_query(F.data.startswith("add_"))
async def process_task_type(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    task_type = callback.data.replace("add_", "")
    dp.task_type = task_type
    await callback.message.reply("Введіть посилання (URL) для завдання:")

@dp.callback_query(F.data.startswith("open_profile_"))
async def open_specific_profile(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    profile_name = callback.data.replace("open_profile_", "")
    
    await callback.answer(f"Відкриваю браузер для профілю {profile_name}...")
    
    try:
        # Імпортуємо TwitterAPI для відкриття браузера
        from core.twitter_api import TwitterAPI
        
        # Створюємо екземпляр API для конкретного профілю
        api = TwitterAPI(f"profiles/{profile_name}")
        
        # Відкриваємо браузер
        await api.open_browser_for_login()
        
        await callback.message.reply(f"✅ Браузер для профілю {profile_name} відкрито!")
        
    except Exception as e:
        await callback.message.reply(f"❌ Помилка відкриття браузера для {profile_name}: {str(e)}")

@dp.callback_query(F.data == "open_all_profiles")
async def open_all_profiles_from_menu(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    await callback.answer("Відкриваю браузери для всіх профілів...")
    
    try:
        await cmd_open_browsers(callback.message)
    except Exception as e:
        await callback.message.reply(f"❌ Помилка відкриття браузерів: {str(e)}")

@dp.callback_query(F.data.startswith("toggle_profile_"))
async def toggle_profile_status_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    profile_name = callback.data.replace("toggle_profile_", "")
    
    try:
        from .utils import toggle_profile_status
        success = toggle_profile_status(profile_name)
        
        if success:
            # Отримуємо оновлений статус профілю
            profiles = get_profiles()
            profile = next((p for p in profiles if p["name"] == profile_name), None)
            
            if profile:
                new_status = "✅ активний" if profile["active"] else "❌ неактивний"
                await callback.answer(f"Профіль {profile_name} тепер {new_status}")
                
                # Оновлюємо повідомлення з новим статусом
                await callback.message.edit_reply_markup(
                    reply_markup=await get_profiles_keyboard()
                )
            else:
                await callback.answer("✅ Статус профілю змінено")
        else:
            await callback.answer("❌ Помилка зміни статусу профілю")
            
    except Exception as e:
        await callback.answer(f"❌ Помилка: {str(e)}")

async def get_profiles_keyboard():
    """Створює оновлену клавіатуру для профілів"""
    profiles = get_profiles()
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    for profile in profiles:
        row = []
        
        # Кнопка для відкриття браузера
        row.append(InlineKeyboardButton(
            text=f"🖥 {profile['name']}", 
            callback_data=f"open_profile_{profile['name']}"
        ))
        
        # Кнопка для зміни статусу
        if profile["active"]:
            row.append(InlineKeyboardButton(
                text="❌ Вимкнути", 
                callback_data=f"toggle_profile_{profile['name']}"
            ))
        else:
            row.append(InlineKeyboardButton(
                text="✅ Увімкнути", 
                callback_data=f"toggle_profile_{profile['name']}"
            ))
        
        keyboard.inline_keyboard.append(row)
        
        # Додаємо кнопку видалення на окремому рядку
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"🗑 Видалити {profile['name']}", 
                callback_data=f"delete_profile_{profile['name']}"
            )
        ])
    
    return keyboard

@dp.callback_query(F.data.startswith("delete_profile_"))
async def delete_profile_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    profile_name = callback.data.replace("delete_profile_", "")
    
    try:
        from .utils import delete_profile
        success = delete_profile(profile_name)
        
        if success:
            await callback.answer(f"✅ Профіль {profile_name} видалено")
            
            # Оновлюємо повідомлення з новим списком профілів
            profiles = get_profiles()
            if not profiles:
                await callback.message.edit_text("👥 Немає профілів")
                return
            
            response = "👥 Profiles:\n\n"
            for profile in profiles:
                status = "✅ Active" if profile["active"] else "❌ Inactive"
                
                from .utils import get_profile_browser_data_size
                browser_data_size = get_profile_browser_data_size(profile["name"])
                
                if browser_data_size > 0:
                    size_mb = browser_data_size / (1024 * 1024)
                    browser_status = f"🖥 Browser data: {size_mb:.1f}MB"
                else:
                    browser_status = "🖥 No browser data"
                
                response += f"📁 {profile['name']}\n"
                response += f"Username: {profile['username']}\n"
                response += f"Status: {status}\n"
                response += f"{browser_status}\n\n"
            
            await callback.message.edit_text(response, reply_markup=await get_profiles_keyboard())
        else:
            await callback.answer("❌ Помилка видалення профілю")
            
    except Exception as e:
        await callback.answer(f"❌ Помилка: {str(e)}")

@dp.message(F.text.startswith("http"))
async def process_task_url(message: types.Message):
    if not hasattr(dp, 'task_type'):
        return
    if dp.task_type == "comment":
        # Для коментаря залишаємо стару логіку
        task = {
            "task_id": get_next_task_id(),
            "type": dp.task_type,
            "target_url": message.text,
            "status": "pending"
        }
        await message.reply("✅ URL received! Now send the comment text (or multiple comments separated by new lines):")
        dp.pending_task = task
        return
    # Для інших типів завдань питаємо кількість
    dp.pending_task = {
        "task_id": get_next_task_id(),
        "type": dp.task_type,
        "target_url": message.text,
        "status": "pending"
    }
    action_word = {
        "like": "лайків",
        "follow": "фолов",
        "retweet": "ретвітів",
        "visit": "візитів"
    }.get(dp.task_type, "дій")
    await message.reply(f"Вкажіть скільки потрібно {action_word} (наприклад: 5)")
    delattr(dp, 'task_type')

@dp.message(lambda message: hasattr(dp, 'pending_task') and dp.pending_task and dp.pending_task.get('type') != 'comment' and 'count' not in dp.pending_task)
async def process_task_count(message: types.Message):
    if not message.text.isdigit() or int(message.text) < 1:
        await message.reply("Введіть коректне число (1 або більше)")
        return
    count = int(message.text)
    dp.pending_task["count"] = count
    if save_task(dp.pending_task):
        await message.reply(f"✅ Task added successfully!\nID: {dp.pending_task['task_id']}\nType: {dp.pending_task['type']}\nCount: {count}")
    else:
        await message.reply("❌ Failed to add task!")
    delattr(dp, 'pending_task')

@dp.message(lambda message: hasattr(dp, 'pending_task') and dp.pending_task and dp.pending_task.get('type') == 'comment' and not hasattr(dp, 'pending_comment_text'))
async def process_comment_text(message: types.Message):
    if not hasattr(dp, 'pending_task'):
        return
    # Зберігаємо текст коментаря
    dp.pending_comment_text = message.text.strip()
    if not dp.pending_comment_text:
        await message.reply("❌ No valid comment provided!")
        delattr(dp, 'pending_task')
        return
    await message.reply("Вкажіть скільки акаунтів має залишити цей коментар (наприклад: 3)")

@dp.message(lambda message: hasattr(dp, 'pending_task') and dp.pending_task and dp.pending_task.get('type') == 'comment' and hasattr(dp, 'pending_comment_text'))
async def process_comment_count(message: types.Message):
    if not message.text.isdigit() or int(message.text) < 1:
        await message.reply("Введіть коректне число (1 або більше)")
        return
    count = int(message.text)
    dp.pending_task["comment_text"] = dp.pending_comment_text
    dp.pending_task["comment_count"] = count
    # Зберігаємо таск
    if save_task(dp.pending_task):
        await message.reply(f"✅ Comment task added!\nID: {dp.pending_task['task_id']}\nText: {dp.pending_comment_text}\nAccounts: {count}")
    else:
        await message.reply("❌ Failed to add comment task!")
    delattr(dp, 'pending_task')
    delattr(dp, 'pending_comment_text')

@dp.message(F.text.contains("Run"))
async def cmd_run(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    with open("tasks/tasks.json", "r") as f:
        tasks = json.load(f)
    
    if not tasks["tasks"]:
        return await message.reply("No tasks to run!")
    
    pending_tasks = [t for t in tasks["tasks"] if t["status"] == "pending"]
    if not pending_tasks:
        return await message.reply("No pending tasks to run!")
    
    await message.reply(f"🚀 Starting execution of {len(pending_tasks)} tasks...")
    
    try:
        for task in pending_tasks:
            status_msg = await message.reply(f"⏳ Executing task {task['task_id']}...")
            
            # Створюємо callback для оновлення повідомлення
            async def update_status(progress_message):
                try:
                    await status_msg.edit_text(f"⏳ Executing task {task['task_id']}...\n\n{progress_message}")
                except Exception as e:
                    # Якщо не можемо оновити, відправляємо нове повідомлення
                    await message.reply(progress_message)
            
            success = await twitter_worker.start_task(task["task_id"], update_status)
            
            # Логування результату для кожного профілю
            log_text = f"Task {task['task_id']} ({task['type']}) for {task['target_url']}\n"
            profiles = twitter_worker.get_active_profiles()
            for profile in profiles:
                log_path = f"profiles/{profile}/log.json"
                try:
                    with open(log_path, "r") as f:
                        logs = json.load(f)
                    if logs["logs"]:
                        last_log = logs["logs"][-1]
                        emoji = "✅" if last_log.get("success") else "❌"
                        log_text += f"{emoji} {profile}: {last_log.get('error', 'Success')}\n"
                except Exception as e:
                    log_text += f"❓ {profile}: log error: {e}\n"
            
            if success:
                await status_msg.edit_text(f"✅ Task {task['task_id']} completed!\n" + log_text)
            else:
                await status_msg.edit_text(f"❌ Task {task['task_id']} failed!\n" + log_text)
            
            await asyncio.sleep(2)  # Small delay between tasks
        
        await message.reply("🎉 All tasks completed!")
        
    except Exception as e:
        await message.reply(f"❌ Error executing tasks: {str(e)}")

@dp.message(F.text.contains("Stop"))
async def cmd_stop(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    if twitter_worker and twitter_worker.stop_task():
        await message.reply("⏹ Tasks stopped!")
    else:
        await message.reply("No active tasks to stop!")

@dp.message(F.text.contains("Stats"))
async def cmd_stats(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    from .utils import get_task_stats
    stats = get_task_stats()
    profiles = get_profiles()
    
    response = "📊 Statistics:\n\n"
    response += f"📋 Tasks:\n"
    response += f"  Total: {stats['total']}\n"
    response += f"  Pending: {stats['pending']}\n"
    response += f"  Completed: {stats['completed']}\n"
    response += f"  Failed: {stats['failed']}\n\n"
    response += f"👥 Profiles:\n"
    response += f"  Total: {len(profiles)}\n"
    response += f"  Active: {len([p for p in profiles if p['active']])}\n\n"
    
    # Додаємо інформацію про стан браузера
    browser_visible = get_browser_visibility_status()
    browser_emoji = "👁️" if browser_visible else "🙈"
    browser_mode = "ВИДИМИЙ" if browser_visible else "HEADLESS"
    response += f"🖥️ Browser Mode:\n"
    response += f"  {browser_emoji} Current: {browser_mode}\n"
    
    # Додаємо inline кнопки для швидкого перемикання
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="👁️ Показати браузер" if not browser_visible else "🙈 Приховати браузер",
                callback_data="toggle_browser_visibility"
            )
        ]
    ])
    
    await message.reply(response, reply_markup=keyboard)

@dp.message(Command("open_browsers"))
async def cmd_open_browsers(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    await message.reply("🖥 Відкриваю браузери для всіх профілів...\n\nАвторизуйтесь у кожному вікні, потім закрийте вікна вручну.\nСесії збережуться автоматично після закриття.")
    try:
        await twitter_worker.open_browsers_for_profiles()
        await message.reply("✅ Всі браузери закриті. Сесії збережено.")
    except Exception as e:
        await message.reply(f"❌ Помилка при відкритті браузерів: {e}")

@dp.message(Command("open_profile"))
async def cmd_open_specific_profile(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    # Отримуємо назву профілю з повідомлення
    args = message.text.split()
    if len(args) < 2:
        return await message.reply("Usage: /open_profile <profile_name>\nExample: /open_profile prof_1")
    
    profile_name = args[1]
    
    # Перевіряємо чи існує профіль
    profiles = get_profiles()
    profile_exists = any(p["name"] == profile_name for p in profiles)
    
    if not profile_exists:
        return await message.reply(f"❌ Profile '{profile_name}' not found!")
    
    await message.reply(f"🖥 Opening browser for profile {profile_name}...")
    
    try:
        from core.twitter_api import TwitterAPI
        api = TwitterAPI(f"profiles/{profile_name}")
        await api.open_browser_for_login()
        await message.reply(f"✅ Browser for profile {profile_name} opened!")
        
    except Exception as e:
        await message.reply(f"❌ Error opening browser for {profile_name}: {str(e)}")

@dp.message(Command("open_profiles"))
async def cmd_open_multiple_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    # Отримуємо назви профілів з повідомлення
    args = message.text.split()
    if len(args) < 2:
        return await message.reply("Usage: /open_profiles <profile1> <profile2> ...\nExample: /open_profiles prof_1 prof_2 prof_3")
    
    profile_names = args[1:]
    
    # Перевіряємо чи існують профілі
    profiles = get_profiles()
    existing_profiles = [p["name"] for p in profiles]
    
    invalid_profiles = [name for name in profile_names if name not in existing_profiles]
    if invalid_profiles:
        return await message.reply(f"❌ Profiles not found: {', '.join(invalid_profiles)}")
    
    await message.reply(f"🖥 Opening browsers for profiles: {', '.join(profile_names)}...")
    
    try:
        from core.twitter_api import TwitterAPI
        
        for profile_name in profile_names:
            try:
                api = TwitterAPI(f"profiles/{profile_name}")
                await api.open_browser_for_login()
                await asyncio.sleep(2)  # Delay between opening browsers
            except Exception as e:
                await message.reply(f"❌ Error opening browser for {profile_name}: {str(e)}")
        
        await message.reply(f"✅ Browsers for profiles {', '.join(profile_names)} opened!")
        
    except Exception as e:
        await message.reply(f"❌ Error: {str(e)}")

@dp.message(Command("toggle_profile"))
async def cmd_toggle_profile(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    # Отримуємо назву профілю з повідомлення
    args = message.text.split()
    if len(args) < 2:
        return await message.reply("Usage: /toggle_profile <profile_name>\nExample: /toggle_profile prof_1")
    
    profile_name = args[1]
    
    # Перевіряємо чи існує профіль
    profiles = get_profiles()
    profile_exists = any(p["name"] == profile_name for p in profiles)
    
    if not profile_exists:
        return await message.reply(f"❌ Profile '{profile_name}' not found!")
    
    try:
        from .utils import toggle_profile_status
        success = toggle_profile_status(profile_name)
        
        if success:
            # Отримуємо оновлений статус профілю
            profiles = get_profiles()
            profile = next((p for p in profiles if p["name"] == profile_name), None)
            
            if profile:
                new_status = "✅ активний" if profile["active"] else "❌ неактивний"
                await message.reply(f"Профіль {profile_name} тепер {new_status}")
            else:
                await message.reply("✅ Статус профілю змінено")
        else:
            await message.reply("❌ Помилка зміни статусу профілю")
            
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.message(Command("disable_all_profiles"))
async def cmd_disable_all_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    try:
        from .utils import get_profiles, toggle_profile_status
        profiles = get_profiles()
        active_profiles = [p for p in profiles if p["active"]]
        
        if not active_profiles:
            return await message.reply("❌ Немає активних профілів для вимкнення")
        
        disabled_count = 0
        for profile in active_profiles:
            if toggle_profile_status(profile["name"]):
                disabled_count += 1
        
        await message.reply(f"✅ Вимкнено {disabled_count} профілів")
        
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.message(Command("enable_all_profiles"))
async def cmd_enable_all_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    try:
        from .utils import get_profiles, toggle_profile_status
        profiles = get_profiles()
        inactive_profiles = [p for p in profiles if not p["active"]]
        
        if not inactive_profiles:
            return await message.reply("❌ Немає неактивних профілів для увімкнення")
        
        enabled_count = 0
        for profile in inactive_profiles:
            if toggle_profile_status(profile["name"]):
                enabled_count += 1
        
        await message.reply(f"✅ Увімкнено {enabled_count} профілів")
        
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

# Додаємо кнопку в меню
@dp.message(F.text.contains("Відкрити всі браузери"))
async def menu_open_browsers(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    await cmd_open_browsers(message)

@dp.message(F.text.contains("Відкрити конкретні"))
async def menu_open_specific_browsers(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    profiles = get_profiles()
    if not profiles:
        return await message.reply("No profiles found!")
    
    # Створюємо inline кнопки для вибору профілів
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    # Додаємо кнопки для кожного профілю
    for profile in profiles:
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"🖥 {profile['name']}", 
                callback_data=f"open_profile_{profile['name']}"
            )
        ])
    
    # Додаємо кнопку для відкриття всіх
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(
            text="🖥 Відкрити всі", 
            callback_data="open_all_profiles"
        )
    ])
    
    await message.reply("Виберіть профілі для відкриття браузерів:", reply_markup=keyboard)

@dp.message(F.text.contains("✅ Увімкнути всі"))
async def menu_enable_all_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await cmd_enable_all_profiles(message)

@dp.message(F.text.contains("❌ Вимкнути всі"))
async def menu_disable_all_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await cmd_disable_all_profiles(message)

@dp.message(F.text.contains("🌐 Призначити проксі"))
async def menu_assign_proxies(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await message.reply("🌐 Призначаю проксі до всіх профілів...")
    
    from .utils import assign_proxies_to_profiles
    success, result = assign_proxies_to_profiles()
    
    if success:
        await message.reply(f"✅ {result}")
    else:
        await message.reply(f"❌ {result}")

@dp.message(F.text.contains("🔐 Перевірити авторизацію"))
async def menu_check_auth(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    await message.reply("🔐 Перевіряю статус авторизації всіх профілів... (це може зайняти час)")
    from core.worker import check_profiles_auth
    import io
    import sys
    # Перехоплюємо stdout, щоб зібрати результат
    old_stdout = sys.stdout
    sys.stdout = mystdout = io.StringIO()
    try:
        await check_profiles_auth()
    finally:
        sys.stdout = old_stdout
    result = mystdout.getvalue()
    # --- Виправлення: розбивка довгого тексту на частини ---
    MAX_LEN = 4000
    if not result.strip():
        await message.reply("✅ Всі профілі авторизовані!")
    else:
        for i in range(0, len(result), MAX_LEN):
            await message.reply(result[i:i+MAX_LEN])

@dp.message(F.text.contains("🧪 Тест проксі"))
async def menu_test_proxies(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await message.reply("🧪 Тестую проксі всіх профілів...")
    
    profiles = get_profiles()
    if not profiles:
        return await message.reply("❌ Профілі не знайдено")
    
    from .utils import get_proxy_info, test_proxy_connection
    results = []
    
    for profile in profiles:
        proxy_info = get_proxy_info(profile["name"])
        if proxy_info:
            success, message_text = test_proxy_connection(proxy_info["full_url"])
            status_emoji = "✅" if success else "❌"
            results.append(f"{status_emoji} {profile['name']}: {message_text}")
        else:
            results.append(f"⚠️ {profile['name']}: Проксі не налаштований")
    
    response = "🧪 Результати тесту проксі:\n\n" + "\n".join(results)
    await message.reply(response)

@dp.message(F.text.contains("📊 Статистика проксі"))
async def menu_proxy_stats(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    profiles = get_profiles()
    if not profiles:
        return await message.reply("❌ Профілі не знайдено")
    
    from .utils import get_proxy_info
    stats = {"with_proxy": 0, "without_proxy": 0, "total": len(profiles)}
    
    response = "📊 Статистика проксі:\n\n"
    
    for profile in profiles:
        proxy_info = get_proxy_info(profile["name"])
        if proxy_info:
            stats["with_proxy"] += 1
            response += f"🌐 {profile['name']}: {proxy_info.get('host', 'Unknown')}\n"
        else:
            stats["without_proxy"] += 1
            response += f"⚠️ {profile['name']}: Без проксі\n"
    
    response += f"\n📈 Загалом: {stats['total']}\n"
    response += f"✅ З проксі: {stats['with_proxy']}\n"
    response += f"❌ Без проксі: {stats['without_proxy']}"
    
    await message.reply(response)

@dp.message(F.text.contains("Створити профілі"))
async def cmd_create_multiple_profiles(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    await message.reply("🔄 Введіть кількість профілів для створення (наприклад: 5)\n\n"
                       "Профілі будуть створені з:\n"
                       "• Рандомними user-agent'ами\n"
                       "• Username: @user1, @user2, @user3...\n"
                       "• Proxy: http://user:pass@ip:port (можна змінити пізніше)")

@dp.message(lambda message: message.text.isdigit() and int(message.text) > 0 and int(message.text) <= 50, StateFilter(None))
async def process_profile_count(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    
    count = int(message.text)
    
    if count > 50:
        await message.reply("❌ Максимальна кількість профілів: 50")
        return
    
    status_msg = await message.reply(f"🔄 Створюю {count} профілів...")
    
    try:
        from .utils import create_multiple_profiles
        created_profiles = create_multiple_profiles(count)
        
        if created_profiles:
            response = f"✅ Створено {len(created_profiles)} профілів:\n\n"
            for profile in created_profiles:
                response += f"📁 {profile}\n"
            
            response += f"\n🖥 Натисніть 'Відкрити браузери' для авторизації!"
            await status_msg.edit_text(response)
        else:
            await status_msg.edit_text("❌ Помилка створення профілів")
            
    except Exception as e:
        await status_msg.edit_text(f"❌ Помилка: {str(e)}")

@dp.callback_query(F.data.startswith("delete_task_"))
async def delete_task_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    task_id = int(callback.data.replace("delete_task_", ""))
    with open("tasks/tasks.json", "r", encoding="utf-8") as f:
        tasks = json.load(f)
    new_tasks = [t for t in tasks["tasks"] if t["task_id"] != task_id]
    tasks["tasks"] = new_tasks
    with open("tasks/tasks.json", "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)
    await callback.answer(f"🗑 Таск {task_id} видалено!", show_alert=True)
    await callback.message.edit_text("Таск видалено. Оновіть Tasks для перегляду.")

@dp.callback_query(F.data == "clear_all_tasks")
async def clear_all_tasks_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    # Підтвердження
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Так, очистити все", callback_data="confirm_clear_all_tasks")],
        [InlineKeyboardButton(text="❌ Скасувати", callback_data="cancel_clear_all_tasks")]
    ])
    await callback.message.edit_text("Ви впевнені, що хочете видалити всі таски?", reply_markup=keyboard)

@dp.callback_query(F.data == "confirm_clear_all_tasks")
async def confirm_clear_all_tasks_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    with open("tasks/tasks.json", "w", encoding="utf-8") as f:
        json.dump({"tasks": []}, f, indent=2, ensure_ascii=False)
    await callback.answer("🧹 Всі таски очищено!", show_alert=True)
    await callback.message.edit_text("Всі таски очищено.")

@dp.callback_query(F.data == "cancel_clear_all_tasks")
async def cancel_clear_all_tasks_callback(callback: types.CallbackQuery):
    await callback.message.edit_text("Очищення скасовано.")

@dp.callback_query(F.data.startswith("task_info_"))
async def task_info_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    task_id = int(callback.data.replace("task_info_", ""))
    with open("tasks/tasks.json", "r", encoding="utf-8") as f:
        tasks = json.load(f)
    task = next((t for t in tasks["tasks"] if t["task_id"] == task_id), None)
    if not task:
        return await callback.answer("Таск не знайдено!", show_alert=True)
    info = f"ℹ️ Task ID: {task['task_id']}\nType: {task['type']}\nTarget: {task['target_url']}\nStatus: {task['status']}"
    if "comments" in task:
        info += f"\nComments: {task['comments']}"
    if "priority" in task:
        info += f"\nPriority: {task['priority']}"
    await callback.answer(info, show_alert=True)

async def start_bot(worker):
    print("Starting bot...")
    global twitter_worker
    twitter_worker = worker
    dp.bot = bot
    
    try:
        print(f"Bot username: {(await bot.me()).username}")
        print("Starting polling...")
        await dp.start_polling(bot)
    except Exception as e:
        print(f"Error starting bot: {e}")
    finally:
        print("Bot stopped")

@dp.message(Command("addadmin"))
async def cmd_addadmin(message: types.Message):
    if message.from_user.id != OWNER_ID:
        return await message.reply("Access denied.")
    args = message.text.split()
    if len(args) != 2 or not args[1].isdigit():
        return await message.reply("Usage: /addadmin <user_id>")
    uid = int(args[1])
    if add_admin(uid):
        await message.reply(f"✅ User {uid} added to admins!")
    else:
        await message.reply(f"User {uid} is already admin.")

@dp.message(Command("removeadmin"))
async def cmd_removeadmin(message: types.Message):
    if message.from_user.id != OWNER_ID:
        return await message.reply("Access denied.")
    args = message.text.split()
    if len(args) != 2 or not args[1].isdigit():
        return await message.reply("Usage: /removeadmin <user_id>")
    uid = int(args[1])
    if remove_admin(uid):
        await message.reply(f"✅ User {uid} removed from admins!")
    else:
        await message.reply(f"User {uid} is not admin.")

@dp.message(Command("admins"))
async def cmd_admins(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    admins = get_admins()
    admins_list = '\n'.join(str(a) for a in admins)
    await message.reply(f"👑 Owner: {OWNER_ID}\n👥 Admins:\n{admins_list if admins_list else 'No other admins.'}")

@dp.message(F.text.contains("🎲 Управління рандомізатором"))
async def menu_randomizer_management(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    profiles = get_profiles()
    if not profiles:
        return await message.reply("❌ Профілі не знайдено")
    
    # Створюємо inline кнопки для кожного профілю
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    response = "🎲 Управління рандомізатором:\n\n"
    response += "Виберіть профіль для зміни налаштувань:\n\n"
    
    for profile in profiles:
        # Перевіряємо поточний статус рандомізатора
        config_path = os.path.join("profiles", profile["name"], "config.json")
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
            randomizer_enabled = config.get("randomizer_enabled", True)
            status_emoji = "✅" if randomizer_enabled else "❌"
            status_text = "Увімкнено" if randomizer_enabled else "Вимкнено"
        except:
            status_emoji = "❓"
            status_text = "Помилка"
        
        response += f"{status_emoji} {profile['name']}: {status_text}\n"
        
        # Додаємо кнопки для кожного профілю
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"{status_emoji} {profile['name']}", 
                callback_data=f"toggle_randomizer_{profile['name']}"
            )
        ])
    
    # Додаємо масові дії
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="────────────", callback_data="noop")
    ])
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="✅ Увімкнути всі", callback_data="enable_all_randomizer"),
        InlineKeyboardButton(text="❌ Вимкнути всі", callback_data="disable_all_randomizer")
    ])
    # Кнопка для зміни відсотка
    from .utils import get_randomizer_percent
    percent = get_randomizer_percent()
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text=f"⚙️ Змінити % профілів (зараз: {percent}%)", callback_data="change_randomizer_percent")
    ])
    
    await message.reply(response, reply_markup=keyboard)

class RandomizerPercentState(StatesGroup):
    waiting_for_percent = State()

@dp.callback_query(F.data == "change_randomizer_percent")
async def change_randomizer_percent_callback(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    await callback.message.reply("Введіть новий відсоток профілів, які братимуть участь у рандомайзері (1-100):")
    await state.set_state(RandomizerPercentState.waiting_for_percent)

@dp.message(RandomizerPercentState.waiting_for_percent)
async def set_randomizer_percent_handler(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    try:
        percent = int(message.text.strip())
        if not (1 <= percent <= 100):
            raise ValueError
    except Exception:
        return await message.reply("❌ Введіть ціле число від 1 до 100!")
    from .utils import set_randomizer_percent
    set_randomizer_percent(percent)
    await message.reply(f"✅ Відсоток профілів для рандомайзера змінено на {percent}%!")
    await state.clear()
    # Оновлюємо меню
    await menu_randomizer_management(message)

@dp.callback_query(F.data.startswith("toggle_randomizer_"))
async def toggle_randomizer_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    profile_name = callback.data.replace("toggle_randomizer_", "")
    
    if toggle_profile_randomizer(profile_name):
        # Отримуємо новий статус
        config_path = os.path.join("profiles", profile_name, "config.json")
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
            randomizer_enabled = config.get("randomizer_enabled", True)
            status_emoji = "✅" if randomizer_enabled else "❌"
            status_text = "увімкнено" if randomizer_enabled else "вимкнено"
        except:
            status_emoji = "❓"
            status_text = "помилка"
        
        await callback.answer(f"{status_emoji} Рандомізатор для {profile_name} {status_text}!", show_alert=True)
        
        # Оновлюємо повідомлення
        await menu_randomizer_management(callback.message)
    else:
        await callback.answer("❌ Помилка зміни налаштувань!", show_alert=True)

@dp.callback_query(F.data == "enable_all_randomizer")
async def enable_all_randomizer_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    enabled_count = enable_all_profiles_randomizer()
    await callback.answer(f"✅ Рандомізатор увімкнено для {enabled_count} профілів!", show_alert=True)
    
    # Оновлюємо повідомлення
    await menu_randomizer_management(callback.message)

@dp.callback_query(F.data == "disable_all_randomizer")
async def disable_all_randomizer_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    disabled_count = disable_all_profiles_randomizer()
    await callback.answer(f"❌ Рандомізатор вимкнено для {disabled_count} профілів!", show_alert=True)
    
    # Оновлюємо повідомлення
    await menu_randomizer_management(callback.message)

@dp.message(F.text.contains("📊 Статистика рандомізатора"))
async def menu_randomizer_stats(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    from .utils import get_randomizer_stats, get_randomizer_enabled_profiles, get_randomizer_percent
    stats = get_randomizer_stats()
    enabled_profiles = get_randomizer_enabled_profiles()
    percent = get_randomizer_percent()
    response = "📊 Статистика рандомізатора:\n\n"
    response += f"📈 Всього профілів: {stats['total_profiles']}\n"
    response += f"✅ Увімкнено для рандомізатора: {stats['enabled_for_randomizer']}\n"
    response += f"❌ Вимкнено для рандомізатора: {stats['disabled_for_randomizer']}\n"
    response += f"⚙️ Відсоток для участі: {percent}%\n\n"
    if enabled_profiles:
        response += "🎲 Активні профілі для рандомізатора:\n"
        for profile in enabled_profiles:
            response += f"• {profile}\n"
    else:
        response += "⚠️ Жоден профіль не увімкнено для рандомізатора"
    await message.reply(response)

# === УПРАВЛІННЯ ВИДИМІСТЮ БРАУЗЕРА ===

def get_browser_visibility_status():
    """Отримує поточний стан видимості браузера"""
    try:
        with open("config.json", "r", encoding="utf-8") as f:
            config = json.load(f)
        return not config.get("headless", True)  # Якщо headless=False, то браузер видимий
    except Exception:
        return False

def set_browser_visibility(visible: bool):
    """Встановлює видимість браузера"""
    try:
        with open("config.json", "r", encoding="utf-8") as f:
            config = json.load(f)
        
        config["headless"] = not visible  # visible=True означає headless=False
        
        with open("config.json", "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return True
    except Exception as e:
        logging.getLogger('BrowserVisibility').error(f"Error setting browser visibility: {e}")
        return False

@dp.message(F.text.contains("👁️ Показати браузер") | F.text.contains("👁️ Браузер"))
async def cmd_show_browser(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    try:
        current_status = get_browser_visibility_status()
        
        if current_status:
            await message.reply("ℹ️ Браузер вже видимий!\n\n"
                               "👁️ Поточний режим: ВИДИМИЙ\n"
                               "💡 Всі нові сесії браузера будуть відкриватися з графічним інтерфейсом")
        else:
            success = set_browser_visibility(True)
            
            if success:
                await message.reply("✅ Браузер увімкнено!\n\n"
                                   "👁️ Новий режим: ВИДИМИЙ\n"
                                   "🔄 Зміни застосуються для нових сесій браузера\n"
                                   "💡 Тепер ви зможете бачити що відбувається в браузері")
            else:
                await message.reply("❌ Помилка при зміні налаштувань браузера!")
                
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.message(F.text.contains("🙈 Приховати браузер") | F.text.contains("🙈 Браузер"))
async def cmd_hide_browser(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    try:
        current_status = get_browser_visibility_status()
        
        if not current_status:
            await message.reply("ℹ️ Браузер вже прихований!\n\n"
                               "🙈 Поточний режим: HEADLESS\n"
                               "💡 Всі сесії браузера працюють у фоновому режимі")
        else:
            success = set_browser_visibility(False)
            
            if success:
                await message.reply("✅ Браузер приховано!\n\n"
                                   "🙈 Новий режим: HEADLESS\n"
                                   "🔄 Зміни застосуються для нових сесій браузера\n"
                                   "⚡ Тепер браузер працюватиме швидше у фоновому режимі")
            else:
                await message.reply("❌ Помилка при зміні налаштувань браузера!")
                
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.message(F.text.contains("браузер"))
async def cmd_browser_status(message: types.Message):
    """Показує поточний стан браузера при згадці слова 'браузер'"""
    if not is_admin(message.from_user.id):
        return
    
    # Тільки якщо повідомлення містить питання про стан
    if any(word in message.text.lower() for word in ["статус", "стан", "режим", "як", "що"]):
        try:
            current_status = get_browser_visibility_status()
            
            status_emoji = "👁️" if current_status else "🙈"
            status_text = "ВИДИМИЙ" if current_status else "HEADLESS"
            
            response = f"🖥️ **Стан браузера:**\n\n"
            response += f"{status_emoji} Режим: **{status_text}**\n"
            
            if current_status:
                response += "✨ Браузер відкривається з графічним інтерфейсом\n"
                response += "👀 Ви можете спостерігати за всіма діями\n"
                response += "🐛 Зручно для налагодження\n"
                response += "⚠️ Може працювати повільніше"
            else:
                response += "⚡ Браузер працює у фоновому режимі\n"
                response += "🚀 Максимальна швидкість роботи\n"
                response += "💻 Мінімальне споживання ресурсів\n"
                response += "🔒 Рекомендовано для продакшн"
            
            response += f"\n💡 Для зміни використовуйте кнопки:\n"
            response += f"👁️ Показати браузер / 🙈 Приховати браузер"
            
            await message.reply(response, parse_mode="Markdown")
            
        except Exception as e:
            await message.reply(f"❌ Помилка отримання статусу: {str(e)}")

@dp.callback_query(F.data == "toggle_browser_visibility")
async def toggle_browser_visibility_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    try:
        current_status = get_browser_visibility_status()
        new_status = not current_status  # Перемикаємо
        
        success = set_browser_visibility(new_status)
        
        if success:
            new_emoji = "👁️" if new_status else "🙈"
            new_mode = "ВИДИМИЙ" if new_status else "HEADLESS"
            
            await callback.answer(
                f"{new_emoji} Браузер тепер: {new_mode}!\n"
                f"Зміни застосуються для нових сесій.",
                show_alert=True
            )
            
            # Оновлюємо повідомлення з новою статистикою
            from .utils import get_task_stats
            stats = get_task_stats()
            profiles = get_profiles()
            
            response = "📊 Statistics:\n\n"
            response += f"📋 Tasks:\n"
            response += f"  Total: {stats['total']}\n"
            response += f"  Pending: {stats['pending']}\n"
            response += f"  Completed: {stats['completed']}\n"
            response += f"  Failed: {stats['failed']}\n\n"
            response += f"👥 Profiles:\n"
            response += f"  Total: {len(profiles)}\n"
            response += f"  Active: {len([p for p in profiles if p['active']])}\n\n"
            response += f"🖥️ Browser Mode:\n"
            response += f"  {new_emoji} Current: {new_mode}\n"
            
            # Оновлюємо кнопку
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="👁️ Показати браузер" if not new_status else "🙈 Приховати браузер",
                        callback_data="toggle_browser_visibility"
                    )
                ]
            ])
            
            await callback.message.edit_text(response, reply_markup=keyboard)
            
        else:
            await callback.answer("❌ Помилка при зміні налаштувань!", show_alert=True)
            
    except Exception as e:
        await callback.answer(f"❌ Помилка: {str(e)}", show_alert=True)

@dp.message(F.text.contains("🧹 Очистити browser data"))
async def cmd_cleanup_browser_data(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    try:
        # Показуємо інформацію про дані браузера
        profiles_dir = "profiles"
        
        if not os.path.exists(profiles_dir):
            await message.reply("❌ Папка profiles не існує")
            return
        
        profiles_with_data = []
        total_size = 0
        
        for item in os.listdir(profiles_dir):
            if item.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, item)):
                profile_path = os.path.join(profiles_dir, item)
                browser_data_path = os.path.join(profile_path, "browser_data")
                
                if os.path.exists(browser_data_path):
                    try:
                        # Простий розрахунок розміру
                        size = sum(
                            os.path.getsize(os.path.join(dirpath, filename))
                            for dirpath, dirnames, filenames in os.walk(browser_data_path)
                            for filename in filenames
                        )
                        total_size += size
                        profiles_with_data.append(item)
                    except:
                        profiles_with_data.append(item)
        
        total_size_mb = total_size / (1024 * 1024)
        
        response = "🧹 **Дані браузера:**\n\n"
        response += f"📊 Профілів з даними: {len(profiles_with_data)}\n"
        response += f"💾 Приблизний розмір: {total_size_mb:.1f} MB\n\n"
        
        if profiles_with_data:
            response += "📁 Профілі з даними:\n"
            for profile in profiles_with_data[:10]:  # Показуємо перші 10
                response += f"• {profile}\n"
            
            if len(profiles_with_data) > 10:
                response += f"... та ще {len(profiles_with_data) - 10} профілів\n"
        
        response += "\n⚠️ **Увага!** Очищення видалить:\n"
        response += "• Всі збережені сесії браузера\n"
        response += "• Історію, кукі, автозаповнення\n"
        response += "• Налаштування браузера\n\n"
        response += "✅ Після очищення будуть створені нові чисті профілі"
        
        # Додаємо inline кнопки для дій
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🧹 Очистити ВСЕ",
                    callback_data="cleanup_all_browser_data"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🎯 Очистити вибрано",
                    callback_data="cleanup_selective_browser_data"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Скасувати",
                    callback_data="cancel_cleanup"
                )
            ]
        ])
        
        await message.reply(response, reply_markup=keyboard, parse_mode="Markdown")
        
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.callback_query(F.data == "cleanup_all_browser_data")
async def cleanup_all_browser_data_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    try:
        import shutil
        
        profiles_dir = "profiles"
        cleaned_count = 0
        
        for item in os.listdir(profiles_dir):
            if item.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, item)):
                profile_path = os.path.join(profiles_dir, item)
                browser_data_path = os.path.join(profile_path, "browser_data")
                
                if os.path.exists(browser_data_path):
                    try:
                        shutil.rmtree(browser_data_path)
                        cleaned_count += 1
                    except Exception as e:
                        logging.getLogger('BrowserCleanup').error(f"Error cleaning {item}: {e}")
        
        await callback.answer(
            f"✅ Очищено {cleaned_count} профілів!\n"
            "Нові чисті профілі будуть створені при запуску.",
            show_alert=True
        )
        
        # Оновлюємо повідомлення
        response = f"🧹 **Очищення завершено!**\n\n"
        response += f"✅ Очищено профілів: {cleaned_count}\n"
        response += f"💡 При наступному запуску браузерів будуть створені нові чисті профілі\n"
        response += f"🔄 Всі налаштування, сесії та дані браузера скинуті"
        
        await callback.message.edit_text(response, parse_mode="Markdown")
        
    except Exception as e:
        await callback.answer(f"❌ Помилка: {str(e)}", show_alert=True)

@dp.callback_query(F.data == "cancel_cleanup")
async def cancel_cleanup_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    await callback.answer("❌ Очищення скасовано", show_alert=True)
    await callback.message.edit_text("❌ Очищення browser data скасовано")

@dp.message(F.text.contains("🔍 Device Fingerprints"))
async def cmd_device_fingerprints(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Access denied.")
    
    try:
        from core.anti_detection import DeviceFingerprintManager
        
        profiles_dir = "profiles"
        
        if not os.path.exists(profiles_dir):
            await message.reply("❌ Папка profiles не існує")
            return
        
        fingerprints_info = []
        
        for item in os.listdir(profiles_dir):
            if item.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, item)):
                profile_path = os.path.join(profiles_dir, item)
                
                try:
                    # Створюємо fingerprint manager для профілю
                    dfm = DeviceFingerprintManager(profile_path)
                    fingerprint = dfm.get_fingerprint()
                    
                    if fingerprint:
                        info = {
                            "profile": item,
                            "device_id": fingerprint["device_id"][:8] + "...",
                            "platform": fingerprint["hardware"]["platform"],
                            "screen": f"{fingerprint['browser']['screen_width']}x{fingerprint['browser']['screen_height']}",
                            "language": fingerprint["language"]["language"],
                            "timezone": fingerprint["timezone"]["timezone"],
                            "created": fingerprint["created_at"][:10]  # Тільки дата
                        }
                        fingerprints_info.append(info)
                        
                except Exception as e:
                    fingerprints_info.append({
                        "profile": item,
                        "error": str(e)[:50] + "..." if len(str(e)) > 50 else str(e)
                    })
        
        if not fingerprints_info:
            await message.reply("❌ Профілі з device fingerprints не знайдені")
            return
        
        # Формуємо відповідь
        response = "🔍 **Device Fingerprints:**\n\n"
        
        for info in fingerprints_info[:10]:  # Показуємо перші 10
            if "error" in info:
                response += f"❌ **{info['profile']}**: {info['error']}\n\n"
            else:
                response += f"🤖 **{info['profile']}**\n"
                response += f"   🆔 ID: `{info['device_id']}`\n"
                response += f"   💻 Platform: {info['platform']}\n"
                response += f"   📱 Screen: {info['screen']}\n"
                response += f"   🌍 Language: {info['language']}\n"
                response += f"   🕐 Timezone: {info['timezone']}\n"
                response += f"   📅 Created: {info['created']}\n\n"
        
        if len(fingerprints_info) > 10:
            response += f"... та ще {len(fingerprints_info) - 10} профілів\n\n"
        
        response += "💡 **Кожен профіль має унікальний device fingerprint**\n"
        response += "🔒 Включає: Canvas, WebGL, Audio, Hardware fingerprints\n"
        response += "🍪 Рандомні кукі та browser state\n"
        response += "🎯 Повна імітація нового пристрою"
        
        # Додаємо inline кнопки
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔄 Регенерувати всі",
                    callback_data="regenerate_all_fingerprints"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🎯 Регенерувати вибрані",
                    callback_data="regenerate_selective_fingerprints"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📊 Детальна статистика",
                    callback_data="detailed_fingerprint_stats"
                )
            ]
        ])
        
        await message.reply(response, reply_markup=keyboard, parse_mode="Markdown")
        
    except Exception as e:
        await message.reply(f"❌ Помилка: {str(e)}")

@dp.callback_query(F.data == "regenerate_all_fingerprints")
async def regenerate_all_fingerprints_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    try:
        profiles_dir = "profiles"
        regenerated_count = 0
        
        for item in os.listdir(profiles_dir):
            if item.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, item)):
                profile_path = os.path.join(profiles_dir, item)
                fingerprint_file = os.path.join(profile_path, "device_fingerprint.json")
                
                # Видаляємо старий fingerprint файл
                if os.path.exists(fingerprint_file):
                    try:
                        os.remove(fingerprint_file)
                        regenerated_count += 1
                    except Exception as e:
                        logging.getLogger('FingerprintRegen').error(f"Error removing {item}: {e}")
        
        await callback.answer(
            f"✅ Регенеровано {regenerated_count} fingerprints!\n"
            "Нові fingerprints будуть створені при запуску профілів.",
            show_alert=True
        )
        
        # Оновлюємо повідомлення
        response = f"🔄 **Регенерація завершена!**\n\n"
        response += f"✅ Регенеровано fingerprints: {regenerated_count}\n"
        response += f"💡 При наступному запуску будуть створені нові унікальні fingerprints\n"
        response += f"🔒 Кожен профіль матиме повністю новий device identity"
        
        await callback.message.edit_text(response, parse_mode="Markdown")
        
    except Exception as e:
        await callback.answer(f"❌ Помилка: {str(e)}", show_alert=True)

@dp.callback_query(F.data == "detailed_fingerprint_stats")
async def detailed_fingerprint_stats_callback(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("Access denied.")
    
    try:
        from core.anti_detection import DeviceFingerprintManager
        
        profiles_dir = "profiles"
        platforms = {}
        languages = {}
        timezones = {}
        total_profiles = 0
        
        for item in os.listdir(profiles_dir):
            if item.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, item)):
                profile_path = os.path.join(profiles_dir, item)
                
                try:
                    dfm = DeviceFingerprintManager(profile_path)
                    fingerprint = dfm.get_fingerprint()
                    
                    if fingerprint:
                        total_profiles += 1
                        
                        # Збираємо статистику
                        platform = fingerprint["hardware"]["platform"]
                        platforms[platform] = platforms.get(platform, 0) + 1
                        
                        language = fingerprint["language"]["language"]
                        languages[language] = languages.get(language, 0) + 1
                        
                        timezone = fingerprint["timezone"]["timezone"]
                        timezones[timezone] = timezones.get(timezone, 0) + 1
                        
                except Exception:
                    pass
        
        response = f"📊 **Детальна статистика fingerprints**\n\n"
        response += f"📁 Всього профілів: {total_profiles}\n\n"
        
        # Статистика платформ
        response += "💻 **Платформи:**\n"
        for platform, count in sorted(platforms.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / total_profiles * 100) if total_profiles > 0 else 0
            response += f"   • {platform}: {count} ({percentage:.1f}%)\n"
        
        response += "\n🌍 **Мови:**\n"
        for lang, count in sorted(languages.items(), key=lambda x: x[1], reverse=True)[:5]:
            percentage = (count / total_profiles * 100) if total_profiles > 0 else 0
            response += f"   • {lang}: {count} ({percentage:.1f}%)\n"
        
        response += "\n🕐 **Часові зони:**\n"
        for tz, count in sorted(timezones.items(), key=lambda x: x[1], reverse=True)[:5]:
            percentage = (count / total_profiles * 100) if total_profiles > 0 else 0
            response += f"   • {tz}: {count} ({percentage:.1f}%)\n"
        
        response += f"\n🔒 **Унікальність:**\n"
        response += f"   • Кожен профіль має унікальний Canvas fingerprint\n"
        response += f"   • Кожен профіль має унікальний WebGL fingerprint\n"
        response += f"   • Кожен профіль має унікальний Audio fingerprint\n"
        response += f"   • Рандомні hardware характеристики\n"
        response += f"   • Унікальні кукі та browser state"
        
        await callback.message.edit_text(response, parse_mode="Markdown")
        
    except Exception as e:
        await callback.answer(f"❌ Помилка: {str(e)}", show_alert=True)
