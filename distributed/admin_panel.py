"""
Admin Panel - Центральна панель управління distributed системою
Автоматично запускає coordinator сервер
"""
import customtkinter as ctk
import requests
import threading
import time
import json
import os
import sys
import subprocess
from tkinter import messagebox, filedialog
from typing import List, Dict

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class AdminPanel:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Admin Panel - Distributed System Control")
        self.root.geometry("1400x800")
        
        self.project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.settings_file = os.path.join(self.project_dir, "admin_panel_settings.json")
        self.coordinator_process = None
        
        # Завантажити збережені налаштування
        self.load_settings()
        
        self.start_coordinator()
        self.create_ui()
        self.start_auto_refresh()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def enable_paste(self, widget):
        """Увімкнути вставку через Ctrl+V для CTkEntry"""
        def paste(event=None):
            try:
                widget.delete(0, "end")
                widget.insert(0, self.root.clipboard_get())
            except:
                pass
            return "break"
        
        widget.bind("<Control-v>", paste)
        widget.bind("<Control-V>", paste)
    
    def load_settings(self):
        """Завантажити збережені налаштування"""
        default_settings = {
            "coord_url": "http://127.0.0.1:8080",
            "profiles_dir": os.path.join(self.project_dir, "profiles")
        }
        
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    settings = json.load(f)
                    self.coord_url = settings.get("coord_url", default_settings["coord_url"])
                    self.profiles_dir = settings.get("profiles_dir", default_settings["profiles_dir"])
                    print(f"✅ Settings loaded: {self.coord_url}, {self.profiles_dir}")
            except Exception as e:
                print(f"⚠️ Failed to load settings: {e}")
                self.coord_url = default_settings["coord_url"]
                self.profiles_dir = default_settings["profiles_dir"]
        else:
            self.coord_url = default_settings["coord_url"]
            self.profiles_dir = default_settings["profiles_dir"]
    
    def save_settings(self):
        """Зберегти налаштування"""
        settings = {
            "coord_url": self.coord_url,
            "profiles_dir": self.profiles_dir
        }
        
        try:
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2)
            print(f"💾 Settings saved")
        except Exception as e:
            print(f"⚠️ Failed to save settings: {e}")
        
    def start_coordinator(self):
        """Запустити coordinator сервер"""
        try:
            coordinator_script = os.path.join(self.project_dir, "distributed", "coordinator", "flask_main.py")
            
            if not os.path.exists(coordinator_script):
                messagebox.showerror("Error", f"Coordinator script not found:\n{coordinator_script}")
                return
            
            self.coordinator_process = subprocess.Popen(
                [sys.executable, coordinator_script],
                cwd=self.project_dir,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            
            print(f"Coordinator started (PID: {self.coordinator_process.pid})")
            
            for i in range(10):
                time.sleep(0.5)
                try:
                    response = requests.get(f"{self.coord_url}/health", timeout=1)
                    if response.status_code == 200:
                        print("Coordinator ready!")
                        break
                except:
                    pass
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start coordinator:\n{e}")
    
    def on_closing(self):
        """Закриття програми"""
        if messagebox.askokcancel("Quit", "Close Admin Panel?\n\nCoordinator will be stopped."):
            self.save_settings()  # Зберегти налаштування перед закриттям
            if self.coordinator_process:
                try:
                    self.coordinator_process.terminate()
                    self.coordinator_process.wait(timeout=3)
                    print("Coordinator stopped")
                except:
                    try:
                        self.coordinator_process.kill()
                    except:
                        pass
            self.root.destroy()
    
    def create_ui(self):
        """Створити UI"""
        self.create_header()
        
        main_frame = ctk.CTkFrame(self.root)
        main_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        left_panel = ctk.CTkFrame(main_frame, width=500)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        right_panel = ctk.CTkFrame(main_frame, width=800)
        right_panel.pack(side="right", fill="both", expand=True, padx=(5, 0))
        
        self.create_left_panel(left_panel)
        self.create_right_panel(right_panel)
        
    def create_header(self):
        """Верхня панель"""
        header = ctk.CTkFrame(self.root, height=60)
        header.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(header, text="ADMIN CONTROL PANEL", font=("Arial", 20, "bold")).pack(side="left", padx=10)
        
        ctk.CTkLabel(header, text="Server Running", font=("Arial", 12), text_color="green").pack(side="left", padx=10)
        
        self.status_label = ctk.CTkLabel(header, text="Connecting...", font=("Arial", 14))
        self.status_label.pack(side="left", padx=10)
        
        self.stats_label = ctk.CTkLabel(header, text="0 agents | 0 profiles | 0 tasks", font=("Arial", 12))
        self.stats_label.pack(side="left", padx=20)
        
        ctk.CTkLabel(header, text="Coordinator:", font=("Arial", 11)).pack(side="right", padx=5)
        self.url_entry = ctk.CTkEntry(header, width=250)
        self.url_entry.insert(0, self.coord_url)
        self.url_entry.pack(side="right", padx=5)
        self.enable_paste(self.url_entry)  # Увімкнути Ctrl+V
        
        ctk.CTkButton(header, text="Connect", width=80, command=self.connect_to_coordinator).pack(side="right", padx=5)
        
    def create_left_panel(self, parent):
        """Ліва панель - агенти та профілі"""
        tabview = ctk.CTkTabview(parent)
        tabview.pack(fill="both", expand=True, padx=5, pady=5)
        
        agents_tab = tabview.add("Agents")
        profiles_tab = tabview.add("Profiles")
        
        self.create_agents_section(agents_tab)
        self.create_profiles_section(profiles_tab)
        
    def create_agents_section(self, parent):
        """Секція агентів"""
        control = ctk.CTkFrame(parent)
        control.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(control, text="Refresh Agents", command=self.refresh_agents).pack(side="left", padx=5)
        
        self.agents_scroll = ctk.CTkScrollableFrame(parent)
        self.agents_scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
    def create_profiles_section(self, parent):
        """Секція профілів"""
        control = ctk.CTkFrame(parent)
        control.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(control, text="➕ Create New", fg_color="purple", hover_color="darkviolet", command=self.create_new_profile).pack(side="left", padx=5)
        ctk.CTkButton(control, text="Scan Local Profiles", command=self.scan_local_profiles).pack(side="left", padx=5)
        ctk.CTkButton(control, text="Sync All", fg_color="green", hover_color="darkgreen", command=self.sync_all_profiles).pack(side="left", padx=5)
        ctk.CTkButton(control, text="Release All", fg_color="orange", hover_color="darkorange", command=self.release_all_profiles).pack(side="left", padx=5)
        
        path_frame = ctk.CTkFrame(parent)
        path_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(path_frame, text="Profiles Dir:", font=("Arial", 11, "bold")).pack(side="left", padx=5)
        self.profiles_path_entry = ctk.CTkEntry(path_frame, width=300)
        self.profiles_path_entry.insert(0, self.profiles_dir)
        self.profiles_path_entry.pack(side="left", padx=5, fill="x", expand=True)
        self.enable_paste(self.profiles_path_entry)  # Увімкнути Ctrl+V
        
        ctk.CTkButton(path_frame, text="Browse", width=80, command=self.browse_profiles_dir).pack(side="left", padx=5)
        
        self.profiles_scroll = ctk.CTkScrollableFrame(parent)
        self.profiles_scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
    def create_right_panel(self, parent):
        """Права панель - завдання"""
        tabview = ctk.CTkTabview(parent)
        tabview.pack(fill="both", expand=True, padx=5, pady=5)
        
        tasks_tab = tabview.add("Tasks")
        create_tab = tabview.add("Create Task")
        bulk_tab = tabview.add("Bulk Tasks")
        
        self.create_tasks_section(tasks_tab)
        self.create_task_form(create_tab)
        self.create_bulk_section(bulk_tab)
        
    def create_tasks_section(self, parent):
        """Список завдань"""
        filter_frame = ctk.CTkFrame(parent)
        filter_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(filter_frame, text="Status:", font=("Arial", 11, "bold")).pack(side="left", padx=5)
        
        self.task_filter = ctk.CTkOptionMenu(
            filter_frame,
            values=["All", "pending", "assigned", "running", "completed", "failed"],
            command=lambda x: self.refresh_tasks()
        )
        self.task_filter.pack(side="left", padx=5)
        
        ctk.CTkButton(filter_frame, text="Refresh", command=self.refresh_tasks).pack(side="left", padx=5)
        ctk.CTkButton(filter_frame, text="Auto-Assign All", fg_color="green", hover_color="darkgreen", command=self.auto_assign_all).pack(side="left", padx=5)
        
        self.tasks_scroll = ctk.CTkScrollableFrame(parent)
        self.tasks_scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
    def create_task_form(self, parent):
        """Форма створення завдання"""
        form = ctk.CTkScrollableFrame(parent)
        form.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(form, text="Task Type:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(5, 2))
        self.task_type = ctk.CTkOptionMenu(form, values=["like", "retweet", "comment", "follow", "view"])
        self.task_type.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Target (URL or @username):", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        self.task_target = ctk.CTkEntry(form, placeholder_text="https://twitter.com/...")
        self.task_target.pack(fill="x", pady=5)
        self.enable_paste(self.task_target)  # Увімкнути Ctrl+V
        
        ctk.CTkLabel(form, text="Count:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        self.task_count = ctk.CTkEntry(form, placeholder_text="1")
        self.task_count.insert(0, "1")
        self.task_count.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Comment Text:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        self.task_comment = ctk.CTkTextbox(form, height=80)
        self.task_comment.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Priority:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        self.task_priority = ctk.CTkSlider(form, from_=1, to=10, number_of_steps=9)
        self.task_priority.set(5)
        self.task_priority.pack(fill="x", pady=5)
        
        self.priority_label = ctk.CTkLabel(form, text="Priority: 5")
        self.priority_label.pack()
        self.task_priority.configure(command=lambda v: self.priority_label.configure(text=f"Priority: {int(v)}"))
        
        self.auto_assign_var = ctk.CTkCheckBox(form, text="Auto-assign after creation", font=("Arial", 12))
        self.auto_assign_var.pack(pady=10)
        self.auto_assign_var.select()
        
        ctk.CTkButton(form, text="CREATE TASK", font=("Arial", 15, "bold"), height=45, fg_color="green", hover_color="darkgreen", command=self.create_task).pack(pady=15)
        
    def create_bulk_section(self, parent):
        """Масове створення"""
        form = ctk.CTkScrollableFrame(parent)
        form.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(form, text="Bulk Task Creation", font=("Arial", 16, "bold")).pack(pady=10)
        ctk.CTkLabel(form, text="Paste targets (one per line)", font=("Arial", 12)).pack(pady=5)
        
        ctk.CTkLabel(form, text="Task Type:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        self.bulk_task_type = ctk.CTkOptionMenu(form, values=["like", "retweet", "comment", "follow", "view"])
        self.bulk_task_type.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Targets List:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        self.bulk_targets = ctk.CTkTextbox(form, height=200)
        self.bulk_targets.pack(fill="both", expand=True, pady=5)
        
        ctk.CTkLabel(form, text="Count per target:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        self.bulk_count = ctk.CTkEntry(form, placeholder_text="1")
        self.bulk_count.insert(0, "1")
        self.bulk_count.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Priority:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        self.bulk_priority = ctk.CTkSlider(form, from_=1, to=10, number_of_steps=9)
        self.bulk_priority.set(5)
        self.bulk_priority.pack(fill="x", pady=5)
        
        self.bulk_auto_assign = ctk.CTkCheckBox(form, text="Auto-assign all tasks", font=("Arial", 12))
        self.bulk_auto_assign.pack(pady=10)
        self.bulk_auto_assign.select()
        
        ctk.CTkButton(form, text="CREATE ALL TASKS", font=("Arial", 15, "bold"), height=45, fg_color="purple", hover_color="darkviolet", command=self.create_bulk_tasks).pack(pady=15)
        
    def connect_to_coordinator(self):
        """Підключитися"""
        self.coord_url = self.url_entry.get().strip()
        self.save_settings()  # Зберегти нове значення
        self.refresh_all()
        
    def start_auto_refresh(self):
        """Автооновлення"""
        def refresh_loop():
            try:
                self.refresh_all()
            except:
                pass
            self.root.after(3000, refresh_loop)
        
        # Перший рефреш через 1 секунду після старту
        self.root.after(1000, refresh_loop)
        
        # Автоматично синхронізувати локальні профілі при старті (через 2 секунди)
        self.root.after(2000, self.auto_sync_on_startup)
        
    def refresh_all(self):
        """Оновити все"""
        self.refresh_agents()
        self.refresh_profiles()
        self.refresh_tasks()
        self.update_stats()
        
    def refresh_agents(self):
        """Оновити агентів"""
        try:
            response = requests.get(f"{self.coord_url}/agents", timeout=2)
            agents = response.json()
            
            if self.agents_scroll.winfo_exists():
                for widget in self.agents_scroll.winfo_children():
                    widget.destroy()
            else:
                return
            
            self.status_label.configure(text="Connected", text_color="green")
            
            if not agents:
                ctk.CTkLabel(self.agents_scroll, text="No agents connected", font=("Arial", 14)).pack(pady=20)
                return
            
            for agent in agents:
                self.create_agent_card(agent)
        except:
            if self.status_label.winfo_exists():
                self.status_label.configure(text="Connection Error", text_color="red")
            
    def create_agent_card(self, agent):
        """Картка агента з кнопками управління"""
        card = ctk.CTkFrame(self.agents_scroll, fg_color="#2b2b2b")
        card.pack(fill="x", padx=5, pady=5)
        
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=8)
        
        node_id = agent['node_id'][:12]
        last_hb = time.time() - agent.get('last_heartbeat', 0)
        status_emoji = "🟢" if last_hb < 10 else "🟡" if last_hb < 30 else "🔴"
        
        ctk.CTkLabel(header, text=f"{status_emoji} Agent {node_id}", font=("Arial", 14, "bold")).pack(side="left")
        ctk.CTkLabel(header, text=f"{last_hb:.0f}s ago", font=("Arial", 11), text_color="gray").pack(side="right")
        
        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(fill="x", padx=10, pady=5)
        
        details = f"Address: {agent['host']}:{agent['port']}\nCPU: {agent['cpu']:.1f}% | RAM: {agent['mem']:.1f}%\nActive Tasks: {agent['active_tasks']}/{agent['capabilities'].get('max_browsers', 1)}\nBrowsers: {agent['browser_instances']}"
        
        ctk.CTkLabel(info, text=details, font=("Arial", 10), justify="left").pack(anchor="w")
        
        # Кнопки управління агентом
        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkButton(
            buttons, text="📊 Details", width=80, height=28,
            command=lambda a=agent: self.show_agent_details(a)
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            buttons, text="🔄 Ping", width=70, height=28,
            fg_color="blue", hover_color="darkblue",
            command=lambda a=agent: self.ping_agent(a)
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            buttons, text="🆓 Release All Profiles", width=140, height=28,
            fg_color="orange", hover_color="darkorange",
            command=lambda a=agent: self.release_agent_profiles(a)
        ).pack(side="left", padx=2)
        
    def refresh_profiles(self):
        """Оновити профілі"""
        try:
            response = requests.get(f"{self.coord_url}/profiles", timeout=2)
            profiles = response.json()
            
            if not self.profiles_scroll.winfo_exists():
                return
                
            for widget in self.profiles_scroll.winfo_children():
                widget.destroy()
            
            if not profiles:
                ctk.CTkLabel(self.profiles_scroll, text="No profiles synced\n\nClick 'Scan Local Profiles'", font=("Arial", 13), justify="center").pack(pady=30)
                return
            
            available = [p for p in profiles if not p.get('owner_node')]
            assigned = [p for p in profiles if p.get('owner_node')]
            
            if available:
                ctk.CTkLabel(self.profiles_scroll, text=f"Available Profiles ({len(available)})", font=("Arial", 13, "bold"), text_color="green").pack(anchor="w", padx=5, pady=(5, 2))
                for profile in available[:20]:
                    self.create_profile_card(profile)
            
            if assigned:
                ctk.CTkLabel(self.profiles_scroll, text=f"Assigned Profiles ({len(assigned)})", font=("Arial", 13, "bold"), text_color="orange").pack(anchor="w", padx=5, pady=(15, 2))
                for profile in assigned[:20]:
                    self.create_profile_card(profile)
        except:
            pass
            
    def create_profile_card(self, profile):
        """Картка профіля з повним управлінням"""
        card = ctk.CTkFrame(self.profiles_scroll, fg_color="#2b2b2b")
        card.pack(fill="x", padx=5, pady=2)
        
        status = "🟢" if profile['active'] else "🔴"
        auth = "✅" if profile['authorized'] else "❌"
        owner = f"📍 {profile['owner_node'][:8]}" if profile.get('owner_node') else "🆓"
        
        info = f"{status} {auth} {profile['profile_id']} | {owner} | v{profile['version']}"
        
        label = ctk.CTkLabel(card, text=info, font=("Arial", 10))
        label.pack(side="left", padx=10, pady=5)
        
        # Кнопки управління профілем
        buttons_frame = ctk.CTkFrame(card, fg_color="transparent")
        buttons_frame.pack(side="right", padx=5)
        
        ctk.CTkButton(
            buttons_frame, text="📂 Open", width=70, height=25,
            fg_color="blue", hover_color="darkblue",
            command=lambda p=profile: self.open_profile_folder(p)
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            buttons_frame, text="✏️ Edit", width=70, height=25,
            fg_color="purple", hover_color="darkviolet",
            command=lambda p=profile: self.edit_profile(p)
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            buttons_frame, text="🗑️ Delete", width=70, height=25,
            fg_color="red", hover_color="darkred",
            command=lambda p=profile: self.delete_profile(p)
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            buttons_frame, text="🌐 Open", width=70, height=25,
            fg_color="cyan", hover_color="darkcyan",
            command=lambda p=profile: self.open_browser_local(p)
        ).pack(side="left", padx=2)
        
        if not profile.get('owner_node'):
            ctk.CTkButton(
                buttons_frame, text="📌 Assign", width=70, height=25,
                fg_color="green", hover_color="darkgreen",
                command=lambda p=profile: self.assign_profile_to_agent(p)
            ).pack(side="left", padx=2)
        else:
            ctk.CTkButton(
                buttons_frame, text="🚀 Start", width=70, height=25,
                fg_color="green", hover_color="darkgreen",
                command=lambda p=profile: self.start_browser_on_agent(p)
            ).pack(side="left", padx=2)
            
            ctk.CTkButton(
                buttons_frame, text="🛑 Stop", width=70, height=25,
                fg_color="red", hover_color="darkred",
                command=lambda p=profile: self.stop_browser_on_agent(p)
            ).pack(side="left", padx=2)
            
            ctk.CTkButton(
                buttons_frame, text="🆓 Release", width=80, height=25,
                fg_color="orange", hover_color="darkorange",
                command=lambda p=profile: self.release_profile(p)
            ).pack(side="left", padx=2)
            
    def refresh_tasks(self):
        """Оновити завдання"""
        try:
            filter_val = self.task_filter.get()
            url = f"{self.coord_url}/tasks"
            if filter_val != "All":
                url += f"?status={filter_val}"
            
            response = requests.get(url, timeout=2)
            tasks = response.json()
            
            if not self.tasks_scroll.winfo_exists():
                return
                
            for widget in self.tasks_scroll.winfo_children():
                widget.destroy()
            
            if not tasks:
                ctk.CTkLabel(self.tasks_scroll, text="No tasks", font=("Arial", 14)).pack(pady=20)
                return
            
            for task in tasks:
                self.create_task_card(task)
        except:
            pass
            
    def create_task_card(self, task):
        """Картка завдання"""
        card = ctk.CTkFrame(self.tasks_scroll, fg_color="#2b2b2b")
        card.pack(fill="x", padx=5, pady=5)
        
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=5)
        
        task_id = task['id'][:8]
        ctk.CTkLabel(header, text=f"{task['type'].upper()} - {task_id}", font=("Arial", 12, "bold")).pack(side="left")
        
        status_colors = {"pending": "orange", "assigned": "blue", "running": "cyan", "completed": "green", "failed": "red"}
        status = task['status']
        ctk.CTkLabel(header, text=status.upper(), text_color=status_colors.get(status, "white"), font=("Arial", 11, "bold")).pack(side="right")
        
        info = f"Target: {task['target'][:60]} | Count: {task['count']} | Priority: {task['priority']} | OK: {task['progress_ok']} Fail: {task['progress_fail']}"
        ctk.CTkLabel(card, text=info, font=("Arial", 10)).pack(padx=10, pady=5, anchor="w")
        
        if status == "pending":
            buttons = ctk.CTkFrame(card, fg_color="transparent")
            buttons.pack(fill="x", padx=10, pady=5)
            ctk.CTkButton(buttons, text="Assign", width=100, height=28, fg_color="green", hover_color="darkgreen", command=lambda tid=task['id']: self.assign_task(tid)).pack(side="left", padx=5)
            
    def update_stats(self):
        """Оновити статистику"""
        try:
            agents = requests.get(f"{self.coord_url}/agents", timeout=1).json()
            profiles = requests.get(f"{self.coord_url}/profiles", timeout=1).json()
            tasks = requests.get(f"{self.coord_url}/tasks", timeout=1).json()
            
            if self.stats_label.winfo_exists():
                self.stats_label.configure(text=f"{len(agents)} agents | {len(profiles)} profiles | {len(tasks)} tasks")
        except:
            pass
            
    def scan_local_profiles(self):
        """Сканувати профілі"""
        profiles_dir = self.profiles_path_entry.get().strip()
        
        if not os.path.exists(profiles_dir):
            messagebox.showerror("Error", f"Directory not found:\n{profiles_dir}")
            return
        
        profile_dirs = [d for d in os.listdir(profiles_dir) if d.startswith('prof_')]
        
        if not profile_dirs:
            messagebox.showinfo("Scan Complete", f"No profiles found in:\n{profiles_dir}")
            return
        
        # Запитати чи синхронізувати автоматично
        if messagebox.askyesno("Scan Complete", f"Found {len(profile_dirs)} profiles.\n\nSync them to coordinator now?"):
            self.sync_all_profiles()
        else:
            messagebox.showinfo("Scan Complete", f"Found {len(profile_dirs)} profiles")
            self.refresh_profiles()
        
    def sync_all_profiles(self):
        """Синхронізувати профілі"""
        profiles_dir = self.profiles_path_entry.get().strip()
        
        if not os.path.exists(profiles_dir):
            messagebox.showerror("Error", f"Directory not found:\n{profiles_dir}")
            return
        
        profile_dirs = [d for d in os.listdir(profiles_dir) if d.startswith('prof_')]
        synced = 0
        
        for profile_id in profile_dirs:
            try:
                config_path = os.path.join(profiles_dir, profile_id, "config.json")
                authorized = os.path.exists(config_path)
                
                payload = {
                    "profile_id": profile_id,
                    "active": True,
                    "authorized": authorized,
                    "version": 1,
                    "owner_node": None
                }
                
                requests.post(f"{self.coord_url}/profiles/sync", json=payload, timeout=2)
                synced += 1
            except:
                pass
        
        messagebox.showinfo("Success", f"Synced {synced}/{len(profile_dirs)} profiles!")
        self.refresh_profiles()
    
    def auto_sync_on_startup(self):
        """Автоматична синхронізація профілів при старті"""
        try:
            profiles_dir = self.profiles_path_entry.get().strip()
            
            if not os.path.exists(profiles_dir):
                return
            
            profile_dirs = [d for d in os.listdir(profiles_dir) if d.startswith('prof_')]
            
            if not profile_dirs:
                return
            
            print(f"🔄 Auto-syncing {len(profile_dirs)} local profiles...")
            
            synced = 0
            for profile_id in profile_dirs:
                try:
                    config_path = os.path.join(profiles_dir, profile_id, "config.json")
                    authorized = os.path.exists(config_path)
                    
                    payload = {
                        "profile_id": profile_id,
                        "active": True,
                        "authorized": authorized,
                        "version": 1,
                        "owner_node": None
                    }
                    
                    requests.post(f"{self.coord_url}/profiles/sync", json=payload, timeout=2)
                    synced += 1
                except:
                    pass
            
            print(f"✅ Auto-synced {synced}/{len(profile_dirs)} profiles on startup")
            self.refresh_profiles()
            
        except Exception as e:
            print(f"⚠️ Auto-sync failed: {e}")
        
    def release_all_profiles(self):
        """Звільнити всі профілі"""
        if not messagebox.askyesno("Confirm", "Release ALL assigned profiles?"):
            return
        
        try:
            profiles = requests.get(f"{self.coord_url}/profiles", timeout=2).json()
            released = 0
            
            for profile in profiles:
                if profile.get('owner_node'):
                    payload = {
                        "profile_id": profile['profile_id'],
                        "active": profile['active'],
                        "authorized": profile['authorized'],
                        "version": profile['version'] + 1,
                        "owner_node": None
                    }
                    requests.post(f"{self.coord_url}/profiles/sync", json=payload, timeout=2)
                    released += 1
            
            messagebox.showinfo("Success", f"Released {released} profiles!")
            self.refresh_profiles()
        except Exception as e:
            messagebox.showerror("Error", str(e))
            
    def release_profile(self, profile):
        """Звільнити профіль"""
        try:
            payload = {
                "profile_id": profile['profile_id'],
                "active": profile['active'],
                "authorized": profile['authorized'],
                "version": profile['version'] + 1,
                "owner_node": None
            }
            requests.post(f"{self.coord_url}/profiles/sync", json=payload, timeout=2)
            messagebox.showinfo("Success", f"Profile {profile['profile_id']} released!")
            self.refresh_profiles()
        except Exception as e:
            messagebox.showerror("Error", str(e))
            
    def browse_profiles_dir(self):
        """Вибрати директорію"""
        dir_path = filedialog.askdirectory(initialdir=self.profiles_dir)
        if dir_path:
            self.profiles_path_entry.delete(0, "end")
            self.profiles_path_entry.insert(0, dir_path)
            self.profiles_dir = dir_path
            self.save_settings()  # Зберегти нову теку
            
    def create_task(self):
        """Створити завдання"""
        try:
            task_type = self.task_type.get()
            target = self.task_target.get().strip()
            count = int(self.task_count.get())
            comment = self.task_comment.get("1.0", "end").strip()
            priority = int(self.task_priority.get())
            
            if not target:
                messagebox.showerror("Error", "Target is required!")
                return
            
            payload = {
                "type": task_type,
                "target": target,
                "count": count,
                "comment_text": comment if comment else None,
                "priority": priority
            }
            
            response = requests.post(f"{self.coord_url}/tasks/create", json=payload, timeout=5)
            response.raise_for_status()
            result = response.json()
            task_id = result.get('task_id')
            
            if self.auto_assign_var.get():
                try:
                    requests.post(f"{self.coord_url}/tasks/assign/{task_id}", timeout=5)
                    messagebox.showinfo("Success", f"Task created and assigned!\nID: {task_id[:8]}")
                except:
                    messagebox.showinfo("Success", f"Task created!\nID: {task_id[:8]}\n\nAuto-assign failed")
            else:
                messagebox.showinfo("Success", f"Task created!\nID: {task_id[:8]}")
            
            self.task_target.delete(0, "end")
            self.task_comment.delete("1.0", "end")
            self.refresh_tasks()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create task:\n{e}")
            
    def create_bulk_tasks(self):
        """Створити багато завдань"""
        try:
            task_type = self.bulk_task_type.get()
            targets_text = self.bulk_targets.get("1.0", "end").strip()
            count = int(self.bulk_count.get())
            priority = int(self.bulk_priority.get())
            
            if not targets_text:
                messagebox.showerror("Error", "Targets list is empty!")
                return
            
            targets = [line.strip() for line in targets_text.split('\n') if line.strip()]
            
            if not messagebox.askyesno("Confirm", f"Create {len(targets)} tasks?"):
                return
            
            created = 0
            assigned = 0
            
            for target in targets:
                try:
                    payload = {"type": task_type, "target": target, "count": count, "priority": priority}
                    response = requests.post(f"{self.coord_url}/tasks/create", json=payload, timeout=5)
                    result = response.json()
                    task_id = result.get('task_id')
                    created += 1
                    
                    if self.bulk_auto_assign.get():
                        try:
                            requests.post(f"{self.coord_url}/tasks/assign/{task_id}", timeout=5)
                            assigned += 1
                        except:
                            pass
                except:
                    pass
            
            msg = f"Created {created}/{len(targets)} tasks!"
            if self.bulk_auto_assign.get():
                msg += f"\nAssigned: {assigned}"
            messagebox.showinfo("Success", msg)
            
            self.bulk_targets.delete("1.0", "end")
            self.refresh_tasks()
        except Exception as e:
            messagebox.showerror("Error", f"Bulk creation failed:\n{e}")
            
    def assign_task(self, task_id):
        """Призначити завдання"""
        try:
            response = requests.post(f"{self.coord_url}/tasks/assign/{task_id}", timeout=5)
            response.raise_for_status()
            result = response.json()
            
            messagebox.showinfo("Success", f"Task assigned!\nProfile: {result.get('profile_id')}\nAgent: {result.get('node_id', '')[:8]}")
            self.refresh_tasks()
            self.refresh_profiles()
        except Exception as e:
            messagebox.showerror("Error", f"Assignment failed:\n{e}")
            
    def auto_assign_all(self):
        """Автопризначення всіх pending"""
        try:
            response = requests.get(f"{self.coord_url}/tasks?status=pending", timeout=2)
            pending_tasks = response.json()
            
            if not pending_tasks:
                messagebox.showinfo("Info", "No pending tasks")
                return
            
            if not messagebox.askyesno("Confirm", f"Auto-assign {len(pending_tasks)} tasks?"):
                return
            
            assigned = 0
            for task in pending_tasks:
                try:
                    requests.post(f"{self.coord_url}/tasks/assign/{task['id']}", timeout=5)
                    assigned += 1
                except:
                    pass
            
            messagebox.showinfo("Success", f"Assigned {assigned}/{len(pending_tasks)} tasks!")
            self.refresh_tasks()
            self.refresh_profiles()
        except Exception as e:
            messagebox.showerror("Error", str(e))
    
    # === ДОДАТКОВІ ФУНКЦІЇ УПРАВЛІННЯ ===
    
    def show_agent_details(self, agent):
        """Показати детальну інформацію про агент"""
        node_id = agent['node_id']
        last_hb = time.time() - agent.get('last_heartbeat', 0)
        
        details = f"""Agent Details:
        
ID: {node_id}
Address: {agent['host']}:{agent['port']}
Status: {'🟢 Online' if last_hb < 10 else '🟡 Stale' if last_hb < 30 else '🔴 Offline'}
Last Heartbeat: {last_hb:.1f} seconds ago

System Metrics:
CPU: {agent['cpu']:.1f}%
RAM: {agent['mem']:.1f}%

Capacity:
Active Tasks: {agent['active_tasks']}/{agent['capabilities'].get('max_browsers', 1)}
Browser Instances: {agent['browser_instances']}
Max Browsers: {agent['capabilities'].get('max_browsers', 1)}
Max Profiles: {agent['capabilities'].get('max_profiles', 10)}
"""
        messagebox.showinfo("Agent Details", details)
    
    def ping_agent(self, agent):
        """Перевірити доступність агента"""
        try:
            # Спробуємо отримати свіжі дані
            response = requests.get(f"{self.coord_url}/agents", timeout=2)
            agents = response.json()
            
            # Знаходимо наш агент
            current = next((a for a in agents if a['node_id'] == agent['node_id']), None)
            
            if current:
                last_hb = time.time() - current.get('last_heartbeat', 0)
                if last_hb < 10:
                    messagebox.showinfo("Ping Success", f"✅ Agent is ONLINE\nLast heartbeat: {last_hb:.1f}s ago")
                else:
                    messagebox.showwarning("Ping Warning", f"⚠️ Agent is STALE\nLast heartbeat: {last_hb:.1f}s ago")
            else:
                messagebox.showerror("Ping Failed", "❌ Agent not found in coordinator")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to ping agent:\n{e}")
    
    def release_agent_profiles(self, agent):
        """Звільнити всі профілі агента"""
        if not messagebox.askyesno("Confirm", f"Release all profiles from agent {agent['node_id'][:8]}?"):
            return
        
        try:
            profiles = requests.get(f"{self.coord_url}/profiles", timeout=2).json()
            released = 0
            
            for profile in profiles:
                if profile.get('owner_node') == agent['node_id']:
                    payload = {
                        "profile_id": profile['profile_id'],
                        "active": profile['active'],
                        "authorized": profile['authorized'],
                        "version": profile['version'] + 1,
                        "owner_node": None
                    }
                    requests.post(f"{self.coord_url}/profiles/sync", json=payload, timeout=2)
                    released += 1
            
            messagebox.showinfo("Success", f"Released {released} profiles from agent!")
            self.refresh_profiles()
        except Exception as e:
            messagebox.showerror("Error", str(e))
    
    def open_profile_folder(self, profile):
        """Відкрити папку профіля в провіднику"""
        profile_id = profile['profile_id']
        profile_path = os.path.join(self.profiles_path_entry.get().strip(), profile_id)
        
        if not os.path.exists(profile_path):
            messagebox.showerror("Error", f"Profile folder not found:\n{profile_path}")
            return
        
        try:
            # Відкрити в провіднику Windows
            os.startfile(profile_path)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open folder:\n{e}")
    
    def assign_profile_to_agent(self, profile):
        """Призначити профіль конкретному агенту"""
        try:
            # Отримуємо список агентів
            agents = requests.get(f"{self.coord_url}/agents", timeout=2).json()
            
            if not agents:
                messagebox.showwarning("No Agents", "No agents connected!")
                return
            
            # Створюємо діалог вибору агента
            dialog = ctk.CTkToplevel(self.root)
            dialog.title("Assign Profile to Agent")
            dialog.geometry("400x300")
            dialog.transient(self.root)
            dialog.grab_set()
            
            ctk.CTkLabel(
                dialog,
                text=f"Assign {profile['profile_id']} to agent:",
                font=("Arial", 14, "bold")
            ).pack(pady=20)
            
            # Список агентів
            agent_frame = ctk.CTkScrollableFrame(dialog)
            agent_frame.pack(fill="both", expand=True, padx=20, pady=10)
            
            selected_agent = None
            
            def select_agent(agent):
                nonlocal selected_agent
                selected_agent = agent
                dialog.destroy()
            
            for agent in agents:
                node_id = agent['node_id'][:12]
                last_hb = time.time() - agent.get('last_heartbeat', 0)
                status = "🟢" if last_hb < 10 else "🟡"
                
                info = f"{status} {node_id}\nCPU: {agent['cpu']:.1f}% | Tasks: {agent['active_tasks']}/{agent['capabilities'].get('max_browsers', 1)}"
                
                btn = ctk.CTkButton(
                    agent_frame,
                    text=info,
                    height=50,
                    command=lambda a=agent: select_agent(a)
                )
                btn.pack(fill="x", pady=5)
            
            # Чекаємо закриття діалогу
            self.root.wait_window(dialog)
            
            if selected_agent:
                # Призначаємо профіль координатору
                payload = {
                    "profile_id": profile['profile_id'],
                    "active": profile['active'],
                    "authorized": profile['authorized'],
                    "version": profile['version'] + 1,
                    "owner_node": selected_agent['node_id']
                }
                
                requests.post(f"{self.coord_url}/profiles/sync", json=payload, timeout=2)
                
                # Завантажуємо повні дані профілю з диска
                profile_path = os.path.join(self.profiles_dir, profile['profile_id'])
                config = {}
                fingerprint = {}
                device_fp = {}
                
                try:
                    config_file = os.path.join(profile_path, "config.json")
                    if os.path.exists(config_file):
                        with open(config_file, "r", encoding="utf-8") as f:
                            config = json.load(f)
                    
                    fp_file = os.path.join(profile_path, "fingerprint.json")
                    if os.path.exists(fp_file):
                        with open(fp_file, "r", encoding="utf-8") as f:
                            fingerprint = json.load(f)
                    
                    device_file = os.path.join(profile_path, "device_fingerprint.json")
                    if os.path.exists(device_file):
                        with open(device_file, "r", encoding="utf-8") as f:
                            device_fp = json.load(f)
                except:
                    pass
                
                # Відправляємо профіль агенту
                agent_host = selected_agent['host']
                agent_port = selected_agent['port']
                
                # Якщо host = 0.0.0.0, замінити на localhost
                if agent_host == '0.0.0.0':
                    agent_host = '127.0.0.1'
                
                agent_url = f"http://{agent_host}:{agent_port}"
                
                setup_payload = {
                    "profile_id": profile['profile_id'],
                    "config": config,
                    "fingerprint": fingerprint,
                    "device_fingerprint": device_fp
                }
                
                try:
                    resp = requests.post(f"{agent_url}/profile/setup", json=setup_payload, timeout=3)
                    if resp.status_code == 200:
                        messagebox.showinfo("Success", f"Profile assigned and setup on agent {selected_agent['node_id'][:8]}!\n\nAgent is ready to work with this profile.")
                    else:
                        messagebox.showwarning("Partial Success", f"Profile assigned to coordinator, but agent setup failed:\n{resp.text}")
                except Exception as e:
                    messagebox.showwarning("Partial Success", f"Profile assigned to coordinator, but couldn't reach agent:\n{e}\n\nAgent will sync on next heartbeat.")
                
                self.refresh_profiles()
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to assign profile:\n{e}")
    
    def create_new_profile(self):
        """Створити новий профіль"""
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Create New Profile")
        dialog.geometry("600x700")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Основні налаштування
        ctk.CTkLabel(dialog, text="Create New Profile", font=("Arial", 18, "bold")).pack(pady=15)
        
        form = ctk.CTkScrollableFrame(dialog)
        form.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Profile ID
        ctk.CTkLabel(form, text="Profile ID:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(5, 2))
        profile_id_entry = ctk.CTkEntry(form, placeholder_text="prof_1")
        profile_id_entry.pack(fill="x", pady=5)
        
        # Proxy
        ctk.CTkLabel(form, text="Proxy (optional):", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        proxy_type = ctk.CTkOptionMenu(form, values=["None", "HTTP", "HTTPS", "SOCKS5"])
        proxy_type.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Format: host:port:username:password or protocol://host:port:user:pass", font=("Arial", 9)).pack(anchor="w")
        proxy_entry = ctk.CTkEntry(form, placeholder_text="proxy.example.com:8080:user:pass")
        proxy_entry.pack(fill="x", pady=5)
        self.enable_paste(proxy_entry)  # Увімкнути Ctrl+V
        
        # Fingerprint Settings
        ctk.CTkLabel(form, text="Browser Fingerprint:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        
        ctk.CTkLabel(form, text="User Agent:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        ua_entry = ctk.CTkEntry(form, placeholder_text="Mozilla/5.0...")
        ua_entry.insert(0, "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        ua_entry.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Screen Resolution:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        resolution = ctk.CTkOptionMenu(form, values=["1920x1080", "1366x768", "1536x864", "2560x1440"])
        resolution.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Timezone:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        timezone_entry = ctk.CTkEntry(form, placeholder_text="America/New_York")
        timezone_entry.insert(0, "Europe/Kyiv")
        timezone_entry.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Language:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        lang_entry = ctk.CTkEntry(form, placeholder_text="en-US")
        lang_entry.insert(0, "uk-UA")
        lang_entry.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="WebGL Vendor:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        webgl_entry = ctk.CTkEntry(form, placeholder_text="Intel Inc.")
        webgl_entry.insert(0, "Google Inc. (NVIDIA)")
        webgl_entry.pack(fill="x", pady=5)
        
        # Device Fingerprint
        ctk.CTkLabel(form, text="Device Info:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        
        ctk.CTkLabel(form, text="Device Name:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        device_name = ctk.CTkEntry(form, placeholder_text="DESKTOP-ABC123")
        device_name.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Hardware Cores:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        cores = ctk.CTkOptionMenu(form, values=["4", "6", "8", "12", "16"])
        cores.set("8")
        cores.pack(fill="x", pady=5)
        
        # Canvas Fingerprint
        randomize_canvas = ctk.CTkCheckBox(form, text="Randomize Canvas Fingerprint", font=("Arial", 11))
        randomize_canvas.pack(pady=10)
        randomize_canvas.select()
        
        # Функція збереження
        def save_profile():
            profile_id = profile_id_entry.get().strip()
            if not profile_id:
                messagebox.showerror("Error", "Profile ID is required!")
                return
            
            # Створити теку профілю
            profile_path = os.path.join(self.profiles_dir, profile_id)
            os.makedirs(profile_path, exist_ok=True)
            os.makedirs(os.path.join(profile_path, "extensions"), exist_ok=True)
            
            # Створити config.json
            config = {
                "profile_id": profile_id,
                "created_at": time.time(),
                "active": True,
                "authorized": False
            }
            
            # Додати proxy якщо вказано
            if proxy_type.get() != "None" and proxy_entry.get():
                proxy_str = proxy_entry.get().strip()
                protocol = proxy_type.get().lower()
                
                # Перевірити чи є protocol:// в строці
                if '://' in proxy_str:
                    parts = proxy_str.split('://', 1)
                    protocol = parts[0]  # http, https, socks5
                    proxy_str = parts[1]  # host:port:user:pass
                
                proxy_parts = proxy_str.split(":")
                if len(proxy_parts) >= 2:
                    config["proxy"] = {
                        "protocol": protocol,
                        "host": proxy_parts[0],
                        "port": proxy_parts[1],
                        "username": proxy_parts[2] if len(proxy_parts) > 2 else None,
                        "password": proxy_parts[3] if len(proxy_parts) > 3 else None
                    }
                proxy_parts = proxy_str.split(":")
                if len(proxy_parts) >= 2:
                    config["proxy"] = {
                        "protocol": protocol,
                        "host": proxy_parts[0],
                        "port": proxy_parts[1],
                        "username": proxy_parts[2] if len(proxy_parts) > 2 else None,
                        "password": proxy_parts[3] if len(proxy_parts) > 3 else None
                    }
            
            with open(os.path.join(profile_path, "config.json"), "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2)
            
            # Створити fingerprint.json
            fingerprint = {
                "user_agent": ua_entry.get(),
                "screen_resolution": resolution.get(),
                "timezone": timezone_entry.get(),
                "language": lang_entry.get(),
                "webgl_vendor": webgl_entry.get(),
                "canvas_randomize": randomize_canvas.get()
            }
            
            with open(os.path.join(profile_path, "fingerprint.json"), "w", encoding="utf-8") as f:
                json.dump(fingerprint, f, indent=2)
            
            # Створити device_fingerprint.json
            device_fp = {
                "device_name": device_name.get(),
                "hardware_cores": int(cores.get()),
                "platform": "Win32",
                "created_at": time.time()
            }
            
            with open(os.path.join(profile_path, "device_fingerprint.json"), "w", encoding="utf-8") as f:
                json.dump(device_fp, f, indent=2)
            
            # Синхронізувати з координатором
            try:
                payload = {
                    "profile_id": profile_id,
                    "active": True,
                    "authorized": False,
                    "version": 1,
                    "owner_node": None,
                    "config": config,
                    "fingerprint": fingerprint,
                    "device_fingerprint": device_fp
                }
                
                requests.post(f"{self.coord_url}/profiles/create", json=payload, timeout=2)
                messagebox.showinfo("Success", f"Profile '{profile_id}' created successfully!")
                dialog.destroy()
                self.refresh_profiles()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to sync profile:\n{e}")
        
        # Кнопки
        btn_frame = ctk.CTkFrame(dialog)
        btn_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkButton(btn_frame, text="Cancel", command=dialog.destroy).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="CREATE PROFILE", fg_color="purple", hover_color="darkviolet", command=save_profile).pack(side="right", padx=5)
    
    def edit_profile(self, profile):
        """Редагувати існуючий профіль"""
        profile_id = profile['profile_id']
        profile_path = os.path.join(self.profiles_dir, profile_id)
        
        # Завантажити існуючі дані
        config = {}
        fingerprint = {}
        device_fp = {}
        
        try:
            config_path = os.path.join(profile_path, "config.json")
            if os.path.exists(config_path):
                with open(config_path, "r", encoding="utf-8") as f:
                    config = json.load(f)
            
            fp_path = os.path.join(profile_path, "fingerprint.json")
            if os.path.exists(fp_path):
                with open(fp_path, "r", encoding="utf-8") as f:
                    fingerprint = json.load(f)
            
            device_path = os.path.join(profile_path, "device_fingerprint.json")
            if os.path.exists(device_path):
                with open(device_path, "r", encoding="utf-8") as f:
                    device_fp = json.load(f)
        except:
            pass
        
        dialog = ctk.CTkToplevel(self.root)
        dialog.title(f"Edit Profile: {profile_id}")
        dialog.geometry("600x700")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ctk.CTkLabel(dialog, text=f"Edit Profile: {profile_id}", font=("Arial", 18, "bold")).pack(pady=15)
        
        form = ctk.CTkScrollableFrame(dialog)
        form.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Proxy
        ctk.CTkLabel(form, text="Proxy:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(5, 2))
        proxy_info = config.get("proxy", {})
        proxy_type = ctk.CTkOptionMenu(form, values=["None", "HTTP", "HTTPS", "SOCKS5"])
        if proxy_info:
            proxy_type.set(proxy_info.get("type", "HTTP").upper())
        proxy_type.pack(fill="x", pady=5)
        
        proxy_entry = ctk.CTkEntry(form, placeholder_text="host:port:username:password")
        if proxy_info:
            proxy_str = f"{proxy_info.get('host', '')}:{proxy_info.get('port', '')}"
            if proxy_info.get('username'):
                proxy_str += f":{proxy_info['username']}:{proxy_info.get('password', '')}"
            proxy_entry.insert(0, proxy_str)
        proxy_entry.pack(fill="x", pady=5)
        self.enable_paste(proxy_entry)  # Увімкнути Ctrl+V
        
        # Fingerprint
        ctk.CTkLabel(form, text="Browser Fingerprint:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        
        ctk.CTkLabel(form, text="User Agent:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        ua_entry = ctk.CTkEntry(form)
        ua_entry.insert(0, fingerprint.get("user_agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"))
        ua_entry.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Screen Resolution:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        resolution = ctk.CTkOptionMenu(form, values=["1920x1080", "1366x768", "1536x864", "2560x1440"])
        resolution.set(fingerprint.get("screen_resolution", "1920x1080"))
        resolution.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Timezone:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        timezone_entry = ctk.CTkEntry(form)
        timezone_entry.insert(0, fingerprint.get("timezone", "Europe/Kyiv"))
        timezone_entry.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Language:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        lang_entry = ctk.CTkEntry(form)
        lang_entry.insert(0, fingerprint.get("language", "uk-UA"))
        lang_entry.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="WebGL Vendor:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        webgl_entry = ctk.CTkEntry(form)
        webgl_entry.insert(0, fingerprint.get("webgl_vendor", "Google Inc. (NVIDIA)"))
        webgl_entry.pack(fill="x", pady=5)
        
        # Device Info
        ctk.CTkLabel(form, text="Device Info:", font=("Arial", 13, "bold")).pack(anchor="w", pady=(10, 2))
        
        ctk.CTkLabel(form, text="Device Name:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        device_name = ctk.CTkEntry(form)
        device_name.insert(0, device_fp.get("device_name", "DESKTOP-PC"))
        device_name.pack(fill="x", pady=5)
        
        ctk.CTkLabel(form, text="Hardware Cores:", font=("Arial", 11)).pack(anchor="w", pady=(5, 2))
        cores = ctk.CTkOptionMenu(form, values=["4", "6", "8", "12", "16"])
        cores.set(str(device_fp.get("hardware_cores", 8)))
        cores.pack(fill="x", pady=5)
        
        randomize_canvas = ctk.CTkCheckBox(form, text="Randomize Canvas Fingerprint", font=("Arial", 11))
        if fingerprint.get("canvas_randomize", True):
            randomize_canvas.select()
        randomize_canvas.pack(pady=10)
        
        # Функція збереження
        def save_changes():
            # Оновити config.json
            if proxy_type.get() != "None" and proxy_entry.get():
                proxy_parts = proxy_entry.get().split(":")
                if len(proxy_parts) >= 2:
                    config["proxy"] = {
                        "type": proxy_type.get().lower(),
                        "host": proxy_parts[0],
                        "port": proxy_parts[1],
                        "username": proxy_parts[2] if len(proxy_parts) > 2 else None,
                        "password": proxy_parts[3] if len(proxy_parts) > 3 else None
                    }
            else:
                config.pop("proxy", None)
            
            config["updated_at"] = time.time()
            
            with open(os.path.join(profile_path, "config.json"), "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2)
            
            # Оновити fingerprint.json
            fingerprint_new = {
                "user_agent": ua_entry.get(),
                "screen_resolution": resolution.get(),
                "timezone": timezone_entry.get(),
                "language": lang_entry.get(),
                "webgl_vendor": webgl_entry.get(),
                "canvas_randomize": randomize_canvas.get()
            }
            
            with open(os.path.join(profile_path, "fingerprint.json"), "w", encoding="utf-8") as f:
                json.dump(fingerprint_new, f, indent=2)
            
            # Оновити device_fingerprint.json
            device_fp_new = {
                "device_name": device_name.get(),
                "hardware_cores": int(cores.get()),
                "platform": "Win32",
                "updated_at": time.time()
            }
            
            with open(os.path.join(profile_path, "device_fingerprint.json"), "w", encoding="utf-8") as f:
                json.dump(device_fp_new, f, indent=2)
            
            # Синхронізувати з координатором
            try:
                payload = {
                    "profile_id": profile_id,
                    "active": profile.get('active', True),
                    "authorized": profile.get('authorized', False),
                    "version": profile.get('version', 1) + 1,
                    "owner_node": profile.get('owner_node'),
                    "config": config,
                    "fingerprint": fingerprint_new,
                    "device_fingerprint": device_fp_new
                }
                
                requests.post(f"{self.coord_url}/profiles/update", json=payload, timeout=2)
                messagebox.showinfo("Success", f"Profile '{profile_id}' updated successfully!")
                dialog.destroy()
                self.refresh_profiles()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update profile:\n{e}")
        
        # Кнопки
        btn_frame = ctk.CTkFrame(dialog)
        btn_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkButton(btn_frame, text="Cancel", command=dialog.destroy).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="SAVE CHANGES", fg_color="purple", hover_color="darkviolet", command=save_changes).pack(side="right", padx=5)
    
    def open_browser_local(self, profile):
        """Відкрити браузер локально на машині з адмін панеллю (Playwright)"""
        profile_id = profile['profile_id']
        profile_path = os.path.join(self.profiles_dir, profile_id)
        
        if not os.path.exists(profile_path):
            messagebox.showerror("Error", f"Profile directory not found:\n{profile_path}")
            return
        
        # Запитати чи користувач хоче відкрити браузер
        if not messagebox.askyesno("Open Browser", f"Open browser with profile:\n{profile_id}\n\nBrowser will start on THIS machine (Admin Panel machine)."):
            return
        
        try:
            messagebox.showinfo("Starting", f"Starting browser for {profile_id}...\n\nBrowser will open in a new window.\n\nNote: This may take 10-20 seconds.")
            
            # Запускаємо браузер в окремому потоці
            def launch_browser():
                browser = None
                playwright = None
                try:
                    # Імпортуємо Playwright
                    from playwright.sync_api import sync_playwright
                    
                    # Завантажити fingerprint якщо є
                    fingerprint = {}
                    fp_file = os.path.join(profile_path, "fingerprint.json")
                    if os.path.exists(fp_file):
                        with open(fp_file, "r", encoding="utf-8") as f:
                            fingerprint = json.load(f)
                    
                    # Завантажити config з proxy
                    config_file = os.path.join(profile_path, "config.json")
                    proxy_config = None
                    if os.path.exists(config_file):
                        with open(config_file, "r", encoding="utf-8") as f:
                            config = json.load(f)
                            proxy = config.get('proxy')
                            if proxy:
                                # Playwright підтримує proxy з автентифікацією "з коробки"
                                # Визначити протокол
                                protocol = proxy.get('protocol', 'http')  # http, https, socks5
                                host = proxy['host']
                                port = proxy['port']
                                
                                # Видалити protocol:// якщо є в host
                                if '://' in host:
                                    parts = host.split('://')
                                    protocol = parts[0]
                                    host = parts[1]
                                
                                # Playwright ВИМАГАЄ protocol:// в server URL
                                if '://' not in protocol:
                                    proxy_url = f"{protocol}://{host}:{port}"
                                else:
                                    proxy_url = f"{host}:{port}"
                                
                                proxy_config = {
                                    "server": proxy_url
                                }
                                # Додати username/password якщо є
                                if proxy.get('username') and proxy.get('password'):
                                    proxy_config["username"] = proxy['username']
                                    proxy_config["password"] = proxy['password']
                                    print(f"🔐 Proxy auth: {proxy['username']}@{host}:{port}")
                                else:
                                    print(f"🔌 Proxy: {proxy_url} (no auth)")
                    
                    # Створити browser_data директорію
                    browser_data_dir = os.path.join(profile_path, "browser_data")
                    os.makedirs(browser_data_dir, exist_ok=True)
                    
                    print(f"🚀 Launching Chromium for {profile_id}...")
                    
                    # Запустити Playwright
                    playwright = sync_playwright().start()
                    
                    # Параметри запуску
                    launch_args = {
                        "headless": False,
                        "args": [
                            "--no-first-run",
                            "--no-default-browser-check",
                            "--disable-blink-features=AutomationControlled"
                        ]
                    }
                    
                    # Додати proxy якщо є
                    if proxy_config:
                        launch_args["proxy"] = proxy_config
                        print(f"🔌 Using proxy: {proxy_config['server']}")
                        
                        # Додати bypass для локальних адрес
                        if 'username' in proxy_config:
                            print(f"🔑 Proxy auth: {proxy_config['username']}")
                    
                    # ВАЖЛИВО: Використовуємо persistent context замість launch+new_context
                    # Це дозволяє зберігати cookies та автентифікацію proxy
                    try:
                        context = playwright.chromium.launch_persistent_context(
                            browser_data_dir,
                            headless=False,
                            proxy=proxy_config if proxy_config else None,
                            user_agent=fingerprint.get('user_agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'),
                            viewport=fingerprint.get('viewport', {"width": 1920, "height": 1080}),
                            locale=fingerprint.get('locale', 'en-US'),
                            timezone_id=fingerprint.get('timezone', 'America/New_York'),
                            args=[
                                "--no-first-run",
                                "--no-default-browser-check", 
                                "--disable-blink-features=AutomationControlled"
                            ]
                        )
                        
                        # Браузер вже запущений з контекстом
                        browser = None  # persistent context не повертає browser об'єкт окремо
                        
                    except Exception as e:
                        print(f"❌ Failed to launch persistent context: {e}")
                        raise
                    
                    # Відкрити сторінку
                    page = context.new_page()
                    
                    # Видалити webdriver property
                    page.add_init_script("""
                        Object.defineProperty(navigator, 'webdriver', {
                            get: () => undefined
                        });
                    """)
                    
                    print(f"✅ Browser opened for {profile_id}")
                    
                    # Якщо є proxy, протестувати його
                    if proxy_config:
                        print(f"🧪 Testing proxy connection...")
                        try:
                            # Збільшений timeout для повільних proxy
                            page.goto("https://httpbin.org/ip", timeout=60000, wait_until="domcontentloaded")
                            print(f"✅ Proxy working! Current IP shown in browser")
                            
                            # Затримка після тесту щоб не тригерити rate limit
                            time.sleep(2)
                            
                        except Exception as e:
                            print(f"⚠️ Proxy test failed: {e}")
                            print(f"💡 Browser will stay open - check proxy credentials")
                    else:
                        # Відкрити порожню сторінку
                        page.goto("about:blank")
                    
                    print(f"👁️ Monitoring browser state for {profile_id}...")
                    
                    # Моніторинг стану браузера
                    while True:
                        try:
                            # Перевірити чи браузер ще живий
                            page.url
                            time.sleep(2)
                        except Exception as e:
                            print(f"🔴 Browser closed/crashed for {profile_id}: {type(e).__name__}")
                            break
                    
                except KeyboardInterrupt:
                    print(f"⚠️ Browser monitoring stopped for {profile_id}")
                    
                except Exception as e:
                    print(f"❌ Failed to open browser for {profile_id}: {e}")
                    import traceback
                    print("📋 Full error traceback:")
                    traceback.print_exc()
                    
                    # Показати помилку в UI (якщо можливо)
                    try:
                        self.root.after(0, lambda: messagebox.showerror("Browser Error", f"Failed to open browser:\n{str(e)[:200]}"))
                    except:
                        pass
                
                finally:
                    # Спробувати закрити браузер якщо він ще відкритий
                    if context:
                        try:
                            context.close()
                            print(f"🛑 Browser cleanup completed for {profile_id}")
                        except:
                            pass
                    
                    if browser:
                        try:
                            browser.close()
                        except:
                            pass
                    
                    if playwright:
                        try:
                            playwright.stop()
                        except:
                            pass
            
            threading.Thread(target=launch_browser, daemon=True).start()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start browser:\n{e}")
    
    def start_browser_on_agent(self, profile):
        """Надіслати команду агенту відкрити браузер з профілем"""
        profile_id = profile['profile_id']
        owner_node = profile.get('owner_node')
        
        if not owner_node:
            messagebox.showwarning("Not Assigned", "Profile is not assigned to any agent!")
            return
        
        try:
            # Знайти агента
            agents = requests.get(f"{self.coord_url}/agents", timeout=2).json()
            agent = next((a for a in agents if a['node_id'] == owner_node), None)
            
            if not agent:
                messagebox.showerror("Error", "Agent not found or offline!")
                return
            
            # Завантажити дані профілю
            profile_path = os.path.join(self.profiles_dir, profile_id)
            config = {}
            fingerprint = {}
            device_fp = {}
            
            if os.path.exists(profile_path):
                try:
                    config_file = os.path.join(profile_path, "config.json")
                    if os.path.exists(config_file):
                        with open(config_file, "r", encoding="utf-8") as f:
                            config = json.load(f)
                    
                    fp_file = os.path.join(profile_path, "fingerprint.json")
                    if os.path.exists(fp_file):
                        with open(fp_file, "r", encoding="utf-8") as f:
                            fingerprint = json.load(f)
                    
                    device_file = os.path.join(profile_path, "device_fingerprint.json")
                    if os.path.exists(device_file):
                        with open(device_file, "r", encoding="utf-8") as f:
                            device_fp = json.load(f)
                except:
                    pass
            
            # Відправити команду агенту
            agent_url = f"http://{agent['host']}:{agent['port']}"
            
            # Якщо host = 0.0.0.0, замінити на localhost
            if agent['host'] == '0.0.0.0':
                agent_url = f"http://127.0.0.1:{agent['port']}"
            
            # Спочатку setup профілю (якщо ще не було)
            setup_payload = {
                "profile_id": profile_id,
                "config": config,
                "fingerprint": fingerprint,
                "device_fingerprint": device_fp
            }
            
            try:
                resp = requests.post(f"{agent_url}/profile/setup", json=setup_payload, timeout=3)
                resp.raise_for_status()
            except:
                pass  # Можливо вже є
            
            # Тепер запустити браузер
            start_payload = {
                "profile_id": profile_id,
                "task": {
                    "type": "manual",
                    "target": "https://twitter.com"
                }
            }
            
            resp = requests.post(f"{agent_url}/profile/start", json=start_payload, timeout=5)
            resp.raise_for_status()
            
            result = resp.json()
            messagebox.showinfo("Success", f"Browser started on agent:\n{agent['node_id'][:12]}\n\nProfile: {profile_id}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start browser on agent:\n{e}")
    
    def stop_browser_on_agent(self, profile):
        """Зупинити браузер на агенті"""
        profile_id = profile['profile_id']
        owner_node = profile.get('owner_node')
        
        if not owner_node:
            messagebox.showwarning("Not Assigned", "Profile is not assigned to any agent!")
            return
        
        try:
            # Знайти агента
            agents = requests.get(f"{self.coord_url}/agents", timeout=2).json()
            agent = next((a for a in agents if a['node_id'] == owner_node), None)
            
            if not agent:
                messagebox.showerror("Error", "Agent not found or offline!")
                return
            
            # Відправити команду зупинки
            agent_url = f"http://{agent['host']}:{agent['port']}"
            
            # Якщо host = 0.0.0.0, замінити на localhost
            if agent['host'] == '0.0.0.0':
                agent_url = f"http://127.0.0.1:{agent['port']}"
            
            stop_payload = {"profile_id": profile_id}
            
            resp = requests.post(f"{agent_url}/profile/stop", json=stop_payload, timeout=5)
            resp.raise_for_status()
            
            messagebox.showinfo("Success", f"Browser stopped on agent:\n{agent['node_id'][:12]}\n\nProfile: {profile_id}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to stop browser on agent:\n{e}")
    
    def delete_profile(self, profile):
        """Видалити профіль повністю"""
        profile_id = profile['profile_id']
        
        # Перевірити чи профіль призначений агенту
        if profile.get('owner_node'):
            messagebox.showerror("Cannot Delete", f"Profile {profile_id} is assigned to an agent!\n\nRelease it first before deleting.")
            return
        
        # Підтвердження
        confirm_msg = f"Delete profile '{profile_id}'?\n\nThis will:\n• Remove profile from coordinator\n• Delete local profile folder and all data\n\nThis action CANNOT be undone!"
        
        if not messagebox.askyesno("Confirm Delete", confirm_msg):
            return
        
        try:
            # Видалити з координатора
            try:
                # Спробувати видалити через API (якщо є такий endpoint)
                requests.delete(f"{self.coord_url}/profiles/{profile_id}", timeout=2)
            except:
                # Якщо немає endpoint, просто синхронізуємо як неактивний
                payload = {
                    "profile_id": profile_id,
                    "active": False,
                    "authorized": False,
                    "version": profile.get('version', 0) + 1,
                    "owner_node": None
                }
                requests.post(f"{self.coord_url}/profiles/sync", json=payload, timeout=2)
            
            # Видалити локальну папку профілю
            profile_path = os.path.join(self.profiles_dir, profile_id)
            if os.path.exists(profile_path):
                import shutil
                shutil.rmtree(profile_path)
                print(f"🗑️ Deleted local profile folder: {profile_path}")
            
            messagebox.showinfo("Success", f"Profile '{profile_id}' deleted successfully!")
            self.refresh_profiles()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete profile:\n{e}")
            
    def run(self):
        """Запустити"""
        self.root.mainloop()


if __name__ == '__main__':
    app = AdminPanel()
    app.run()
