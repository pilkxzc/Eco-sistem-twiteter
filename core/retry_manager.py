"""
Розумний менеджер повторних спроб з адаптивними стратегіями
"""
import asyncio
import random
import time
import logging
from typing import Optional, Callable, Any, Dict, List
from dataclasses import dataclass
from enum import Enum


class FailureType(Enum):
    """Типи помилок для різних стратегій повторів"""
    NETWORK_ERROR = "network_error"
    RATE_LIMITED = "rate_limited"
    CAPTCHA_REQUIRED = "captcha_required"
    AUTH_REQUIRED = "auth_required"
    BLOCKED_TEMPORARILY = "blocked_temporarily"
    BLOCKED_PERMANENTLY = "blocked_permanently"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class RetryConfig:
    """Конфігурація для повторних спроб"""
    max_retries: int = 3
    base_delay: float = 1.0
    max_delay: float = 300.0
    exponential_base: float = 2.0
    jitter: bool = True
    backoff_strategy: str = "exponential"  # exponential, linear, custom


class ErrorClassifier:
    """Класифікує помилки для визначення стратегії повтору"""
    
    def __init__(self):
        self.logger = logging.getLogger('ErrorClassifier')
    
    def classify_error(self, error: Exception, page_content: str = "") -> FailureType:
        """Класифікує помилку за типом"""
        error_str = str(error).lower()
        page_content_lower = page_content.lower()
        
        # Мережеві помилки
        network_indicators = [
            'timeout', 'connection', 'network', 'net::err', 
            'dns', 'connection refused', 'connection reset'
        ]
        
        if any(indicator in error_str for indicator in network_indicators):
            return FailureType.NETWORK_ERROR
        
        # Rate limiting
        rate_limit_indicators = [
            'rate limit', 'too many requests', '429', 
            'quota exceeded', 'api limit'
        ]
        
        if any(indicator in error_str for indicator in rate_limit_indicators):
            return FailureType.RATE_LIMITED
        
        # Капча на сторінці
        captcha_indicators = [
            'captcha', 'recaptcha', 'hcaptcha', 'verification',
            'security check', 'prove you\'re human'
        ]
        
        if any(indicator in page_content_lower for indicator in captcha_indicators):
            return FailureType.CAPTCHA_REQUIRED
        
        # Потрібна авторизація
        auth_indicators = [
            'login', 'authenticate', 'signin', 'unauthorized',
            'session expired', 'please log in'
        ]
        
        if any(indicator in page_content_lower for indicator in auth_indicators):
            return FailureType.AUTH_REQUIRED
        
        # Тимчасове блокування
        temp_block_indicators = [
            'temporarily', 'suspended', 'restricted',
            'try again later', 'account locked'
        ]
        
        if any(indicator in page_content_lower for indicator in temp_block_indicators):
            return FailureType.BLOCKED_TEMPORARILY
        
        # Постійне блокування
        perm_block_indicators = [
            'permanently', 'banned', 'terminated',
            'account disabled', 'violation'
        ]
        
        if any(indicator in page_content_lower for indicator in perm_block_indicators):
            return FailureType.BLOCKED_PERMANENTLY
        
        return FailureType.UNKNOWN_ERROR
    
    def should_retry(self, failure_type: FailureType, attempt: int, max_retries: int) -> bool:
        """Визначає чи варто повторювати спробу"""
        
        # Ніколи не повторюємо для постійних блокувань
        if failure_type == FailureType.BLOCKED_PERMANENTLY:
            return False
        
        # Обмежуємо повтори для тимчасових блокувань
        if failure_type == FailureType.BLOCKED_TEMPORARILY:
            return attempt < min(2, max_retries)
        
        # Звичайна логіка для інших типів
        return attempt < max_retries


