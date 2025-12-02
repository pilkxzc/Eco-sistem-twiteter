import json
import os
import random
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
import importlib.util
import datetime
import time

# Динамічно імпортуємо TwitterAPI
spec = importlib.util.spec_from_file_location("twitter_api", os.path.join(os.path.dirname(__file__), "..", "core", "twitter_api.py"))
twitter_api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(twitter_api)
TwitterAPI = twitter_api.TwitterAPI

# Додаємо імпорт функції для відсотка
import importlib.util
spec_utils = importlib.util.spec_from_file_location("utils", os.path.join(os.path.dirname(__file__), "utils.py"))
utils = importlib.util.module_from_spec(spec_utils)
spec_utils.loader.exec_module(utils)

with open("config.json", "r") as f:
    config = json.load(f)

bot = Bot(token=config["randomizer_telegram_token"])
dp = Dispatcher()

COOLDOWN_FILE = "randomizer_cooldown.json"
COOLDOWN_SECONDS = 3600  # 1 година

def load_cooldown():
    if not os.path.exists(COOLDOWN_FILE):
        return {}
    with open(COOLDOWN_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except Exception:
            return {}

def save_cooldown(data):
    with open(COOLDOWN_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def get_active_profiles():
    profiles = []
    profiles_dir = "profiles"
    if not os.path.exists(profiles_dir):
        return profiles
    for prof_dir in os.listdir(profiles_dir):
        if not prof_dir.startswith("prof_"):
            continue
        config_path = os.path.join(profiles_dir, prof_dir, "config.json")
        if os.path.exists(config_path):
            try:
                with open(config_path, "r") as f:
                    prof_conf = json.load(f)
                    # Перевіряємо чи профіль активний І увімкнений для рандомізатора
                    if prof_conf.get("active", False) and prof_conf.get("randomizer_enabled", True):
                        profiles.append(prof_dir)
            except Exception:
                continue
    return profiles

def log_action(profile, action, result, url, error=None):
    with open("randomizer_log.txt", "a", encoding="utf-8") as f:
        time = datetime.datetime.now().isoformat()
        line = f"[{time}] {profile}: {action.upper()} -> {result} | {url}"
        if error:
            line += f" | ERROR: {error}"
        f.write(line + "\n")

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.reply("Send me a tweet or profile link, and I'll maybe like or follow it from a random account!")

@dp.message()
async def handle_link(message: Message):
    text = message.text.strip()
    # Remove leading @ and spaces
    while text.startswith('@') or text.startswith(' '):
        text = text[1:]
    # Simple URL check
    if not (text.startswith("http://") or text.startswith("https://")):
        await message.reply("Please send a valid Twitter/X link.")
        return
    profiles = get_active_profiles()
    if not profiles:
        await message.reply("❌ No active profiles available!")
        return
    # Враховуємо відсоток профілів для randomizer
    percent = utils.get_randomizer_percent()
    if percent < 100:
        k = max(1, int(len(profiles) * percent / 100))
        profiles = random.sample(profiles, k)
    # Попередньо визначаємо дії для кожного профілю (з урахуванням cooldown)
    actions = []
    like_count = 0
    visit_count = 0
    follow_count = 0
    cooldown_data = load_cooldown()
    now = int(time.time())
    url_key = text.split('?')[0]
    cooldown_results = []
    for profile_name in profiles:
        cooldown_key = f"{profile_name}|{url_key}"
        last_time = cooldown_data.get(cooldown_key, 0)
        if now - last_time < COOLDOWN_SECONDS:
            mins = int((COOLDOWN_SECONDS - (now - last_time)) / 60)
            cooldown_results.append(f"⏳ Дія для {profile_name} пропущена (cooldown {mins} хв)")
            continue
        r = random.random()
        if "/status/" in text:
            if r < 0.4:
                actions.append((profile_name, "like"))
                like_count += 1
            else:
                actions.append((profile_name, "visit"))
                visit_count += 1
        else:
            if r < 0.05:
                actions.append((profile_name, "follow"))
                follow_count += 1
            else:
                actions.append((profile_name, "visit"))
                visit_count += 1
    summary = f"Буде виконано:\n❤️ Лайків: {like_count}\n👁️ Переглядів: {visit_count}\n👥 Підписок: {follow_count}"
    await message.reply(summary)
    # Далі виконуємо дії
    results = cooldown_results[:]
    for profile_name, action in actions:
        profile_path = os.path.join("profiles", profile_name)
        api = TwitterAPI(profile_path)
        try:
            await api.init_browser()
            if action == "like":
                result = await api.like_tweet(text)
            elif action == "follow":
                result = await api.follow_user(text)
            elif action == "visit":
                result = await api.visit_profile(text)
            else:
                result = False
            await api.save_session()
            await api.close()
            if result:
                results.append(f"✅ {action.upper()} from {profile_name}")
                log_action(profile_name, action, "SUCCESS", text)
                cooldown_data[f"{profile_name}|{url_key}"] = int(time.time())
            else:
                results.append(f"❌ {action.upper()} failed from {profile_name}")
                log_action(profile_name, action, "FAIL", text)
        except Exception as e:
            results.append(f"❌ Error from {profile_name}: {e}")
            log_action(profile_name, action, "ERROR", text, error=str(e))
            try:
                await api.close()
            except:
                pass
    save_cooldown(cooldown_data)
    await message.reply("\n".join(results))

if __name__ == "__main__":
    print("Starting randomizer bot...")
    asyncio.run(dp.start_polling(bot)) 