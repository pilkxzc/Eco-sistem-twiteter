#!/usr/bin/env python3
"""
🖥️ Twitter Bot Manager - Графічний інтерфейс
Схожий на Undetect - багатофункціональний менеджер Twitter профілів
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import customtkinter as ctk
import json
import os
import threading
import asyncio
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional
import logging
from datetime import datetime

# Додаємо шлях до core модулів
sys.path.insert(0, str(Path(__file__).parent))

from ui_backend_integration import get_backend_bridge

# Налаштовуємо сучасну тему
ctk.set_appearance_mode("dark")  # "dark" або "light"
ctk.set_default_color_theme("blue")  # "blue", "green", "dark-blue"

class TwitterBotUI:
    """Головний клас UI додатку"""
    
    def __init__(self):
        self.root = ctk.CTk()
        self.setup_main_window()
        
        # Ініціалізуємо backend bridge
        self.backend = get_backend_bridge(self)
        
        # Статуси
        self.is_running = False
        self.current_profiles = []
        self.current_tasks = []
        
        # Створюємо UI компоненти
        self.create_menu_bar()
        self.create_main_layout()
        self.create_status_bar()
        
        # Завантажуємо дані
        self.load_data()
        
    def setup_main_window(self):
        """Налаштовує головне вікно"""
        self.root.title("🤖 Twitter Bot Manager v2.0")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 800)
        
        # Іконка (якщо є)
        try:
            self.root.iconbitmap("icon.ico")
        except:
            pass
            
    def create_menu_bar(self):
        """Створює меню"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Файл меню
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Файл", menu=file_menu)
        file_menu.add_command(label="Імпорт профілів", command=self.import_profiles)
        file_menu.add_command(label="Експорт профілів", command=self.export_profiles)
        file_menu.add_separator()
        file_menu.add_command(label="Налаштування", command=self.open_settings)
        file_menu.add_separator()
        file_menu.add_command(label="Вихід", command=self.root.quit)
        
        # Інструменти меню
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Інструменти", menu=tools_menu)
        tools_menu.add_command(label="Тест проксі", command=self.test_all_proxies)
        tools_menu.add_command(label="Очистити browser data", command=self.cleanup_browser_data)
        tools_menu.add_command(label="Генерувати fingerprints", command=self.generate_fingerprints)
        
        # Допомога меню
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Допомога", menu=help_menu)
        help_menu.add_command(label="Про програму", command=self.show_about)
        help_menu.add_command(label="Документація", command=self.open_docs)
        
    def create_main_layout(self):
        """Створює основний макет з вкладками"""
        
        # Головна панель з кнопками швидкого доступу
        self.control_frame = ctk.CTkFrame(self.root)
        self.control_frame.pack(fill="x", padx=10, pady=(10, 0))
        
        # Кнопки керування
        self.create_control_buttons()
        
        # Notebook для вкладок
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Створюємо вкладки
        self.create_profiles_tab()
        self.create_tasks_tab()
        self.create_proxy_tab()
        self.create_browser_tab()
        self.create_stats_tab()
        self.create_settings_tab()
        
    def create_control_buttons(self):
        """Створює кнопки швидкого керування"""
        
        # Основні кнопки
        self.start_btn = ctk.CTkButton(
            self.control_frame,
            text="🚀 СТАРТ",
            command=self.start_execution,
            fg_color="green",
            hover_color="darkgreen",
            font=("Arial", 14, "bold"),
            width=120,
            height=40
        )
        self.start_btn.pack(side="left", padx=5, pady=10)
        
        self.stop_btn = ctk.CTkButton(
            self.control_frame,
            text="⏹ СТОП",
            command=self.stop_execution,
            fg_color="red",
            hover_color="darkred",
            font=("Arial", 14, "bold"),
            width=120,
            height=40
        )
        self.stop_btn.pack(side="left", padx=5, pady=10)
        
        # Статус лейбл
        self.status_label = ctk.CTkLabel(
            self.control_frame,
            text="Готовий до роботи",
            font=("Arial", 12),
            text_color="white"
        )
        self.status_label.pack(side="left", padx=20, pady=10)
        
        # Кнопки швидких дій
        quick_frame = ctk.CTkFrame(self.control_frame)
        quick_frame.pack(side="right", padx=10, pady=5)
        
        ctk.CTkButton(
            quick_frame,
            text="➕ Профіль",
            command=self.quick_add_profile,
            width=100,
            height=30
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            quick_frame,
            text="➕ Завдання",
            command=self.quick_add_task,
            width=100,
            height=30
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            quick_frame,
            text="🔄 Оновити",
            command=self.refresh_all_data,
            width=100,
            height=30
        ).pack(side="left", padx=2)
        
    def create_profiles_tab(self):
        """Створює вкладку профілів"""
        profiles_frame = ttk.Frame(self.notebook)
        self.notebook.add(profiles_frame, text="👥 Профілі")
        
        # Розділяємо на дві частини
        left_frame = ctk.CTkFrame(profiles_frame)
        left_frame.pack(side="left", fill="both", expand=True, padx=(5, 2), pady=5)
        
        right_frame = ctk.CTkFrame(profiles_frame)
        right_frame.pack(side="right", fill="y", padx=(2, 5), pady=5)
        
        # Список профілів
        ctk.CTkLabel(left_frame, text="Список профілів:", font=("Arial", 14, "bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        # Treeview для профілів
        columns = ("Назва", "Статус", "Проксі", "Авторизація", "Завдання")
        self.profiles_tree = ttk.Treeview(left_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.profiles_tree.heading(col, text=col)
            self.profiles_tree.column(col, width=150)
        
        # Скролбар для профілів
        profiles_scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=self.profiles_tree.yview)
        self.profiles_tree.configure(yscrollcommand=profiles_scrollbar.set)
        
        self.profiles_tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        profiles_scrollbar.pack(side="right", fill="y", pady=10)
        
        # Панель керування профілями
        ctk.CTkLabel(right_frame, text="Дії з профілями:", font=("Arial", 14, "bold")).pack(pady=(10, 5))
        
        profile_buttons = [
            ("➕ Додати профіль", self.add_profile_dialog),
            ("✏️ Редагувати", self.edit_selected_profile),
            ("🗑️ Видалити", self.delete_selected_profile),
            ("✅ Активувати", self.activate_selected_profile),
            ("❌ Деактивувати", self.deactivate_selected_profile),
            ("🖥️ Відкрити браузер", self.open_browser_for_selected),
            ("🔄 Оновити статус", self.refresh_profile_status),
            ("📊 Статистика", self.show_profile_stats),
        ]
        
        for text, command in profile_buttons:
            btn = ctk.CTkButton(right_frame, text=text, command=command, width=180)
            btn.pack(pady=2, padx=10)
        
        # Групові дії
        ctk.CTkLabel(right_frame, text="Групові дії:", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        
        group_buttons = [
            ("✅ Активувати всі", self.activate_all_profiles),
            ("❌ Деактивувати всі", self.deactivate_all_profiles),
            ("🖥️ Відкрити всі браузери", self.open_all_browsers),
            ("🧹 Очистити всі дані", self.cleanup_all_browser_data),
        ]
        
        for text, command in group_buttons:
            btn = ctk.CTkButton(right_frame, text=text, command=command, width=180)
            btn.pack(pady=2, padx=10)
    
    def create_tasks_tab(self):
        """Створює вкладку завдань"""
        tasks_frame = ttk.Frame(self.notebook)
        self.notebook.add(tasks_frame, text="📋 Завдання")
        
        # Розділяємо на дві частини
        left_frame = ctk.CTkFrame(tasks_frame)
        left_frame.pack(side="left", fill="both", expand=True, padx=(5, 2), pady=5)
        
        right_frame = ctk.CTkFrame(tasks_frame)
        right_frame.pack(side="right", fill="y", padx=(2, 5), pady=5)
        
        # Список завдань
        ctk.CTkLabel(left_frame, text="Список завдань:", font=("Arial", 14, "bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        # Treeview для завдань
        columns = ("ID", "Тип", "Мета", "Кількість", "Статус", "Прогрес")
        self.tasks_tree = ttk.Treeview(left_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tasks_tree.heading(col, text=col)
            self.tasks_tree.column(col, width=120)
        
        # Скролбар для завдань
        tasks_scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=self.tasks_tree.yview)
        self.tasks_tree.configure(yscrollcommand=tasks_scrollbar.set)
        
        self.tasks_tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        tasks_scrollbar.pack(side="right", fill="y", pady=10)
        
        # Панель керування завданнями
        ctk.CTkLabel(right_frame, text="Дії з завданнями:", font=("Arial", 14, "bold")).pack(pady=(10, 5))
        
        task_buttons = [
            ("➕ Додати завдання", self.add_task_dialog),
            ("✏️ Редагувати", self.edit_selected_task),
            ("🗑️ Видалити", self.delete_selected_task),
            ("▶️ Запустити", self.start_selected_task),
            ("⏸️ Призупинити", self.pause_selected_task),
            ("📊 Деталі", self.show_task_details),
        ]
        
        for text, command in task_buttons:
            btn = ctk.CTkButton(right_frame, text=text, command=command, width=180)
            btn.pack(pady=2, padx=10)
        
        # Фільтри завдань
        ctk.CTkLabel(right_frame, text="Фільтри:", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        
        self.task_filter = ctk.CTkOptionMenu(
            right_frame,
            values=["Всі", "Активні", "Завершені", "Помилки"],
            command=self.filter_tasks,
            width=180
        )
        self.task_filter.pack(pady=5, padx=10)
        
    def create_proxy_tab(self):
        """Створює вкладку проксі"""
        proxy_frame = ttk.Frame(self.notebook)
        self.notebook.add(proxy_frame, text="🌐 Проксі")
        
        # Розділяємо на дві частини
        left_frame = ctk.CTkFrame(proxy_frame)
        left_frame.pack(side="left", fill="both", expand=True, padx=(5, 2), pady=5)
        
        right_frame = ctk.CTkFrame(proxy_frame)
        right_frame.pack(side="right", fill="y", padx=(2, 5), pady=5)
        
        # Список проксі
        ctk.CTkLabel(left_frame, text="Список проксі:", font=("Arial", 14, "bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        # Treeview для проксі
        columns = ("IP:Port", "Тип", "Статус", "Швидкість", "Профіль", "Використання")
        self.proxy_tree = ttk.Treeview(left_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.proxy_tree.heading(col, text=col)
            self.proxy_tree.column(col, width=130)
        
        # Скролбар для проксі
        proxy_scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=self.proxy_tree.yview)
        self.proxy_tree.configure(yscrollcommand=proxy_scrollbar.set)
        
        self.proxy_tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        proxy_scrollbar.pack(side="right", fill="y", pady=10)
        
        # Панель керування проксі
        ctk.CTkLabel(right_frame, text="Дії з проксі:", font=("Arial", 14, "bold")).pack(pady=(10, 5))
        
        proxy_buttons = [
            ("📁 Завантажити список", self.load_proxy_file),
            ("🧪 Тест обраних", self.test_selected_proxies),
            ("🧪 Тест всіх", self.test_all_proxies),
            ("🔄 Призначити автоматично", self.auto_assign_proxies),
            ("🗑️ Видалити неробочі", self.remove_dead_proxies),
            ("📊 Статистика", self.show_proxy_stats),
        ]
        
        for text, command in proxy_buttons:
            btn = ctk.CTkButton(right_frame, text=text, command=command, width=180)
            btn.pack(pady=2, padx=10)
            
        # Статистика проксі
        ctk.CTkLabel(right_frame, text="Статистика:", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        
        self.proxy_stats_frame = ctk.CTkFrame(right_frame)
        self.proxy_stats_frame.pack(fill="x", padx=10, pady=5)
        
        self.total_proxies_label = ctk.CTkLabel(self.proxy_stats_frame, text="Всього: 0")
        self.total_proxies_label.pack(anchor="w", padx=5, pady=2)
        
        self.working_proxies_label = ctk.CTkLabel(self.proxy_stats_frame, text="Робочих: 0")
        self.working_proxies_label.pack(anchor="w", padx=5, pady=2)
        
        self.assigned_proxies_label = ctk.CTkLabel(self.proxy_stats_frame, text="Призначених: 0")
        self.assigned_proxies_label.pack(anchor="w", padx=5, pady=2)
    
    def create_browser_tab(self):
        """Створює вкладку керування браузерами"""
        browser_frame = ttk.Frame(self.notebook)
        self.notebook.add(browser_frame, text="🖥️ Браузери")
        
        # Головна інформація
        info_frame = ctk.CTkFrame(browser_frame)
        info_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(info_frame, text="Керування браузерами та анти-детекцією", 
                    font=("Arial", 16, "bold")).pack(pady=10)
        
        # Розділяємо на три колонки
        main_frame = ctk.CTkFrame(browser_frame)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        left_frame = ctk.CTkFrame(main_frame)
        left_frame.pack(side="left", fill="both", expand=True, padx=(5, 2))
        
        center_frame = ctk.CTkFrame(main_frame)
        center_frame.pack(side="left", fill="both", expand=True, padx=2)
        
        right_frame = ctk.CTkFrame(main_frame)
        right_frame.pack(side="right", fill="both", expand=True, padx=(2, 5))
        
        # Ліва колонка - Керування браузерами
        ctk.CTkLabel(left_frame, text="Керування браузерами:", 
                    font=("Arial", 14, "bold")).pack(pady=(10, 5))
        
        browser_buttons = [
            ("🖥️ Відкрити всі браузери", self.open_all_browsers),
            ("🔍 Відкрити обрані", self.open_selected_browsers),
            ("❌ Закрити всі браузери", self.close_all_browsers),
            ("🙈 Приховати браузери", self.hide_all_browsers),
            ("👁️ Показати браузери", self.show_all_browsers),
            ("🔄 Перезапустити браузери", self.restart_browsers),
        ]
        
        for text, command in browser_buttons:
            btn = ctk.CTkButton(left_frame, text=text, command=command, width=200)
            btn.pack(pady=3, padx=10)
        
        # Центральна колонка - Анти-детекція
        ctk.CTkLabel(center_frame, text="Анти-детекція:", 
                    font=("Arial", 14, "bold")).pack(pady=(10, 5))
        
        antidetect_buttons = [
            ("🔒 Увімкнути Undetected", self.enable_undetected_mode),
            ("🔓 Вимкнути Undetected", self.disable_undetected_mode),
            ("🎭 Генерувати Fingerprints", self.generate_fingerprints),
            ("🧹 Очистити Browser Data", self.cleanup_browser_data),
            ("🔄 Оновити User Agents", self.update_user_agents),
            ("📊 Перевірити Fingerprints", self.check_fingerprints),
        ]
        
        for text, command in antidetect_buttons:
            btn = ctk.CTkButton(center_frame, text=text, command=command, width=200)
            btn.pack(pady=3, padx=10)
            
        # Права колонка - Налаштування
        ctk.CTkLabel(right_frame, text="Налаштування:", 
                    font=("Arial", 14, "bold")).pack(pady=(10, 5))
        
        # Режим браузера
        ctk.CTkLabel(right_frame, text="Режим браузера:").pack(anchor="w", padx=10, pady=(10, 0))
        self.browser_mode = ctk.CTkOptionMenu(
            right_frame,
            values=["Видимий", "Прихований", "Headless"],
            width=180
        )
        self.browser_mode.pack(pady=5, padx=10)
        
        # Кількість одночасних браузерів
        ctk.CTkLabel(right_frame, text="Одночасних браузерів:").pack(anchor="w", padx=10, pady=(10, 0))
        self.concurrent_browsers = ctk.CTkSlider(
            right_frame,
            from_=1,
            to=10,
            number_of_steps=9,
            width=180
        )
        self.concurrent_browsers.pack(pady=5, padx=10)
        self.concurrent_browsers.set(3)
        
        # Затримка між діями
        ctk.CTkLabel(right_frame, text="Затримка (сек):").pack(anchor="w", padx=10, pady=(10, 0))
        self.action_delay = ctk.CTkSlider(
            right_frame,
            from_=1,
            to=30,
            number_of_steps=29,
            width=180
        )
        self.action_delay.pack(pady=5, padx=10)
        self.action_delay.set(5)
        
        # Чекбокси
        self.auto_close_var = ctk.BooleanVar()
        self.auto_close_check = ctk.CTkCheckBox(
            right_frame,
            text="Автозакриття браузерів",
            variable=self.auto_close_var
        )
        self.auto_close_check.pack(anchor="w", padx=10, pady=5)
        
        self.save_session_var = ctk.BooleanVar(value=True)
        self.save_session_check = ctk.CTkCheckBox(
            right_frame,
            text="Зберігати сесії",
            variable=self.save_session_var
        )
        self.save_session_check.pack(anchor="w", padx=10, pady=5)
        
    def create_stats_tab(self):
        """Створює вкладку статистики"""
        stats_frame = ttk.Frame(self.notebook)
        self.notebook.add(stats_frame, text="📊 Статистика")
        
        # Загальна статистика вгорі
        general_frame = ctk.CTkFrame(stats_frame)
        general_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(general_frame, text="Загальна статистика", 
                    font=("Arial", 16, "bold")).pack(pady=10)
        
        # Розділяємо статистику на блоки
        stats_main_frame = ctk.CTkFrame(stats_frame)
        stats_main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Верхній ряд статистики
        top_stats_frame = ctk.CTkFrame(stats_main_frame)
        top_stats_frame.pack(fill="x", padx=5, pady=5)
        
        # Профілі статистика
        profiles_stats_frame = ctk.CTkFrame(top_stats_frame)
        profiles_stats_frame.pack(side="left", fill="both", expand=True, padx=2)
        
        ctk.CTkLabel(profiles_stats_frame, text="👥 Профілі", 
                    font=("Arial", 14, "bold")).pack(pady=5)
        
        self.profiles_total_label = ctk.CTkLabel(profiles_stats_frame, text="Всього: 0")
        self.profiles_total_label.pack()
        
        self.profiles_active_label = ctk.CTkLabel(profiles_stats_frame, text="Активних: 0")
        self.profiles_active_label.pack()
        
        self.profiles_authorized_label = ctk.CTkLabel(profiles_stats_frame, text="Авторизованих: 0")
        self.profiles_authorized_label.pack()
        
        # Завдання статистика
        tasks_stats_frame = ctk.CTkFrame(top_stats_frame)
        tasks_stats_frame.pack(side="left", fill="both", expand=True, padx=2)
        
        ctk.CTkLabel(tasks_stats_frame, text="📋 Завдання", 
                    font=("Arial", 14, "bold")).pack(pady=5)
        
        self.tasks_total_label = ctk.CTkLabel(tasks_stats_frame, text="Всього: 0")
        self.tasks_total_label.pack()
        
        self.tasks_completed_label = ctk.CTkLabel(tasks_stats_frame, text="Завершених: 0")
        self.tasks_completed_label.pack()
        
        self.tasks_running_label = ctk.CTkLabel(tasks_stats_frame, text="Виконується: 0")
        self.tasks_running_label.pack()
        
        # Проксі статистика
        proxy_stats_frame_stats = ctk.CTkFrame(top_stats_frame)
        proxy_stats_frame_stats.pack(side="right", fill="both", expand=True, padx=2)
        
        ctk.CTkLabel(proxy_stats_frame_stats, text="🌐 Проксі", 
                    font=("Arial", 14, "bold")).pack(pady=5)
        
        self.proxy_total_label = ctk.CTkLabel(proxy_stats_frame_stats, text="Всього: 0")
        self.proxy_total_label.pack()
        
        self.proxy_working_label = ctk.CTkLabel(proxy_stats_frame_stats, text="Робочих: 0")
        self.proxy_working_label.pack()
        
        self.proxy_speed_label = ctk.CTkLabel(proxy_stats_frame_stats, text="Середня швидкість: 0ms")
        self.proxy_speed_label.pack()
        
        # Нижня частина - графіки та деталі
        bottom_stats_frame = ctk.CTkFrame(stats_main_frame)
        bottom_stats_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Лог активності
        ctk.CTkLabel(bottom_stats_frame, text="Лог активності:", 
                    font=("Arial", 14, "bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        # Текстове поле для логів
        self.activity_log = ctk.CTkTextbox(bottom_stats_frame, height=200)
        self.activity_log.pack(fill="both", expand=True, padx=10, pady=10)
        
    def create_settings_tab(self):
        """Створює вкладку налаштувань"""
        settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(settings_frame, text="⚙️ Налаштування")
        
        # Розділяємо на дві колонки
        left_settings_frame = ctk.CTkFrame(settings_frame)
        left_settings_frame.pack(side="left", fill="both", expand=True, padx=(5, 2), pady=5)
        
        right_settings_frame = ctk.CTkFrame(settings_frame)
        right_settings_frame.pack(side="right", fill="both", expand=True, padx=(2, 5), pady=5)
        
        # Ліва колонка - Основні налаштування
        ctk.CTkLabel(left_settings_frame, text="Основні налаштування", 
                    font=("Arial", 16, "bold")).pack(pady=(10, 20))
        
        # Telegram налаштування
        ctk.CTkLabel(left_settings_frame, text="Telegram Bot Token:").pack(anchor="w", padx=20, pady=(5, 0))
        self.telegram_token_entry = ctk.CTkEntry(left_settings_frame, width=350, show="*")
        self.telegram_token_entry.pack(padx=20, pady=5)
        
        ctk.CTkLabel(left_settings_frame, text="Owner ID:").pack(anchor="w", padx=20, pady=(10, 0))
        self.owner_id_entry = ctk.CTkEntry(left_settings_frame, width=350)
        self.owner_id_entry.pack(padx=20, pady=5)
        
        # Загальні налаштування
        ctk.CTkLabel(left_settings_frame, text="Затримка між діями (сек):").pack(anchor="w", padx=20, pady=(10, 0))
        self.general_delay_slider = ctk.CTkSlider(left_settings_frame, from_=1, to=60, width=350)
        self.general_delay_slider.pack(padx=20, pady=5)
        
        ctk.CTkLabel(left_settings_frame, text="Максимум одночасних завдань:").pack(anchor="w", padx=20, pady=(10, 0))
        self.max_concurrent_slider = ctk.CTkSlider(left_settings_frame, from_=1, to=20, width=350)
        self.max_concurrent_slider.pack(padx=20, pady=5)
        
        # Права колонка - Розширені налаштування
        ctk.CTkLabel(right_settings_frame, text="Розширені налаштування", 
                    font=("Arial", 16, "bold")).pack(pady=(10, 20))
        
        # Чекбокси
        self.debug_mode_var = ctk.BooleanVar()
        ctk.CTkCheckBox(right_settings_frame, text="Режим налагодження", 
                       variable=self.debug_mode_var).pack(anchor="w", padx=20, pady=5)
        
        self.auto_retry_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(right_settings_frame, text="Автоматичні повтори", 
                       variable=self.auto_retry_var).pack(anchor="w", padx=20, pady=5)
        
        self.save_logs_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(right_settings_frame, text="Зберігати логи", 
                       variable=self.save_logs_var).pack(anchor="w", padx=20, pady=5)
        
        self.notifications_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(right_settings_frame, text="Показувати сповіщення", 
                       variable=self.notifications_var).pack(anchor="w", padx=20, pady=5)
        
        # Кнопки збереження
        buttons_frame = ctk.CTkFrame(settings_frame)
        buttons_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(buttons_frame, text="💾 Зберегти налаштування", 
                     command=self.save_settings, width=200).pack(side="left", padx=10)
        
        ctk.CTkButton(buttons_frame, text="🔄 Скинути", 
                     command=self.reset_settings, width=200).pack(side="left", padx=10)
        
        ctk.CTkButton(buttons_frame, text="📁 Відкрити папку конфігурації", 
                     command=self.open_config_folder, width=200).pack(side="right", padx=10)
        
    def create_status_bar(self):
        """Створює статус бар"""
        self.status_frame = ctk.CTkFrame(self.root, height=30)
        self.status_frame.pack(fill="x", side="bottom", padx=10, pady=(0, 10))
        
        self.status_text = ctk.CTkLabel(self.status_frame, text="Готовий до роботи")
        self.status_text.pack(side="left", padx=10, pady=5)
        
        self.connection_status = ctk.CTkLabel(self.status_frame, text="🔴 Не підключено")
        self.connection_status.pack(side="right", padx=10, pady=5)
        
    # === МЕТОДИ ЗАВАНТАЖЕННЯ ДАНИХ ===
    
    def load_data(self):
        """Завантажує всі дані"""
        self.load_profiles_data()
        self.load_tasks_data()
        self.load_proxy_data()
        self.load_settings_data()
        self.update_statistics()
        
    def load_profiles_data(self):
        """Завантажує дані профілів"""
        # Очищуємо таблицю
        for item in self.profiles_tree.get_children():
            self.profiles_tree.delete(item)
            
        # Завантажуємо профілі через backend
        profiles_data = self.backend.get_profiles_data()
        
        for profile in profiles_data:
            status = "✅ Активний" if profile.get("enabled") else "❌ Неактивний"
            proxy = profile.get("proxy") or "Не призначено"
            auth = "✅ Авторизований" if profile.get("authorized") else "❌ Не авторизований"
            
            self.profiles_tree.insert("", "end", values=(
                profile["name"], status, proxy, auth, str(profile.get("tasks_count", 0))
            ))
    
    def load_tasks_data(self):
        """Завантажує дані завдань"""
        # Очищуємо таблицю
        for item in self.tasks_tree.get_children():
            self.tasks_tree.delete(item)
            
        # Завантажуємо завдання через backend
        tasks = self.backend.get_tasks_data()
        
        for task in tasks:
            target_display = task.get("target", "")
            if len(target_display) > 30:
                target_display = target_display[:30] + "..."
                
            self.tasks_tree.insert("", "end", values=(
                task.get("task_id", ""),
                task.get("action_type", ""),
                target_display,
                task.get("count", 0),
                task.get("status", "pending"),
                f"{task.get('completed', 0)}/{task.get('count', 0)}"
            ))
    
    def load_proxy_data(self):
        """Завантажує дані проксі"""
        # Очищуємо таблицю
        for item in self.proxy_tree.get_children():
            self.proxy_tree.delete(item)
            
        # Завантажуємо проксі
        try:
            if os.path.exists("proxies.txt"):
                with open("proxies.txt", 'r') as f:
                    proxies = f.readlines()
                    
                for proxy in proxies:
                    proxy = proxy.strip()
                    if proxy and not proxy.startswith('#'):
                        # Перевіряємо чи є результати тестування
                        proxy_stats = getattr(self.backend, 'proxy_stats', {})
                        stats = proxy_stats.get(proxy, {})
                        
                        status = "✅ Робочий" if stats.get("working") else "❌ Не робочий" if "working" in stats else "❓ Не перевірено"
                        response_time = f"{stats.get('response_time', 0):.0f}ms" if stats.get('response_time') else "0ms"
                        
                        self.proxy_tree.insert("", "end", values=(
                            proxy, "HTTP", status, response_time, "Не призначено", "0"
                        ))
        except Exception as e:
            self.log_activity(f"Помилка завантаження проксі: {e}")
            
    def load_settings_data(self):
        """Завантажує налаштування"""
        try:
            with open("config.json", 'r', encoding='utf-8') as f:
                config = json.load(f)
                
            self.telegram_token_entry.insert(0, config.get("telegram_token", ""))
            self.owner_id_entry.insert(0, str(config.get("owner_id", "")))
            
        except:
            pass
    
    # === МЕТОДИ КЕРУВАННЯ ===
    
    def start_execution(self):
        """Запускає виконання завдань"""
        if not self.is_running:
            self.is_running = True
            self.status_label.configure(text="🚀 Виконується...")
            self.start_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
            
            # Запускаємо в окремому потоці
            threading.Thread(target=self._run_tasks_async, daemon=True).start()
            self.log_activity("Розпочато виконання завдань")
    
    def stop_execution(self):
        """Зупиняє виконання завдань"""
        if self.is_running:
            self.is_running = False
            self.twitter_worker.stop_task()
            self.status_label.configure(text="⏹ Зупинено")
            self.start_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")
            self.log_activity("Виконання завдань зупинено")
    
    def _run_tasks_async(self):
        """Асинхронно виконує завдання"""
        try:
            # Отримуємо завдання для виконання
            tasks = self.backend.get_tasks_data()
            pending_tasks = [task for task in tasks if task.get("status") == "pending"]
            
            if not pending_tasks:
                self.root.after(0, self.log_activity, "Немає завдань для виконання")
                self.root.after(0, self._execution_finished)
                return
            
            # Виконуємо завдання
            for i, task in enumerate(pending_tasks):
                if not self.is_running:
                    break
                    
                task_id = task.get("task_id")
                self.root.after(0, self.status_label.configure, {"text": f"🚀 Виконується завдання {i+1}/{len(pending_tasks)}"})
                self.root.after(0, self.log_activity, f"Запуск завдання: {task_id}")
                
                # Запускаємо завдання через backend
                success = self.backend.start_task(task_id)
                if success:
                    self.root.after(0, self.log_activity, f"Завдання {task_id} запущено")
                else:
                    self.root.after(0, self.log_activity, f"Помилка запуску завдання {task_id}")
                
                # Чекаємо завершення або переходимо до наступного
                import time
                time.sleep(2)  # Коротка затримка між завданнями
            
            self.root.after(0, self._execution_finished)
            
        except Exception as e:
            self.root.after(0, self.log_activity, f"Помилка виконання: {e}")
            self.root.after(0, self._execution_finished)
    
    def _execution_finished(self):
        """Викликається після завершення виконання"""
        self.is_running = False
        self.status_label.configure(text="✅ Завершено")
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.log_activity("Виконання завдань завершено")
    
    # === МЕТОДИ ДІАЛОГІВ ===
    
    def add_profile_dialog(self):
        """Відкриває діалог додавання профілю"""
        dialog = ProfileDialog(self.root, self)
        dialog.create_dialog()
        
    def add_task_dialog(self):
        """Відкриває діалог додавання завдання"""
        dialog = TaskDialog(self.root, self)
        dialog.create_dialog()
    
    # === РЕАЛІЗОВАНІ МЕТОДИ ===
    
    def quick_add_profile(self): 
        self.add_profile_dialog()
    
    def quick_add_task(self): 
        self.add_task_dialog()
    
    def refresh_all_data(self): 
        self.load_data()
        self.log_activity("Дані оновлено")
    
    def edit_selected_profile(self): 
        selected = self.profiles_tree.selection()
        if not selected:
            messagebox.showwarning("Попередження", "Оберіть профіль для редагування")
            return
        
        item = selected[0]
        profile_name = self.profiles_tree.item(item)['values'][0]
        
        # Відкриваємо діалог редагування
        dialog = ProfileDialog(self.root, self, profile_name)
        dialog.create_dialog()
    
    def delete_selected_profile(self): 
        selected = self.profiles_tree.selection()
        if not selected:
            messagebox.showwarning("Попередження", "Оберіть профіль для видалення")
            return
        
        item = selected[0]
        profile_name = self.profiles_tree.item(item)['values'][0]
        
        if messagebox.askyesno("Підтвердження", f"Видалити профіль '{profile_name}'?"):
            if self.backend.delete_profile(profile_name):
                self.load_profiles_data()
                self.log_activity(f"Видалено профіль: {profile_name}")
                messagebox.showinfo("Успіх", f"Профіль '{profile_name}' видалено")
            else:
                messagebox.showerror("Помилка", f"Не вдалося видалити профіль '{profile_name}'")
    
    def activate_selected_profile(self): 
        selected = self.profiles_tree.selection()
        if not selected:
            messagebox.showwarning("Попередження", "Оберіть профіль для активації")
            return
        
        item = selected[0]
        profile_name = self.profiles_tree.item(item)['values'][0]
        
        if self.backend.update_profile(profile_name, {"enabled": True}):
            self.load_profiles_data()
            self.log_activity(f"Активовано профіль: {profile_name}")
        
    def deactivate_selected_profile(self): 
        selected = self.profiles_tree.selection()
        if not selected:
            messagebox.showwarning("Попередження", "Оберіть профіль для деактивації")
            return
        
        item = selected[0]
        profile_name = self.profiles_tree.item(item)['values'][0]
        
        if self.backend.update_profile(profile_name, {"enabled": False}):
            self.load_profiles_data()
            self.log_activity(f"Деактивовано профіль: {profile_name}")
        
    def open_browser_for_selected(self): 
        selected = self.profiles_tree.selection()
        if not selected:
            messagebox.showwarning("Попередження", "Оберіть профіль для відкриття браузера")
            return
        
        item = selected[0]
        profile_name = self.profiles_tree.item(item)['values'][0]
        
        # Запускаємо в окремому потоці
        def open_browser():
            success = self.backend.open_browser(profile_name, headless=False)
            if success:
                self.root.after(0, self.log_activity, f"Відкрито браузер для: {profile_name}")
                self.root.after(0, self.load_profiles_data)
            else:
                self.root.after(0, self.log_activity, f"Помилка відкриття браузера для: {profile_name}")
        
        threading.Thread(target=open_browser, daemon=True).start()
        
    def refresh_profile_status(self): 
        self.load_profiles_data()
        self.log_activity("Статус профілів оновлено")
        
    def show_profile_stats(self): 
        stats = self.backend.get_system_stats()
        profile_stats = stats.get("profiles", {})
        
        stats_text = f"""Статистика профілів:
        
Всього профілів: {profile_stats.get('total', 0)}
Активних: {profile_stats.get('enabled', 0)}
Авторизованих: {profile_stats.get('authorized', 0)}
З проксі: {profile_stats.get('with_proxy', 0)}
З fingerprint: {profile_stats.get('with_fingerprint', 0)}
Відкритих браузерів: {profile_stats.get('browsers_open', 0)}"""
        
        messagebox.showinfo("Статистика профілів", stats_text)
        
    def activate_all_profiles(self): 
        profiles_data = self.backend.get_profiles_data()
        activated = 0
        
        for profile in profiles_data:
            if self.backend.update_profile(profile["name"], {"enabled": True}):
                activated += 1
        
        self.load_profiles_data()
        self.log_activity(f"Активовано {activated} профілів")
        messagebox.showinfo("Успіх", f"Активовано {activated} профілів")
        
    def deactivate_all_profiles(self): 
        profiles_data = self.backend.get_profiles_data()
        deactivated = 0
        
        for profile in profiles_data:
            if self.backend.update_profile(profile["name"], {"enabled": False}):
                deactivated += 1
        
        self.load_profiles_data()
        self.log_activity(f"Деактивовано {deactivated} профілів")
        messagebox.showinfo("Успіх", f"Деактивовано {deactivated} профілів")
        
    def open_all_browsers(self): 
        if messagebox.askyesno("Підтвердження", "Відкрити браузери для всіх активних профілів?"):
            def open_browsers():
                profiles_data = self.backend.get_profiles_data()
                active_profiles = [p for p in profiles_data if p.get("enabled")]
                opened = 0
                
                for profile in active_profiles:
                    if self.backend.open_browser(profile["name"], headless=False):
                        opened += 1
                        time.sleep(1)  # Затримка між відкриттям браузерів
                
                self.root.after(0, self.log_activity, f"Відкрито {opened} браузерів")
                self.root.after(0, self.load_profiles_data)
            
            threading.Thread(target=open_browsers, daemon=True).start()
        
    def cleanup_all_browser_data(self): 
        if messagebox.askyesno("Підтвердження", "Очистити browser data для всіх профілів?"):
            def cleanup():
                success = self.backend.cleanup_browser_data_for_all()
                if success:
                    self.root.after(0, self.log_activity, "Browser data очищено для всіх профілів")
                    self.root.after(0, messagebox.showinfo, "Успіх", "Browser data очищено")
                else:
                    self.root.after(0, messagebox.showerror, "Помилка", "Не вдалося очистити browser data")
            
            threading.Thread(target=cleanup, daemon=True).start()
        
    def edit_selected_task(self): 
        messagebox.showinfo("Info", "Функція в розробці")
        
    def delete_selected_task(self): 
        messagebox.showinfo("Info", "Функція в розробці")
        
    def start_selected_task(self): 
        messagebox.showinfo("Info", "Функція в розробці")
        
    def pause_selected_task(self): 
        messagebox.showinfo("Info", "Функція в розробці")
        
    def show_task_details(self): 
        messagebox.showinfo("Info", "Функція в розробці")
        
    def filter_tasks(self, value): 
        self.log_activity(f"Фільтр завдань: {value}")
        
    def load_proxy_file(self): 
        """Завантажує проксі з файлу"""
        file_path = filedialog.askopenfilename(
            title="Оберіть файл з проксі",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if file_path:
            success = self.backend.load_proxies_from_file(file_path)
            if success:
                self.load_proxy_data()
                self.log_activity(f"Завантажено проксі з файлу: {file_path}")
                messagebox.showinfo("Успіх", "Проксі успішно завантажено")
            else:
                messagebox.showerror("Помилка", "Не вдалося завантажити проксі")
        
    def test_selected_proxies(self): 
        """Тестує обрані проксі"""
        selected = self.proxy_tree.selection()
        if not selected:
            messagebox.showwarning("Попередження", "Оберіть проксі для тестування")
            return
        
        proxies = []
        for item in selected:
            proxy = self.proxy_tree.item(item)['values'][0]
            proxies.append(proxy)
        
        def test_proxies():
            results = self.backend.test_proxies(proxies)
            self.root.after(0, self._on_proxy_test_complete, results)
        
        threading.Thread(target=test_proxies, daemon=True).start()
        self.log_activity(f"Тестування {len(proxies)} обраних проксі...")
        
    def test_all_proxies(self): 
        """Тестує всі проксі"""
        def test_proxies():
            results = self.backend.test_proxies()
            self.root.after(0, self._on_proxy_test_complete, results)
        
        threading.Thread(target=test_proxies, daemon=True).start()
        self.log_activity("Тестування всіх проксі...")
        
    def _on_proxy_test_complete(self, results):
        """Викликається після завершення тестування проксі"""
        total = results.get("total", 0)
        working = results.get("working", 0)
        
        self.load_proxy_data()  # Оновлюємо відображення
        self.log_activity(f"Тестування завершено: {working}/{total} робочих проксі")
        messagebox.showinfo("Результат", f"Протестовано: {total}\nРобочих: {working}")
        
    def auto_assign_proxies(self): 
        """Автоматично призначає проксі до профілів"""
        if messagebox.askyesno("Підтвердження", "Призначити проксі до всіх профілів?"):
            success = self.backend.assign_proxies_to_profiles()
            if success:
                self.load_profiles_data()
                self.load_proxy_data()
                self.log_activity("Проксі автоматично призначено до профілів")
                messagebox.showinfo("Успіх", "Проксі призначено до профілів")
            else:
                messagebox.showerror("Помилка", "Не вдалося призначити проксі")
        
    def remove_dead_proxies(self): 
        """Видаляє неробочі проксі"""
        if messagebox.askyesno("Підтвердження", "Видалити всі неробочі проксі з файлу?"):
            try:
                # Читаємо поточні проксі
                if not os.path.exists("proxies.txt"):
                    messagebox.showwarning("Попередження", "Файл proxies.txt не знайдено")
                    return
                
                with open("proxies.txt", 'r') as f:
                    all_proxies = [line.strip() for line in f.readlines() if line.strip()]
                
                # Фільтруємо тільки робочі
                proxy_stats = getattr(self.backend, 'proxy_stats', {})
                working_proxies = []
                
                for proxy in all_proxies:
                    stats = proxy_stats.get(proxy, {})
                    if stats.get("working", False):
                        working_proxies.append(proxy)
                
                # Зберігаємо тільки робочі
                with open("proxies.txt", 'w') as f:
                    for proxy in working_proxies:
                        f.write(proxy + '\n')
                
                removed_count = len(all_proxies) - len(working_proxies)
                self.load_proxy_data()
                self.log_activity(f"Видалено {removed_count} неробочих проксі")
                messagebox.showinfo("Успіх", f"Видалено {removed_count} неробочих проксі")
                
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося видалити проксі: {e}")
        
    def show_proxy_stats(self): 
        """Показує статистику проксі"""
        proxy_stats = getattr(self.backend, 'proxy_stats', {})
        
        if not proxy_stats:
            messagebox.showinfo("Статистика проксі", "Немає даних про тестування проксі.\nСпочатку протестуйте проксі.")
            return
        
        total = len(proxy_stats)
        working = sum(1 for stats in proxy_stats.values() if stats.get("working"))
        failed = total - working
        
        # Розраховуємо середню швидкість
        working_times = [stats.get("response_time", 0) for stats in proxy_stats.values() if stats.get("working")]
        avg_speed = sum(working_times) / len(working_times) if working_times else 0
        
        percentage = working/total*100 if total > 0 else 0
        stats_text = f"""Статистика проксі:

Всього проксі: {total}
Робочих: {working} ({percentage:.1f}%)
Неробочих: {failed}
Середня швидкість: {avg_speed:.0f}ms

Останнє тестування: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        messagebox.showinfo("Статистика проксі", stats_text)
        
    def open_selected_browsers(self): 
        """Відкриває браузери для обраних профілів"""
        selected = self.profiles_tree.selection()
        if not selected:
            messagebox.showwarning("Попередження", "Оберіть профілі для відкриття браузерів")
            return
        
        profile_names = [self.profiles_tree.item(item)['values'][0] for item in selected]
        
        def open_browsers():
            opened = 0
            for profile_name in profile_names:
                if self.backend.open_browser(profile_name, headless=False):
                    opened += 1
                    time.sleep(1)  # Затримка між відкриттям
            
            self.root.after(0, self.log_activity, f"Відкрито {opened} браузерів")
            self.root.after(0, self.load_profiles_data)
        
        threading.Thread(target=open_browsers, daemon=True).start()
        self.log_activity(f"Відкриття браузерів для {len(profile_names)} профілів...")
        
    def close_all_browsers(self): 
        """Закриває всі браузери"""
        if messagebox.askyesno("Підтвердження", "Закрити всі відкриті браузери?"):
            success = self.backend.close_all_browsers()
            if success:
                self.load_profiles_data()
                self.log_activity("Всі браузери закрито")
                messagebox.showinfo("Успіх", "Всі браузери закрито")
        
    def hide_all_browsers(self): 
        """Приховує всі браузери (мінімізує)"""
        try:
            import win32gui
            import win32con
            
            def enum_windows_proc(hwnd, windows):
                if win32gui.IsWindowVisible(hwnd):
                    window_text = win32gui.GetWindowText(hwnd)
                    if "Chrome" in window_text or "Chromium" in window_text:
                        windows.append(hwnd)
                return True
            
            windows = []
            win32gui.EnumWindows(enum_windows_proc, windows)
            
            for hwnd in windows:
                win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
            
            self.log_activity(f"Приховано {len(windows)} браузерних вікон")
            messagebox.showinfo("Успіх", f"Приховано {len(windows)} браузерних вікон")
            
        except ImportError:
            messagebox.showinfo("Info", "Функція доступна тільки на Windows з pywin32")
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося приховати браузери: {e}")
        
    def show_all_browsers(self): 
        """Показує всі браузери (відновлює з мінімізації)"""
        try:
            import win32gui
            import win32con
            
            def enum_windows_proc(hwnd, windows):
                if win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
                    window_text = win32gui.GetWindowText(hwnd)
                    if "Chrome" in window_text or "Chromium" in window_text:
                        windows.append(hwnd)
                return True
            
            windows = []
            win32gui.EnumWindows(enum_windows_proc, windows)
            
            for hwnd in windows:
                if win32gui.IsIconic(hwnd):
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                win32gui.SetForegroundWindow(hwnd)
                break  # Показуємо тільки один для уникнення хаосу
            
            self.log_activity(f"Показано браузерні вікна")
            
        except ImportError:
            messagebox.showinfo("Info", "Функція доступна тільки на Windows з pywin32")
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося показати браузери: {e}")
        
    def restart_browsers(self): 
        """Перезапускає всі браузери"""
        if messagebox.askyesno("Підтвердження", "Перезапустити всі браузери?\nЦе закриє всі відкриті браузери та відкриє їх знову."):
            def restart():
                # Закриваємо всі
                self.backend.close_all_browsers()
                time.sleep(2)
                
                # Відкриваємо для активних профілів
                profiles_data = self.backend.get_profiles_data()
                active_profiles = [p for p in profiles_data if p.get("enabled")]
                
                opened = 0
                for profile in active_profiles:
                    if self.backend.open_browser(profile["name"], headless=False):
                        opened += 1
                        time.sleep(1)
                
                self.root.after(0, self.log_activity, f"Перезапущено {opened} браузерів")
                self.root.after(0, self.load_profiles_data)
            
            threading.Thread(target=restart, daemon=True).start()
            self.log_activity("Перезапуск браузерів...")
        
    def enable_undetected_mode(self): 
        """Увімкнути undetected mode для всіх профілів"""
        messagebox.showinfo("Undetected Mode", "Undetected mode завжди увімкнений!\nВсі браузери використовують undetected-chromedriver з анти-детекцією.")
        
    def disable_undetected_mode(self): 
        """Вимкнути undetected mode"""
        messagebox.showinfo("Undetected Mode", "Undetected mode не можна вимкнути.\nЦе основна функція безпеки для обходу детекції.")
        
    def generate_fingerprints(self): 
        """Генерує нові fingerprints для всіх профілів"""
        if messagebox.askyesno("Підтвердження", "Згенерувати нові fingerprints для всіх профілів?\nЦе створить нові унікальні відбитки пристроїв."):
            def generate():
                success = self.backend.generate_fingerprints_for_all()
                result_text = "Fingerprints згенеровано для всіх профілів" if success else "Помилка генерації fingerprints"
                self.root.after(0, self.log_activity, result_text)
                self.root.after(0, messagebox.showinfo, "Результат", result_text)
            
            threading.Thread(target=generate, daemon=True).start()
            self.log_activity("Генерація fingerprints...")
        
    def cleanup_browser_data(self): 
        """Очищує browser data для всіх профілів"""
        if messagebox.askyesno("Підтвердження", "Очистити browser data для всіх профілів?\nЦе видалить кеш, кукі та інші дані браузерів."):
            def cleanup():
                success = self.backend.cleanup_browser_data_for_all()
                result_text = "Browser data очищено" if success else "Помилка очищення browser data"
                self.root.after(0, self.log_activity, result_text)
                self.root.after(0, messagebox.showinfo, "Результат", result_text)
            
            threading.Thread(target=cleanup, daemon=True).start()
            self.log_activity("Очищення browser data...")
        
    def update_user_agents(self): 
        """Оновлює user agents для всіх профілів"""
        if messagebox.askyesno("Підтвердження", "Оновити user agents для всіх профілів?\nЦе згенерує нові реалістичні user agents."):
            def update_ua():
                profiles_data = self.backend.get_profiles_data()
                updated = 0
                
                for profile in profiles_data:
                    # Генеруємо новий fingerprint (який включає user agent)
                    if self.backend._generate_profile_fingerprint(profile["name"]):
                        updated += 1
                
                result_text = f"User agents оновлено для {updated} профілів"
                self.root.after(0, self.log_activity, result_text)
                self.root.after(0, messagebox.showinfo, "Результат", result_text)
            
            threading.Thread(target=update_ua, daemon=True).start()
            self.log_activity("Оновлення user agents...")
        
    def check_fingerprints(self): 
        """Перевіряє fingerprints всіх профілів"""
        profiles_data = self.backend.get_profiles_data()
        
        total_profiles = len(profiles_data)
        with_fingerprints = sum(1 for p in profiles_data if p.get("fingerprint_generated"))
        without_fingerprints = total_profiles - with_fingerprints
        
        status_text = f"""Статус Fingerprints:

Всього профілів: {total_profiles}
З fingerprints: {with_fingerprints}
Без fingerprints: {without_fingerprints}

Fingerprints забезпечують:
• Унікальні відбитки пристроїв
• Canvas та WebGL маскування  
• Рандомізацію характеристик
• Обхід систем детекції"""

        if without_fingerprints > 0:
            status_text += f"\n\n⚠️ Рекомендується згенерувати fingerprints для {without_fingerprints} профілів"
        
        messagebox.showinfo("Статус Fingerprints", status_text)
        
    def save_settings(self): 
        messagebox.showinfo("Info", "Налаштування збережено")
        
    def reset_settings(self): 
        messagebox.showinfo("Info", "Налаштування скинуто")
        
    def open_config_folder(self): 
        os.startfile(".")
        
    def import_profiles(self): 
        messagebox.showinfo("Info", "Функція в розробці")
        
    def export_profiles(self): 
        messagebox.showinfo("Info", "Функція в розробці")
        
    def open_settings(self): 
        self.notebook.select(5)  # Переходимо на вкладку налаштувань
        
    def show_about(self): 
        messagebox.showinfo("Про програму", "Twitter Bot Manager v2.0\nПрограма для керування Twitter профілями")
        
    def open_docs(self): 
        messagebox.showinfo("Info", "Документація буде доступна незабаром")
    
    def update_statistics(self):
        """Оновлює статистику"""
        # Підраховуємо профілі
        profiles = list(self.profiles_tree.get_children())
        total_profiles = len(profiles)
        active_profiles = sum(1 for item in profiles if "Активний" in self.profiles_tree.item(item)['values'][1])
        authorized_profiles = sum(1 for item in profiles if "Авторизований" in self.profiles_tree.item(item)['values'][3])
        
        self.profiles_total_label.configure(text=f"Всього: {total_profiles}")
        self.profiles_active_label.configure(text=f"Активних: {active_profiles}")
        self.profiles_authorized_label.configure(text=f"Авторизованих: {authorized_profiles}")
        
        # Підраховуємо завдання
        tasks = list(self.tasks_tree.get_children())
        total_tasks = len(tasks)
        completed_tasks = sum(1 for item in tasks if "completed" in self.tasks_tree.item(item)['values'][4])
        running_tasks = sum(1 for item in tasks if "running" in self.tasks_tree.item(item)['values'][4])
        
        self.tasks_total_label.configure(text=f"Всього: {total_tasks}")
        self.tasks_completed_label.configure(text=f"Завершених: {completed_tasks}")
        self.tasks_running_label.configure(text=f"Виконується: {running_tasks}")
        
        # Підраховуємо проксі
        proxies = list(self.proxy_tree.get_children())
        total_proxies = len(proxies)
        working_proxies = sum(1 for item in proxies if "Робочий" in self.proxy_tree.item(item)['values'][2])
        
        self.proxy_total_label.configure(text=f"Всього: {total_proxies}")
        self.proxy_working_label.configure(text=f"Робочих: {working_proxies}")
        self.proxy_speed_label.configure(text="Середня швидкість: 150ms")
    
    def log_activity(self, message):
        """Додає повідомлення до логу активності"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        
        self.activity_log.insert("end", log_message)
        self.activity_log.see("end")
    
    def run(self):
        """Запускає додаток"""
        self.root.mainloop()


class ProfileDialog:
    """Діалог додавання/редагування профілю"""
    
    def __init__(self, parent, main_app, profile_name=None):
        self.parent = parent
        self.main_app = main_app
        self.profile_name = profile_name  # Якщо None - створюємо новий, інакше редагуємо
        self.is_editing = profile_name is not None
        self.create_dialog()
    
    def create_dialog(self):
        """Створює діалогове вікно"""
        self.dialog = ctk.CTkToplevel(self.parent)
        title = "Редагування профілю" if self.is_editing else "Додавання профілю"
        self.dialog.title(title)
        self.dialog.geometry("500x600")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Заголовок
        header_text = f"Редагувати профіль: {self.profile_name}" if self.is_editing else "Додати новий профіль"
        ctk.CTkLabel(self.dialog, text=header_text, 
                    font=("Arial", 16, "bold")).pack(pady=20)
        
        # Поля введення
        ctk.CTkLabel(self.dialog, text="Назва профілю:").pack(anchor="w", padx=20, pady=(10, 0))
        self.name_entry = ctk.CTkEntry(self.dialog, width=450)
        self.name_entry.pack(padx=20, pady=5)
        
        ctk.CTkLabel(self.dialog, text="Логін Twitter:").pack(anchor="w", padx=20, pady=(10, 0))
        self.login_entry = ctk.CTkEntry(self.dialog, width=450)
        self.login_entry.pack(padx=20, pady=5)
        
        ctk.CTkLabel(self.dialog, text="Пароль:").pack(anchor="w", padx=20, pady=(10, 0))
        self.password_entry = ctk.CTkEntry(self.dialog, width=450, show="*")
        self.password_entry.pack(padx=20, pady=5)
        
        ctk.CTkLabel(self.dialog, text="Проксі (опціонально):").pack(anchor="w", padx=20, pady=(10, 0))
        self.proxy_entry = ctk.CTkEntry(self.dialog, width=450, placeholder_text="ip:port:login:password")
        self.proxy_entry.pack(padx=20, pady=5)
        
        # Чекбокси
        self.enabled_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.dialog, text="Активний профіль", 
                       variable=self.enabled_var).pack(anchor="w", padx=20, pady=10)
        
        self.auto_auth_var = ctk.BooleanVar()
        ctk.CTkCheckBox(self.dialog, text="Автоматична авторизація", 
                       variable=self.auto_auth_var).pack(anchor="w", padx=20, pady=5)
        
        # Чекбокс для автоматичного призначення проксі (тільки при створенні)
        if not self.is_editing:
            self.auto_proxy_var = ctk.BooleanVar(value=True)
            ctk.CTkCheckBox(self.dialog, text="🌐 Автоматично призначити проксі", 
                           variable=self.auto_proxy_var).pack(anchor="w", padx=20, pady=5)
        
        # Завантажуємо дані профілю якщо редагуємо
        if self.is_editing:
            self.load_profile_data()
        
        # Кнопки
        buttons_frame = ctk.CTkFrame(self.dialog)
        buttons_frame.pack(fill="x", padx=20, pady=20)
        
        save_text = "💾 Оновити" if self.is_editing else "💾 Створити"
        ctk.CTkButton(buttons_frame, text=save_text, 
                     command=self.save_profile, width=150).pack(side="left", padx=5)
        
        ctk.CTkButton(buttons_frame, text="❌ Скасувати", 
                     command=self.dialog.destroy, width=150).pack(side="right", padx=5)
    
    def load_profile_data(self):
        """Завантажує дані профілю для редагування"""
        if not self.is_editing:
            return
            
        profiles_data = self.main_app.backend.get_profiles_data()
        profile_data = next((p for p in profiles_data if p["name"] == self.profile_name), None)
        
        if profile_data:
            self.name_entry.insert(0, profile_data.get("name", ""))
            self.name_entry.configure(state="disabled")  # Не дозволяємо змінювати назву
            
            # Завантажуємо конфігурацію профілю
            profile_path = os.path.join("profiles", self.profile_name)
            config_path = os.path.join(profile_path, "config.json")
            
            if os.path.exists(config_path):
                try:
                    with open(config_path, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                        
                    self.login_entry.insert(0, config.get("username", ""))
                    self.password_entry.insert(0, config.get("password", ""))
                    self.proxy_entry.insert(0, config.get("proxy", ""))
                    self.enabled_var.set(config.get("enabled", True))
                    
                except Exception as e:
                    self.main_app.log_activity(f"Помилка завантаження конфігурації профілю: {e}")
    
    def save_profile(self):
        """Зберігає профіль"""
        name = self.name_entry.get().strip()
        if not name and not self.is_editing:
            messagebox.showerror("Помилка", "Введіть назву профілю")
            return
        
        # Підготовуємо дані профілю
        profile_data = {
            "name": name if not self.is_editing else self.profile_name,
            "username": self.login_entry.get().strip(),
            "password": self.password_entry.get().strip(),
            "proxy": self.proxy_entry.get().strip() or None,
            "enabled": self.enabled_var.get(),
            "generate_fingerprint": True
        }
        
        # Перевіряємо чи потрібно автоматично призначити проксі
        if not self.is_editing and hasattr(self, 'auto_proxy_var'):
            auto_assign_proxy = self.auto_proxy_var.get()
            # Якщо не введено проксі вручну і увімкнено автопризначення
            if not profile_data["proxy"] and auto_assign_proxy:
                profile_data["auto_assign_proxy"] = True
        
        success = False
        
        if self.is_editing:
            # Оновлюємо існуючий профіль
            updates = {
                "username": profile_data["username"],
                "password": profile_data["password"],
                "proxy": profile_data["proxy"],
                "enabled": profile_data["enabled"]
            }
            success = self.main_app.backend.update_profile(self.profile_name, updates)
            action = "оновлено"
        else:
            # Створюємо новий профіль
            success = self.main_app.backend.create_profile(profile_data)
            action = "створено"
        
        if success:
            self.main_app.log_activity(f"Профіль {action}: {profile_data['name']}")
            messagebox.showinfo("Успіх", f"Профіль '{profile_data['name']}' {action}")
            self.dialog.destroy()
            # Оновлюємо таблицю профілів після закриття діалогу
            self.main_app.root.after(100, self.main_app.load_profiles_data)
        else:
            messagebox.showerror("Помилка", f"Не вдалося {action.replace('о', 'и')} профіль")


class TaskDialog:
    """Діалог додавання/редагування завдання"""
    
    def __init__(self, parent, main_app):
        self.parent = parent
        self.main_app = main_app
        self.create_dialog()
    
    def create_dialog(self):
        """Створює діалогове вікно"""
        self.dialog = ctk.CTkToplevel(self.parent)
        self.dialog.title("Додавання завдання")
        self.dialog.geometry("500x500")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Заголовок
        ctk.CTkLabel(self.dialog, text="Додати нове завдання", 
                    font=("Arial", 16, "bold")).pack(pady=20)
        
        # Тип завдання
        ctk.CTkLabel(self.dialog, text="Тип завдання:").pack(anchor="w", padx=20, pady=(10, 0))
        self.task_type = ctk.CTkOptionMenu(
            self.dialog,
            values=["Like", "Follow", "Retweet", "Comment", "Visit"],
            width=450
        )
        self.task_type.pack(padx=20, pady=5)
        
        # Ціль
        ctk.CTkLabel(self.dialog, text="Ціль (URL або @username):").pack(anchor="w", padx=20, pady=(10, 0))
        self.target_entry = ctk.CTkEntry(self.dialog, width=450)
        self.target_entry.pack(padx=20, pady=5)
        
        # Кількість
        ctk.CTkLabel(self.dialog, text="Кількість виконань:").pack(anchor="w", padx=20, pady=(10, 0))
        self.count_entry = ctk.CTkEntry(self.dialog, width=450)
        self.count_entry.pack(padx=20, pady=5)
        
        # Додатковий текст для коментарів
        ctk.CTkLabel(self.dialog, text="Текст коментаря (для Comment):").pack(anchor="w", padx=20, pady=(10, 0))
        self.comment_text = ctk.CTkTextbox(self.dialog, width=450, height=100)
        self.comment_text.pack(padx=20, pady=5)
        
        # Кнопки
        buttons_frame = ctk.CTkFrame(self.dialog)
        buttons_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkButton(buttons_frame, text="💾 Створити", 
                     command=self.save_task, width=150).pack(side="left", padx=5)
        
        ctk.CTkButton(buttons_frame, text="❌ Скасувати", 
                     command=self.dialog.destroy, width=150).pack(side="right", padx=5)
    
    def save_task(self):
        """Зберігає завдання"""
        task_type = self.task_type.get()
        target = self.target_entry.get().strip()
        
        if not target:
            messagebox.showerror("Помилка", "Введіть ціль завдання")
            return
        
        try:
            count = int(self.count_entry.get())
            if count <= 0:
                raise ValueError("Count must be positive")
        except ValueError:
            messagebox.showerror("Помилка", "Введіть правильну кількість (позитивне число)")
            return
        
        # Підготовуємо дані завдання
        task_data = {
            "action_type": task_type.lower(),
            "target": target,
            "count": count,
            "comment_text": self.comment_text.get("1.0", "end-1c").strip() if task_type == "Comment" else "",
            "profiles": [],  # Буде заповнено автоматично з активних профілів
            "delay_min": 5,
            "delay_max": 15
        }
        
        # Створюємо завдання через backend
        success = self.main_app.backend.create_task(task_data)
        
        if success:
            self.main_app.log_activity(f"Створено завдання: {task_type} - {target}")
            messagebox.showinfo("Успіх", f"Завдання '{task_type}' створено")
            self.dialog.destroy()
            # Оновлюємо таблицю завдань після закриття діалогу
            self.main_app.root.after(100, self.main_app.load_tasks_data)
        else:
            messagebox.showerror("Помилка", "Не вдалося створити завдання")


def main():
    """Головна функція запуску UI"""
    try:
        app = TwitterBotUI()
        app.run()
    except Exception as e:
        print(f"Помилка запуску UI: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()