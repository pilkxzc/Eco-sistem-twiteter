import asyncio
import json
import os
import logging
from datetime import datetime
from core.twitter_api import TwitterAPI
from telegram_bot.utils import update_task_status
import psutil

class TwitterWorker:
    def __init__(self):
        self.running = False
        self.active_task = None
        self._load_config()
        self._setup_logging()
        
    def _load_config(self):
        with open("config.json", "r") as f:
            self.config = json.load(f)
    
    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('TwitterWorker')
            
    def get_active_profiles(self):
        profiles = []
        profiles_dir = "profiles"
        
        # Create profiles directory if it doesn't exist
        if not os.path.exists(profiles_dir):
            os.makedirs(profiles_dir)
            self.logger.info(f"Created profiles directory: {profiles_dir}")
            return profiles
        
        for prof_dir in os.listdir(profiles_dir):
            if not prof_dir.startswith("prof_"):
                continue
                
            config_path = os.path.join(profiles_dir, prof_dir, "config.json")
            if os.path.exists(config_path):
                try:
                    with open(config_path, "r") as f:
                        config = json.load(f)
                        if config.get("active", False):
                            profiles.append(prof_dir)
                            self.logger.info(f"Found active profile: {prof_dir}")
                except Exception as e:
                    self.logger.error(f"Error loading profile {prof_dir}: {e}")
        
        return profiles
        
    async def execute_task(self, task, telegram_callback=None):
        self.logger.info(f"Executing task {task['task_id']}")
        profiles = self.get_active_profiles()
        if not profiles:
            self.logger.warning("No active profiles found")
            if telegram_callback:
                await telegram_callback("❌ Немає активних профілів")
            return False
        import random
        random.shuffle(profiles)
        semaphore = asyncio.Semaphore(1)  # Тільки 1 браузер одночасно
        results = []
        CHUNK_SIZE = 10  # Скільки профілів у одному повідомленні

        async def process_with_semaphore(profile_name, *args, **kwargs):
            async with semaphore:
                return await self._process_profile(profile_name, *args, **kwargs)

        async def send_progress_chunk(progress_chunk):
            if not progress_chunk:
                return
            msg = "\n".join(progress_chunk)
            if telegram_callback:
                await telegram_callback(msg)

        # --- ДЛЯ COMMENT TASK З КІЛЬКІСТЮ ---
        if task["type"] == "comment" and "comment_text" in task and "comment_count" in task:
            n = min(task["comment_count"], len(profiles))
            selected_profiles = profiles[:n]
            self.logger.info(f"Comment task: {n} profiles will comment: {selected_profiles}")
            if telegram_callback:
                await telegram_callback(f"💬 {n} акаунтів залишать коментар: {task['comment_text']}")
            successful = 0
            for i, profile_name in enumerate(selected_profiles):
                if not self.running:
                    self.logger.info("Task execution stopped")
                    if telegram_callback:
                        await telegram_callback("⏹ Виконання завдання зупинено")
                    break
                self.logger.info(f"Processing profile {i+1}/{n}: {profile_name}")
                # Надсилаємо лише одне повідомлення про поточний профіль
                if telegram_callback:
                    await telegram_callback(f"📋 Профіль {i+1}/{n}: {profile_name}")
                try:
                    result = await process_with_semaphore(profile_name, task, telegram_callback, comment_text=task["comment_text"])
                    if result:
                        successful += 1
                except Exception as e:
                    self.logger.error(f"Error processing profile {profile_name}: {str(e)}")
                    self._log_result(profile_name, task, False, str(e))
                    if telegram_callback:
                        await telegram_callback(f"❌ Помилка обробки {profile_name}: {str(e)}")
            final_message = f"🎉 Завдання {task['task_id']} завершено: {successful}/{n} успішно"
            self.logger.info(f"Task {task['task_id']} completed: {successful}/{n} successful")
            if telegram_callback:
                await telegram_callback(final_message)
            kill_extra_chromium_processes()
            return successful > 0
        # --- ДЛЯ LIKE TASK ---
        if task["type"] == "like":
            n = len(profiles)
            selected_profiles = profiles  # всі активні
            self.logger.info(f"Like task: {n} profiles will like: {selected_profiles}")
            if telegram_callback:
                await telegram_callback(f"❤️ {n} акаунтів поставлять лайк")
            successful = 0
            for i, profile_name in enumerate(selected_profiles):
                if not self.running:
                    self.logger.info("Task execution stopped")
                    if telegram_callback:
                        await telegram_callback("⏹ Виконання завдання зупинено")
                    break
                self.logger.info(f"Processing profile {i+1}/{n}: {profile_name}")
                # Надсилаємо лише одне повідомлення про поточний профіль
                if telegram_callback:
                    await telegram_callback(f"📋 Профіль {i+1}/{n}: {profile_name}")
                try:
                    result = await process_with_semaphore(profile_name, task, telegram_callback)
                    if result:
                        successful += 1
                except Exception as e:
                    self.logger.error(f"Error processing profile {profile_name}: {str(e)}")
                    self._log_result(profile_name, task, False, str(e))
                    if telegram_callback:
                        await telegram_callback(f"❌ Помилка обробки {profile_name}: {str(e)}")
            final_message = f"🎉 Завдання {task['task_id']} завершено: {successful}/{n} успішно"
            self.logger.info(f"Task {task['task_id']} completed: {successful}/{n} successful")
            if telegram_callback:
                await telegram_callback(final_message)
            kill_extra_chromium_processes()
            return successful > 0
        # --- СТАРА ЛОГІКА ДЛЯ ІНШИХ ТАСКІВ ---
        self.logger.info(f"Executing task with {len(profiles)} profiles in random order: {profiles}")
        if telegram_callback:
            await telegram_callback(f"🚀 Починаю виконання завдання {task['task_id']} ({task['type']})\n📊 Профілі в рандомному порядку: {', '.join(profiles)}")
        total = len(profiles)
        successful = 0
        for i, profile_name in enumerate(profiles):
            if not self.running:
                self.logger.info("Task execution stopped")
                if telegram_callback:
                    await telegram_callback("⏹ Виконання завдання зупинено")
                break
            self.logger.info(f"Processing profile {i+1}/{total}: {profile_name}")
            # Надсилаємо лише одне повідомлення про поточний профіль
            if telegram_callback:
                await telegram_callback(f"📋 Профіль {i+1}/{total}: {profile_name}")
            try:
                if task["type"] == "comment" and "comments" in task:
                    comment_idx = i % len(task["comments"])
                    comment_text = task["comments"][comment_idx]
                    result = await process_with_semaphore(profile_name, task, telegram_callback, comment_text=comment_text)
                else:
                    result = await process_with_semaphore(profile_name, task, telegram_callback)
                if result:
                    successful += 1
            except Exception as e:
                self.logger.error(f"Error processing profile {profile_name}: {str(e)}")
                self._log_result(profile_name, task, False, str(e))
                if telegram_callback:
                    await telegram_callback(f"❌ Помилка обробки {profile_name}: {str(e)}")
        final_message = f"🎉 Завдання {task['task_id']} завершено: {successful}/{total} успішно"
        self.logger.info(f"Task {task['task_id']} completed: {successful}/{total} successful")
        if telegram_callback:
            await telegram_callback(final_message)
        kill_extra_chromium_processes()
        return successful > 0

    async def _process_profile(self, profile_name, task, telegram_callback=None, comment_text=None):
        self.logger.info(f"Processing task {task['task_id']} with profile {profile_name}")
        profile_path = os.path.join("profiles", profile_name)
        api = TwitterAPI(profile_path)
        try:
            await api.init_browser()
            self.logger.info(f"Browser initialized for profile {profile_name}")
            if telegram_callback:
                await telegram_callback(f"🖥 Відкриваю браузер для {profile_name}...")
            result = False
            if task["type"] == "like":
                result = await api.like_tweet(task["target_url"])
            elif task["type"] == "follow":
                result = await api.follow_user(task["target_url"])
            elif task["type"] == "retweet":
                result = await api.retweet(task["target_url"])
            elif task["type"] == "visit":
                result = await api.visit_profile(task["target_url"])
            elif task["type"] == "comment" and comment_text:
                result = await api.comment_tweet(task["target_url"], comment_text)
            elif task["type"] == "subscribe_topic":
                result = await api.subscribe_to_topic(task["target_url"])
            elif task["type"] == "subscribe_space":
                result = await api.subscribe_to_space(task["target_url"])
            else:
                self.logger.error(f"Unknown task type: {task['type']}")
                return False
            if result:
                await api.save_session()
            self._log_result(profile_name, task, result)
            if telegram_callback:
                emoji = "✅" if result else "❌"
                status = "успішно" if result else "не вдалося"
                await telegram_callback(f"{emoji} {profile_name}: {task['type']} {status}")
            return result
        except Exception as e:
            self.logger.error(f"Error processing {profile_name}: {str(e)}")
            self._log_result(profile_name, task, False, str(e))
            if telegram_callback:
                await telegram_callback(f"❌ {profile_name}: помилка - {str(e)}")
            return False
        finally:
            try:
                await api.close()
                self.logger.info(f"Browser closed for profile {profile_name}")
                if telegram_callback:
                    await telegram_callback(f"🔒 Закриваю браузер для {profile_name}")
            except Exception as e:
                self.logger.error(f"Error closing browser for {profile_name}: {e}")
            # --- Додаю: після кожного профілю закриваємо всі зайві Chromium ---
            try:
                kill_extra_chromium_processes()
            except Exception as e:
                self.logger.warning(f"Could not kill extra Chromium processes: {e}")
            
    def _log_result(self, profile_name, task, success, error=None):
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "task_id": task["task_id"],
            "type": task["type"],
            "target_url": task["target_url"],
            "success": success
        }
        
        if error:
            log_entry["error"] = error
            
        profile_dir = os.path.join("profiles", profile_name)
        if not os.path.exists(profile_dir):
            os.makedirs(profile_dir)
            
        log_path = os.path.join(profile_dir, "log.json")
        
        try:
            with open(log_path, "r") as f:
                logs = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            logs = {"logs": [], "stats": {"total_tasks": 0, "successful": 0, "failed": 0}}
            
        logs["logs"].append(log_entry)
        
        # Update statistics
        logs["stats"]["total_tasks"] += 1
        if success:
            logs["stats"]["successful"] += 1
        else:
            logs["stats"]["failed"] += 1
        
        with open(log_path, "w") as f:
            json.dump(logs, f, indent=2)
            
        self.logger.info(f"Logged result for profile {profile_name}: {success}")
            
    async def start_task(self, task_id, telegram_callback=None):
        if self.running:
            self.logger.warning("Task already running")
            return False
            
        try:
            with open("tasks/tasks.json", "r") as f:
                tasks = json.load(f)
        except FileNotFoundError:
            self.logger.error("Tasks file not found")
            return False
            
        task = next((t for t in tasks["tasks"] if t["task_id"] == task_id), None)
        if not task:
            self.logger.error(f"Task {task_id} not found")
            return False
            
        if task["status"] != "pending":
            self.logger.warning(f"Task {task_id} is not pending (status: {task['status']})")
            return False
            
        self.running = True
        self.active_task = task
        self.logger.info(f"Starting task {task_id}")
        
        try:
            # Update task status to running
            update_task_status(task_id, "running")
            
            # Створюємо callback для Telegram повідомлень
            async def telegram_message(message):
                if telegram_callback:
                    await telegram_callback(message)
            
            success = await self.execute_task(task, telegram_message)
            status = "completed" if success else "failed"
            update_task_status(task_id, status)
            self.logger.info(f"Task {task_id} {status}")
            return success
            
        except Exception as e:
            self.logger.error(f"Task {task_id} failed: {str(e)}")
            update_task_status(task_id, "failed")
            return False
        finally:
            self.running = False
            self.active_task = None
            
    def stop_task(self):
        if not self.running:
            self.logger.warning("No task running")
            return False
            
        self.running = False
        self.logger.info("Task stopped")
        if self.active_task:
            update_task_status(self.active_task["task_id"], "stopped")
        return True
        
    def get_status(self):
        return {
            "running": self.running,
            "active_task": self.active_task,
            "active_profiles": len(self.get_active_profiles())
        }

    async def open_browsers_for_profiles(self, url="https://twitter.com/login"):
        """
        Відкрити браузери для всіх активних профілів для ручної авторизації.
        """
        self.logger.info("Opening browsers for all active profiles for manual login...")
        profiles = self.get_active_profiles()
        if not profiles:
            self.logger.warning("No active profiles found")
            return False
        
        browser_instances = []
        
        async def open_browser(profile_name):
            profile_path = os.path.join("profiles", profile_name)
            api = TwitterAPI(profile_path)
            try:
                await api.init_browser()
                self.logger.info(f"Browser opened for profile {profile_name}")
                await api.page.goto(url)
                self.logger.info(f"Browser ready for profile {profile_name}. Close window manually when done.")
                browser_instances.append((profile_name, api))
            except Exception as e:
                self.logger.error(f"Error opening browser for {profile_name}: {e}")
        
        # Відкриваємо браузери паралельно
        tasks = [open_browser(profile) for profile in profiles]
        await asyncio.gather(*tasks)
        
        if not browser_instances:
            self.logger.warning("No browsers were opened successfully")
            return False
        
        # Чекаємо, поки користувач закриє всі вікна
        self.logger.info(f"Opened {len(browser_instances)} browsers. Close them manually when done with login.")
        
        try:
            # Чекаємо, поки всі браузери будуть закриті
            while browser_instances:
                # Перевіряємо, які браузери ще відкриті
                still_open = []
                for profile_name, api in browser_instances:
                    try:
                        # Перевіряємо, чи браузер ще працює
                        if api.browser.is_connected():
                            still_open.append((profile_name, api))
                        else:
                            # Браузер закрито, зберігаємо сесію
                            await api.save_session()
                            self.logger.info(f"Browser closed for {profile_name}, session saved")
                    except Exception:
                        # Браузер закрито, зберігаємо сесію
                        try:
                            await api.save_session()
                            self.logger.info(f"Browser closed for {profile_name}, session saved")
                        except Exception as e:
                            self.logger.error(f"Error saving session for {profile_name}: {e}")
                
                browser_instances = still_open
                
                if browser_instances:
                    # Чекаємо 2 секунди перед наступною перевіркою
                    await asyncio.sleep(0.1)
                else:
                    break
                    
        except KeyboardInterrupt:
            self.logger.info("Interrupted by user")
        finally:
            # Закриваємо всі браузери, які ще відкриті
            for profile_name, api in browser_instances:
                try:
                    await api.save_session()
                    await api.close()
                    self.logger.info(f"Browser closed for {profile_name}, session saved")
                except Exception as e:
                    self.logger.error(f"Error closing browser for {profile_name}: {e}")
        
        self.logger.info("All browsers closed.")
        return True

