#!/usr/bin/env python3
"""
🚀 Twitter Bot Launcher - Лончер для вибору режиму запуску
"""

import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
import subprocess
import sys
import os
from pathlib import Path

# Налаштовуємо тему
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class BotLauncher:
    """Лончер для вибору режиму запуску бота"""
    
    def __init__(self):
        self.root = ctk.CTk()
        self.setup_window()
        self.create_ui()
        
    def setup_window(self):
        """Налаштовує вікно лончера"""
        self.root.title("🤖 Twitter Bot Launcher")
        self.root.geometry("600x500")
        self.root.resizable(False, False)
        
        # Центруємо вікно
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (600 // 2)
        y = (self.root.winfo_screenheight() // 2) - (500 // 2)
        self.root.geometry(f"600x500+{x}+{y}")
        
    def create_ui(self):
        """Створює інтерфейс"""
        
        # Заголовок
        title_frame = ctk.CTkFrame(self.root)
        title_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(
            title_frame,
            text="🤖 Twitter Bot Manager",
            font=("Arial", 24, "bold")
        ).pack(pady=15)
        
        ctk.CTkLabel(
            title_frame,
            text="Оберіть режим запуску",
            font=("Arial", 14)
        ).pack(pady=5)
        
        # Основні кнопки запуску
        main_frame = ctk.CTkFrame(self.root)
        main_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # UI Mode
        ui_frame = ctk.CTkFrame(main_frame)
        ui_frame.pack(fill="x", padx=20, pady=15)
        
        ctk.CTkLabel(
            ui_frame,
            text="🖥️ Графічний інтерфейс",
            font=("Arial", 16, "bold")
        ).pack(pady=5)
        
        ctk.CTkLabel(
            ui_frame,
            text="Зручний UI для керування профілями, завданнями та браузерами",
            font=("Arial", 12)
        ).pack(pady=5)
        
        ctk.CTkButton(
            ui_frame,
            text="🚀 Запустити UI",
            command=self.launch_ui,
            height=40,
            font=("Arial", 14, "bold"),
            fg_color="green",
            hover_color="darkgreen"
        ).pack(pady=10)
        
        # Telegram Bot Mode
        telegram_frame = ctk.CTkFrame(main_frame)
        telegram_frame.pack(fill="x", padx=20, pady=15)
        
        ctk.CTkLabel(
            telegram_frame,
            text="📱 Telegram Bot",
            font=("Arial", 16, "bold")
        ).pack(pady=5)
        
        ctk.CTkLabel(
            telegram_frame,
            text="Керування через Telegram бота (консольний режим)",
            font=("Arial", 12)
        ).pack(pady=5)
        
        ctk.CTkButton(
            telegram_frame,
            text="📱 Запустити Telegram Bot",
            command=self.launch_telegram_bot,
            height=40,
            font=("Arial", 14, "bold"),
            fg_color="blue",
            hover_color="darkblue"
        ).pack(pady=10)
        
        # Додаткові опції
        options_frame = ctk.CTkFrame(main_frame)
        options_frame.pack(fill="x", padx=20, pady=15)
        
        ctk.CTkLabel(
            options_frame,
            text="⚙️ Додаткові опції",
            font=("Arial", 16, "bold")
        ).pack(pady=5)
        
        buttons_row1 = ctk.CTkFrame(options_frame)
        buttons_row1.pack(fill="x", pady=5)
        
        ctk.CTkButton(
            buttons_row1,
            text="🔧 Швидке налаштування",
            command=self.quick_setup,
            width=180
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            buttons_row1,
            text="👥 Налаштування профілів",
            command=self.setup_profiles,
            width=180
        ).pack(side="right", padx=5)
        
        buttons_row2 = ctk.CTkFrame(options_frame)
        buttons_row2.pack(fill="x", pady=5)
        
        ctk.CTkButton(
            buttons_row2,
            text="🧹 Очистити дані",
            command=self.cleanup_data,
            width=180
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            buttons_row2,
            text="📖 Документація",
            command=self.open_docs,
            width=180
        ).pack(side="right", padx=5)
        
        # Статус
        self.status_label = ctk.CTkLabel(
            self.root,
            text="Готовий до запуску",
            font=("Arial", 12)
        )
        self.status_label.pack(pady=10)
        
    def launch_ui(self):
        """Запускає UI додаток"""
        try:
            self.status_label.configure(text="Запуск графічного інтерфейсу...")
            self.root.update()
            
            # Перевіряємо залежності
            try:
                import customtkinter
            except ImportError:
                messagebox.showerror(
                    "Помилка",
                    "Не встановлено customtkinter.\nВиконайте: pip install customtkinter"
                )
                return
            
            # Запускаємо UI
            subprocess.Popen([sys.executable, "ui_app.py"])
            
            self.status_label.configure(text="UI запущено! Можете закрити це вікно.")
            
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося запустити UI: {e}")
            self.status_label.configure(text="Помилка запуску UI")
    
    def launch_telegram_bot(self):
        """Запускає Telegram бота"""
        try:
            self.status_label.configure(text="Запуск Telegram бота...")
            self.root.update()
            
            # Перевіряємо конфігурацію
            if not os.path.exists("config.json"):
                if messagebox.askyesno(
                    "Налаштування",
                    "Файл config.json не знайдено.\nЗапустити швидке налаштування?"
                ):
                    self.quick_setup()
                    return
                else:
                    return
            
            # Запускаємо бота
            subprocess.Popen([sys.executable, "main.py"])
            
            self.status_label.configure(text="Telegram бот запущено! Перевірте консоль.")
            
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося запустити Telegram бота: {e}")
            self.status_label.configure(text="Помилка запуску Telegram бота")
    
    def quick_setup(self):
        """Запускає швидке налаштування"""
        try:
            self.status_label.configure(text="Запуск швидкого налаштування...")
            self.root.update()
            
            if os.path.exists("quick_setup.py"):
                subprocess.run([sys.executable, "quick_setup.py"])
                self.status_label.configure(text="Налаштування завершено")
            else:
                messagebox.showerror("Помилка", "Файл quick_setup.py не знайдено")
                
        except Exception as e:
            messagebox.showerror("Помилка", f"Помилка налаштування: {e}")
            self.status_label.configure(text="Помилка налаштування")
    
    def setup_profiles(self):
        """Запускає налаштування профілів"""
        try:
            self.status_label.configure(text="Запуск налаштування профілів...")
            self.root.update()
            
            if os.path.exists("setup_profiles.py"):
                subprocess.run([sys.executable, "setup_profiles.py"])
                self.status_label.configure(text="Налаштування профілів завершено")
            else:
                messagebox.showerror("Помилка", "Файл setup_profiles.py не знайдено")
                
        except Exception as e:
            messagebox.showerror("Помилка", f"Помилка налаштування профілів: {e}")
            self.status_label.configure(text="Помилка налаштування профілів")
    
    def cleanup_data(self):
        """Очищає дані"""
        if messagebox.askyesno(
            "Підтвердження",
            "Очистити всі дані браузерів?\nЦя дія незворотна!"
        ):
            try:
                self.status_label.configure(text="Очищення даних...")
                self.root.update()
                
                if os.path.exists("cleanup_browser_data.py"):
                    subprocess.run([sys.executable, "cleanup_browser_data.py"])
                    self.status_label.configure(text="Дані очищено")
                    messagebox.showinfo("Успіх", "Дані браузерів очищено")
                else:
                    messagebox.showerror("Помилка", "Файл cleanup_browser_data.py не знайдено")
                    
            except Exception as e:
                messagebox.showerror("Помилка", f"Помилка очищення: {e}")
                self.status_label.configure(text="Помилка очищення")
    
    def open_docs(self):
        """Відкриває документацію"""
        try:
            if os.path.exists("README.md"):
                import webbrowser
                # Конвертуємо шлях в абсолютний для браузера
                docs_path = os.path.abspath("README.md")
                webbrowser.open(f"file://{docs_path}")
            else:
                messagebox.showinfo(
                    "Документація",
                    "Файл README.md не знайдено.\nПеревірте GitHub репозиторій для документації."
                )
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося відкрити документацію: {e}")
    
    def run(self):
        """Запускає лончер"""
        self.root.mainloop()


def main():
    """Головна функція"""
    try:
        launcher = BotLauncher()
        launcher.run()
    except Exception as e:
        print(f"Помилка запуску лончера: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()