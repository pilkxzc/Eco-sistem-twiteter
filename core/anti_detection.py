"""
Модуль для розширеної анти-детекції браузера та обходу систем захисту
"""
import random
import asyncio
import time
import uuid
import hashlib
import base64
import json
import os
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional


class DeviceFingerprintManager:
    """Управляє створенням унікальних device fingerprints для кожного профілю"""
    
    def __init__(self, profile_path):
        self.profile_path = profile_path
        self.fingerprint_file = os.path.join(profile_path, "device_fingerprint.json")
        self.logger = logging.getLogger(f'DeviceFingerprint_{os.path.basename(profile_path)}')
        
        # Завантажуємо або створюємо fingerprint
        self.fingerprint = self._load_or_create_fingerprint()
    
    def _load_or_create_fingerprint(self):
        """Завантажує існуючий або створює новий device fingerprint"""
        if os.path.exists(self.fingerprint_file):
            try:
                with open(self.fingerprint_file, 'r', encoding='utf-8') as f:
                    fingerprint = json.load(f)
                self.logger.info("Завантажено існуючий device fingerprint")
                return fingerprint
            except Exception as e:
                self.logger.error(f"Помилка завантаження fingerprint: {e}")
        
        # Створюємо новий fingerprint
        fingerprint = self._generate_device_fingerprint()
        self._save_fingerprint(fingerprint)
        self.logger.info("Створено новий device fingerprint")
        return fingerprint
    
    def _generate_device_fingerprint(self):
        """Генерує повністю унікальний device fingerprint"""
        
        # Базові системні характеристики
        hardware_specs = self._generate_hardware_specs()
        browser_specs = self._generate_browser_specs()
        canvas_fingerprint = self._generate_canvas_fingerprint()
        webgl_fingerprint = self._generate_webgl_fingerprint()
        audio_fingerprint = self._generate_audio_fingerprint()
        
        # Часові та локаційні дані
        timezone_data = self._generate_timezone_data()
        language_data = self._generate_language_data()
        
        # Мережеві характеристики
        network_data = self._generate_network_data()
        
        fingerprint = {
            "device_id": str(uuid.uuid4()),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "hardware": hardware_specs,
            "browser": browser_specs,
            "canvas": canvas_fingerprint,
            "webgl": webgl_fingerprint,
            "audio": audio_fingerprint,
            "timezone": timezone_data,
            "language": language_data,
            "network": network_data,
            "permissions": self._generate_permissions(),
            "plugins": self._generate_plugins(),
            "fonts": self._generate_fonts()
        }
        
        return fingerprint
    
    def _save_fingerprint(self, fingerprint):
        """Зберігає fingerprint у файл"""
        try:
            os.makedirs(os.path.dirname(self.fingerprint_file), exist_ok=True)
            with open(self.fingerprint_file, 'w', encoding='utf-8') as f:
                json.dump(fingerprint, f, indent=2, ensure_ascii=False)
            self.logger.info("Device fingerprint збережено")
        except Exception as e:
            self.logger.error(f"Помилка збереження fingerprint: {e}")
    
    def _generate_hardware_specs(self):
        """Генерує рандомні hardware характеристики"""
        cpu_cores = random.choice([2, 4, 6, 8, 12, 16])
        ram_gb = random.choice([4, 8, 16, 32, 64])
        
        gpu_vendors = ["NVIDIA", "AMD", "Intel"]
        gpu_models = {
            "NVIDIA": ["RTX 4090", "RTX 4080", "RTX 3080", "GTX 1660", "RTX 3060"],
            "AMD": ["RX 7800 XT", "RX 6700 XT", "RX 5700", "RX 580"],
            "Intel": ["Iris Xe", "UHD Graphics 630", "HD Graphics 520"]
        }
        
        gpu_vendor = random.choice(gpu_vendors)
        gpu_model = random.choice(gpu_models[gpu_vendor])
        
        return {
            "cpu_cores": cpu_cores,
            "memory_gb": ram_gb,
            "gpu_vendor": gpu_vendor,
            "gpu_model": gpu_model,
            "platform": random.choice(["Win32", "MacIntel", "Linux x86_64"]),
            "hardware_concurrency": cpu_cores,
            "device_memory": ram_gb,
            "max_touch_points": random.choice([0, 1, 5, 10])
        }
    
    def _generate_browser_specs(self):
        """Генерує рандомні browser характеристики"""
        screen_widths = [1920, 1366, 1536, 1440, 2560, 3840]
        screen_heights = [1080, 768, 864, 900, 1440, 2160]
        
        screen_width = random.choice(screen_widths)
        screen_height = random.choice(screen_heights)
        
        return {
            "screen_width": screen_width,
            "screen_height": screen_height,
            "available_width": screen_width,
            "available_height": screen_height - random.choice([40, 48, 60]),  # taskbar
            "color_depth": random.choice([24, 32]),
            "pixel_depth": random.choice([24, 32]),
            "device_pixel_ratio": random.choice([1, 1.25, 1.5, 2]),
            "inner_width": screen_width - random.randint(0, 100),
            "inner_height": screen_height - random.randint(100, 200),
            "outer_width": screen_width,
            "outer_height": screen_height
        }
    
    def _generate_canvas_fingerprint(self):
        """Генерує унікальний Canvas fingerprint"""
        # Створюємо унікальну базу для Canvas
        unique_seed = str(uuid.uuid4())
        canvas_hash = hashlib.md5(unique_seed.encode()).hexdigest()
        
        return {
            "hash": canvas_hash,
            "text_rendering_data": base64.b64encode(unique_seed.encode()).decode(),
            "geometry_data": hashlib.sha256(unique_seed.encode()).hexdigest()[:16]
        }
    
    def _generate_webgl_fingerprint(self):
        """Генерує унікальний WebGL fingerprint"""
        vendors = ["Google Inc.", "Mozilla", "Apple Inc."]
        renderers = [
            "ANGLE (NVIDIA GeForce RTX 3080 Direct3D11 vs_5_0 ps_5_0)",
            "ANGLE (AMD Radeon RX 6700 XT Direct3D11 vs_5_0 ps_5_0)",
            "ANGLE (Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0)"
        ]
        
        return {
            "vendor": random.choice(vendors),
            "renderer": random.choice(renderers),
            "version": f"WebGL 1.0 (OpenGL ES 2.0 Chromium)",
            "shading_language_version": "WebGL GLSL ES 1.0 (OpenGL ES GLSL ES 1.0 Chromium)",
            "extensions": random.sample([
                "WEBKIT_EXT_texture_filter_anisotropic",
                "EXT_texture_filter_anisotropic", 
                "WEBKIT_WEBGL_compressed_texture_s3tc",
                "WEBGL_compressed_texture_s3tc",
                "OES_texture_float",
                "OES_texture_half_float"
            ], k=random.randint(3, 6))
        }
    
    def _generate_audio_fingerprint(self):
        """Генерує унікальний Audio fingerprint"""
        unique_seed = str(uuid.uuid4())
        audio_hash = hashlib.sha256(unique_seed.encode()).hexdigest()[:32]
        
        return {
            "hash": audio_hash,
            "sample_rate": random.choice([44100, 48000]),
            "buffer_size": random.choice([128, 256, 512, 1024])
        }
    
    def _generate_timezone_data(self):
        """Генерує рандомні timezone дані"""
        timezones = [
            "America/New_York", "America/Los_Angeles", "Europe/London", 
            "Europe/Berlin", "Europe/Paris", "Asia/Tokyo", "Asia/Shanghai",
            "Australia/Sydney", "America/Chicago", "Europe/Amsterdam"
        ]
        
        selected_tz = random.choice(timezones)
        
        return {
            "timezone": selected_tz,
            "timezone_offset": random.choice([-480, -420, -360, -300, -240, 0, 60, 120, 480, 540]),
            "dst_offset": random.choice([0, 60])
        }
    
    def _generate_language_data(self):
        """Генерує рандомні мовні налаштування"""
        languages = [
            ["en-US", "en"], ["en-GB", "en"], ["de-DE", "de"], 
            ["fr-FR", "fr"], ["es-ES", "es"], ["it-IT", "it"],
            ["ja-JP", "ja"], ["zh-CN", "zh"], ["pt-BR", "pt"]
        ]
        
        selected_lang = random.choice(languages)
        
        return {
            "language": selected_lang[0],
            "languages": selected_lang,
            "accept_language": f"{selected_lang[0]},q=0.9,en;q=0.8"
        }
    
    def _generate_network_data(self):
        """Генерує рандомні мережеві характеристики"""
        connection_types = ["4g", "wifi", "ethernet", "3g"]
        
        return {
            "connection_type": random.choice(connection_types),
            "downlink": round(random.uniform(1.0, 100.0), 2),
            "effective_type": random.choice(["slow-2g", "2g", "3g", "4g"]),
            "rtt": random.randint(50, 500)
        }
    
    def _generate_permissions(self):
        """Генерує рандомні permissions"""
        return {
            "notifications": random.choice(["granted", "denied", "default"]),
            "geolocation": random.choice(["granted", "denied", "default"]),
            "camera": random.choice(["granted", "denied", "default"]),
            "microphone": random.choice(["granted", "denied", "default"])
        }
    
    def _generate_plugins(self):
        """Генерує список рандомних plugins"""
        all_plugins = [
            "Chrome PDF Plugin", "Chromium PDF Plugin", "Microsoft Edge PDF Plugin",
            "Chrome PDF Viewer", "WebKit built-in PDF", "Adobe Acrobat",
            "Widevine Content Decryption Module", "ClearKey CDM"
        ]
        
        return random.sample(all_plugins, k=random.randint(2, 5))
    
    def _generate_fonts(self):
        """Генерує список рандомних шрифтів"""
        common_fonts = [
            "Arial", "Times New Roman", "Courier New", "Helvetica", "Georgia",
            "Verdana", "Comic Sans MS", "Trebuchet MS", "Arial Black", "Impact",
            "Lucida Console", "Tahoma", "Palatino", "Garamond", "Bookman"
        ]
        
        system_fonts = [
            "Segoe UI", "Roboto", "San Francisco", "Ubuntu", "Cantarell",
            "DejaVu Sans", "Liberation Sans", "Noto Sans", "Source Sans Pro"
        ]
        
        all_fonts = common_fonts + system_fonts
        return random.sample(all_fonts, k=random.randint(8, 15))
    
    def _save_fingerprint(self, fingerprint):
        """Зберігає fingerprint в файл"""
        try:
            os.makedirs(os.path.dirname(self.fingerprint_file), exist_ok=True)
            with open(self.fingerprint_file, 'w', encoding='utf-8') as f:
                json.dump(fingerprint, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Помилка збереження fingerprint: {e}")
    
    def get_fingerprint(self):
        """Повертає device fingerprint"""
        return self.fingerprint
    
    def get_current_fingerprint(self):
        """Повертає поточний fingerprint"""
        return self.fingerprint
    
    def generate_realistic_fingerprint(self):
        """Генерує новий реалістичний fingerprint"""
        fingerprint = self._generate_device_fingerprint()
        self.fingerprint = fingerprint
        self._save_fingerprint(fingerprint)
        return fingerprint
    
    def apply_to_page(self, page):
        """Застосовує fingerprint до сторінки"""
        return page.add_init_script(f"""
            // Hardware fingerprint
            Object.defineProperty(navigator, 'hardwareConcurrency', {{
                get: () => {self.fingerprint['hardware']['hardware_concurrency']}
            }});
            
            Object.defineProperty(navigator, 'deviceMemory', {{
                get: () => {self.fingerprint['hardware']['device_memory']}
            }});
            
            Object.defineProperty(navigator, 'platform', {{
                get: () => '{self.fingerprint['hardware']['platform']}'
            }});
            
            Object.defineProperty(navigator, 'maxTouchPoints', {{
                get: () => {self.fingerprint['hardware']['max_touch_points']}
            }});
            
            // Screen fingerprint
            Object.defineProperty(screen, 'width', {{
                get: () => {self.fingerprint['browser']['screen_width']}
            }});
            
            Object.defineProperty(screen, 'height', {{
                get: () => {self.fingerprint['browser']['screen_height']}
            }});
            
            Object.defineProperty(screen, 'availWidth', {{
                get: () => {self.fingerprint['browser']['available_width']}
            }});
            
            Object.defineProperty(screen, 'availHeight', {{
                get: () => {self.fingerprint['browser']['available_height']}
            }});
            
            Object.defineProperty(screen, 'colorDepth', {{
                get: () => {self.fingerprint['browser']['color_depth']}
            }});
            
            Object.defineProperty(screen, 'pixelDepth', {{
                get: () => {self.fingerprint['browser']['pixel_depth']}
            }});
            
            // Language fingerprint
            Object.defineProperty(navigator, 'language', {{
                get: () => '{self.fingerprint['language']['language']}'
            }});
            
            Object.defineProperty(navigator, 'languages', {{
                get: () => {json.dumps(self.fingerprint['language']['languages'])}
            }});
            
            // Canvas fingerprint spoofing
            const originalGetContext = HTMLCanvasElement.prototype.getContext;
            HTMLCanvasElement.prototype.getContext = function(type, ...args) {{
                const context = originalGetContext.call(this, type, ...args);
                if (type === '2d') {{
                    const originalGetImageData = context.getImageData;
                    context.getImageData = function(...args) {{
                        const imageData = originalGetImageData.apply(this, args);
                        // Додаємо мікро-шум для унікальності
                        for (let i = 0; i < imageData.data.length; i += 4) {{
                            imageData.data[i] += Math.floor(Math.random() * 3) - 1;
                            imageData.data[i + 1] += Math.floor(Math.random() * 3) - 1;
                            imageData.data[i + 2] += Math.floor(Math.random() * 3) - 1;
                        }}
                        return imageData;
                    }};
                }}
                return context;
            }};
            
            // WebGL fingerprint spoofing
            const originalGetParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {{
                if (parameter === this.VENDOR) {{
                    return '{self.fingerprint['webgl']['vendor']}';
                }}
                if (parameter === this.RENDERER) {{
                    return '{self.fingerprint['webgl']['renderer']}';
                }}
                return originalGetParameter.call(this, parameter);
            }};
            
            // Audio fingerprint spoofing
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            if (AudioContext) {{
                const originalCreateAnalyser = AudioContext.prototype.createAnalyser;
                AudioContext.prototype.createAnalyser = function() {{
                    const analyser = originalCreateAnalyser.call(this);
                    const originalGetFrequencyData = analyser.getFrequencyData;
                    analyser.getFrequencyData = function(array) {{
                        originalGetFrequencyData.call(this, array);
                        // Додаємо шум до audio fingerprint
                        for (let i = 0; i < array.length; i++) {{
                            array[i] += Math.floor(Math.random() * 3) - 1;
                        }}
                    }};
                    return analyser;
                }};
            }}
            
            // Permissions spoofing
            const originalQuery = navigator.permissions.query;
            navigator.permissions.query = function(permission) {{
                const permissionMap = {json.dumps(self.fingerprint['permissions'])};
                if (permissionMap[permission.name]) {{
                    return Promise.resolve({{state: permissionMap[permission.name]}});
                }}
                return originalQuery.call(this, permission);
            }};
            
            console.log('🔒 Device fingerprint applied: {self.fingerprint["device_id"][:8]}...');
        """)

class CookieRandomizer:
    """Управляє рандомізацією кукі та браузера стану"""
    
    def __init__(self, profile_path: str):
        self.profile_path = profile_path
        self.logger = logging.getLogger(f'CookieRandomizer_{os.path.basename(profile_path)}')
    
    def apply_random_cookies(self, driver):
        """Застосовує рандомні кукі до Selenium WebDriver"""
        try:
            # Генеруємо випадкові кукі
            random_cookies = self._generate_random_cookies()
            
            for cookie in random_cookies:
                try:
                    driver.add_cookie(cookie)
                except Exception as e:
                    self.logger.debug(f"Could not add cookie {cookie['name']}: {e}")
            
            self.logger.debug(f"Applied {len(random_cookies)} random cookies")
            
        except Exception as e:
            self.logger.error(f"Error applying random cookies: {e}")
    
    def _generate_random_cookies(self) -> List[Dict[str, str]]:
        """Генерує список випадкових кукі"""
        cookies = []
        
        # Базові кукі для симуляції попередньої активності
        base_cookies = [
            {
                "name": "session_id", 
                "value": str(uuid.uuid4()),
                "domain": ".twitter.com",
                "path": "/"
            },
            {
                "name": "user_pref", 
                "value": random.choice(["dark", "light"]),
                "domain": ".twitter.com",
                "path": "/"
            },
            {
                "name": "lang", 
                "value": random.choice(["en", "uk", "es", "fr", "de"]),
                "domain": ".twitter.com",
                "path": "/"
            },
            {
                "name": "visited_count", 
                "value": str(random.randint(1, 50)),
                "domain": ".twitter.com",
                "path": "/"
            },
            {
                "name": "last_activity", 
                "value": str(int(time.time()) - random.randint(3600, 86400)),
                "domain": ".twitter.com",
                "path": "/"
            }
        ]
        
        return base_cookies
    def generate_random_cookies(self, domain="twitter.com"):
        """Генерує рандомні початкові кукі для домену"""
        cookies = []
        
        # Базові tracking/analytics кукі
        tracking_cookies = [
            {
                "name": "_ga",
                "value": f"GA1.2.{random.randint(100000000, 999999999)}.{int(time.time())}",
                "domain": f".{domain}",
                "path": "/",
                "expires": int(time.time()) + 365 * 24 * 60 * 60  # 1 год
            },
            {
                "name": "_gid", 
                "value": f"GA1.2.{random.randint(100000000, 999999999)}",
                "domain": f".{domain}",
                "path": "/",
                "expires": int(time.time()) + 24 * 60 * 60  # 1 день
            },
            {
                "name": "_gat",
                "value": "1",
                "domain": f".{domain}",
                "path": "/",
                "expires": int(time.time()) + 60  # 1 хвилина
            }
        ]
        
        # Preference кукі
        pref_cookies = [
            {
                "name": "lang",
                "value": random.choice(["en", "en-US", "en-GB", "de", "fr", "es"]),
                "domain": f".{domain}",
                "path": "/",
                "expires": int(time.time()) + 365 * 24 * 60 * 60
            },
            {
                "name": "theme",
                "value": random.choice(["light", "dark", "auto"]),
                "domain": f".{domain}",
                "path": "/",
                "expires": int(time.time()) + 365 * 24 * 60 * 60
            }
        ]
        
        # Session кукі
        session_cookies = [
            {
                "name": "_session_id",
                "value": hashlib.md5(str(uuid.uuid4()).encode()).hexdigest(),
                "domain": domain,
                "path": "/",
                "httpOnly": True,
                "secure": True
            },
            {
                "name": "csrf_token",
                "value": base64.b64encode(os.urandom(32)).decode()[:32],
                "domain": domain,
                "path": "/",
                "httpOnly": True,
                "secure": True
            }
        ]
        
        cookies.extend(tracking_cookies)
        cookies.extend(random.sample(pref_cookies, k=random.randint(1, len(pref_cookies))))
        cookies.extend(session_cookies)
        
        return cookies
    
    def generate_realistic_browser_state(self):
        """Генерує реалістичний стан браузера"""
        
        # Рандомні дати відвідування
        visit_times = []
        current_time = int(time.time())
        for _ in range(random.randint(5, 20)):
            visit_times.append(current_time - random.randint(0, 7 * 24 * 60 * 60))  # За тиждень
        
        # Рандомна історія пошукових запитів
        search_terms = [
            "news", "weather", "email", "social media", "youtube", "netflix",
            "amazon", "shopping", "google maps", "calendar", "photos"
        ]
        
        browser_state = {
            "visit_history": {
                "twitter.com": visit_times,
                "google.com": [current_time - random.randint(0, 2 * 24 * 60 * 60)],
                "youtube.com": [current_time - random.randint(0, 3 * 24 * 60 * 60)]
            },
            "search_history": random.sample(search_terms, k=random.randint(3, 7)),
            "download_history": [],
            "form_data": {
                "email_domains": [f"@{domain}" for domain in ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com"]],
                "common_passwords": []  # Не зберігаємо реальні паролі
            },
            "bookmarks": [
                {"title": "Twitter", "url": "https://twitter.com"},
                {"title": "Google", "url": "https://google.com"}
            ]
        }
        
        return browser_state
    
    def apply_random_local_storage(self, page, domain="twitter.com"):
        """Застосовує рандомні localStorage дані"""
        
        storage_data = {
            # Базові налаштування
            "theme": random.choice(["light", "dark", "auto"]),
            "language": random.choice(["en", "en-US", "de", "fr", "es"]),
            "timezone": random.choice([
                "America/New_York", "Europe/London", "Europe/Berlin", 
                "Asia/Tokyo", "America/Los_Angeles"
            ]),
            
            # Analytics/tracking IDs
            "client_id": str(uuid.uuid4()),
            "session_id": hashlib.md5(str(uuid.uuid4()).encode()).hexdigest(),
            "visit_count": random.randint(1, 50),
            "last_visit": int(time.time()) - random.randint(0, 7 * 24 * 60 * 60),
            
            # UI стан
            "sidebar_collapsed": random.choice([True, False]),
            "notifications_enabled": random.choice([True, False]),
            "auto_play_enabled": random.choice([True, False]),
            
            # Розмір шрифту та UI
            "font_size": random.choice(["small", "medium", "large"]),
            "high_contrast": random.choice([True, False]),
            
            # Рандомні налаштування
            "experiments": {
                f"exp_{i}": random.choice([True, False]) 
                for i in range(random.randint(3, 8))
            }
        }
        
        return page.evaluate(f"""
            // Додаємо localStorage дані
            const storageData = {json.dumps(storage_data)};
            for (const [key, value] of Object.entries(storageData)) {{
                localStorage.setItem(key, typeof value === 'object' ? JSON.stringify(value) : String(value));
            }}
            
            // Додаємо sessionStorage дані
            sessionStorage.setItem('session_start', Date.now());
            sessionStorage.setItem('page_views', Math.floor(Math.random() * 20) + 1);
            sessionStorage.setItem('scroll_position', 0);
            
            console.log('🍪 Random browser state applied');
        """)
    
    def inject_realistic_activity(self, page):
        """Додає JavaScript для симуляції реалістичної активності"""
        
        return page.add_init_script(f"""
            // Симулюємо activity tracking
            let mouseActivity = 0;
            let keyboardActivity = 0;
            let scrollActivity = 0;
            
            // Відстежуємо активність миші
            document.addEventListener('mousemove', () => {{
                mouseActivity++;
                if (mouseActivity % 50 === 0) {{
                    localStorage.setItem('mouse_activity', mouseActivity);
                }}
            }});
            
            // Відстежуємо скролінг
            document.addEventListener('scroll', () => {{
                scrollActivity++;
                localStorage.setItem('scroll_activity', scrollActivity);
            }});
            
            // Відстежуємо клавіатуру
            document.addEventListener('keydown', () => {{
                keyboardActivity++;
                localStorage.setItem('keyboard_activity', keyboardActivity);
            }});
            
            // Періодично оновлюємо час сесії
            setInterval(() => {{
                const sessionStart = sessionStorage.getItem('session_start') || Date.now();
                const sessionTime = Date.now() - parseInt(sessionStart);
                sessionStorage.setItem('session_time', sessionTime);
            }}, 30000); // Кожні 30 секунд
            
            // Симулюємо heartbeat
            setInterval(() => {{
                const heartbeat = {{
                    timestamp: Date.now(),
                    active: document.hasFocus(),
                    visible: !document.hidden
                }};
                sessionStorage.setItem('heartbeat', JSON.stringify(heartbeat));
            }}, 60000); // Кожну хвилину
            
            console.log('🎯 Activity tracking initialized');
        """)
        
    async def setup_random_cookies_and_state(self, context, page, domain="twitter.com"):
        """Повна настройка рандомних кукі та стану браузера"""
        try:
            # Додаємо рандомні кукі
            cookies = self.generate_random_cookies(domain)
            for cookie in cookies:
                await context.add_cookies([cookie])
            
            # Застосовуємо localStorage
            await self.apply_random_local_storage(page, domain)
            
            # Додаємо activity tracking
            await self.inject_realistic_activity(page)
            
            self.logger.info(f"Applied {len(cookies)} random cookies and browser state")
            
        except Exception as e:
            self.logger.error(f"Error setting up cookies and state: {e}")

class AntiDetectionManager:
    """Управляє всіма аспектами анти-детекції"""
    
    def __init__(self, profile_path=None):
        self.logger = logging.getLogger('AntiDetection')
        self.profile_path = profile_path
        
        # Ініціалізуємо менеджери fingerprint та cookies
        if profile_path:
            self.device_fingerprint = DeviceFingerprintManager(profile_path)
            self.cookie_randomizer = CookieRandomizer(profile_path)
        else:
            self.device_fingerprint = None
            self.cookie_randomizer = None
        
    def get_advanced_browser_args(self) -> List[str]:
        """Повертає розширений список аргументів браузера для кращої анти-детекції"""
        return [
            # Основні анти-детекція параметри
            "--disable-blink-features=AutomationControlled",
            "--disable-automation",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--disable-features=TranslateUI",
            "--disable-ipc-flooding-protection",
            
            # Приховування webdriver
            "--exclude-switches=enable-automation",
            "--exclude-switches=enable-logging",
            
            # Стабільність
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            
            # Мімікрія під звичайний браузер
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
    
    def get_realistic_user_agents(self) -> List[str]:
        """Повертає список реалістичних User-Agent для різних пристроїв"""
        return [
            # Windows Chrome (найпопулярніші версії)
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            
            # Windows Firefox
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
            
            # Windows Edge
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
            
            # macOS Chrome
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            
            # macOS Safari
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
            
            # Linux Chrome
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ]
    
    def get_viewport_sizes(self) -> List[Dict[str, int]]:
        """Повертає список реалістичних розмірів вікна"""
        return [
            {"width": 1920, "height": 1080},  # Full HD
            {"width": 1366, "height": 768},   # Популярний розмір ноутбука
            {"width": 1440, "height": 900},   # MacBook
            {"width": 1536, "height": 864},   # Scaled HD
            {"width": 1600, "height": 900},   # Widescreen
            {"width": 1280, "height": 720},   # HD
            {"width": 1024, "height": 768},   # Старіший стандарт
        ]
    
    async def setup_browser_stealth(self, page) -> None:
        """Налаштовує скритність браузера після ініціалізації"""
        try:
            # Видаляємо webdriver властивість
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined,
                });
            """)
            
            # Перевизначаємо plugins
            await page.add_init_script("""
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5],
                });
            """)
            
            # Перевизначаємо languages
            await page.add_init_script("""
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en'],
                });
            """)
            
            # Приховуємо headless режим
            await page.add_init_script("""
                Object.defineProperty(navigator, 'headless', {
                    get: () => false,
                });
            """)
            
            # Емулюємо permissions
            await page.add_init_script("""
                const originalQuery = window.navigator.permissions.query;
                return window.navigator.permissions.query = (parameters) => (
                    parameters.name === 'notifications' ?
                        Promise.resolve({ state: Notification.permission }) :
                        originalQuery(parameters)
                );
            """)
            
            self.logger.info("Browser stealth setup completed")
            
        except Exception as e:
            self.logger.error(f"Error setting up browser stealth: {e}")
    
    def get_random_headers(self) -> Dict[str, str]:
        """Генерує рандомні, але реалістичні HTTP заголовки"""
        accept_languages = [
            "en-US,en;q=0.9",
            "en-US,en;q=0.9,uk;q=0.8",
            "en-US,en;q=0.9,ru;q=0.8",
            "en-GB,en;q=0.9,en-US;q=0.8",
        ]
        
        return {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': random.choice(accept_languages),
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
        }
    
    async def random_mouse_movement(self, page) -> None:
        """Імітує природні рухи миші"""
        try:
            viewport = await page.viewport_size()
            if not viewport:
                return
                
            # Генеруємо кілька рандомних рухів
            for _ in range(random.randint(2, 5)):
                x = random.randint(50, viewport['width'] - 50)
                y = random.randint(50, viewport['height'] - 50)
                
                await page.mouse.move(x, y)
                await asyncio.sleep(random.uniform(0.1, 0.3))
                
        except Exception as e:
            self.logger.error(f"Error in random mouse movement: {e}")
    
    async def random_scroll(self, page) -> None:
        """Імітує природне прокручування"""
        try:
            # Рандомне прокручування вгору/вниз
            for _ in range(random.randint(1, 3)):
                delta_y = random.randint(-300, 300)
                await page.mouse.wheel(0, delta_y)
                await asyncio.sleep(random.uniform(0.5, 1.5))
                
        except Exception as e:
            self.logger.error(f"Error in random scroll: {e}")
    
    async def simulate_human_behavior(self, page) -> None:
        """Симулює людську поведінку на сторінці"""
        try:
            # Рандомна пауза перед початком дій
            await asyncio.sleep(random.uniform(1, 3))
            
            # Рандомні рухи миші
            if random.choice([True, False]):
                await self.random_mouse_movement(page)
            
            # Рандомне прокручування
            if random.choice([True, False]):
                await self.random_scroll(page)
                
            # Додаткова пауза
            await asyncio.sleep(random.uniform(0.5, 2))
            
        except Exception as e:
            self.logger.error(f"Error simulating human behavior: {e}")


class RateLimiter:
    """Управляє швидкістю виконання дій для уникнення підозр"""
    
    def __init__(self):
        self.action_history: Dict[str, List[float]] = {}
        self.logger = logging.getLogger('RateLimiter')
    
    def should_wait(self, action_type: str, profile_id: str) -> float:
        """Визначає, чи потрібно почекати перед виконанням дії"""
        key = f"{profile_id}_{action_type}"
        current_time = time.time()
        
        if key not in self.action_history:
            self.action_history[key] = []
        
        # Очищуємо стару історію (старше 1 години)
        self.action_history[key] = [
            t for t in self.action_history[key] 
            if current_time - t < 3600
        ]
        
        # Правила rate limiting
        recent_actions = len([
            t for t in self.action_history[key]
            if current_time - t < 300  # За останні 5 хвилин
        ])
        
        # Адаптивні затримки залежно від типу дії
        delays = {
            'like': {'max_per_5min': 10, 'base_delay': (2, 8)},
            'follow': {'max_per_5min': 5, 'base_delay': (5, 15)},
            'comment': {'max_per_5min': 3, 'base_delay': (10, 30)},
            'retweet': {'max_per_5min': 8, 'base_delay': (3, 10)},
            'visit': {'max_per_5min': 20, 'base_delay': (1, 3)},
        }
        
        rule = delays.get(action_type, {'max_per_5min': 5, 'base_delay': (5, 15)})
        
        # Якщо перевищено ліміт - довга затримка
        if recent_actions >= rule['max_per_5min']:
            wait_time = random.uniform(300, 600)  # 5-10 хвилин
            self.logger.warning(f"Rate limit exceeded for {action_type}, waiting {wait_time:.1f}s")
            return wait_time
        
        # Звичайна затримка
        min_delay, max_delay = rule['base_delay']
        
        # Збільшуємо затримку якщо багато недавніх дій
        multiplier = 1 + (recent_actions * 0.3)
        wait_time = random.uniform(min_delay, max_delay) * multiplier
        
        return wait_time
    
    def record_action(self, action_type: str, profile_id: str):
        """Записує виконану дію"""
        key = f"{profile_id}_{action_type}"
        current_time = time.time()
        
        if key not in self.action_history:
            self.action_history[key] = []
        
        self.action_history[key].append(current_time)
        self.logger.info(f"Recorded {action_type} action for {profile_id}")


class SessionManager:
    """Покращене управління сесіями"""
    
    def __init__(self):
        self.logger = logging.getLogger('SessionManager')
    
    async def save_enhanced_session(self, page, profile_path: str) -> bool:
        """Зберігає розширену інформацію про сесію"""
        try:
            # Отримуємо cookies
            cookies = await page.context.cookies()
            
            # Отримуємо localStorage
            local_storage = await page.evaluate("""
                () => {
                    const storage = {};
                    for (let i = 0; i < localStorage.length; i++) {
                        const key = localStorage.key(i);
                        storage[key] = localStorage.getItem(key);
                    }
                    return storage;
                }
            """)
            
            # Отримуємо sessionStorage
            session_storage = await page.evaluate("""
                () => {
                    const storage = {};
                    for (let i = 0; i < sessionStorage.length; i++) {
                        const key = sessionStorage.key(i);
                        storage[key] = sessionStorage.getItem(key);
                    }
                    return storage;
                }
            """)
            
            session_data = {
                "cookies": cookies,
                "localStorage": local_storage,
                "sessionStorage": session_storage,
                "timestamp": time.time(),
                "url": page.url,
                "user_agent": await page.evaluate("navigator.userAgent")
            }
            
            import json
            import os
            
            session_file = os.path.join(profile_path, "session.json")
            with open(session_file, "w", encoding="utf-8") as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Enhanced session saved to {session_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving enhanced session: {e}")
            return False
    
    async def restore_enhanced_session(self, page, profile_path: str) -> bool:
        """Відновлює розширену сесію"""
        try:
            import json
            import os
            
            session_file = os.path.join(profile_path, "session.json")
            if not os.path.exists(session_file):
                return False
            
            with open(session_file, "r", encoding="utf-8") as f:
                session_data = json.load(f)
            
            # Встановлюємо cookies
            if "cookies" in session_data:
                await page.context.add_cookies(session_data["cookies"])
            
            # Переходимо на збережену сторінку
            if "url" in session_data and "twitter.com" in session_data["url"]:
                await page.goto(session_data["url"])
            else:
                await page.goto("https://twitter.com")
            
            # Відновлюємо localStorage
            if "localStorage" in session_data:
                for key, value in session_data["localStorage"].items():
                    await page.evaluate(f"localStorage.setItem('{key}', '{value}')")
            
            # Відновлюємо sessionStorage
            if "sessionStorage" in session_data:
                for key, value in session_data["sessionStorage"].items():
                    await page.evaluate(f"sessionStorage.setItem('{key}', '{value}')")
            
            self.logger.info("Enhanced session restored successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error restoring enhanced session: {e}")
            return False
    
    async def apply_full_device_randomization(self, context, page):
        """Застосовує повну рандомізацію пристрою та fingerprints"""
        try:
            if not self.device_fingerprint or not self.cookie_randomizer:
                self.logger.warning("Device fingerprint or cookie randomizer not initialized")
                return
            
            # Застосовуємо device fingerprint
            await self.device_fingerprint.apply_to_page(page)
            
            # Застосовуємо рандомні кукі та browser state
            await self.cookie_randomizer.setup_random_cookies_and_state(context, page)
            
            # Додаємо рандомні timezone та locale з fingerprint
            fingerprint = self.device_fingerprint.get_fingerprint()
            
            await page.emulate_timezone(fingerprint['timezone']['timezone'])
            await context.set_extra_http_headers({
                'Accept-Language': fingerprint['language']['accept_language']
            })
            
            self.logger.info("Full device randomization applied successfully")
            
        except Exception as e:
            self.logger.error(f"Error applying device randomization: {e}")
    
    def get_device_info(self):
        """Повертає інформацію про згенерований пристрій"""
        if not self.device_fingerprint:
            return None
            
        fingerprint = self.device_fingerprint.get_fingerprint()
        return {
            "device_id": fingerprint["device_id"][:8] + "...",
            "platform": fingerprint["hardware"]["platform"],
            "browser_size": f"{fingerprint['browser']['screen_width']}x{fingerprint['browser']['screen_height']}",
            "language": fingerprint["language"]["language"],
            "timezone": fingerprint["timezone"]["timezone"],
            "created_at": fingerprint["created_at"]
        }