"""
Менеджер проксі з автоматичною ротацією та тестуванням
"""
import asyncio
import random
import time
import logging
import requests
import aiohttp
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import json
import os


@dataclass
class ProxyInfo:
    """Інформація про проксі"""
    url: str
    username: str = ""
    password: str = ""
    host: str = ""
    port: int = 0
    protocol: str = "http"
    failures: int = 0
    last_used: float = 0
    last_test: float = 0
    working: bool = True
    response_time: float = 0


class ProxyTester:
    """Тестувач проксі"""
    
    def __init__(self):
        self.logger = logging.getLogger('ProxyTester')
        self.test_urls = [
            "http://httpbin.org/ip",
            "https://api.ipify.org?format=json",
            "http://ip-api.com/json"
        ]
    
    async def test_proxy(self, proxy_info: ProxyInfo, timeout: int = 10) -> Tuple[bool, float]:
        """Тестує проксі та повертає (працює, час_відповіді)"""
        try:
            proxy_url = self._build_proxy_url(proxy_info)
            
            start_time = time.time()
            
            async with aiohttp.ClientSession() as session:
                proxy_config = {
                    'http': proxy_url,
                    'https': proxy_url
                } if proxy_url else None
                
                # Пробуємо кілька URL для тесту
                for test_url in self.test_urls:
                    try:
                        async with session.get(
                            test_url,
                            proxy=proxy_url if proxy_url else None,
                            timeout=aiohttp.ClientTimeout(total=timeout)
                        ) as response:
                            if response.status == 200:
                                response_time = time.time() - start_time
                                data = await response.json()
                                self.logger.info(f"Proxy test successful: {data.get('ip', 'unknown')} in {response_time:.2f}s")
                                return True, response_time
                    except Exception as e:
                        self.logger.debug(f"Test URL {test_url} failed: {e}")
                        continue
                
                return False, 0.0
                
        except Exception as e:
            self.logger.error(f"Proxy test error: {e}")
            return False, 0.0
    
    def _build_proxy_url(self, proxy_info: ProxyInfo) -> Optional[str]:
        """Будує URL проксі"""
        try:
            if proxy_info.username and proxy_info.password:
                return f"{proxy_info.protocol}://{proxy_info.username}:{proxy_info.password}@{proxy_info.host}:{proxy_info.port}"
            else:
                return f"{proxy_info.protocol}://{proxy_info.host}:{proxy_info.port}"
        except Exception:
            return proxy_info.url
    
    def test_proxy_sync(self, proxy_info: ProxyInfo, timeout: int = 10) -> Tuple[bool, float]:
        """Синхронний тест проксі"""
        try:
            proxy_url = self._build_proxy_url(proxy_info)
            proxies = {
                'http': proxy_url,
                'https': proxy_url
            } if proxy_url else None
            
            start_time = time.time()
            
            for test_url in self.test_urls:
                try:
                    response = requests.get(
                        test_url,
                        proxies=proxies,
                        timeout=timeout
                    )
                    if response.status_code == 200:
                        response_time = time.time() - start_time
                        return True, response_time
                except Exception:
                    continue
            
            return False, 0.0
            
        except Exception as e:
            self.logger.error(f"Sync proxy test error: {e}")
            return False, 0.0