def kill_extra_chromium_processes():
    """Залишає тільки 1 процес chromium/chrome, всі інші завершує."""
    # Збираємо всі процеси chromium/chrome
    chrome_names = ["chrome.exe", "chromium.exe", "msedge.exe"]
    chrome_procs = [p for p in psutil.process_iter(['pid', 'name']) if p.info['name'] and p.info['name'].lower() in chrome_names]
    # Якщо більше 1 — залишаємо найстаріший, решту kill
    if len(chrome_procs) > 1:
        chrome_procs.sort(key=lambda p: p.create_time())
        for proc in chrome_procs[1:]:
            try:
                proc.kill()
            except Exception:
                pass

async def check_profiles_auth():
    """
    Відкриває всі профілі по черзі, перевіряє чи вони авторизовані у Twitter.
    Якщо профіль не авторизований — виводить його назву у консоль.
    """
    import os
    profiles_dir = "profiles"
    if not os.path.exists(profiles_dir):
        print("profiles/ directory not found!")
        return
    profiles = [d for d in os.listdir(profiles_dir) if d.startswith("prof_") and os.path.isdir(os.path.join(profiles_dir, d))]
    if not profiles:
        print("No profiles found!")
        return
    for i, profile_name in enumerate(sorted(profiles)):
        profile_path = os.path.join(profiles_dir, profile_name)
        print(f"[{i+1}/{len(profiles)}] Checking {profile_name}...")
        api = TwitterAPI(profile_path)
        try:
            await api.init_browser()
            is_auth = await api.check_auth_status()
            await api.close()
            if not is_auth:
                print(f"❌ NOT AUTHORIZED: {profile_name}")
        except Exception as e:
            print(f"❌ ERROR with {profile_name}: {e}")
        finally:
            try:
                await api.close()
            except:
                pass
    print("Done.")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "check_auth":
        asyncio.run(check_profiles_auth())