class RetryStrategy:
    """Стратегії для розрахунку затримок між спробами"""
    
    @staticmethod
    def exponential_backoff(attempt: int, config: RetryConfig) -> float:
        """Експоненціальний backoff"""
        delay = config.base_delay * (config.exponential_base ** attempt)
        delay = min(delay, config.max_delay)
        
        if config.jitter:
            # Додаємо випадковість ±25%
            jitter = delay * 0.25
            delay += random.uniform(-jitter, jitter)
        
        return max(0, delay)
    
    @staticmethod
    def linear_backoff(attempt: int, config: RetryConfig) -> float:
        """Лінійний backoff"""
        delay = config.base_delay * (attempt + 1)
        delay = min(delay, config.max_delay)
        
        if config.jitter:
            jitter = delay * 0.25
            delay += random.uniform(-jitter, jitter)
        
        return max(0, delay)
    
    @staticmethod
    def adaptive_backoff(attempt: int, config: RetryConfig, failure_type: FailureType) -> float:
        """Адаптивний backoff залежно від типу помилки"""
        
        # Базові множники для різних типів помилок
        type_multipliers = {
            FailureType.NETWORK_ERROR: 1.0,
            FailureType.RATE_LIMITED: 3.0,
            FailureType.CAPTCHA_REQUIRED: 2.0,
            FailureType.AUTH_REQUIRED: 1.5,
            FailureType.BLOCKED_TEMPORARILY: 5.0,
            FailureType.UNKNOWN_ERROR: 2.0,
        }
        
        multiplier = type_multipliers.get(failure_type, 2.0)
        
        # Базова затримка з експоненціальним зростанням
        base_delay = config.base_delay * multiplier * (config.exponential_base ** attempt)
        delay = min(base_delay, config.max_delay)
        
        if config.jitter:
            jitter = delay * 0.3
            delay += random.uniform(-jitter, jitter)
        
        return max(1.0, delay)