class ProxyManager:
    """Головний менеджер проксі з ротацією"""
    
    def __init__(self, config: dict):
        self.config = config
        self.logger = logging.getLogger('ProxyManager')
        self.tester = ProxyTester()
        self.proxies: List[ProxyInfo] = []
        self.proxy_assignments: Dict[str, str] = {}  # profile_id -> proxy_url
        self.failure_counts: Dict[str, int] = {}
        
        # Налаштування з конфігу
        self.rotation_enabled = config.get('proxy_rotation_enabled', True)
        self.rotate_on_failure = config.get('proxy_rotation_on_failure', True)
        self.max_failures = config.get('proxy_max_failures', 3)
        self.test_timeout = config.get('proxy_test_timeout', 10)
        
        # Завантажуємо проксі
        self._load_proxies()
    
    def _load_proxies(self):
        """Завантажує проксі з файлу"""
        try:
            proxies_file = "proxies.txt"
            if not os.path.exists(proxies_file):
                self.logger.warning("proxies.txt not found")
                return
            
            with open(proxies_file, "r") as f:
                lines = f.readlines()
            
            for line_num, line in enumerate(lines, 1):
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                proxy_info = self._parse_proxy_line(line)
                if proxy_info:
                    self.proxies.append(proxy_info)
                else:
                    self.logger.warning(f"Invalid proxy format on line {line_num}: {line}")
            
            self.logger.info(f"Loaded {len(self.proxies)} proxies from {proxies_file}")
            
        except Exception as e:
            self.logger.error(f"Error loading proxies: {e}")
    
    def _parse_proxy_line(self, line: str) -> Optional[ProxyInfo]:
        """Парсить рядок проксі"""
        try:
            # Формати: 
            # http://user:pass@host:port
            # host:port:user:pass
            # host:port
            
            if line.startswith(('http://', 'https://', 'socks4://', 'socks5://')):
                # URL формат
                import re
                match = re.match(r'(https?|socks[45])://(?:([^:]+):([^@]+)@)?([^:]+):(\d+)', line)
                if match:
                    protocol, username, password, host, port = match.groups()
                    return ProxyInfo(
                        url=line,
                        protocol=protocol,
                        username=username or "",
                        password=password or "",
                        host=host,
                        port=int(port)
                    )
            else:
                # host:port:user:pass або host:port формат
                parts = line.split(':')
                if len(parts) == 2:
                    # host:port
                    host, port = parts
                    proxy_url = f"http://{host}:{port}"
                    return ProxyInfo(
                        url=proxy_url,
                        host=host,
                        port=int(port)
                    )
                elif len(parts) == 4:
                    # host:port:user:pass
                    host, port, username, password = parts
                    proxy_url = f"http://{username}:{password}@{host}:{port}"
                    return ProxyInfo(
                        url=proxy_url,
                        username=username,
                        password=password,
                        host=host,
                        port=int(port)
                    )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error parsing proxy line '{line}': {e}")
            return None
    
    async def get_proxy_for_profile(self, profile_id: str) -> Optional[str]:
        """Отримує проксі для профілю"""
        try:
            # Якщо ротація вимкнена, повертаємо поточний
            if not self.rotation_enabled:
                return self.proxy_assignments.get(profile_id)
            
            # Якщо профіль має проксі і він працює
            current_proxy = self.proxy_assignments.get(profile_id)
            if current_proxy:
                proxy_info = self._find_proxy_by_url(current_proxy)
                if proxy_info and proxy_info.working:
                    failures = self.failure_counts.get(profile_id, 0)
                    if failures < self.max_failures:
                        return current_proxy
            
            # Потрібен новий проксі
            new_proxy = await self._select_best_proxy(exclude_url=current_proxy)
            if new_proxy:
                self.proxy_assignments[profile_id] = new_proxy.url
                self.failure_counts[profile_id] = 0
                self.logger.info(f"Assigned new proxy to {profile_id}: {new_proxy.host}:{new_proxy.port}")
                return new_proxy.url
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting proxy for {profile_id}: {e}")
            return None
    
    async def _select_best_proxy(self, exclude_url: str = None) -> Optional[ProxyInfo]:
        """Вибирає найкращий доступний проксі"""
        try:
            # Фільтруємо працюючі проксі
            available_proxies = [
                p for p in self.proxies 
                if p.working and p.url != exclude_url
            ]
            
            if not available_proxies:
                self.logger.warning("No working proxies available")
                return None
            
            # Сортуємо за кількістю помилок та часом використання
            available_proxies.sort(key=lambda p: (p.failures, p.last_used))
            
            # Повертаємо найкращий
            return available_proxies[0]
            
        except Exception as e:
            self.logger.error(f"Error selecting best proxy: {e}")
            return None
    
    def _find_proxy_by_url(self, url: str) -> Optional[ProxyInfo]:
        """Знаходить проксі за URL"""
        for proxy in self.proxies:
            if proxy.url == url:
                return proxy
        return None
    
    async def test_all_proxies(self) -> Dict[str, bool]:
        """Тестує всі проксі"""
        self.logger.info("Testing all proxies...")
        results = {}
        
        # Тестуємо паралельно, але з обмеженням
        semaphore = asyncio.Semaphore(10)  # Максимум 10 одночасних тестів
        
        async def test_single_proxy(proxy_info: ProxyInfo):
            async with semaphore:
                is_working, response_time = await self.tester.test_proxy(proxy_info, self.test_timeout)
                proxy_info.working = is_working
                proxy_info.response_time = response_time
                proxy_info.last_test = time.time()
                
                if not is_working:
                    proxy_info.failures += 1
                else:
                    proxy_info.failures = 0  # Скидаємо лічильник помилок
                
                results[proxy_info.url] = is_working
                
                status = "✅ WORKING" if is_working else "❌ FAILED"
                self.logger.info(f"{status} {proxy_info.host}:{proxy_info.port} ({response_time:.2f}s)")
        
        # Запускаємо всі тести
        tasks = [test_single_proxy(proxy) for proxy in self.proxies]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        working_count = sum(1 for working in results.values() if working)
        self.logger.info(f"Proxy testing completed: {working_count}/{len(self.proxies)} working")
        
        return results
    
    def mark_proxy_failed(self, profile_id: str, error_details: str = ""):
        """Позначає проксі як невдалий для профілю"""
        try:
            if profile_id in self.proxy_assignments:
                proxy_url = self.proxy_assignments[profile_id]
                proxy_info = self._find_proxy_by_url(proxy_url)
                
                if proxy_info:
                    proxy_info.failures += 1
                    self.logger.warning(f"Proxy failure for {profile_id}: {proxy_info.host}:{proxy_info.port} (failures: {proxy_info.failures})")
                    
                    # Збільшуємо лічильник помилок для профілю
                    self.failure_counts[profile_id] = self.failure_counts.get(profile_id, 0) + 1
                    
                    # Якщо занадто багато помилок, позначаємо проксі як неробочий
                    if proxy_info.failures >= self.max_failures:
                        proxy_info.working = False
                        self.logger.error(f"Proxy marked as not working: {proxy_info.host}:{proxy_info.port}")
                    
                    # Логуємо деталі помилки
                    if error_details:
                        self.logger.debug(f"Proxy error details: {error_details}")
            
        except Exception as e:
            self.logger.error(f"Error marking proxy as failed: {e}")
    
    def get_proxy_stats(self) -> Dict:
        """Повертає статистику проксі"""
        try:
            total_proxies = len(self.proxies)
            working_proxies = sum(1 for p in self.proxies if p.working)
            assigned_proxies = len(self.proxy_assignments)
            
            # Топ 5 проксі за швидкістю
            working_with_time = [p for p in self.proxies if p.working and p.response_time > 0]
            fastest_proxies = sorted(working_with_time, key=lambda p: p.response_time)[:5]
            
            return {
                "total": total_proxies,
                "working": working_proxies,
                "assigned": assigned_proxies,
                "rotation_enabled": self.rotation_enabled,
                "fastest": [
                    {
                        "host": p.host,
                        "port": p.port,
                        "response_time": p.response_time,
                        "failures": p.failures
                    }
                    for p in fastest_proxies
                ]
            }
            
        except Exception as e:
            self.logger.error(f"Error getting proxy stats: {e}")
            return {"error": str(e)}
    
    def save_proxy_state(self):
        """Зберігає стан проксі"""
        try:
            state = {
                "assignments": self.proxy_assignments,
                "failure_counts": self.failure_counts,
                "proxy_states": [
                    {
                        "url": p.url,
                        "working": p.working,
                        "failures": p.failures,
                        "last_used": p.last_used,
                        "last_test": p.last_test,
                        "response_time": p.response_time
                    }
                    for p in self.proxies
                ]
            }
            
            with open("proxy_state.json", "w") as f:
                json.dump(state, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving proxy state: {e}")
    
    def load_proxy_state(self):
        """Завантажує стан проксі"""
        try:
            if not os.path.exists("proxy_state.json"):
                return
                
            with open("proxy_state.json", "r") as f:
                state = json.load(f)
            
            # Відновлюємо призначення
            self.proxy_assignments = state.get("assignments", {})
            self.failure_counts = state.get("failure_counts", {})
            
            # Відновлюємо стани проксі
            proxy_states = {s["url"]: s for s in state.get("proxy_states", [])}
            
            for proxy in self.proxies:
                if proxy.url in proxy_states:
                    saved_state = proxy_states[proxy.url]
                    proxy.working = saved_state.get("working", True)
                    proxy.failures = saved_state.get("failures", 0)
                    proxy.last_used = saved_state.get("last_used", 0)
                    proxy.last_test = saved_state.get("last_test", 0)
                    proxy.response_time = saved_state.get("response_time", 0)
            
            self.logger.info("Proxy state loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Error loading proxy state: {e}")


# Глобальний менеджер проксі
_proxy_manager = None

def get_proxy_manager() -> Optional[ProxyManager]:
    """Повертає глобальний екземпляр менеджера проксі"""
    global _proxy_manager
    if _proxy_manager is None:
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
            _proxy_manager = ProxyManager(config)
            _proxy_manager.load_proxy_state()
        except Exception as e:
            logging.getLogger('ProxyManager').error(f"Error initializing proxy manager: {e}")
    return _proxy_manager