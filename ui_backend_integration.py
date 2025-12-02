#!/usr/bin/env python3
"""
🔗 UI Backend Integration - Інтеграція UI з існуючим backend
"""

import asyncio
import json
import os
import random
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

# Імпорти backend компонентів
from core.worker import TwitterWorker
from core.proxy_manager import ProxyManager
from core.anti_detection import DeviceFingerprintManager, AntiDetectionManager
from core.undetected_browser import UndetectedBrowserManager
from telegram_bot.utils import (
    get_profiles, add_profile, save_task, get_next_task_id,
    get_admins, add_admin, remove_admin,
    get_randomizer_enabled_profiles, toggle_profile_randomizer
)

class UIBackendBridge:
    """Міст між UI та backend логікою"""
    
    def __init__(self, ui_app=None):
        self.ui_app = ui_app
        self.logger = logging.getLogger('UIBackend')
        
        # Backend компоненти
        self.twitter_worker = TwitterWorker()
        
        # Ініціалізуємо proxy manager з конфігурацією
        try:
            from core.proxy_manager import get_proxy_manager
            self.proxy_manager = get_proxy_manager()
        except Exception as e:
            self.logger.warning(f"Could not initialize proxy manager: {e}")
            self.proxy_manager = None
            
        self.anti_detection = AntiDetectionManager()
        
        # Стан системи
        self.running_tasks = {}
        self.browser_instances = {}
        self.proxy_stats = {}
        
        # Завантажуємо конфігурацію
        self.config = self._load_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """Завантажує конфігурацію"""
        try:
            with open("config.json", 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.warning("Config file not found, using defaults")
            return {}
        except Exception as e:
            self.logger.error(f"Error loading config: {e}")
            return {}
    
    # === ПРОФІЛІ ===
    
    def get_profiles_data(self) -> List[Dict[str, Any]]:
        """Отримує детальну інформацію про всі профілі"""
        profiles_data = []
        profiles = get_profiles()
        
        for profile in profiles:
            # get_profiles() повертає список словників з ключем 'name'
            profile_name = profile.get('name') if isinstance(profile, dict) else str(profile)
            profile_data = self._get_profile_info(profile_name)
            profiles_data.append(profile_data)
            
        return profiles_data
    
    def _get_profile_info(self, profile_name: str) -> Dict[str, Any]:
        """Отримує інформацію про конкретний профіль"""
        # Додаємо префікс prof_ якщо його немає  
        if not profile_name.startswith("prof_"):
            profile_name = f"prof_{profile_name}"
            
        profile_path = os.path.join("profiles", profile_name)
        
        # Базова інформація
        info = {
            "name": profile_name,
            "path": profile_path,
            "enabled": False,
            "authorized": False,
            "proxy": None,
            "last_activity": None,
            "tasks_count": 0,
            "browser_open": False,
            "fingerprint_generated": False
        }
        
        # Завантажуємо конфігурацію профілю
        config_path = os.path.join(profile_path, "config.json")
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    info.update({
                        "enabled": config.get("active", False),  # Telegram bot використовує "active"
                        "authorized": config.get("authorized", False),
                        "proxy": config.get("proxy"),
                        "user_agent": config.get("user_agent"),
                        "screen_resolution": config.get("screen_resolution")
                    })
            except Exception as e:
                self.logger.error(f"Error loading profile config for {profile_name}: {e}")
        
        # Перевіряємо логи
        log_path = os.path.join(profile_path, "log.json")
        if os.path.exists(log_path):
            try:
                with open(log_path, 'r', encoding='utf-8') as f:
                    logs = json.load(f)
                    if logs and isinstance(logs, list) and len(logs) > 0:
                        info["last_activity"] = logs[-1].get("timestamp")
                        info["tasks_count"] = len(logs)
            except Exception as e:
                self.logger.error(f"Error loading profile logs for {profile_name}: {e}")
        
        # Перевіряємо fingerprints
        fingerprint_path = os.path.join(profile_path, "fingerprint.json")
        info["fingerprint_generated"] = os.path.exists(fingerprint_path)
        
        # Перевіряємо чи відкритий браузер
        info["browser_open"] = profile_name in self.browser_instances
        
        return info
    
    def create_profile(self, profile_data: Dict[str, Any]) -> bool:
        """Створює новий профіль"""
        try:
            profile_name = profile_data.get("name")
            if not profile_name:
                raise ValueError("Profile name is required")
            
            # Додаємо префікс prof_ для сумісності з get_profiles()
            if not profile_name.startswith("prof_"):
                profile_name = f"prof_{profile_name}"
            
            # Створюємо директорію профілю
            profile_path = os.path.join("profiles", profile_name)
            os.makedirs(profile_path, exist_ok=True)
            
            # Створюємо конфігурацію профілю
            config = {
                "active": profile_data.get("enabled", True),  # Telegram bot використовує "active"
                "username": profile_data.get("username", ""),
                "password": profile_data.get("password", ""),
                "proxy": profile_data.get("proxy"),
                "authorized": False,
                "created_at": datetime.now().isoformat(),
                "user_agent": "",
                "screen_resolution": "1920x1080",
                "fingerprint": {},
                "randomizer_enabled": True
            }
            
            config_path = os.path.join(profile_path, "config.json")
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            # Створюємо порожній лог
            log_path = os.path.join(profile_path, "log.json")
            with open(log_path, 'w', encoding='utf-8') as f:
                json.dump([], f)
            
            # Генеруємо fingerprint
            if profile_data.get("generate_fingerprint", True):
                self._generate_profile_fingerprint(profile_name)
            
            # Автоматично призначаємо проксі якщо запитано та не було вказано
            if not profile_data.get("proxy") and profile_data.get("auto_assign_proxy", False):
                assigned_proxy = self._auto_assign_proxy_to_profile(profile_name)
                if assigned_proxy:
                    self.logger.info(f"Auto-assigned proxy {assigned_proxy} to profile {profile_name}")
                else:
                    self.logger.warning(f"Could not auto-assign proxy to profile {profile_name}")
            
            self.logger.info(f"Created profile: {profile_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating profile: {e}")
            return False
    
    def update_profile(self, profile_name: str, updates: Dict[str, Any]) -> bool:
        """Оновлює профіль"""
        try:
            # Додаємо префікс prof_ якщо його немає
            if not profile_name.startswith("prof_"):
                profile_name = f"prof_{profile_name}"
                
            profile_path = os.path.join("profiles", profile_name)
            config_path = os.path.join(profile_path, "config.json")
            
            if not os.path.exists(config_path):
                raise FileNotFoundError(f"Profile config not found: {profile_name}")
            
            # Завантажуємо поточну конфігурацію
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Оновлюємо (конвертуємо enabled в active для сумісності)
            if "enabled" in updates:
                updates["active"] = updates.pop("enabled")
            config.update(updates)
            config["updated_at"] = datetime.now().isoformat()
            
            # Зберігаємо
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Updated profile: {profile_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error updating profile {profile_name}: {e}")
            return False
    
    def delete_profile(self, profile_name: str) -> bool:
        """Видаляє профіль"""
        try:
            import shutil
            profile_path = os.path.join("profiles", profile_name)
            
            if os.path.exists(profile_path):
                # Закриваємо браузер якщо відкритий
                if profile_name in self.browser_instances:
                    self.close_browser(profile_name)
                
                # Видаляємо папку
                shutil.rmtree(profile_path)
                
                self.logger.info(f"Deleted profile: {profile_name}")
                return True
            else:
                self.logger.warning(f"Profile not found: {profile_name}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error deleting profile {profile_name}: {e}")
            return False
    
    def _generate_profile_fingerprint(self, profile_name: str) -> bool:
        """Генерує fingerprint для профілю"""
        try:
            profile_path = os.path.join("profiles", profile_name)
            fingerprint_manager = DeviceFingerprintManager(profile_path)
            
            fingerprint = fingerprint_manager.generate_realistic_fingerprint()
            
            fingerprint_path = os.path.join(profile_path, "fingerprint.json")
            with open(fingerprint_path, 'w', encoding='utf-8') as f:
                json.dump(fingerprint, f, indent=2, ensure_ascii=False)
            
            # Оновлюємо конфігурацію профілю
            self.update_profile(profile_name, {
                "user_agent": fingerprint.get("user_agent"),
                "screen_resolution": f"{fingerprint['browser']['screen_width']}x{fingerprint['browser']['screen_height']}",
                "fingerprint": fingerprint
            })
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error generating fingerprint for {profile_name}: {e}")
            return False
    
    # === ЗАВДАННЯ ===
    
    def get_tasks_data(self) -> List[Dict[str, Any]]:
        """Отримує інформацію про всі завдання"""
        try:
            with open("tasks/tasks.json", 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("tasks", [])
        except Exception as e:
            self.logger.error(f"Error loading tasks: {e}")
            return []
    
    def create_task(self, task_data: Dict[str, Any]) -> bool:
        """Створює нове завдання"""
        try:
            task_id = get_next_task_id()
            
            task = {
                "task_id": task_id,
                "action_type": task_data.get("action_type"),
                "target": task_data.get("target"),
                "count": task_data.get("count", 1),
                "status": "pending",
                "created_at": datetime.now().isoformat(),
                "completed": 0,
                "errors": 0,
                "profiles": task_data.get("profiles", []),
                "comment_text": task_data.get("comment_text", ""),
                "delay_min": task_data.get("delay_min", 5),
                "delay_max": task_data.get("delay_max", 15)
            }
            
            save_task(task)
            self.logger.info(f"Created task: {task_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating task: {e}")
            return False
    
    def delete_task(self, task_id: str) -> bool:
        """Видаляє завдання"""
        try:
            # Зупиняємо завдання якщо воно виконується
            if task_id in self.running_tasks:
                self.stop_task(task_id)
            
            # Завантажуємо завдання
            tasks_data = self.get_tasks_data()
            tasks_data = [task for task in tasks_data if task.get("task_id") != task_id]
            
            # Зберігаємо
            with open("tasks/tasks.json", 'w', encoding='utf-8') as f:
                json.dump({"tasks": tasks_data}, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Deleted task: {task_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error deleting task {task_id}: {e}")
            return False
    
    def start_task(self, task_id: str) -> bool:
        """Запускає завдання"""
        try:
            if task_id in self.running_tasks:
                self.logger.warning(f"Task {task_id} is already running")
                return False
            
            # Знаходимо завдання
            tasks = self.get_tasks_data()
            task = next((t for t in tasks if t.get("task_id") == task_id), None)
            
            if not task:
                raise ValueError(f"Task not found: {task_id}")
            
            # Запускаємо в окремому потоці
            def run_task():
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(self.twitter_worker.start_task(task_id))
                except Exception as e:
                    self.logger.error(f"Error running task {task_id}: {e}")
                finally:
                    if task_id in self.running_tasks:
                        del self.running_tasks[task_id]
            
            thread = threading.Thread(target=run_task, daemon=True)
            thread.start()
            
            self.running_tasks[task_id] = {
                "thread": thread,
                "started_at": datetime.now(),
                "task": task
            }
            
            self.logger.info(f"Started task: {task_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error starting task {task_id}: {e}")
            return False
    
    def stop_task(self, task_id: str) -> bool:
        """Зупиняє завдання"""
        try:
            if task_id not in self.running_tasks:
                self.logger.warning(f"Task {task_id} is not running")
                return False
            
            # Зупиняємо worker
            self.twitter_worker.stop_task()
            
            # Видаляємо з запущених
            del self.running_tasks[task_id]
            
            self.logger.info(f"Stopped task: {task_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error stopping task {task_id}: {e}")
            return False
    
    # === ПРОКСІ ===
    
    def load_proxies_from_file(self, file_path: str) -> bool:
        """Завантажує проксі з файлу"""
        try:
            with open(file_path, 'r') as f:
                proxies = [line.strip() for line in f.readlines() if line.strip()]
            
            # Зберігаємо у proxies.txt
            with open("proxies.txt", 'w') as f:
                f.write('\n'.join(proxies))
            
            self.logger.info(f"Loaded {len(proxies)} proxies from {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading proxies from {file_path}: {e}")
            return False
    
    def test_proxies(self, proxies: List[str] = None) -> Dict[str, Any]:
        """Тестує проксі"""
        try:
            if not self.proxy_manager:
                self.logger.error("Proxy manager not initialized")
                return {"total": 0, "working": 0, "results": {}}
                
            if proxies is None:
                # Завантажуємо всі проксі
                try:
                    with open("proxies.txt", 'r') as f:
                        proxies = [line.strip() for line in f.readlines() if line.strip()]
                except FileNotFoundError:
                    self.logger.warning("proxies.txt not found")
                    return {"total": 0, "working": 0, "results": {}}
            
            results = {}
            
            for proxy in proxies:
                try:
                    # Створюємо ProxyInfo для тестування
                    from core.proxy_manager import ProxyInfo
                    proxy_info = self._parse_proxy_string(proxy)
                    
                    if proxy_info:
                        # Тестуємо проксі синхронно
                        is_working, response_time = self.proxy_manager.tester.test_proxy_sync(proxy_info)
                        results[proxy] = {
                            "working": is_working,
                            "response_time": response_time,
                            "tested_at": datetime.now().isoformat()
                        }
                    else:
                        results[proxy] = {
                            "working": False,
                            "error": "Invalid proxy format",
                            "tested_at": datetime.now().isoformat()
                        }
                        
                except Exception as e:
                    results[proxy] = {
                        "working": False,
                        "error": str(e),
                        "tested_at": datetime.now().isoformat()
                    }
            
            # Зберігаємо результати
            self.proxy_stats = results
            
            working_count = sum(1 for r in results.values() if r.get("working"))
            
            self.logger.info(f"Tested {len(proxies)} proxies. Working: {working_count}")
            return {
                "total": len(proxies),
                "working": working_count,
                "results": results
            }
            
        except Exception as e:
            self.logger.error(f"Error testing proxies: {e}")
            return {"total": 0, "working": 0, "results": {}}
    
    def _parse_proxy_string(self, proxy_string: str):
        """Парсить рядок проксі в ProxyInfo"""
        try:
            from core.proxy_manager import ProxyInfo
            
            # Формат: ip:port:username:password або ip:port
            parts = proxy_string.split(':')
            
            if len(parts) >= 2:
                host = parts[0]
                port = int(parts[1])
                username = parts[2] if len(parts) > 2 else ""
                password = parts[3] if len(parts) > 3 else ""
                
                proxy_url = f"http://{host}:{port}"
                if username and password:
                    proxy_url = f"http://{username}:{password}@{host}:{port}"
                
                return ProxyInfo(
                    url=proxy_url,
                    host=host,
                    port=port,
                    username=username,
                    password=password,
                    protocol="http"
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error parsing proxy string {proxy_string}: {e}")
            return None
    
    def _auto_assign_proxy_to_profile(self, profile_name: str) -> Optional[str]:
        """Автоматично призначає доступний проксі до одного профілю"""
        try:
            # Отримуємо доступні проксі з файлу
            proxies_file = "proxies.txt"
            if not os.path.exists(proxies_file):
                self.logger.warning("Proxies file not found")
                return None
            
            with open(proxies_file, 'r', encoding='utf-8') as f:
                proxy_lines = [line.strip() for line in f if line.strip()]
            
            if not proxy_lines:
                self.logger.warning("No proxies available in file")
                return None
            
            # Отримуємо вже використані проксі
            used_proxies = set()
            try:
                existing_profiles = get_profiles()
                for profile in existing_profiles:
                    if isinstance(profile, dict):
                        proxy = profile.get('proxy')
                        if proxy:
                            used_proxies.add(proxy)
            except Exception as e:
                self.logger.warning(f"Could not check used proxies: {e}")
            
            # Шукаємо вільний проксі
            available_proxies = [p for p in proxy_lines if p not in used_proxies]
            
            if available_proxies:
                # Вибираємо випадковий доступний проксі
                selected_proxy = random.choice(available_proxies)
                
                # Призначаємо проксі профілю
                if self.update_profile(profile_name, {"proxy": selected_proxy}):
                    return selected_proxy
            else:
                # Якщо всі проксі зайняті, використовуємо будь-який
                selected_proxy = random.choice(proxy_lines)
                if self.update_profile(profile_name, {"proxy": selected_proxy}):
                    return selected_proxy
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error auto-assigning proxy to {profile_name}: {e}")
            return None
    
    def assign_proxies_to_profiles(self) -> bool:
        """Автоматично призначає проксі до профілів"""
        try:
            profiles = get_profiles()
            
            # Отримуємо робочі проксі
            working_proxies = [
                proxy for proxy, stats in self.proxy_stats.items()
                if stats.get("working", False)
            ]
            
            if not working_proxies:
                self.logger.warning("No working proxies available")
                return False
            
            # Призначаємо проксі
            assigned = 0
            for i, profile in enumerate(profiles):
                profile_name = profile.get('name') if isinstance(profile, dict) else str(profile)
                proxy = working_proxies[i % len(working_proxies)]
                
                if self.update_profile(profile_name, {"proxy": proxy}):
                    assigned += 1
            
            self.logger.info(f"Assigned proxies to {assigned} profiles")
            return True
            
        except Exception as e:
            self.logger.error(f"Error assigning proxies: {e}")
            return False
    
    # === БРАУЗЕРИ ===
    
    def open_browser(self, profile_name: str, headless: bool = False) -> bool:
        """Відкриває браузер для профілю"""
        try:
            if profile_name in self.browser_instances:
                self.logger.warning(f"Browser already open for {profile_name}")
                return True
            
            profile_path = os.path.join("profiles", profile_name)
            
            # Створюємо undetected браузер
            browser_manager = UndetectedBrowserManager(profile_path)
            driver = browser_manager.create_undetected_browser(headless=headless)
            
            self.browser_instances[profile_name] = {
                "driver": driver,
                "manager": browser_manager,
                "opened_at": datetime.now()
            }
            
            self.logger.info(f"Opened browser for {profile_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error opening browser for {profile_name}: {e}")
            return False
    
    def close_browser(self, profile_name: str) -> bool:
        """Закриває браузер для профілю"""
        try:
            if profile_name not in self.browser_instances:
                self.logger.warning(f"No browser open for {profile_name}")
                return False
            
            browser_info = self.browser_instances[profile_name]
            driver = browser_info["driver"]
            
            # Закриваємо браузер
            driver.quit()
            
            # Видаляємо з списку
            del self.browser_instances[profile_name]
            
            self.logger.info(f"Closed browser for {profile_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error closing browser for {profile_name}: {e}")
            return False
    
    def close_all_browsers(self) -> bool:
        """Закриває всі браузери"""
        try:
            profiles = list(self.browser_instances.keys())
            closed = 0
            
            for profile_name in profiles:
                if self.close_browser(profile_name):
                    closed += 1
            
            self.logger.info(f"Closed {closed} browsers")
            return True
            
        except Exception as e:
            self.logger.error(f"Error closing all browsers: {e}")
            return False
    
    # === АНТИ-ДЕТЕКЦІЯ ===
    
    def generate_fingerprints_for_all(self) -> bool:
        """Генерує fingerprints для всіх профілів"""
        try:
            profiles = get_profiles()
            generated = 0
            
            for profile_name in profiles:
                if self._generate_profile_fingerprint(profile_name):
                    generated += 1
            
            self.logger.info(f"Generated fingerprints for {generated} profiles")
            return True
            
        except Exception as e:
            self.logger.error(f"Error generating fingerprints: {e}")
            return False
    
    def cleanup_browser_data_for_profile(self, profile_name: str) -> bool:
        """Очищає browser data для профілю"""
        try:
            profile_path = os.path.join("profiles", profile_name)
            browser_data_path = os.path.join(profile_path, "browser_data")
            
            if os.path.exists(browser_data_path):
                import shutil
                shutil.rmtree(browser_data_path)
                os.makedirs(browser_data_path, exist_ok=True)
                
                self.logger.info(f"Cleaned browser data for {profile_name}")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error cleaning browser data for {profile_name}: {e}")
            return False
    
    def cleanup_browser_data_for_all(self) -> bool:
        """Очищає browser data для всіх профілів"""
        try:
            profiles = get_profiles()
            cleaned = 0
            
            for profile_name in profiles:
                if self.cleanup_browser_data_for_profile(profile_name):
                    cleaned += 1
            
            self.logger.info(f"Cleaned browser data for {cleaned} profiles")
            return True
            
        except Exception as e:
            self.logger.error(f"Error cleaning browser data for all profiles: {e}")
            return False
    
    # === СТАТИСТИКА ===
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Отримує загальну статистику системи"""
        try:
            profiles = self.get_profiles_data()
            tasks = self.get_tasks_data()
            
            stats = {
                "profiles": {
                    "total": len(profiles),
                    "enabled": sum(1 for p in profiles if p.get("enabled")),
                    "authorized": sum(1 for p in profiles if p.get("authorized")),
                    "with_proxy": sum(1 for p in profiles if p.get("proxy")),
                    "with_fingerprint": sum(1 for p in profiles if p.get("fingerprint_generated")),
                    "browsers_open": len(self.browser_instances)
                },
                "tasks": {
                    "total": len(tasks),
                    "pending": sum(1 for t in tasks if t.get("status") == "pending"),
                    "running": sum(1 for t in tasks if t.get("status") == "running"),
                    "completed": sum(1 for t in tasks if t.get("status") == "completed"),
                    "failed": sum(1 for t in tasks if t.get("status") == "failed"),
                    "currently_running": len(self.running_tasks)
                },
                "proxies": {
                    "total": len(self.proxy_stats),
                    "working": sum(1 for r in self.proxy_stats.values() if r.get("working")),
                    "average_response_time": self._calculate_average_response_time()
                },
                "system": {
                    "uptime": self._get_uptime(),
                    "last_updated": datetime.now().isoformat()
                }
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting system stats: {e}")
            return {}
    
    def _calculate_average_response_time(self) -> float:
        """Розраховує середній час відповіді проксі"""
        working_times = [
            r.get("response_time", 0) for r in self.proxy_stats.values()
            if r.get("working") and r.get("response_time")
        ]
        
        if working_times:
            return sum(working_times) / len(working_times)
        return 0.0
    
    def _get_uptime(self) -> str:
        """Отримує час роботи системи"""
        # Простий варіант - можна розширити
        return "N/A"
    
    # === НАЛАШТУВАННЯ ===
    
    def save_config(self, config_data: Dict[str, Any]) -> bool:
        """Зберігає конфігурацію"""
        try:
            # Об'єднуємо з існуючою конфігурацією
            self.config.update(config_data)
            
            # Зберігаємо
            with open("config.json", 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            
            self.logger.info("Configuration saved")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving config: {e}")
            return False
    
    def get_config(self) -> Dict[str, Any]:
        """Отримує поточну конфігурацію"""
        return self.config.copy()


# Синглтон для глобального доступу
_backend_bridge = None

def get_backend_bridge(ui_app=None) -> UIBackendBridge:
    """Отримує екземпляр backend bridge"""
    global _backend_bridge
    if _backend_bridge is None:
        _backend_bridge = UIBackendBridge(ui_app)
    return _backend_bridge