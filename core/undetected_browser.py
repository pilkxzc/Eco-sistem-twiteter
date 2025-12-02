"""
🔒 Undetected Browser Manager - створює повністю невидимі браузери
"""
import os
import json
import time
import random
import logging
import tempfile
import shutil
from typing import Optional, Dict, Any
import undetected_chromedriver as uc
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from core.anti_detection import DeviceFingerprintManager, CookieRandomizer


class UndetectedBrowserManager:
    """Управляє унікальними undetected браузерами для кожного профілю"""
    
    def __init__(self, profile_path: str):
        self.profile_path = profile_path
        self.profile_name = os.path.basename(profile_path)
        self.logger = logging.getLogger(f'UndetectedBrowser_{self.profile_name}')
        
        # Налаштовуємо шляхи
        self.browser_data_dir = os.path.join(profile_path, "browser_data")
        self.temp_profile_dir = None
        self.driver = None
        self.proxy_auth = None
        self.extension_dirs = []  # Список тимчасових папок extension
        
        # Ініціалізуємо fingerprint та cookie managers
        self.fingerprint_manager = DeviceFingerprintManager(profile_path)
        self.cookie_randomizer = CookieRandomizer(profile_path)
        
        # Завантажуємо конфігурацію профілю
        self.config = self._load_profile_config()
        
    def _load_profile_config(self) -> Dict[str, Any]:
        """Завантажує конфігурацію профілю"""
        try:
            config_path = os.path.join(self.profile_path, "config.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            self.logger.warning(f"Could not load profile config: {e}")
        return {}

    
    def _create_unique_temp_profile(self) -> str:
        """
        Створює унікальну тимчасову папку для профілю браузера.
        Це забезпечує повну ізоляцію між профілями.
        """
        temp_dir = tempfile.mkdtemp(prefix=f"undetected_{self.profile_name}_")
        
        # Копіюємо існуючі дані профілю якщо є
        if os.path.exists(self.browser_data_dir):
            try:
                # Копіюємо тільки важливі файли, не весь кеш
                important_files = [
                    "Default/Preferences",
                    "Default/Cookies",
                    "Default/Local Storage",
                    "Default/Session Storage"
                ]
                
                for file_pattern in important_files:
                    src_path = os.path.join(self.browser_data_dir, file_pattern)
                    if os.path.exists(src_path):
                        dst_path = os.path.join(temp_dir, file_pattern)
                        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
                        if os.path.isdir(src_path):
                            shutil.copytree(src_path, dst_path)
                        else:
                            shutil.copy2(src_path, dst_path)
                            
            except Exception as e:
                self.logger.warning(f"Could not copy profile data: {e}")
        
        self.logger.debug(f"Created temp profile directory: {temp_dir}")
        return temp_dir
    
    def _get_undetected_chrome_options(self) -> Options:
        """
        Налаштовує специфічні опції Chrome для максимальної анти-детекції
        """
        options = Options()
        
        # Базові аргументи для стелс режиму
        stealth_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-automation",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--disable-features=TranslateUI",
            "--disable-ipc-flooding-protection",
            "--exclude-switches=enable-automation",
            "--exclude-switches=enable-logging",
            "--disable-dev-shm-usage",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-web-security",
            "--disable-features=VizDisplayCompositor",
            "--disable-extensions-http-throttling",
            "--aggressive-cache-discard",
            "--disable-hang-monitor",
            "--disable-prompt-on-repost",
            "--disable-sync",
            "--force-color-profile=srgb",
            "--metrics-recording-only",
            "--use-mock-keychain",
            "--disable-component-extensions-with-background-pages",
        ]
        
        for arg in stealth_args:
            options.add_argument(arg)
        
        # Застосовуємо fingerprint
        fingerprint = self.fingerprint_manager.get_current_fingerprint()
        if fingerprint:
            # User agent
            options.add_argument(f"--user-agent={fingerprint.get('user_agent', '')}")
            
            # Розмір вікна
            viewport_width = fingerprint['browser']['screen_width'] + random.randint(-20, 20)
            viewport_height = fingerprint['browser']['screen_height'] + random.randint(-50, 50)
            options.add_argument(f"--window-size={viewport_width},{viewport_height}")
        
        # Налаштовуємо проксі якщо є
        proxy_config = self.config.get("proxy")
        if proxy_config:
            self._configure_proxy(options, proxy_config)
            
            # Проксі вже налаштовано в _configure_proxy - нічого більше не потрібно
        
        return options
    
    def _configure_proxy(self, options: Options, proxy_string: str):
        """Налаштовує проксі для браузера"""
        try:
            self.logger.info(f"Configuring proxy: {proxy_string}")
            
            # Парсимо проксі у форматі ip:port:login:password
            proxy_parts = proxy_string.split(':')
            
            if len(proxy_parts) >= 2:
                host = proxy_parts[0].strip()
                port = proxy_parts[1].strip()
                
                if len(proxy_parts) >= 4:
                    # Проксі з авторизацією - використовуємо Selenium Proxy
                    username = proxy_parts[2].strip()
                    password = proxy_parts[3].strip()
                    
                    # Спочатку спробуємо простий спосіб через --proxy-server
                    proxy_url = f"http://{username}:{password}@{host}:{port}"
                    options.add_argument(f"--proxy-server={proxy_url}")
                    
                    # Зберігаємо дані для додаткового налаштування через Selenium
                    self.proxy_auth = {
                        "username": username, 
                        "password": password, 
                        "host": host, 
                        "port": port,
                        "proxy_url": proxy_url
                    }
                    
                    self.logger.info(f"Configured authenticated proxy: {host}:{port} with user {username}")
                    
                    # Додаткові опції для стабільності проксі
                    options.add_argument("--proxy-bypass-list=<-loopback>")
                    options.add_argument("--disable-extensions-http-throttling")
                    options.add_argument("--disable-background-timer-throttling")
                    options.add_argument("--disable-renderer-backgrounding")
                else:
                    # Проксі без авторизації - використовуємо стандартний спосіб
                    options.add_argument(f"--proxy-server=http://{host}:{port}")
                    self.proxy_auth = None
                    self.logger.info(f"Configured proxy: {host}:{port}")
                    
                    # Додаткові налаштування для простого проксі
                    options.add_argument("--proxy-bypass-list=<-loopback>")
                
            else:
                self.logger.warning(f"Invalid proxy format: {proxy_string}")
                
        except Exception as e:
            self.logger.error(f"Error configuring proxy {proxy_string}: {e}")
    
    def _create_proxy_auth_extension(self) -> Optional[str]:
        """Створює Chrome extension для авторизації проксі"""
        try:
            if not self.proxy_auth:
                return None
            
            username = self.proxy_auth["username"]
            password = self.proxy_auth["password"]
            
            # Створюємо тимчасову папку для extension використовуючи системний tempfile
            try:
                # Спробуємо створити в системному temp
                extension_dir = tempfile.mkdtemp(prefix=f"proxy_auth_{self.profile_name}_")
                self.logger.info(f"Created extension dir in system temp: {extension_dir}")
            except PermissionError:
                # Якщо не вдається, використовуємо AppData
                try:
                    appdata_temp = os.path.join(os.environ.get('APPDATA', os.path.expanduser("~")), "TempExtensions")
                    os.makedirs(appdata_temp, exist_ok=True)
                    extension_name = f"proxy_auth_{self.profile_name}_{int(time.time() * 1000)}"
                    extension_dir = os.path.join(appdata_temp, extension_name)
                    os.makedirs(extension_dir, exist_ok=True)
                    self.logger.info(f"Created extension dir in AppData: {extension_dir}")
                except Exception as e:
                    self.logger.error(f"Cannot create extension directory anywhere: {e}")
                    return None
            
            # manifest.json
            manifest = {
                "manifest_version": 2,
                "name": "Proxy Auth",
                "version": "1.0",
                "permissions": [
                    "proxy",
                    "tabs",
                    "unlimitedStorage",
                    "storage",
                    "<all_urls>",
                    "webRequest",
                    "webRequestBlocking"
                ],
                "background": {
                    "scripts": ["background.js"]
                },
                "minimum_chrome_version": "22.0.0"
            }
            
            # background.js
            background_js = f"""
            var config = {{
                mode: "fixed_servers",
                rules: {{
                    singleProxy: {{
                        scheme: "http",
                        host: "{self.proxy_auth["host"]}",
                        port: parseInt("{self.proxy_auth["port"]}")
                    }},
                    bypassList: ["localhost"]
                }}
            }};

            chrome.proxy.settings.set({{value: config, scope: "regular"}}, function() {{}});

            function callbackFn(details) {{
                return {{
                    authCredentials: {{
                        username: "{username}",
                        password: "{password}"
                    }}
                }};
            }}

            chrome.webRequest.onAuthRequired.addListener(
                callbackFn,
                {{urls: ["<all_urls>"]}},
                ['blocking']
            );
            """
            
            # Записуємо файли
            with open(os.path.join(extension_dir, "manifest.json"), 'w') as f:
                json.dump(manifest, f)
            
            with open(os.path.join(extension_dir, "background.js"), 'w') as f:
                f.write(background_js)
            
            self.logger.info(f"Created proxy auth extension at: {extension_dir}")
            self.extension_dirs.append(extension_dir)  # Запам'ятовуємо для очищення
            return extension_dir
            
        except Exception as e:
            self.logger.error(f"Error creating proxy auth extension: {e}")
            return None
    
    def create_undetected_browser(self, headless: bool = False) -> uc.Chrome:
        """Створює повністю унікальний undetected браузер"""
        try:
            # Створюємо унікальну тимчасову папку профілю
            self.temp_profile_dir = self._create_unique_temp_profile()
            
            # Отримуємо опції
            options = self._get_undetected_chrome_options()
            
            # Додаємо user data dir
            options.add_argument(f"--user-data-dir={self.temp_profile_dir}")
            
            # Headless режим якщо потрібно
            if headless:
                options.add_argument("--headless=new")
            
            # Отримуємо правильний ChromeDriver через webdriver-manager
            try:
                driver_path = ChromeDriverManager().install()
                self.logger.info(f"Using ChromeDriver: {driver_path}")
            except Exception as e:
                self.logger.warning(f"Could not get driver from webdriver-manager: {e}, using default")
                driver_path = None
            
            # Створюємо унікальний браузер з автоматичним визначенням версії
            self.driver = uc.Chrome(
                options=options,
                version_main=None,  # Автоматичне визначення версії Chrome
                driver_executable_path=driver_path,  # Використовуємо драйвер від webdriver-manager
                browser_executable_path=None,  # Використовуємо системний Chrome
                user_data_dir=self.temp_profile_dir,
                use_subprocess=True,
                debug=False
            )
            
            # Застосовуємо додаткові fingerprint modifications
            self._apply_advanced_stealth()
            
            # Застосовуємо рандомні кукі та стан
            self._apply_random_cookies_and_state()
            
            # Налаштовуємо додаткову авторизацію проксі якщо потрібно
            if self.proxy_auth:
                self._setup_proxy_authentication()
            
            self.logger.info(f"Created undetected browser for {self.profile_name}")
            return self.driver
            
        except Exception as e:
            self.logger.error(f"Error creating undetected browser for {self.profile_name}: {e}")
            return None
    
    def _apply_advanced_stealth(self):
        """Застосовує додаткові stealth модифікації"""
        try:
            # Виконуємо JavaScript для маскування selenium
            stealth_script = """
            // Видаляємо webdriver property
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            
            // Перевизначаємо plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
            
            // Перевизначаємо languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['uk-UA', 'uk', 'en-US', 'en'],
            });
            
            // Маскуємо automation
            window.chrome = {
                runtime: {},
            };
            
            // Перевизначаємо permissions
            Object.defineProperty(navigator, 'permissions', {
                get: () => ({
                    query: () => Promise.resolve({ state: 'granted' }),
                }),
            });
            """
            
            self.driver.execute_script(stealth_script)
            self.logger.debug(f"Applied stealth modifications for {self.profile_name}")
            
        except Exception as e:
            self.logger.warning(f"Error applying stealth modifications: {e}")
    
    def _apply_random_cookies_and_state(self):
        """Застосовує рандомні кукі та стан браузера"""
        try:
            # Застосовуємо кукі через cookie randomizer
            self.cookie_randomizer.apply_random_cookies(self.driver)
            
            # Встановлюємо рандомний viewport
            fingerprint = self.fingerprint_manager.get_current_fingerprint()
            if fingerprint:
                viewport_script = f"""
                Object.defineProperty(screen, 'width', {{
                    get: () => {fingerprint['browser']['screen_width']},
                }});
                Object.defineProperty(screen, 'height', {{
                    get: () => {fingerprint['browser']['screen_height']},
                }});
                """
                
                self.driver.execute_script(viewport_script)
                self.logger.debug(f"Applied random cookies and state for {self.profile_name}")
            
        except Exception as e:
            self.logger.warning(f"Error applying random cookies and state: {e}")
    
    def _setup_proxy_authentication(self):
        """Налаштовує авторизацію проксі через веб-драйвер"""
        try:
            # Додаємо обробник авторизації проксі
            proxy_script = f"""
            // Налаштовуємо автоматичну авторизацію для проксі
            chrome.webRequest.onAuthRequired.addListener(
                function(details) {{
                    return {{
                        authCredentials: {{
                            username: '{self.proxy_auth["username"]}',
                            password: '{self.proxy_auth["password"]}'
                        }}
                    }};
                }},
                {{urls: ["<all_urls>"]}},
                ["blocking"]
            );
            
            // Додаткові налаштування для проксі
            console.log('Proxy authentication configured for {self.proxy_auth["host"]}:{self.proxy_auth["port"]}');
            """
            
            # Виконуємо скрипт через CDP (Chrome DevTools Protocol)
            self.driver.execute_cdp_cmd('Runtime.evaluate', {
                'expression': proxy_script
            })
            
            self.logger.info(f"Setup proxy authentication for {self.proxy_auth['host']}:{self.proxy_auth['port']}")
            
        except Exception as e:
            self.logger.warning(f"Could not setup proxy authentication via CDP: {e}")
            # Fallback - просто логуємо що проксі налаштовано через URL
            self.logger.info(f"Using proxy URL authentication: {self.proxy_auth['proxy_url']}")
    
    def close_browser(self):
        """Закриває браузер та очищує ресурси"""
        try:
            if self.driver:
                self.driver.quit()
                self.driver = None
            
            # Очищуємо тимчасову папку профілю
            if self.temp_profile_dir and os.path.exists(self.temp_profile_dir):
                import shutil
                shutil.rmtree(self.temp_profile_dir, ignore_errors=True)
                self.temp_profile_dir = None
            
            # Очищуємо тимчасові папки extension
            for ext_dir in self.extension_dirs:
                if os.path.exists(ext_dir):
                    try:
                        shutil.rmtree(ext_dir, ignore_errors=True)
                    except:
                        pass
            self.extension_dirs.clear()
            
            # Очищуємо старі extension папки у профілі
            self._cleanup_old_extensions()
            
            self.logger.info(f"Closed browser for {self.profile_name}")
            
        except Exception as e:
            self.logger.error(f"Error closing browser for {self.profile_name}: {e}")
    
    def _cleanup_old_extensions(self):
        """Очищає старі extension папки"""
        try:
            # Очищаємо папки в user temp
            user_temp = os.path.join(os.path.expanduser("~"), "temp_extensions")
            if os.path.exists(user_temp):
                # Видаляємо всі папки для цього профілю
                for item in os.listdir(user_temp):
                    if item.startswith(f"proxy_auth_{self.profile_name}_"):
                        item_path = os.path.join(user_temp, item)
                        if os.path.isdir(item_path):
                            shutil.rmtree(item_path, ignore_errors=True)
            
            # Також очищаємо старі папки в профілі (якщо є)
            extensions_dir = os.path.join(self.profile_path, "extensions")
            if os.path.exists(extensions_dir):
                for item in os.listdir(extensions_dir):
                    if item.startswith("proxy_auth_"):
                        item_path = os.path.join(extensions_dir, item)
                        if os.path.isdir(item_path):
                            shutil.rmtree(item_path, ignore_errors=True)
        except Exception as e:
            self.logger.warning(f"Error cleaning up old extensions: {e}")
    
    def get_browser_status(self) -> Dict[str, Any]:
        """Повертає статус браузера"""
        return {
            "profile_name": self.profile_name,
            "is_open": self.driver is not None,
            "temp_profile_dir": self.temp_profile_dir,
            "fingerprint_applied": bool(self.fingerprint_manager.get_current_fingerprint())
        }
    
    def navigate_to_url(self, url: str, wait_for_load: bool = True) -> bool:
        """Переходить на URL з додатковими перевірками"""
        try:
            if not self.driver:
                self.logger.error("Browser not initialized")
                return False
            
            self.driver.get(url)
            
            if wait_for_load:
                # Чекаємо завантаження сторінки
                time.sleep(2)
                
                # Перевіряємо чи сторінка завантажилась
                ready_state = self.driver.execute_script("return document.readyState")
                if ready_state != "complete":
                    time.sleep(3)  # Додаткова затримка
            
            self.logger.info(f"Navigated to {url} for {self.profile_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error navigating to {url} for {self.profile_name}: {e}")
            return False
    
    def take_screenshot(self, filename: str = None) -> str:
        """Робить скріншот"""
        try:
            if not self.driver:
                raise ValueError("Browser not initialized")
            
            if not filename:
                timestamp = int(time.time())
                filename = f"screenshot_{self.profile_name}_{timestamp}.png"
            
            screenshot_path = os.path.join(self.profile_path, filename)
            self.driver.save_screenshot(screenshot_path)
            
            self.logger.info(f"Screenshot saved: {screenshot_path}")
            return screenshot_path
            
        except Exception as e:
            self.logger.error(f"Error taking screenshot for {self.profile_name}: {e}")
            return None