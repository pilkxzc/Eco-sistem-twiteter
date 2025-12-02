@echo off
chcp 65001 >nul
title Twitter Bot Anti-Captcha System

echo.
echo 🚀 =============================================== 🚀
echo    TWITTER BOT ANTI-CAPTCHA SYSTEM STARTER
echo 🚀 =============================================== 🚀
echo.

REM Перевіряємо чи встановлено Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python не знайдено! Будь ласка, встановіть Python 3.8+
    echo 📥 Завантажити можна з: https://python.org
    pause
    exit /b 1
)

echo ✅ Python знайдено
echo.

REM Запускаємо Python скрипт
echo 🚀 Запуск системи...
python start.py

REM Якщо скрипт завершився з помилкою
if errorlevel 1 (
    echo.
    echo ❌ Помилка запуску системи
    echo 📋 Перевірте логи вище для деталей
    pause
    exit /b 1
)

echo.
echo ✅ Система успішно завершила роботу
pause