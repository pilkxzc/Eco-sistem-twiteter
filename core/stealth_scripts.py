"""
Розширена анти-детекція для обходу систем виявлення автоматизації Twitter/X
Використовує найсучасніші техніки маскування браузера з безпечними перевизначеннями
"""

ADVANCED_STEALTH_SCRIPT = """
// ============================================================================
// ANTI-DETECTION: Приховування ознак автоматизації (Safe Edition)
// ============================================================================

(function() {
    'use strict';
    
    // Helper function for safe property override
    const safeDefine = (obj, prop, descriptor) => {
        try {
            const existing = Object.getOwnPropertyDescriptor(obj, prop);
            if (!existing || existing.configurable !== false) {
                Object.defineProperty(obj, prop, descriptor);
                return true;
            }
        } catch(e) {
            // Property is already protected
        }
        return false;
    };

    // 1. Видаляємо всі ознаки webdriver
    safeDefine(navigator, 'webdriver', {
        get: () => undefined,
        configurable: true,
        enumerable: true
    });

    // 2. Перевизначаємо navigator.plugins з реалістичними даними
    safeDefine(navigator, 'plugins', {
        get: function() {
            return [
                {
                    name: 'Chrome PDF Plugin',
                    filename: 'internal-pdf-viewer',
                    description: 'Portable Document Format',
                    length: 1,
                    item: function() { return { type: 'application/pdf', suffixes: 'pdf', description: 'Portable Document Format', enabledPlugin: this }; },
                    namedItem: function() { return this.item(); }
                },
                {
                    name: 'Chrome PDF Viewer',
                    filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai',
                    description: '',
                    length: 1,
                    item: function() { return { type: 'application/pdf', suffixes: 'pdf', description: '', enabledPlugin: this }; },
                    namedItem: function() { return this.item(); }
                },
                {
                    name: 'Native Client',
                    filename: 'internal-nacl-plugin',
                    description: '',
                    length: 2,
                    item: function(index) {
                        const types = [
                            { type: 'application/x-nacl', suffixes: '', description: 'Native Client Executable', enabledPlugin: this },
                            { type: 'application/x-pnacl', suffixes: '', description: 'Portable Native Client Executable', enabledPlugin: this }
                        ];
                        return types[index];
                    },
                    namedItem: function() { return this.item(0); }
                }
            ];
        },
        configurable: true
    });

    // 3. Перевизначаємо navigator.mimeTypes
    safeDefine(navigator, 'mimeTypes', {
        get: function() {
            return [
                { type: 'application/pdf', suffixes: 'pdf', description: 'Portable Document Format' },
                { type: 'application/x-nacl', suffixes: '', description: 'Native Client Executable' },
                { type: 'application/x-pnacl', suffixes: '', description: 'Portable Native Client Executable' }
            ];
        },
        configurable: true
    });

    // 4. Приховуємо headless режим
    safeDefine(navigator, 'headless', {
        get: () => false,
        configurable: true
    });

    // 5. Перевизначаємо chrome runtime
    if (!window.chrome) {
        window.chrome = {};
    }

    if (!window.chrome.runtime) {
        window.chrome.runtime = {
            OnInstalledReason: {
                CHROME_UPDATE: "chrome_update",
                INSTALL: "install",
                SHARED_MODULE_UPDATE: "shared_module_update",
                UPDATE: "update"
            },
            OnRestartRequiredReason: {
                APP_UPDATE: "app_update",
                OS_UPDATE: "os_update",
                PERIODIC: "periodic"
            },
            PlatformArch: {
                ARM: "arm",
                ARM64: "arm64",
                MIPS: "mips",
                MIPS64: "mips64",
                X86_32: "x86-32",
                X86_64: "x86-64"
            },
            PlatformNaclArch: {
                ARM: "arm",
                MIPS: "mips",
        MIPS64: "mips64",
        X86_32: "x86-32",
        X86_64: "x86-64"
    },
    PlatformOs: {
        ANDROID: "android",
        CROS: "cros",
        LINUX: "linux",
        MAC: "mac",
        OPENBSD: "openbsd",
        WIN: "win"
    },
    RequestUpdateCheckStatus: {
        NO_UPDATE: "no_update",
        THROTTLED: "throttled",
        UPDATE_AVAILABLE: "update_available"
    }
};

// 6. Фіксуємо permissions API
const originalQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (parameters) => (
    parameters.name === 'notifications' ?
        Promise.resolve({ state: Notification.permission }) :
        originalQuery(parameters)
);

    // 7. Маскуємо розмір екрану
    const screenWidth = window.screen.width;
    const screenHeight = window.screen.height;

    safeDefine(window.screen, 'availWidth', {
        get: () => screenWidth - Math.floor(Math.random() * 10),
        configurable: true
    });
    
    safeDefine(window.screen, 'availHeight', {
        get: () => screenHeight - Math.floor(Math.random() * 100),
        configurable: true
    });

    // 8. Перевизначаємо Date для природної поведінки
    try {
        const originalDate = Date;
        const originalDateNow = Date.now;
        const startTime = originalDateNow();
        let timeOffset = Math.floor(Math.random() * 100) - 50; // Невеликий офсет

        Date = class extends originalDate {
            constructor(...args) {
                if (args.length === 0) {
                    super(startTime + timeOffset);
                    timeOffset += Math.floor(Math.random() * 10);
                } else {
                    super(...args);
                }
            }
            
            static now() {
                return originalDateNow() + timeOffset;
            }
        };

        Date.prototype = originalDate.prototype;
    } catch(e) { /* Date already modified */ }

    // 9. Приховуємо automation extensions
    safeDefine(navigator, 'webdriver', {
        get: () => false,
        configurable: true
    });
// 8. Перевизначаємо Date для природної поведінки
const originalDate = Date;
const originalDateNow = Date.now;
const startTime = originalDateNow();
let timeOffset = Math.floor(Math.random() * 100) - 50; // Невеликий офсет

Date = class extends originalDate {
    constructor(...args) {
        if (args.length === 0) {
            super(startTime + timeOffset);
            timeOffset += Math.floor(Math.random() * 10);
        } else {
            super(...args);
        }
    }
    
    static now() {
        return originalDateNow() + timeOffset;
    }
};

Date.prototype = originalDate.prototype;

// 9. Приховуємо automation extensions
Object.defineProperty(navigator, 'webdriver', {
    get: () => false,
});

    // 10. Додаємо природні events listeners
    ['mousemove', 'click', 'scroll', 'keydown'].forEach(event => {
        window.addEventListener(event, () => {}, { passive: true, capture: true });
    });

    // 11. Перевизначаємо console для приховування автоматизації
    try {
        const originalConsole = window.console;
        window.console = new Proxy(originalConsole, {
            get(target, prop) {
                if (prop === 'debug') {
                    return () => {}; // Блокуємо debug повідомлення
                }
                return target[prop];
            }
        });
    } catch(e) { /* Console already proxied */ }

    // 12. Маскуємо toString() для функцій
    try {
        const originalToString = Function.prototype.toString;
        Function.prototype.toString = function() {
            if (this === window.navigator.permissions.query) {
                return 'function query() { [native code] }';
            }
            return originalToString.call(this);
        };
    } catch(e) { /* toString already modified */ }

    // 13. Додаємо реалістичні battery API
    if (!navigator.getBattery) {
        navigator.getBattery = () => {
            return Promise.resolve({
                charging: Math.random() > 0.5,
                chargingTime: Math.random() > 0.5 ? Infinity : Math.floor(Math.random() * 10000),
                dischargingTime: Math.random() > 0.5 ? Infinity : Math.floor(Math.random() * 10000),
                level: 0.5 + Math.random() * 0.5, // 50-100%
                addEventListener: function() {},
                removeEventListener: function() {},
                dispatchEvent: function() { return true; }
            });
        };
    }

    // 14. Додаємо connection info
    if (!navigator.connection) {
        navigator.connection = {
            effectiveType: ['slow-2g', '2g', '3g', '4g'][Math.floor(Math.random() * 4)],
            rtt: Math.floor(Math.random() * 100) + 50,
            downlink: Math.random() * 10,
            saveData: false,
            addEventListener: function() {},
            removeEventListener: function() {},
            dispatchEvent: function() { return true; }
        };
    }

    // 15. Приховуємо ознаки Playwright/Puppeteer
    try {
        delete window.__playwright;
        delete window.__puppeteer;
        delete window.__selenium;
        delete window._selenium;
        delete window.callSelenium;
        delete window._Selenium_IDE_Recorder;
        delete window.document.__selenium_unwrapped;
        delete window.document.__webdriver_script_fn;
        delete window.document.$cdc_asdjflasutopfhvcZLmcfl_;
    } catch(e) { /* Already deleted */ }

    // 16. Додаємо природні timing характеристики
    if (window.performance && window.performance.timing) {
        try {
            const timing = window.performance.timing;
            const now = Date.now();
            
            safeDefine(timing, 'navigationStart', { value: now - Math.random() * 10000, configurable: true });
            safeDefine(timing, 'fetchStart', { value: now - Math.random() * 9000, configurable: true });
            safeDefine(timing, 'domainLookupStart', { value: now - Math.random() * 8000, configurable: true });
            safeDefine(timing, 'domainLookupEnd', { value: now - Math.random() * 7000, configurable: true });
            safeDefine(timing, 'connectStart', { value: now - Math.random() * 6000, configurable: true });
            safeDefine(timing, 'secureConnectionStart', { value: now - Math.random() * 5000, configurable: true });
            safeDefine(timing, 'connectEnd', { value: now - Math.random() * 4000, configurable: true });
            safeDefine(timing, 'requestStart', { value: now - Math.random() * 3000, configurable: true });
            safeDefine(timing, 'responseStart', { value: now - Math.random() * 2000, configurable: true });
            safeDefine(timing, 'responseEnd', { value: now - Math.random() * 1000, configurable: true });
            safeDefine(timing, 'domLoading', { value: now - Math.random() * 900, configurable: true });
            safeDefine(timing, 'domInteractive', { value: now - Math.random() * 500, configurable: true });
            safeDefine(timing, 'domContentLoadedEventStart', { value: now - Math.random() * 400, configurable: true });
            safeDefine(timing, 'domContentLoadedEventEnd', { value: now - Math.random() * 300, configurable: true });
            safeDefine(timing, 'domComplete', { value: now - Math.random() * 200, configurable: true });
            safeDefine(timing, 'loadEventStart', { value: now - Math.random() * 100, configurable: true });
            safeDefine(timing, 'loadEventEnd', { value: now - Math.random() * 50, configurable: true });
        } catch(e) { /* Timing already configured */ }
    }

    // 17. Приховуємо CDP (Chrome DevTools Protocol)
    if (window.chrome && window.chrome.runtime) {
        try {
            delete window.chrome.runtime.sendMessage;
            delete window.chrome.runtime.connect;
        } catch(e) { /* Already deleted */ }
    }

    // 18. Додаємо природні pointer events
    if (!window.PointerEvent) {
        window.PointerEvent = class PointerEvent extends MouseEvent {
            constructor(type, init) {
                super(type, init);
                this.pointerId = init?.pointerId || 1;
                this.width = init?.width || 1;
                this.height = init?.height || 1;
                this.pressure = init?.pressure || 0.5;
                this.tangentialPressure = init?.tangentialPressure || 0;
                this.tiltX = init?.tiltX || 0;
                this.tiltY = init?.tiltY || 0;
                this.twist = init?.twist || 0;
                this.pointerType = init?.pointerType || 'mouse';
                this.isPrimary = init?.isPrimary || true;
            }
        };
    }

    // 19. Protect iframe detection - with safety check
    if (window.top === window.self) {
        safeDefine(window, 'top', {
            get: function() { return window.self; },
            configurable: true
        });
    }
    
    if (window.parent === window.self) {
        safeDefine(window, 'parent', {
            get: function() { return window.self; },
            configurable: true
        });
    }

    // 20. Додаємо speechSynthesis
    if (!window.speechSynthesis) {
        window.speechSynthesis = {
            pending: false,
            speaking: false,
            paused: false,
            getVoices: () => [],
            speak: () => {},
            cancel: () => {},
            pause: () => {},
            resume: () => {},
            addEventListener: () => {},
            removeEventListener: () => {},
            dispatchEvent: () => true
        };
    }

    console.log('✅ Advanced anti-detection initialized');
})();
"""

def get_advanced_stealth_script():
    """Повертає розширений скрипт для анти-детекції"""
    return ADVANCED_STEALTH_SCRIPT
