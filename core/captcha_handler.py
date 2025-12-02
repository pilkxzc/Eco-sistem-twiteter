"""
Модуль для обробки та обходу різних типів капч
"""
import asyncio
import random
import time
import logging
from typing import Optional, Tuple, Dict
import base64
import requests
from dataclasses import dataclass


@dataclass
class CaptchaConfig:
    """Конфігурація для різних сервісів розв'язання капч"""
    # 2captcha API
    api_key_2captcha: Optional[str] = None
    
    # AntiCaptcha API  
    api_key_anticaptcha: Optional[str] = None
    
    # CapSolver API
    api_key_capsolver: Optional[str] = None
    
    # Таймаути
    solve_timeout: int = 120
    check_interval: int = 5
    
    # Спроби
    max_retries: int = 3


class CaptchaDetector:
    """Детектор різних типів капч на сторінці"""
    
    def __init__(self):
        self.logger = logging.getLogger('CaptchaDetector')
    
    async def detect_captcha_type(self, page) -> Optional[str]:
        """Визначає тип капчі на сторінці"""
        try:
            # Перевіряємо різні типи капч
            captcha_selectors = {
                'recaptcha_v2': [
                    'iframe[src*="recaptcha"]',
                    '.g-recaptcha',
                    '#recaptcha-anchor',
                    'div[data-sitekey]'
                ],
                'recaptcha_v3': [
                    'script[src*="recaptcha/releases"]',
                    '.grecaptcha-badge'
                ],
                'hcaptcha': [
                    'iframe[src*="hcaptcha"]',
                    '.h-captcha',
                    'div[data-sitekey*="hcaptcha"]'
                ],
                'funcaptcha': [
                    'iframe[src*="funcaptcha"]',
                    '#funcaptcha',
                    '.fc-container'
                ],
                'twitter_challenge': [
                    '[data-testid="ocfEnterTextTextInput"]',
                    '[data-testid="ocfEnterTextNextButton"]',
                    'input[name="verfication_string"]',
                    'input[placeholder*="captcha"]',
                    'input[placeholder*="verification"]'
                ],
                'arkose_labs': [
                    'iframe[src*="arkoselabs"]',
                    '#arkose_challenge',
                    '.arkose-challenge'
                ]
            }
            
            for captcha_type, selectors in captcha_selectors.items():
                for selector in selectors:
                    try:
                        element = await page.wait_for_selector(selector, timeout=2000)
                        if element:
                            # Перевіряємо чи елемент видимий
                            is_visible = await element.is_visible()
                            if is_visible:
                                self.logger.info(f"Detected {captcha_type} captcha")
                                return captcha_type
                    except:
                        continue
            
            # Також перевіряємо за текстом
            page_content = await page.content()
            text_indicators = {
                'recaptcha_v2': ['I\'m not a robot', 'reCAPTCHA'],
                'hcaptcha': ['hCaptcha', 'Please complete the security check'],
                'twitter_challenge': ['verification', 'suspicious activity', 'confirm you\'re human']
            }
            
            for captcha_type, indicators in text_indicators.items():
                for indicator in indicators:
                    if indicator.lower() in page_content.lower():
                        self.logger.info(f"Detected {captcha_type} by text content")
                        return captcha_type
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error detecting captcha: {e}")
            return None


