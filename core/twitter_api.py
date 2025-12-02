from playwright.async_api import async_playwright
import json
import os
import logging
import re
import random
import asyncio
import time

# Імпорти нових модулів
from .anti_detection import AntiDetectionManager, RateLimiter, SessionManager
from .captcha_handler import CaptchaHandler, create_captcha_config_from_global_config
from .retry_manager import RetryManager, STANDARD_RETRY, with_retry
from .proxy_manager import get_proxy_manager
from .undetected_browser import UndetectedBrowserManager

class TwitterAPI:
    def __init__(self, profile_path):
        self.profile_path = profile_path
        self.logger = logging.getLogger(f'TwitterAPI_{os.path.basename(profile_path)}')
        self.config = self._load_config()
        self.session = self._load_session()
        self.global_config = self._load_global_config()
        
        # Ініціалізуємо нові менеджери
        self.anti_detection = AntiDetectionManager(profile_path)
        self.rate_limiter = RateLimiter()
        self.session_manager = SessionManager()
        self.retry_manager = RetryManager(STANDARD_RETRY)
        self.undetected_browser = UndetectedBrowserManager(profile_path)
        
        # Ініціалізуємо captcha handler
        captcha_config = create_captcha_config_from_global_config(self.global_config)
        self.captcha_handler = CaptchaHandler(captcha_config)
        
        # Ініціалізуємо proxy manager
        self.proxy_manager = get_proxy_manager()
        
        # Унікальний ID профілю для rate limiting
        self.profile_id = os.path.basename(self.profile_path)
        
        self._assign_proxy_if_needed()
    
    async def _setup_chrome_profile(self, user_data_dir, profile_name):
        """Налаштовує Chrome профіль як новий користувач"""
        try:
            # Створюємо папки для Chrome профілю
            profile_dirs = [
                "Default",
                "Default/Extensions", 
                "Default/Local Storage",
                "Default/Session Storage",
                "Default/IndexedDB",
                "Default/databases",
                "Default/Local Extension Settings"
            ]
            
            for dir_name in profile_dirs:
                dir_path = os.path.join(user_data_dir, dir_name)
                os.makedirs(dir_path, exist_ok=True)
            
            # Створюємо файл Local State для Chrome
            local_state_path = os.path.join(user_data_dir, "Local State")
            if not os.path.exists(local_state_path):
                # Витягуємо номер профілю
                profile_number = profile_name.replace("prof_", "")
                
                local_state = {
                    "profile": {
                        "info_cache": {
                            "Default": {
                                "avatar_icon": "chrome://theme/IDR_PROFILE_AVATAR_0",
                                "background_apps": False,
                                "is_using_default_avatar": True,
                                "is_using_default_name": False,
                                "name": f"Bot Profile {profile_number}",
                                "user_name": f"bot_profile_{profile_number}"
                            }
                        },
                        "last_used": "Default",
                        "last_active_profiles": ["Default"]
                    },
                    "browser": {
                        "enabled_labs_experiments": [],
                        "last_redirect_origin": ""
                    }
                }
                
                with open(local_state_path, 'w', encoding='utf-8') as f:
                    json.dump(local_state, f, indent=2)
                
                self.logger.info(f"Created Local State for {profile_name}")
            
            # Створюємо файл Preferences для профілю
            preferences_path = os.path.join(user_data_dir, "Default", "Preferences")
            if not os.path.exists(preferences_path):
                # Витягуємо номер профілю
                profile_number = profile_name.replace("prof_", "")
                
                preferences = {
                    "profile": {
                        "avatar_index": int(profile_number) % 26,  # Chrome має 26 аватарів
                        "name": f"Bot Profile {profile_number}",
                        "user_name": f"bot_profile_{profile_number}",
                        "is_using_default_avatar": True,
                        "is_using_default_name": False
                    },
                    "browser": {
                        "show_home_button": True,
                        "check_default_browser": False
                    },
                    "bookmark_bar": {
                        "show_on_all_tabs": False
                    },
                    "distribution": {
                        "skip_first_run_ui": True,
                        "import_bookmarks": False,
                        "import_history": False,
                        "import_search_engine": False,
                        "make_chrome_default": False,
                        "make_chrome_default_for_user": False
                    },
                    "first_run_tabs": [],
                    "session": {
                        "restore_on_startup": 1,
                        "startup_urls": ["https://twitter.com"]
                    },
                    "privacy_sandbox": {
                        "first_party_sets_enabled": False
                    }
                }
                
                with open(preferences_path, 'w', encoding='utf-8') as f:
                    json.dump(preferences, f, indent=2)
                
                self.logger.info(f"Created Preferences for {profile_name}")
            
        except Exception as e:
            self.logger.error(f"Error setting up Chrome profile: {e}")
    
    def _get_enhanced_browser_args(self, profile_name):
        """Отримує розширені аргументи для браузера"""
        base_args = self.anti_detection.get_advanced_browser_args()
        
        # Витягуємо номер профілю
        profile_number = profile_name.replace("prof_", "")
        
        # Додаємо специфічні аргументи для унікальності профілю
        enhanced_args = base_args + [
            f"--profile-directory=Default",
            f"--user-data-dir-name=bot_profile_{profile_number}",
            "--no-first-run",
            "--no-default-browser-check", 
            "--disable-default-apps",
            "--disable-background-mode",
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--disable-features=TranslateUI,BlinkGenPropertyTrees",
            "--disable-ipc-flooding-protection",
            "--password-store=basic",
            "--use-mock-keychain",
            "--no-service-autorun",
            "--disable-component-extensions-with-background-pages",
            "--disable-background-networking",
            "--disable-sync",
            "--metrics-recording-only",
            "--no-report-upload",
            "--disable-crash-reporter",
            "--disable-gpu-sandbox",
            "--disable-software-rasterizer",
            "--disable-features=VizDisplayCompositor"
        ]
        
        return enhanced_args
    
    def _get_or_generate_user_agent(self):
        """Отримує або генерує User-Agent для профілю"""
        # Якщо є збережений user agent - використовуємо його
        if self.config.get("user_agent"):
            return self.config["user_agent"]
        
        # Генеруємо новий
        user_agents = self.anti_detection.get_realistic_user_agents()
        selected_user_agent = random.choice(user_agents)
        
        # Зберігаємо в конфіг профілю
        self.config["user_agent"] = selected_user_agent
        self._save_profile_config()
        
        return selected_user_agent
    
    def _get_or_generate_viewport(self):
        """Отримує або генерує розмір viewport для профілю"""
        # Якщо є збережений viewport - використовуємо його
        if self.config.get("viewport_width") and self.config.get("viewport_height"):
            return {
                "width": self.config["viewport_width"],
                "height": self.config["viewport_height"]
            }
        
        # Генеруємо новий
        viewport_sizes = self.anti_detection.get_viewport_sizes()
        selected_viewport = random.choice(viewport_sizes)
        
        # Зберігаємо в конфіг профілю
        self.config["viewport_width"] = selected_viewport["width"]
        self.config["viewport_height"] = selected_viewport["height"]
        self._save_profile_config()
        
        return selected_viewport
    
    def _save_profile_config(self):
        """Зберігає конфігурацію профілю"""
        try:
            config_path = os.path.join(self.profile_path, "config.json")
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Error saving profile config: {e}")
    
    async def _set_browser_title(self, profile_name):
        """Встановлює назву профілю в заголовок браузера"""
        try:
            profile_number = profile_name.replace("prof_", "")
            
            # Встановлюємо титульну сторінку з інформацією про профіль
            await self.page.evaluate(f"""
                document.title = 'Bot Profile {profile_number} - Twitter Automation';
                
                // Додаємо CSS для відображення номера профілю
                const style = document.createElement('style');
                style.textContent = `
                    body::before {{
                        content: 'Profile {profile_number}';
                        position: fixed;
                        top: 10px;
                        right: 10px;
                        background: #1da1f2;
                        color: white;
                        padding: 5px 10px;
                        border-radius: 5px;
                        font-family: Arial, sans-serif;
                        font-size: 12px;
                        z-index: 10000;
                        pointer-events: none;
                        box-shadow: 0 2px 5px rgba(0,0,0,0.2);
                    }}
                `;
                document.head.appendChild(style);
            """)
            
            self.logger.info(f"Set browser title for {profile_name}")
            
        except Exception as e:
            self.logger.error(f"Error setting browser title: {e}")
    
    async def check_auth_status_undetected(self) -> bool:
        """Перевіряє статус авторизації в undetected браузері"""
        try:
            current_url = self.undetected_browser.get_current_url()
            
            # Перевіряємо URL
            if "twitter.com/login" in current_url or "twitter.com/i/flow/login" in current_url:
                return False
            
            # Перевіряємо наявність елементів авторизованого користувача
            from selenium.webdriver.common.by import By
            from selenium.common.exceptions import TimeoutException, NoSuchElementException
            
            try:
                # Шукаємо елементи що вказують на авторизацію
                auth_selectors = [
                    '[data-testid="SideNav_AccountSwitcher_Button"]',
                    '[data-testid="AppTabBar_Profile_Link"]',
                    '[aria-label="Account menu"]',
                    '[data-testid="primaryColumn"]'
                ]
                
                for selector in auth_selectors:
                    try:
                        element = self.browser.find_element(By.CSS_SELECTOR, selector)
                        if element:
                            return True
                    except (NoSuchElementException, TimeoutException):
                        continue
                
                return False
                
            except Exception as e:
                self.logger.warning(f"Error checking auth elements: {e}")
                return False
            
        except Exception as e:
            self.logger.error(f"Error checking auth status: {e}")
            return False
        
    def _load_config(self):
        with open(os.path.join(self.profile_path, "config.json"), "r") as f:
            return json.load(f)
            
    def _load_global_config(self):
        try:
            with open("config.json", "r") as f:
                return json.load(f)
        except Exception:
            return {}
            
    def _load_session(self):
        try:
            with open(os.path.join(self.profile_path, "session.json"), "r") as f:
                return json.load(f)
        except FileNotFoundError:
            return None
            
    def _parse_proxy(self, proxy_url):
        """Parse proxy URL to extract components"""
        if not proxy_url or proxy_url == "http://user:pass@ip:port":
            return None
            
        # Parse proxy URL: http://user:pass@ip:port
        match = re.match(r'http://([^:]+):([^@]+)@([^:]+):(\d+)', proxy_url)
        if match:
            username, password, host, port = match.groups()
            return {
                "server": f"http://{host}:{port}",
                "username": username,
                "password": password
            }
        return None
    
    def _validate_twitter_url(self, url):
        """Валідує та нормалізує Twitter URL"""
        try:
            # Перевіряємо чи це Twitter URL
            if "twitter.com" not in url and "x.com" not in url:
                self.logger.error(f"Not a Twitter URL: {url}")
                return None
            
            # Нормалізуємо URL
            if url.startswith("//"):
                url = "https:" + url
            elif not url.startswith(("http://", "https://")):
                url = "https://" + url
            
            # Перевіряємо чи URL містить необхідні компоненти
            if "/status/" in url:
                # Це твіт
                self.logger.info(f"Valid tweet URL: {url}")
                return url
            elif "/" in url.split("twitter.com/")[-1] or "/" in url.split("x.com/")[-1]:
                # Це профіль
                self.logger.info(f"Valid profile URL: {url}")
                return url
            else:
                self.logger.error(f"Invalid Twitter URL format: {url}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error validating URL {url}: {e}")
            return None
            
    async def init_undetected_browser(self):
        """Ініціалізує повністю невидимий undetected браузер"""
        try:
            headless = self.global_config.get("headless", True)
            
            self.logger.info(f"Creating undetected browser for {os.path.basename(self.profile_path)}")
            
            # Створюємо undetected браузер
            self.browser = self.undetected_browser.create_undetected_browser(headless=headless)
            
            # Налаштовуємо розмір вікна з fingerprint
            fingerprint = self.undetected_browser.fingerprint_manager.get_fingerprint()
            viewport_width = fingerprint['browser']['inner_width']
            viewport_height = fingerprint['browser']['inner_height']
            
            self.browser.set_window_size(viewport_width, viewport_height)
            
            # Переходимо на Twitter
            self.undetected_browser.navigate_to("https://twitter.com")
            
            # Чекаємо завантаження
            try:
                self.undetected_browser.wait_for_element("body", timeout=10)
            except:
                pass  # Ігноруємо якщо елемент не знайшовся
            
            self.logger.info("Undetected browser initialized successfully")
            
            # Перевіряємо авторизацію
            if await self.check_auth_status_undetected():
                self.logger.info("User is authenticated in undetected browser")
            else:
                self.logger.info("User needs authentication in undetected browser")
            
        except Exception as e:
            self.logger.error(f"Error initializing undetected browser: {e}")
            raise
    
    async def init_browser(self):
        """Ініціалізує звичайний Playwright браузер (fallback)"""
        self.playwright = await async_playwright().start()
        
        # Отримуємо проксі для цього профілю (можливо новий)
        if self.proxy_manager:
            proxy_url = await self.proxy_manager.get_proxy_for_profile(self.profile_id)
            if proxy_url:
                self.config["proxy"] = proxy_url
                self.logger.info(f"Using proxy for profile: {proxy_url}")
        
        proxy_config = self._parse_proxy(self.config.get("proxy"))
        headless = self.global_config.get("headless", True)
        
        # Створюємо повний шлях до browser_data
        profile_name = os.path.basename(self.profile_path)
        user_data_dir = os.path.abspath(os.path.join(self.profile_path, "browser_data"))
        
        self.logger.info(f"Profile: {profile_name}")
        self.logger.info(f"Browser data directory: {user_data_dir}")
        self.logger.info(f"Launching browser with headless={headless}")
        
        # Створюємо папку browser_data якщо не існує
        os.makedirs(user_data_dir, exist_ok=True)
        
        # Створюємо унікальний профіль Chrome
        await self._setup_chrome_profile(user_data_dir, profile_name)
        
        # Отримуємо розширені браузер аргументи
        browser_args = self._get_enhanced_browser_args(profile_name)
        
        # Рандомний реалістичний user agent (зберігаємо в конфігу профілю)
        selected_user_agent = self._get_or_generate_user_agent()
        
        # Рандомний розмір viewport (зберігаємо в конфігу профілю)
        selected_viewport = self._get_or_generate_viewport()
        
        launch_args = {
            "headless": headless,
            "args": browser_args,
            "user_agent": selected_user_agent,
            "viewport": selected_viewport,
            "locale": "en-US",
            "timezone_id": "America/New_York",
            "ignore_default_args": ["--enable-automation"],
            "slow_mo": random.randint(50, 150) if not headless else 0,  # Природна швидкість в видимому режимі
        }
        
        if proxy_config:
            launch_args["proxy"] = proxy_config

        # Запускаємо браузер з persistent context
        self.context = await self.playwright.chromium.launch_persistent_context(
            user_data_dir,
            **launch_args
        )
        self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
        self.browser = self.context.browser  # для сумісності з рештою коду

        # Встановлюємо viewport з невеликою варіацією
        viewport_width = selected_viewport["width"] + random.randint(-50, 50)
        viewport_height = selected_viewport["height"] + random.randint(-50, 50)
        await self.page.set_viewport_size({"width": viewport_width, "height": viewport_height})
        
        # Встановлюємо реалістичні заголовки
        realistic_headers = self.anti_detection.get_random_headers()
        realistic_headers['User-Agent'] = selected_user_agent
        await self.page.set_extra_http_headers(realistic_headers)
        
        # Налаштовуємо розширену анти-детекцію
        await self.anti_detection.setup_browser_stealth(self.page)
        
        # Застосовуємо повну рандомізацію пристрою та fingerprints
        await self.anti_detection.apply_full_device_randomization(self.context, self.page)
        
        # Встановлюємо назву профілю в заголовок браузера
        await self._set_browser_title(profile_name)
        
        # Спробуємо відновити сесію або перейти на Twitter
        try:
            # Спочатку спробуємо відновити розширену сесію
            session_restored = await self.session_manager.restore_enhanced_session(self.page, self.profile_path)
            
            if not session_restored:
                # Якщо не вдалося відновити, переходимо на Twitter
                await self.page.goto("https://twitter.com", wait_until="domcontentloaded")
                await self.page.wait_for_timeout(1000)
            
            # Симулюємо людську поведінку
            await self.anti_detection.simulate_human_behavior(self.page)
            
            if await self.check_auth_status():
                self.logger.info("Користувач авторизований")
            else:
                self.logger.warning("Користувач не авторизований - потрібна ручна авторизація")
                
        except Exception as e:
            self.logger.error(f"Помилка ініціалізації: {e}")
            # Fallback до простої навігації
            try:
                await self.page.goto("https://twitter.com", wait_until="domcontentloaded")
            except Exception as fallback_error:
                self.logger.error(f"Fallback navigation failed: {fallback_error}")
        
    async def _navigate_to_url(self, url, description="page"):
        """Enhanced navigation method to handle CORS and anti-bot issues"""
        try:
            self.logger.info(f"Navigating to {description}: {url}")
            
            # Simple navigation
            try:
                await self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
                current_url = self.page.url
                if "twitter.com" in current_url or "x.com" in current_url:
                    navigation_success = True
                    self.logger.info(f"Successfully navigated to: {current_url}")
                else:
                    self.logger.warning(f"Navigation failed, current URL: {current_url}")
            except Exception as nav_error:
                self.logger.warning(f"Navigation failed: {nav_error}")
            
            if not navigation_success:
                self.logger.error("All navigation strategies failed")
                return False
                
            # Wait for page to fully load
            await self.page.wait_for_timeout(500)
            return True
            
        except Exception as e:
            self.logger.error(f"Navigation failed: {str(e)}")
            return False
        
    # async def _check_auth_status(self): # Видалено
    #     """Перевіряє чи користувач авторизований""" # Видалено
    #     try: # Видалено
    #         # Перевіряємо наявність елементів, які з'являються тільки для авторизованих користувачів # Видалено
    #         auth_indicators = [ # Видалено
    #             '[data-testid="SideNav_AccountSwitcher_Button"]', # Видалено
    #             '[data-testid="AppTabBar_Home_Link"]', # Видалено
    #             '[aria-label="Home timeline"]' # Видалено
    #         ] # Видалено
            
    #         for indicator in auth_indicators: # Видалено
    #             try: # Видалено
    #                 element = await self.page.wait_for_selector(indicator, timeout=2000) # Видалено
    #                 if element: # Видалено
    #                     self.logger.info("User is authenticated") # Видалено
    #                     return True # Видалено
    #             except: # Видалено
    #                 continue # Видалено
            
    #         self.logger.warning("User might not be authenticated") # Видалено
    #         return False # Видалено
            
    #     except Exception as e: # Видалено
    #         self.logger.error(f"Error checking auth status: {e}") # Видалено
    #         return False # Видалено
    
    async def like_tweet_undetected(self, tweet_url: str) -> bool:
        """Лайкає твіт через undetected браузер"""
        try:
            self.logger.info(f"Liking tweet with undetected browser: {tweet_url}")
            
            # Переходимо до твіту
            self.undetected_browser.navigate_to(tweet_url)
            
            # Чекаємо завантаження
            import time
            time.sleep(random.uniform(2, 4))
            
            # Знаходимо кнопку лайка
            from selenium.webdriver.common.by import By
            from selenium.common.exceptions import TimeoutException, NoSuchElementException
            
            like_selectors = [
                '[data-testid="like"]',
                '[aria-label*="Like"]',
                '[role="button"][aria-label*="like" i]'
            ]
            
            for selector in like_selectors:
                try:
                    like_button = self.browser.find_element(By.CSS_SELECTOR, selector)
                    if like_button and like_button.is_enabled():
                        # Симулюємо людську поведінку
                        time.sleep(random.uniform(0.5, 1.5))
                        
                        # Клікаємо
                        like_button.click()
                        
                        # Чекаємо результат
                        time.sleep(random.uniform(1, 2))
                        
                        self.logger.info("Tweet liked successfully with undetected browser")
                        return True
                        
                except (NoSuchElementException, TimeoutException):
                    continue
            
            self.logger.warning("Could not find like button")
            return False
            
        except Exception as e:
            self.logger.error(f"Error liking tweet with undetected browser: {e}")
            return False
        
    async def close(self):
        # Properly close all browsers and contexts
        try:
            # Закриваємо undetected браузер
            if hasattr(self, 'undetected_browser') and self.undetected_browser:
                try:
                    self.undetected_browser.close()
                    self.logger.info("Undetected browser closed")
                except Exception as e:
                    self.logger.error(f"Error closing undetected browser: {e}")
            
            # Перевірка: чи всі дії завершені перед закриттям Playwright
            if hasattr(self, 'page') and self.page:
                try:
                    # Чекаємо, поки не буде активних мережевих запитів (networkidle)
                    await self.page.wait_for_load_state('networkidle', timeout=2000)
                except Exception as e:
                    self.logger.warning(f"Network not idle before close: {e}")
            
            # Закриваємо Playwright браузер
            if hasattr(self, 'context') and self.context:
                await self.context.close()
                self.context = None
            if hasattr(self, 'browser') and self.browser and hasattr(self.browser, 'close'):
                await self.browser.close()
                self.browser = None
            if hasattr(self, 'playwright') and self.playwright:
                await self.playwright.stop()
                self.playwright = None
                
        except Exception as e:
            self.logger.error(f"Error during browser/playwright close: {e}")
        
    async def save_session(self):
        """Save enhanced session state"""
        if hasattr(self, 'context'):
            try:
                # Використовуємо розширений session manager
                success = await self.session_manager.save_enhanced_session(self.page, self.profile_path)
                
                if success:
                    self.logger.info("Enhanced session saved successfully")
                    return True
                else:
                    # Fallback до старого методу
                    return await self._save_session_fallback()
                    
            except Exception as e:
                self.logger.error(f"Error saving enhanced session: {e}")
                return await self._save_session_fallback()
    
    async def _save_session_fallback(self):
        """Fallback method for saving session"""
        try:
            storage = await self.context.storage_state()
            session_data = {
                "cookies": storage["cookies"],
                "origins": storage["origins"],
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ")
            }
            
            with open(os.path.join(self.profile_path, "session.json"), "w") as f:
                json.dump(session_data, f, indent=2)
            self.logger.info("Fallback session saved")
            
            # Також зберігаємо дані браузера в окремій папці
            self.logger.info("Browser data saved to profile directory")
            return True
            
        except Exception as e:
            self.logger.error(f"Error in fallback session save: {e}")
            return False
        
    async def like_tweet(self, tweet_url):
        """Like a tweet with enhanced error handling and rate limiting"""
        return await self.retry_manager.execute_with_retry(
            self._like_tweet_impl,
            tweet_url,
            operation_id=f"like_{self.profile_id}_{hash(tweet_url)}",
            page=self.page
        )
    
    async def _like_tweet_impl(self, tweet_url):
        try:
            # Перевіряємо rate limiting
            wait_time = self.rate_limiter.should_wait('like', self.profile_id)
            if wait_time > 0:
                self.logger.info(f"Rate limiting: waiting {wait_time:.1f}s before like")
                await asyncio.sleep(wait_time)
            
            self.logger.info(f"Liking tweet: {tweet_url}")
            
            # Валідуємо URL
            validated_url = self._validate_twitter_url(tweet_url)
            if not validated_url:
                self.logger.error(f"Invalid URL for like: {tweet_url}")
                return False
            
            # Use enhanced navigation method
            if not await self._navigate_to_url(validated_url, "tweet"):
                return False
            
            # --- Перевірка: чи це основний твіт, а не коментар (reply) ---
            try:
                tweet_article = await self.page.wait_for_selector('article[data-testid="tweet"]', timeout=4000)
                if not tweet_article:
                    self.logger.error("Main tweet article not found on page")
                    return False
                is_reply = False
                # 1. DOM: data-testid="reply" (універсально для всіх мов)
                reply_dom = await tweet_article.query_selector('[data-testid="reply"]')
                if reply_dom:
                    is_reply = True
                # 2. DOM: aria-label містить 'reply' (будь-яка мова, case-insensitive)
                if not is_reply:
                    all_with_aria = await tweet_article.query_selector_all('[aria-label]')
                    for el in all_with_aria:
                        aria = await el.get_attribute('aria-label')
                        if aria and 'reply' in aria.lower():
                            is_reply = True
                            break
                # 3. DOM: посилання на parent tweet у верхній частині (часто replies мають таке)
                if not is_reply:
                    header_links = await tweet_article.query_selector_all('a[href*="/status/"]')
                    for link in header_links:
                        href = await link.get_attribute('href')
                        if href and '/status/' in href:
                            # Якщо посилання не на цей твіт — це reply
                            if not validated_url.endswith(href):
                                is_reply = True
                                break
                if is_reply:
                    self.logger.info("This tweet is a reply/comment (detected by DOM, language-agnostic). Skipping like.")
                    return False
            except Exception as e:
                self.logger.warning(f"Could not reliably determine if tweet is a reply (DOM): {e}")
            
            like_selectors = [
                '[data-testid="like"]',
                '[data-testid="likeButton"]',
                '[aria-label="Like"]',
                '[aria-label="Unlike"]',
                'div[role="button"]:has-text("Like")',
                'div[role="button"]:has-text("Unlike")'
            ]
            
            MAX_ATTEMPTS = 3
            for attempt in range(1, MAX_ATTEMPTS + 1):
                like_button = None
                for selector in like_selectors:
                    try:
                        like_button = await self.page.wait_for_selector(selector, timeout=3000)
                        if like_button:
                            self.logger.info(f"Found like button with selector: {selector}")
                            break
                    except:
                        continue
                if not like_button:
                    self.logger.error("Like button not found with any selector")
                    return False
                # --- Перевірка: чи лайк вже стоїть ---
                try:
                    aria_label = await like_button.get_attribute("aria-label")
                    btn_text = (await like_button.text_content() or "").lower()
                    if (aria_label and "unlike" in aria_label.lower()) or ("unlike" in btn_text):
                        self.logger.info("Tweet is already liked. Skipping.")
                        return True
                except Exception as e:
                    self.logger.warning(f"Could not check like status: {e}")
                # Якщо лайк не стоїть — пробуємо поставити
                await like_button.click()
                await self.page.wait_for_timeout(700)
                
                # Перевіряємо чи з'явилася капча після кліку
                captcha_handled = await self.captcha_handler.handle_captcha(self.page)
                if not captcha_handled:
                    self.logger.warning("Captcha detected but not handled successfully")
                    # Не повертаємо False одразу, можливо капча не критична
                
                # Симулюємо людську поведінку після дії
                await self.anti_detection.simulate_human_behavior(self.page)
                
                # Перевіряємо ще раз після кліку
                try:
                    aria_label = await like_button.get_attribute("aria-label")
                    btn_text = (await like_button.text_content() or "").lower()
                    if (aria_label and "unlike" in aria_label.lower()) or ("unlike" in btn_text):
                        self.logger.info(f"Tweet liked successfully on attempt {attempt}")
                        # Записуємо успішну дію для rate limiting
                        self.rate_limiter.record_action('like', self.profile_id)
                        return True
                except Exception as e:
                    self.logger.warning(f"Could not check like status after click: {e}")
                self.logger.info(f"Like not set, attempt {attempt} failed. Retrying...")
                await asyncio.sleep(random.uniform(1, 3))  # Пауза перед повтором
                
            self.logger.error("Failed to like tweet after multiple attempts")
            return False
            
        except Exception as e:
            self.logger.error(f"Like failed: {str(e)}")
            
            # Перевіряємо чи це помилка через капчу
            page_content = await self.page.content() if hasattr(self, 'page') else ""
            if any(word in page_content.lower() for word in ['captcha', 'verification', 'security check']):
                self.logger.warning("Like failed possibly due to captcha")
            
            # Перевіряємо чи це помилка проксі
            error_str = str(e).lower()
            proxy_error_indicators = [
                'proxy', 'connection', 'timeout', 'network', 'dns',
                'net::err', 'connection refused', 'connection reset'
            ]
            
            if any(indicator in error_str for indicator in proxy_error_indicators):
                self.logger.warning("Like failed possibly due to proxy issues")
                if self.proxy_manager:
                    self.proxy_manager.mark_proxy_failed(self.profile_id, str(e))
            
            raise  # Піднімаємо виняток для retry manager
            
    async def follow_user(self, profile_url):
        try:
            self.logger.info(f"Following user: {profile_url}")
            
            # Handle username input (e.g., @username or username)
            if not profile_url.startswith(('http://', 'https://')):
                # Remove @ if present and construct Twitter profile URL
                username = profile_url.lstrip('@')
                profile_url = f"https://twitter.com/{username}"
                self.logger.info(f"Constructed profile URL: {profile_url}")
            
            # Use enhanced navigation method
            if not await self._navigate_to_url(profile_url, "profile"):
                return False
            
            # Wait a bit more for page to fully load
            await self.page.wait_for_timeout(200)

            # Check if already following (до пошуку кнопки)
            following_indicators = [
                'span:has-text("Following")',
                'span:has-text("Підписаний")',
                '[data-testid="unfollowButton"]',
                '[aria-label="Following"]',
                'span:has-text("Seguindo")'
            ]
            for indicator in following_indicators:
                try:
                    following_element = await self.page.query_selector(indicator)
                    if following_element:
                        self.logger.info(f"Already following this user (found: {indicator})")
                        return True
                except:
                    continue

            # Спробуємо різні селектори для кнопки фоллову
            follow_selectors = [
                '[data-testid="followButton"]',
                '[data-testid="follow"]',
                '[aria-label="Follow"]',
                'div[role="button"]:has-text("Follow")',
                'div[role="button"]:has-text("Підписатися")',
                'div[role="button"]:has-text("Seguir")',
                'span:has-text("Follow")',
                'span:has-text("Підписатися")',
                'span:has-text("Seguir")',
                'div[data-testid="followButton"] span',
                'div[data-testid="follow"] span'
            ]

            follow_button = None
            for selector in follow_selectors:
                try:
                    follow_button = await self.page.wait_for_selector(selector, timeout=1500)
                    if follow_button:
                        is_visible = await follow_button.is_visible()
                        is_enabled = await follow_button.is_enabled()
                        self.logger.info(f"Found follow button with selector: {selector}, visible: {is_visible}, enabled: {is_enabled}")
                        if is_visible and is_enabled:
                            break
                        else:
                            follow_button = None
                except:
                    continue

            if not follow_button:
                # Try to find buttons by text content (швидкий fallback)
                try:
                    buttons = await self.page.query_selector_all('div[role="button"]')
                    for button in buttons:
                        try:
                            text = await button.text_content()
                            if text and ("follow" in text.lower() or "segui" in text.lower() or "підписатися" in text.lower()):
                                follow_button = button
                                self.logger.info(f"Found follow button by text content: {text}")
                                break
                        except:
                            continue
                except Exception as e:
                    self.logger.warning(f"Error searching by text content: {e}")

            if not follow_button:
                self.logger.error("Follow button not found with any selector")
                return False

            # Клікаємо на кнопку фоллову
            try:
                button_text = await follow_button.text_content()
                self.logger.info(f"Clicking button with text: '{button_text}'")
                await follow_button.click()
                await self.page.wait_for_timeout(500)
                self.logger.info("User followed successfully")
                return True
            except Exception as click_error:
                self.logger.error(f"Error clicking follow button: {click_error}")
                return False
                
        except Exception as e:
            self.logger.error(f"Follow failed: {str(e)}")
            return False
            
    async def retweet(self, tweet_url):
        try:
            self.logger.info(f"Retweeting: {tweet_url}")
            
            # Валідуємо URL
            validated_url = self._validate_twitter_url(tweet_url)
            if not validated_url:
                self.logger.error(f"Invalid URL for retweet: {tweet_url}")
                return False
            
            # Use enhanced navigation method
            if not await self._navigate_to_url(validated_url, "tweet"):
                return False
            
            # Спробуємо різні селектори для кнопки репосту
            retweet_selectors = [
                '[data-testid="retweet"]',
                '[data-testid="retweetButton"]',
                '[aria-label="Retweet"]',
                '[aria-label="Repost"]',
                'div[role="button"]:has-text("Repost")',
                'div[role="button"]:has-text("Retweet")'
            ]
            
            retweet_button = None
            for selector in retweet_selectors:
                try:
                    retweet_button = await self.page.wait_for_selector(selector, timeout=3000)
                    if retweet_button:
                        self.logger.info(f"Found retweet button with selector: {selector}")
                        break
                except:
                    continue
            
            if not retweet_button:
                self.logger.error("Retweet button not found with any selector")
                return False
            
            # Клікаємо на кнопку репосту
            await retweet_button.click()
            await self.page.wait_for_timeout(500)
            
            # Спробуємо знайти кнопку підтвердження репосту
            confirm_selectors = [
                '[data-testid="retweetConfirm"]',
                '[data-testid="retweetButton"]',
                'div[role="button"]:has-text("Repost")',
                'div[role="button"]:has-text("Retweet")',
                '[aria-label="Repost"]',
                '[aria-label="Retweet"]'
            ]
            
            confirm_button = None
            for selector in confirm_selectors:
                try:
                    confirm_button = await self.page.wait_for_selector(selector, timeout=3000)
                    if confirm_button:
                        self.logger.info(f"Found confirm button with selector: {selector}")
                        break
                except:
                    continue
            
            if confirm_button:
                await confirm_button.click()
                await self.page.wait_for_timeout(500)
                self.logger.info("Tweet retweeted successfully")
                return True
            else:
                # Можливо репост вже зроблено або не потрібно підтвердження
                self.logger.info("No confirm button found, assuming retweet was successful")
                return True
                
        except Exception as e:
            self.logger.error(f"Retweet failed: {str(e)}")
            return False
            
    async def visit_profile(self, profile_url):
        try:
            self.logger.info(f"Visiting profile: {profile_url}")
            await self.page.goto(profile_url, wait_until="networkidle")
            
            # Wait a bit to simulate real user behavior
            await self.page.wait_for_timeout(300)
            
            # Scroll down a bit to simulate browsing
            await self.page.evaluate("window.scrollBy(0, 500)")
            await self.page.wait_for_timeout(500)
            
            self.logger.info("Profile visited successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Visit profile failed: {str(e)}")
            return False

    async def open_browser_for_login(self):
        """Open browser for manual login"""
        try:
            self.logger.info(f"Opening browser for manual login: {self.profile_path}")
            
            # Ініціалізуємо браузер
            await self.init_browser()
            
            # Відкриваємо Twitter
            await self.page.goto("https://twitter.com/login", wait_until="networkidle")
            
            self.logger.info("Browser opened for manual login")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to open browser for login: {str(e)}")
            return False

    async def check_auth_status(self):
        """Перевіряє чи користувач авторизований"""
        try:
            # Перевіряємо наявність елементів авторизованого користувача
            auth_indicators = [
                '[data-testid="SideNav_AccountSwitcher_Button"]',
                '[data-testid="AppTabBar_Home_Link"]',
                '[aria-label="Home timeline"]',
                '[data-testid="primaryColumn"]'
            ]
            
            for indicator in auth_indicators:
                try:
                    element = await self.page.wait_for_selector(indicator, timeout=3000)
                    if element:
                        self.logger.info("Користувач авторизований")
                        return True
                except:
                    continue
            
            # Додаткова перевірка через URL
            current_url = self.page.url
            if "twitter.com/home" in current_url or "x.com/home" in current_url:
                self.logger.info("Користувач авторизований (home page)")
                return True
            
            self.logger.warning("Користувач не авторизований")
            return False
            
        except Exception as e:
            self.logger.error(f"Помилка перевірки авторизації: {e}")
            return False

    async def auto_login_if_needed(self):
        """Автоматично авторизується якщо потрібно"""
        try:
            # Спочатку переходимо на Twitter
            await self.page.goto("https://twitter.com", wait_until="domcontentloaded")
            await self.page.wait_for_timeout(500)
            
            # Перевіряємо чи вже авторизовані
            if await self.check_auth_status():
                self.logger.info("Вже авторизований")
                return True
            
            # Якщо не авторизовані, переходимо на сторінку логіну
            await self.page.goto("https://twitter.com/login", wait_until="domcontentloaded")
            await self.page.wait_for_timeout(200)
            
            self.logger.info("Потрібна ручна авторизація")
            return False
            
        except Exception as e:
            self.logger.error(f"Помилка автоматичної авторизації: {e}")
            return False

    def _assign_proxy_if_needed(self):
        """Автоматично призначає проксі з файлу proxies.txt до профілю"""
        config_path = os.path.join(self.profile_path, "config.json")
        if not os.path.exists(config_path):
            return
        
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        
        # Перевіряємо чи вже є валідний проксі
        if config.get("proxy") and config["proxy"] != "http://user:pass@ip:port" and config["proxy"] != "":
            self.logger.info(f"Проксі вже призначено: {config['proxy']}")
            return
        
        # Читаємо проксі з файлу
        proxies_path = os.path.join(os.getcwd(), "proxies.txt")
        if not os.path.exists(proxies_path):
            self.logger.warning("Файл proxies.txt не знайдено")
            return
        
        with open(proxies_path, "r", encoding="utf-8") as f:
            proxies = [line.strip() for line in f if line.strip()]
        
        if not proxies:
            self.logger.warning("Файл proxies.txt порожній")
            return
        
        # Знаходимо індекс профілю для детермінованого призначення
        profiles_dir = os.path.dirname(self.profile_path)
        all_profiles = sorted([d for d in os.listdir(profiles_dir) 
                             if os.path.isdir(os.path.join(profiles_dir, d)) and d.startswith("prof_")])
        
        if not all_profiles:
            self.logger.warning("Профілі не знайдено")
            return
        
        try:
            idx = all_profiles.index(os.path.basename(self.profile_path))
            proxy_line = proxies[idx % len(proxies)]
            
            # Парсимо проксі
            parts = proxy_line.split(":")
            if len(parts) == 4:
                ip, port, user, pwd = parts
                proxy_url = f"http://{user}:{pwd}@{ip}:{port}"
            else:
                proxy_url = proxy_line
            
            # Оновлюємо конфігурацію
            config["proxy"] = proxy_url
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Призначено проксі: {proxy_url}")
            
        except Exception as e:
            self.logger.error(f"Помилка при призначенні проксі: {str(e)}")

    async def comment_tweet(self, tweet_url, comment_text):
        try:
            self.logger.info(f"Commenting on tweet: {tweet_url} with text: {comment_text}")
            validated_url = self._validate_twitter_url(tweet_url)
            if not validated_url:
                self.logger.error(f"Invalid URL for comment: {tweet_url}")
                return False
            if not await self._navigate_to_url(validated_url, "tweet"):
                return False
            # Click reply button
            reply_selectors = [
                '[data-testid="reply"]',
                '[aria-label="Reply"]',
                'div[role="button"][data-testid="reply"]',
                'div[role="button"]:has-text("Reply")'
            ]
            reply_button = None
            for selector in reply_selectors:
                try:
                    reply_button = await self.page.wait_for_selector(selector, timeout=4000)
                    if reply_button:
                        self.logger.info(f"Found reply button with selector: {selector}")
                        break
                except:
                    continue
            if not reply_button:
                self.logger.error("Reply button not found")
                return False
            await reply_button.click()
            await self.page.wait_for_timeout(500)
            # Find textarea for comment
            textarea_selectors = [
                'div[role="dialog"] div[role="textbox"]',
                'div[aria-label="Tweet text"]',
                'div[role="textbox"]'
            ]
            textarea = None
            for selector in textarea_selectors:
                try:
                    textarea = await self.page.wait_for_selector(selector, timeout=4000)
                    if textarea:
                        self.logger.info(f"Found textarea with selector: {selector}")
                        break
                except:
                    continue
            if not textarea:
                self.logger.error("Textarea for comment not found")
                return False
            await textarea.fill(comment_text)
            await self.page.wait_for_timeout(500)
            # Click reply/send button (оновлено)
            send_selectors = [
                'div[data-testid="tweetButtonInline"]',
                'div[role="button"][data-testid="tweetButtonInline"]',
                'div[role="button"]:has-text("Reply")',
                'div[role="button"]:has-text("Відповісти")',
                'div[role="button"][aria-label="Reply"]',
                'div[role="button"][aria-label="Відповісти"]',
                'div[role="button"]:text("Reply")',
                'div[role="button"]:text("Відповісти")'
            ]
            send_button = None
            for selector in send_selectors:
                try:
                    send_button = await self.page.wait_for_selector(selector, timeout=4000)
                    if send_button:
                        self.logger.info(f"Found send button with selector: {selector}")
                        await send_button.click()
                        break
                except:
                    continue
            # Якщо кнопку не знайдено або не натиснуто — пробуємо натиснути Enter у textarea
            if not send_button:
                self.logger.warning("Send/Reply button not found, trying Enter in textarea")
                try:
                    await textarea.press('Enter')
                except Exception as e:
                    self.logger.error(f"Failed to press Enter in textarea: {e}")
                # --- 100% патч для кнопки tweetButton ---
                try:
                    # 1. Викликати подію input/change на textarea
                    await self.page.evaluate("""(el) => {
                        el.dispatchEvent(new Event('input', { bubbles: true }));
                        el.dispatchEvent(new Event('change', { bubbles: true }));
                    }""", textarea)
                    self.logger.info("Dispatched input/change on textarea")
                except Exception as e:
                    self.logger.warning(f"Dispatch input/change failed: {e}")
                try:
                    # 2. Зняти фокус з textarea
                    await self.page.evaluate('(el) => el.blur()', textarea)
                    await self.page.wait_for_timeout(500)
                    self.logger.info("Blurred textarea")
                except Exception as e:
                    self.logger.warning(f"Blur textarea failed: {e}")
                try:
                    # 3. Дочекатися, поки кнопка стане активною
                    await self.page.wait_for_selector('button[data-testid="tweetButton"]:not([disabled])', timeout=5000)
                    self.logger.info("Reply button is now enabled")
                except Exception as e:
                    self.logger.error(f"Reply button did not become enabled: {e}")
                try:
                    # 4. Клікнути по кнопці через JS
                    await self.page.evaluate("""
                        () => {
                            const btn = document.querySelector('button[data-testid="tweetButton"]:not([disabled])');
                            if (btn) btn.click();
                        }
                    """)
                    await self.page.wait_for_timeout(500)
                    self.logger.info("Clicked enabled reply button via JS")
                except Exception as e:
                    self.logger.error(f"JS click on enabled reply button failed: {e}")
            await self.page.wait_for_timeout(200)
            self.logger.info("Comment posted successfully")
            return True
        except Exception as e:
            self.logger.error(f"Comment failed: {str(e)}")
            return False

    async def subscribe_to_topic(self, topic_name):
        try:
            self.logger.info(f"Subscribing to topic: {topic_name}")
            
            # Navigate to Twitter topics page
            topics_url = "https://twitter.com/explore/tabs/trending"
            if not await self._navigate_to_url(topics_url, "topics page"):
                return False
            
            # Wait for topics to load
            await self.page.wait_for_timeout(300)
            
            # Search for the specific topic
            search_selectors = [
                '[data-testid="SearchBox_Search_Input"]',
                'input[placeholder*="Search"]',
                'input[aria-label*="Search"]'
            ]
            
            search_box = None
            for selector in search_selectors:
                try:
                    search_box = await self.page.wait_for_selector(selector, timeout=3000)
                    if search_box:
                        self.logger.info(f"Found search box with selector: {selector}")
                        break
                except:
                    continue
            
            if not search_box:
                self.logger.error("Search box not found")
                return False
            
            # Enter topic name and search
            await search_box.fill(topic_name)
            await search_box.press("Enter")
            await self.page.wait_for_timeout(500)
            
            # Look for follow/subscribe button for the topic
            follow_selectors = [
                '[data-testid="followButton"]',
                '[data-testid="follow"]',
                '[aria-label="Follow"]',
                'div[role="button"]:has-text("Follow")',
                'span:has-text("Follow")'
            ]
            
            follow_button = None
            for selector in follow_selectors:
                try:
                    follow_button = await self.page.wait_for_selector(selector, timeout=3000)
                    if follow_button:
                        self.logger.info(f"Found follow button with selector: {selector}")
                        break
                except:
                    continue
            
            if not follow_button:
                self.logger.error("Follow button for topic not found")
                return False
            
            # Click follow button
            await follow_button.click()
            await self.page.wait_for_timeout(500)
            
            self.logger.info(f"Successfully subscribed to topic: {topic_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Subscribe to topic failed: {str(e)}")
            return False

    async def subscribe_to_space(self, space_url):
        try:
            self.logger.info(f"Subscribing to space: {space_url}")
            
            # Navigate to the space
            if not await self._navigate_to_url(space_url, "space"):
                return False
            
            # Wait for space to load
            await self.page.wait_for_timeout(300)
            
            # Look for follow/subscribe button for the space
            follow_selectors = [
                '[data-testid="followButton"]',
                '[data-testid="follow"]',
                '[aria-label="Follow"]',
                'div[role="button"]:has-text("Follow")',
                'span:has-text("Follow")'
            ]
            
            follow_button = None
            for selector in follow_selectors:
                try:
                    follow_button = await self.page.wait_for_selector(selector, timeout=3000)
                    if follow_button:
                        self.logger.info(f"Found follow button with selector: {selector}")
                        break
                except:
                    continue
            
            if not follow_button:
                self.logger.error("Follow button for space not found")
                return False
            
            # Click follow button
            await follow_button.click()
            await self.page.wait_for_timeout(500)
            
            self.logger.info(f"Successfully subscribed to space: {space_url}")
            return True
            
        except Exception as e:
            self.logger.error(f"Subscribe to space failed: {str(e)}")
            return False

    async def report_user(self, username):
        """
        Автоматично надсилає скаргу на профіль користувача за прояви ненависті (hate speech).
        """
        try:
            profile_url = f"https://twitter.com/{username.lstrip('@')}"
            await self.page.goto(profile_url, wait_until="networkidle")
            await self.page.wait_for_timeout(100)

            # Відкрити меню (три крапки)
            more_button = await self.page.wait_for_selector('div[aria-label="More user actions"], div[aria-label="More"]', timeout=5000)
            if more_button:
                await more_button.click()
                self.logger.info("Натиснуто кнопку 'More'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено кнопку 'More'")
                return False

            # Знайти кнопку 'Поскаржитися'
            report_button = await self.page.wait_for_selector('div[role="menuitem"]:has-text("Поскаржитися")', timeout=5000)
            if report_button:
                await report_button.click()
                self.logger.info("Натиснуто 'Поскаржитися'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено кнопку 'Поскаржитися'")
                return False

            # Вибрати 'Прояви ненависті'
            hate_label = await self.page.wait_for_selector('label:has-text("Прояви ненависті")', timeout=5000)
            if hate_label:
                await hate_label.click()
                self.logger.info("Вибрано 'Прояви ненависті'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено 'Прояви ненависті'")
                return False

            # Натиснути 'Далі'
            next_button = await self.page.wait_for_selector('button[data-testid="ChoiceSelectionNextButton"], button:has-text("Далі")', timeout=5000)
            if next_button:
                await next_button.click()
                self.logger.info("Натиснуто 'Далі' після 'Прояви ненависті'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено кнопку 'Далі' після 'Прояви ненависті'")
                return False

            # Вибрати 'Згадки про акти насильства на ґрунті ненависті'
            violence_label = await self.page.wait_for_selector('label:has-text("Згадки про акти насильства на ґрунті ненависті")', timeout=5000)
            if violence_label:
                await violence_label.click()
                self.logger.info("Вибрано 'Згадки про акти насильства на ґрунті ненависті'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено 'Згадки про акти насильства на ґрунті ненависті'")
                return False

            # Натиснути 'Далі' вдруге
            next_button2 = await self.page.wait_for_selector('button[data-testid="ChoiceSelectionNextButton"], button:has-text("Далі")', timeout=5000)
            if next_button2:
                await next_button2.click()
                self.logger.info("Натиснуто 'Далі' після 'Згадки про акти насильства'")
                await self.page.wait_for_timeout(500)
            else:
                self.logger.error("Не знайдено кнопку 'Далі' після 'Згадки про акти насильства'")
                return False

            self.logger.info(f"Скарга на @{username} відправлена (hate speech)")
            return True
        except Exception as e:
            self.logger.error(f"report_user error: {e}")
            return False