class RetryManager:
    """Головний менеджер повторних спроб"""
    
    def __init__(self, config: RetryConfig = None):
        self.config = config or RetryConfig()
        self.classifier = ErrorClassifier()
        self.logger = logging.getLogger('RetryManager')
        self.attempt_history: Dict[str, List[float]] = {}
    
    async def execute_with_retry(
        self,
        func: Callable,
        *args,
        operation_id: str = None,
        custom_config: RetryConfig = None,
        **kwargs
    ) -> Any:
        """Виконує функцію з повторними спробами"""
        
        config = custom_config or self.config
        operation_id = operation_id or f"op_{time.time()}"
        
        last_error = None
        last_page_content = ""
        
        for attempt in range(config.max_retries + 1):
            try:
                self.logger.info(f"Attempt {attempt + 1}/{config.max_retries + 1} for {operation_id}")
                
                # Записуємо час спроби
                if operation_id not in self.attempt_history:
                    self.attempt_history[operation_id] = []
                self.attempt_history[operation_id].append(time.time())
                
                # Виконуємо функцію
                result = await func(*args, **kwargs)
                
                # Якщо успішно - повертаємо результат
                if result is not False and result is not None:
                    if attempt > 0:
                        self.logger.info(f"Success on attempt {attempt + 1} for {operation_id}")
                    return result
                
                # Якщо результат False/None - це також "помилка"
                raise Exception("Function returned False/None")
                
            except Exception as e:
                last_error = e
                self.logger.warning(f"Attempt {attempt + 1} failed for {operation_id}: {e}")
                
                # Намагаємося отримати контент сторінки для аналізу
                try:
                    if 'page' in kwargs:
                        last_page_content = await kwargs['page'].content()
                    elif len(args) > 0 and hasattr(args[0], 'content'):
                        last_page_content = await args[0].content()
                except:
                    pass
                
                # Класифікуємо помилку
                failure_type = self.classifier.classify_error(e, last_page_content)
                self.logger.info(f"Classified error as: {failure_type.value}")
                
                # Перевіряємо чи варто повторювати
                if not self.classifier.should_retry(failure_type, attempt, config.max_retries):
                    self.logger.error(f"Not retrying {operation_id}: {failure_type.value}")
                    break
                
                # Якщо це остання спроба - не чекаємо
                if attempt >= config.max_retries:
                    break
                
                # Розраховуємо затримку
                if config.backoff_strategy == "linear":
                    delay = RetryStrategy.linear_backoff(attempt, config)
                elif config.backoff_strategy == "adaptive":
                    delay = RetryStrategy.adaptive_backoff(attempt, config, failure_type)
                else:
                    delay = RetryStrategy.exponential_backoff(attempt, config)
                
                self.logger.info(f"Waiting {delay:.1f}s before retry {attempt + 2}")
                
                # Спеціальна обробка для різних типів помилок
                await self._handle_specific_error(failure_type, args, kwargs)
                
                # Чекаємо перед наступною спробою
                await asyncio.sleep(delay)
        
        # Якщо всі спроби провалилися
        self.logger.error(f"All attempts failed for {operation_id}")
        if last_error:
            raise last_error
        else:
            raise Exception(f"All {config.max_retries + 1} attempts failed")
    
    async def _handle_specific_error(self, failure_type: FailureType, args, kwargs):
        """Спеціальна обробка для різних типів помилок"""
        
        if failure_type == FailureType.CAPTCHA_REQUIRED:
            # Якщо є доступ до сторінки, можна спробувати розв'язати капчу
            if 'page' in kwargs:
                page = kwargs['page']
                self.logger.info("Attempting to handle captcha...")
                
                # Тут можна інтегрувати CaptchaHandler
                try:
                    from .captcha_handler import CaptchaHandler, create_captcha_config_from_global_config
                    
                    # Завантажуємо глобальну конфігурацію
                    import json
                    try:
                        with open("config.json", "r") as f:
                            global_config = json.load(f)
                    except:
                        global_config = {}
                    
                    captcha_config = create_captcha_config_from_global_config(global_config)
                    captcha_handler = CaptchaHandler(captcha_config)
                    
                    success = await captcha_handler.handle_captcha(page)
                    if success:
                        self.logger.info("Captcha handled successfully")
                    else:
                        self.logger.warning("Failed to handle captcha")
                        
                except Exception as e:
                    self.logger.error(f"Error handling captcha: {e}")
        
        elif failure_type == FailureType.AUTH_REQUIRED:
            # Можна спробувати повторну авторизацію
            self.logger.info("Authentication required - may need manual intervention")
            
        elif failure_type == FailureType.RATE_LIMITED:
            # Для rate limiting додаємо більшу затримку
            additional_delay = random.uniform(10, 30)
            self.logger.info(f"Rate limited - adding extra delay of {additional_delay:.1f}s")
            await asyncio.sleep(additional_delay)
    
    def get_retry_stats(self, operation_id: str) -> Dict:
        """Повертає статистику спроб для операції"""
        if operation_id not in self.attempt_history:
            return {"attempts": 0, "duration": 0}
        
        attempts = self.attempt_history[operation_id]
        return {
            "attempts": len(attempts),
            "duration": attempts[-1] - attempts[0] if len(attempts) > 1 else 0,
            "timestamps": attempts
        }
    
    def clear_history(self, operation_id: str = None):
        """Очищає історію спроб"""
        if operation_id:
            self.attempt_history.pop(operation_id, None)
        else:
            self.attempt_history.clear()


# Декоратор для простого використання
def with_retry(config: RetryConfig = None, operation_id: str = None):
    """Декоратор для автоматичного додавання retry логіки"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            retry_manager = RetryManager(config)
            return await retry_manager.execute_with_retry(
                func, *args, operation_id=operation_id, **kwargs
            )
        return wrapper
    return decorator


# Готові конфігурації для різних сценаріїв
QUICK_RETRY = RetryConfig(
    max_retries=2,
    base_delay=1.0,
    max_delay=10.0,
    backoff_strategy="linear"
)

STANDARD_RETRY = RetryConfig(
    max_retries=3,
    base_delay=2.0,
    max_delay=60.0,
    backoff_strategy="exponential"
)

PERSISTENT_RETRY = RetryConfig(
    max_retries=5,
    base_delay=3.0,
    max_delay=300.0,
    backoff_strategy="adaptive"
)

GENTLE_RETRY = RetryConfig(
    max_retries=2,
    base_delay=5.0,
    max_delay=120.0,
    backoff_strategy="adaptive"
)