class CaptchaSolver:
    """Розв'язувач капч використовуючи різні сервіси"""
    
    def __init__(self, config: CaptchaConfig):
        self.config = config
        self.logger = logging.getLogger('CaptchaSolver')
    
    async def solve_recaptcha_v2(self, page, site_key: str) -> Optional[str]:
        """Розв'язує reCAPTCHA v2"""
        try:
            if not self.config.api_key_2captcha:
                self.logger.warning("No 2captcha API key provided")
                return None
            
            current_url = page.url
            
            # Створюємо завдання у 2captcha
            create_task_data = {
                'key': self.config.api_key_2captcha,
                'method': 'userrecaptcha',
                'googlekey': site_key,
                'pageurl': current_url,
                'json': 1
            }
            
            response = requests.post('http://2captcha.com/in.php', data=create_task_data)
            result = response.json()
            
            if result.get('status') != 1:
                self.logger.error(f"Failed to create 2captcha task: {result}")
                return None
            
            task_id = result['request']
            self.logger.info(f"Created 2captcha task: {task_id}")
            
            # Чекаємо результат
            for _ in range(self.config.solve_timeout // self.config.check_interval):
                await asyncio.sleep(self.config.check_interval)
                
                check_data = {
                    'key': self.config.api_key_2captcha,
                    'action': 'get',
                    'id': task_id,
                    'json': 1
                }
                
                response = requests.get('http://2captcha.com/res.php', params=check_data)
                result = response.json()
                
                if result.get('status') == 1:
                    captcha_solution = result['request']
                    self.logger.info("reCAPTCHA v2 solved successfully")
                    return captcha_solution
                elif result.get('error_text'):
                    self.logger.error(f"2captcha error: {result['error_text']}")
                    return None
            
            self.logger.error("reCAPTCHA v2 solving timeout")
            return None
            
        except Exception as e:
            self.logger.error(f"Error solving reCAPTCHA v2: {e}")
            return None
    
    async def solve_hcaptcha(self, page, site_key: str) -> Optional[str]:
        """Розв'язує hCaptcha"""
        try:
            if not self.config.api_key_2captcha:
                return None
            
            current_url = page.url
            
            create_task_data = {
                'key': self.config.api_key_2captcha,
                'method': 'hcaptcha',
                'sitekey': site_key,
                'pageurl': current_url,
                'json': 1
            }
            
            response = requests.post('http://2captcha.com/in.php', data=create_task_data)
            result = response.json()
            
            if result.get('status') != 1:
                return None
            
            task_id = result['request']
            
            for _ in range(self.config.solve_timeout // self.config.check_interval):
                await asyncio.sleep(self.config.check_interval)
                
                check_data = {
                    'key': self.config.api_key_2captcha,
                    'action': 'get',
                    'id': task_id,
                    'json': 1
                }
                
                response = requests.get('http://2captcha.com/res.php', params=check_data)
                result = response.json()
                
                if result.get('status') == 1:
                    return result['request']
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error solving hCaptcha: {e}")
            return None
    
    async def solve_twitter_challenge(self, page) -> bool:
        """Обробляє специфічні виклики Twitter"""
        try:
            # Шукаємо текстові виклики Twitter
            text_input = None
            input_selectors = [
                '[data-testid="ocfEnterTextTextInput"]',
                'input[name="verfication_string"]',
                'input[placeholder*="captcha"]',
                'input[placeholder*="verification"]',
                'input[type="text"][placeholder*="enter"]'
            ]
            
            for selector in input_selectors:
                try:
                    text_input = await page.wait_for_selector(selector, timeout=3000)
                    if text_input and await text_input.is_visible():
                        break
                except:
                    continue
            
            if not text_input:
                return False
            
            # Шукаємо зображення капчі
            captcha_image = None
            image_selectors = [
                'img[alt*="captcha"]',
                'img[src*="captcha"]',
                'img[alt*="verification"]',
                '.captcha-image img',
                '[data-testid="captcha"] img'
            ]
            
            for selector in image_selectors:
                try:
                    captcha_image = await page.wait_for_selector(selector, timeout=2000)
                    if captcha_image:
                        break
                except:
                    continue
            
            if captcha_image:
                # Якщо є зображення, намагаємося розв'язати через OCR сервіс
                return await self._solve_image_captcha(page, captcha_image, text_input)
            else:
                # Якщо немає зображення, можливо це текстовий виклик
                return await self._handle_text_challenge(page, text_input)
            
        except Exception as e:
            self.logger.error(f"Error solving Twitter challenge: {e}")
            return False
    
    async def _solve_image_captcha(self, page, image_element, text_input) -> bool:
        """Розв'язує капчу по зображенню"""
        try:
            if not self.config.api_key_2captcha:
                self.logger.warning("No API key for image captcha solving")
                return False
            
            # Отримуємо скріншот капчі
            image_data = await image_element.screenshot()
            image_base64 = base64.b64encode(image_data).decode()
            
            # Відправляємо на розв'язання
            create_task_data = {
                'key': self.config.api_key_2captcha,
                'method': 'base64',
                'body': image_base64,
                'json': 1
            }
            
            response = requests.post('http://2captcha.com/in.php', data=create_task_data)
            result = response.json()
            
            if result.get('status') != 1:
                return False
            
            task_id = result['request']
            
            # Чекаємо результат
            for _ in range(60 // 5):  # 60 секунд максимум
                await asyncio.sleep(5)
                
                check_data = {
                    'key': self.config.api_key_2captcha,
                    'action': 'get',
                    'id': task_id,
                    'json': 1
                }
                
                response = requests.get('http://2captcha.com/res.php', params=check_data)
                result = response.json()
                
                if result.get('status') == 1:
                    captcha_text = result['request']
                    
                    # Вводимо розв'язок
                    await text_input.fill(captcha_text)
                    await asyncio.sleep(random.uniform(0.5, 1.5))
                    
                    # Шукаємо кнопку підтвердження
                    submit_selectors = [
                        '[data-testid="ocfEnterTextNextButton"]',
                        'button[type="submit"]',
                        'input[type="submit"]',
                        'button:has-text("Continue")',
                        'button:has-text("Submit")',
                        'button:has-text("Verify")'
                    ]
                    
                    for selector in submit_selectors:
                        try:
                            submit_btn = await page.wait_for_selector(selector, timeout=2000)
                            if submit_btn and await submit_btn.is_visible():
                                await submit_btn.click()
                                self.logger.info("Captcha solution submitted")
                                return True
                        except:
                            continue
                    
                    # Якщо не знайшли кнопку, пробуємо Enter
                    await text_input.press('Enter')
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error solving image captcha: {e}")
            return False
    
    async def _handle_text_challenge(self, page, text_input) -> bool:
        """Обробляє текстові виклики (наприклад, підтвердження телефону)"""
        try:
            # Для текстових викликів часто потрібне ручне втручання
            # Можна спробувати стандартні відповіді або чекати вводу
            
            self.logger.warning("Text challenge detected - may require manual intervention")
            
            # Перевіряємо чи є підказки на сторінці
            page_text = await page.text_content('body')
            
            # Якщо це код з SMS/email - чекаємо невелику кількість часу
            if any(keyword in page_text.lower() for keyword in ['sms', 'email', 'code', 'phone']):
                self.logger.info("Waiting for potential manual code entry...")
                await asyncio.sleep(30)  # Даємо час на ручний ввід
            
            return True  # Повертаємо True щоб не блокувати процес
            
        except Exception as e:
            self.logger.error(f"Error handling text challenge: {e}")
            return False


class CaptchaHandler:
    """Головний клас для обробки всіх типів капч"""
    
    def __init__(self, config: CaptchaConfig):
        self.config = config
        self.detector = CaptchaDetector()
        self.solver = CaptchaSolver(config)
        self.logger = logging.getLogger('CaptchaHandler')
    
    async def handle_captcha(self, page) -> bool:
        """Головний метод для обробки капчі"""
        try:
            # Детектуємо тип капчі
            captcha_type = await self.detector.detect_captcha_type(page)
            
            if not captcha_type:
                return True  # Немає капчі
            
            self.logger.info(f"Handling {captcha_type} captcha")
            
            # Обробляємо в залежності від типу
            if captcha_type == 'recaptcha_v2':
                return await self._handle_recaptcha_v2(page)
            elif captcha_type == 'hcaptcha':
                return await self._handle_hcaptcha(page)
            elif captcha_type == 'twitter_challenge':
                return await self.solver.solve_twitter_challenge(page)
            elif captcha_type in ['funcaptcha', 'arkose_labs']:
                return await self._handle_arkose_funcaptcha(page)
            else:
                self.logger.warning(f"Unsupported captcha type: {captcha_type}")
                return False
            
        except Exception as e:
            self.logger.error(f"Error handling captcha: {e}")
            return False
    
    async def _handle_recaptcha_v2(self, page) -> bool:
        """Обробляє reCAPTCHA v2"""
        try:
            # Отримуємо site key
            site_key = await page.evaluate("""
                () => {
                    const elements = document.querySelectorAll('[data-sitekey]');
                    return elements.length > 0 ? elements[0].getAttribute('data-sitekey') : null;
                }
            """)
            
            if not site_key:
                self.logger.error("Could not find reCAPTCHA site key")
                return False
            
            # Розв'язуємо капчу
            solution = await self.solver.solve_recaptcha_v2(page, site_key)
            
            if not solution:
                return False
            
            # Вставляємо рішення
            await page.evaluate(f"""
                document.getElementById('g-recaptcha-response').innerHTML = '{solution}';
                if (window.grecaptcha) {{
                    window.grecaptcha.getResponse = function() {{ return '{solution}'; }};
                }}
            """)
            
            # Клікаємо submit або тригеримо callback
            await page.evaluate("""
                const form = document.querySelector('form');
                if (form) {
                    form.submit();
                } else {
                    // Пробуємо знайти submit кнопку
                    const submitBtn = document.querySelector('input[type="submit"], button[type="submit"]');
                    if (submitBtn) submitBtn.click();
                }
            """)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error handling reCAPTCHA v2: {e}")
            return False
    
    async def _handle_hcaptcha(self, page) -> bool:
        """Обробляє hCaptcha"""
        try:
            # Аналогічно до reCAPTCHA
            site_key = await page.evaluate("""
                () => {
                    const elements = document.querySelectorAll('[data-sitekey]');
                    for (let el of elements) {
                        if (el.getAttribute('data-sitekey').includes('hcaptcha') || 
                            el.className.includes('h-captcha')) {
                            return el.getAttribute('data-sitekey');
                        }
                    }
                    return null;
                }
            """)
            
            if not site_key:
                return False
            
            solution = await self.solver.solve_hcaptcha(page, site_key)
            
            if not solution:
                return False
            
            # Вставляємо рішення для hCaptcha
            await page.evaluate(f"""
                const responseElement = document.querySelector('[name="h-captcha-response"]');
                if (responseElement) {{
                    responseElement.value = '{solution}';
                }}
            """)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error handling hCaptcha: {e}")
            return False
    
    async def _handle_arkose_funcaptcha(self, page) -> bool:
        """Обробляє FunCaptcha/Arkose Labs"""
        try:
            # Ці капчі складніше автоматизувати
            # Поки що логуємо і чекаємо ручного розв'язання
            self.logger.warning("Arkose/FunCaptcha detected - manual solving may be required")
            
            # Даємо час на ручне розв'язання
            await asyncio.sleep(60)
            
            # Перевіряємо чи капча зникла
            remaining_captcha = await self.detector.detect_captcha_type(page)
            return remaining_captcha is None
            
        except Exception as e:
            self.logger.error(f"Error handling Arkose/FunCaptcha: {e}")
            return False


def create_captcha_config_from_global_config(global_config: dict) -> CaptchaConfig:
    """Створює конфігурацію капчі з глобальної конфігурації"""
    return CaptchaConfig(
        api_key_2captcha=global_config.get('captcha_2captcha_api_key'),
        api_key_anticaptcha=global_config.get('captcha_anticaptcha_api_key'),
        api_key_capsolver=global_config.get('captcha_capsolver_api_key'),
        solve_timeout=global_config.get('captcha_solve_timeout', 120),
        check_interval=global_config.get('captcha_check_interval', 5),
        max_retries=global_config.get('captcha_max_retries', 3)
    )