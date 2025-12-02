"""
Графічна програма для керування distributed системою
Показує агентів, профілі, завдання та дозволяє керувати ними
"""
import customtkinter as ctk
import requests
import time
from tkinter import messagebox
from typing import List, Dict

# Налаштування customtkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class CoordinatorGUI:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("🎛️ Distributed System Manager")
        self.root.geometry("1200x700")
        
        # Coordinator URL
        self.coord_url = "http://localhost:8080"
        
        # Створюємо UI
        self.create_header()
        self.create_tabs()
        
        # Запускаємо автооновлення через after (без потоків)
        self.start_auto_refresh()
        
    def create_header(self):
        """Верхня панель з налаштуваннями"""
        header = ctk.CTkFrame(self.root)
        header.pack(fill="x", padx=10, pady=5)
        
        # URL координатора
        ctk.CTkLabel(header, text="Coordinator URL:", font=("Arial", 12, "bold")).pack(side="left", padx=5)
        
        self.url_entry = ctk.CTkEntry(header, width=300)
        self.url_entry.insert(0, self.coord_url)
        self.url_entry.pack(side="left", padx=5)
        
        # Кнопка застосувати URL
        ctk.CTkButton(
            header, 
            text="✓ Apply", 
            width=80,
            command=self.apply_url
        ).pack(side="left", padx=5)
        
        # Статус з'єднання
        self.status_label = ctk.CTkLabel(header, text="🔴 Disconnected", font=("Arial", 12))
        self.status_label.pack(side="left", padx=20)
        
        # Кнопка оновити
        ctk.CTkButton(
            header,
            text="🔄 Refresh",
            width=100,
            command=self.refresh_all
        ).pack(side="right", padx=5)
        
    def create_tabs(self):
        """Створюємо вкладки"""
        self.tabview = ctk.CTkTabview(self.root)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Створюємо вкладки
        self.tabview.add("👥 Agents")
        self.tabview.add("📁 Profiles")
        self.tabview.add("📋 Tasks")
        self.tabview.add("➕ Create Task")
        
        # Наповнюємо вкладки
        self.create_agents_tab()
        self.create_profiles_tab()
        self.create_tasks_tab()
        self.create_create_task_tab()
        
    def create_agents_tab(self):
        """Вкладка зі списком агентів"""
        tab = self.tabview.tab("👥 Agents")
        
        # Scrollable frame
        scroll = ctk.CTkScrollableFrame(tab)
        scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.agents_frame = scroll
        
    def create_profiles_tab(self):
        """Вкладка зі списком профілів"""
        tab = self.tabview.tab("📁 Profiles")
        
        scroll = ctk.CTkScrollableFrame(tab)
        scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.profiles_frame = scroll
        
    def create_tasks_tab(self):
        """Вкладка зі списком завдань"""
        tab = self.tabview.tab("📋 Tasks")
        
        # Фільтр по статусу
        filter_frame = ctk.CTkFrame(tab)
        filter_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(filter_frame, text="Filter:", font=("Arial", 12, "bold")).pack(side="left", padx=5)
        
        self.task_filter = ctk.CTkOptionMenu(
            filter_frame,
            values=["All", "pending", "assigned", "running", "completed", "failed"],
            command=self.refresh_tasks
        )
        self.task_filter.pack(side="left", padx=5)
        
        scroll = ctk.CTkScrollableFrame(tab)
        scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.tasks_frame = scroll
        
    def create_create_task_tab(self):
        """Вкладка для створення нових завдань"""
        tab = self.tabview.tab("➕ Create Task")
        
        form = ctk.CTkFrame(tab)
        form.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Task Type
        ctk.CTkLabel(form, text="Task Type:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(10, 5))
        self.task_type = ctk.CTkOptionMenu(
            form,
            values=["like", "retweet", "comment", "follow", "view"]
        )
        self.task_type.pack(fill="x", pady=5)
        
        # Target (URL або username)
        ctk.CTkLabel(form, text="Target (Tweet URL or @username):", font=("Arial", 14, "bold")).pack(anchor="w", pady=(10, 5))
        self.task_target = ctk.CTkEntry(form, placeholder_text="https://twitter.com/user/status/123...")
        self.task_target.pack(fill="x", pady=5)
        
        # Count
        ctk.CTkLabel(form, text="Count:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(10, 5))
        self.task_count = ctk.CTkEntry(form, placeholder_text="1")
        self.task_count.insert(0, "1")
        self.task_count.pack(fill="x", pady=5)
        
        # Comment Text (optional)
        ctk.CTkLabel(form, text="Comment Text (optional):", font=("Arial", 14, "bold")).pack(anchor="w", pady=(10, 5))
        self.task_comment = ctk.CTkTextbox(form, height=100)
        self.task_comment.pack(fill="x", pady=5)
        
        # Priority
        ctk.CTkLabel(form, text="Priority (1-10):", font=("Arial", 14, "bold")).pack(anchor="w", pady=(10, 5))
        self.task_priority = ctk.CTkSlider(form, from_=1, to=10, number_of_steps=9)
        self.task_priority.set(5)
        self.task_priority.pack(fill="x", pady=5)
        
        self.priority_label = ctk.CTkLabel(form, text="Priority: 5")
        self.priority_label.pack(pady=5)
        self.task_priority.configure(command=lambda v: self.priority_label.configure(text=f"Priority: {int(v)}"))
        
        # Create button
        ctk.CTkButton(
            form,
            text="✅ Create Task",
            font=("Arial", 16, "bold"),
            height=50,
            command=self.create_task
        ).pack(pady=20)
        
    def apply_url(self):
        """Застосувати новий URL координатора"""
        self.coord_url = self.url_entry.get().strip()
        self.refresh_all()
        
    def start_auto_refresh(self):
        """Запустити автооновлення кожні 3 секунди безпечним способом"""
        def refresh_once():
            try:
                self.refresh_all()
            except Exception as e:
                # Avoid crashing UI on refresh errors
                pass
            # schedule next refresh
            self.root.after(3000, refresh_once)

        # Kick off first refresh shortly after start
        self.root.after(1000, refresh_once)
        
    def refresh_all(self):
        """Оновити всі дані"""
        self.refresh_agents()
        self.refresh_profiles()
        self.refresh_tasks()
        
    def refresh_agents(self):
        """Оновити список агентів"""
        try:
            response = requests.get(f"{self.coord_url}/agents", timeout=2)
            agents = response.json()

            # Safely clear frame only if it exists
            if not self.agents_frame.winfo_exists():
                return
            for widget in self.agents_frame.winfo_children():
                try:
                    widget.destroy()
                except Exception:
                    pass

            # Connection OK
            if self.status_label.winfo_exists():
                self.status_label.configure(text="🟢 Connected", text_color="green")

            if not agents:
                ctk.CTkLabel(
                    self.agents_frame,
                    text="No agents connected",
                    font=("Arial", 14)
                ).pack(pady=20)
                return

            # Render agents
            for agent in agents:
                self.create_agent_card(agent)

        except Exception as e:
            if self.status_label.winfo_exists():
                self.status_label.configure(text=f"🔴 Error: {e}", text_color="red")
            
    def create_agent_card(self, agent: dict):
        """Створити картку агента"""
        card = ctk.CTkFrame(self.agents_frame)
        card.pack(fill="x", padx=5, pady=5)
        
        # Заголовок
        header = ctk.CTkFrame(card)
        header.pack(fill="x", padx=10, pady=5)
        
        node_id = agent['node_id'][:8]
        ctk.CTkLabel(
            header,
            text=f"🖥️ Agent {node_id}",
            font=("Arial", 14, "bold")
        ).pack(side="left")
        
        # Час останнього heartbeat
        last_hb = time.time() - agent.get('last_heartbeat', 0)
        status_text = f"✅ Active ({last_hb:.0f}s ago)" if last_hb < 10 else f"⚠️ Stale ({last_hb:.0f}s ago)"
        status_color = "green" if last_hb < 10 else "orange"
        
        ctk.CTkLabel(
            header,
            text=status_text,
            text_color=status_color,
            font=("Arial", 12)
        ).pack(side="right")
        
        # Деталі
        details = ctk.CTkFrame(card)
        details.pack(fill="x", padx=10, pady=5)
        
        info_text = (
            f"📍 {agent['host']}:{agent['port']}  |  "
            f"💻 CPU: {agent['cpu']:.1f}%  |  "
            f"🧠 MEM: {agent['mem']:.1f}%  |  "
            f"📋 Tasks: {agent['active_tasks']}/{agent['capabilities'].get('max_browsers', 1)}  |  "
            f"🌐 Browsers: {agent['browser_instances']}"
        )
        
        ctk.CTkLabel(details, text=info_text, font=("Arial", 11)).pack(anchor="w")
        
    def refresh_profiles(self):
        """Оновити список профілів"""
        try:
            response = requests.get(f"{self.coord_url}/profiles", timeout=2)
            profiles = response.json()
            
            # Очищаємо фрейм
            for widget in self.profiles_frame.winfo_children():
                widget.destroy()
            
            if not profiles:
                ctk.CTkLabel(
                    self.profiles_frame,
                    text="No profiles synced",
                    font=("Arial", 14)
                ).pack(pady=20)
                return
            
            # Показуємо профілі
            for profile in profiles:
                self.create_profile_card(profile)
                
        except Exception as e:
            pass
            
    def create_profile_card(self, profile: dict):
        """Створити картку профіля"""
        card = ctk.CTkFrame(self.profiles_frame)
        card.pack(fill="x", padx=5, pady=3)
        
        # Статус
        status = "🟢" if profile['active'] else "🔴"
        auth = "✅ Authorized" if profile['authorized'] else "❌ Not authorized"
        owner = f"📍 {profile['owner_node'][:8]}" if profile['owner_node'] else "🆓 Available"
        
        info = f"{status} {profile['profile_id']}  |  {auth}  |  {owner}  |  v{profile['version']}"
        
        ctk.CTkLabel(card, text=info, font=("Arial", 11)).pack(padx=10, pady=5, anchor="w")
        
    def refresh_tasks(self, *args):
        """Оновити список завдань"""
        try:
            # Фільтр
            filter_val = self.task_filter.get()
            url = f"{self.coord_url}/tasks"
            if filter_val != "All":
                url += f"?status={filter_val}"
            
            response = requests.get(url, timeout=2)
            tasks = response.json()
            
            # Очищаємо фрейм
            for widget in self.tasks_frame.winfo_children():
                widget.destroy()
            
            if not tasks:
                ctk.CTkLabel(
                    self.tasks_frame,
                    text="No tasks",
                    font=("Arial", 14)
                ).pack(pady=20)
                return
            
            # Показуємо завдання
            for task in tasks:
                self.create_task_card(task)
                
        except Exception as e:
            pass
            
    def create_task_card(self, task: dict):
        """Створити картку завдання"""
        card = ctk.CTkFrame(self.tasks_frame)
        card.pack(fill="x", padx=5, pady=5)
        
        # Заголовок
        header = ctk.CTkFrame(card)
        header.pack(fill="x", padx=10, pady=5)
        
        task_id = task['id'][:8]
        ctk.CTkLabel(
            header,
            text=f"📋 {task['type'].upper()} - {task_id}",
            font=("Arial", 13, "bold")
        ).pack(side="left")
        
        # Статус
        status_colors = {
            "pending": "orange",
            "assigned": "blue",
            "running": "cyan",
            "completed": "green",
            "failed": "red"
        }
        status_emoji = {
            "pending": "⏳",
            "assigned": "📤",
            "running": "🏃",
            "completed": "✅",
            "failed": "❌"
        }
        
        status = task['status']
        ctk.CTkLabel(
            header,
            text=f"{status_emoji.get(status, '❓')} {status.upper()}",
            text_color=status_colors.get(status, "white"),
            font=("Arial", 12, "bold")
        ).pack(side="right")
        
        # Деталі
        details = ctk.CTkFrame(card)
        details.pack(fill="x", padx=10, pady=5)
        
        info_text = (
            f"🎯 Target: {task['target'][:50]}{'...' if len(task['target']) > 50 else ''}  |  "
            f"🔢 Count: {task['count']}  |  "
            f"⭐ Priority: {task['priority']}  |  "
            f"✅ OK: {task['progress_ok']}  |  "
            f"❌ Fail: {task['progress_fail']}"
        )
        
        ctk.CTkLabel(details, text=info_text, font=("Arial", 10)).pack(anchor="w")
        
        # Assigned profiles
        if task['assigned_profiles']:
            profiles_text = f"👥 Profiles: {', '.join(task['assigned_profiles'])}"
            ctk.CTkLabel(details, text=profiles_text, font=("Arial", 10), text_color="cyan").pack(anchor="w")
        
        # Кнопка Assign (якщо pending)
        if status == "pending":
            ctk.CTkButton(
                card,
                text="📤 Assign Task",
                width=120,
                height=30,
                command=lambda tid=task['id']: self.assign_task(tid)
            ).pack(padx=10, pady=5)
        
    def create_task(self):
        """Створити нове завдання"""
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
            task_id = result.get('task_id', 'Unknown')
            
            messagebox.showinfo("Success", f"Task created!\nID: {task_id}")
            
            # Очищаємо форму
            self.task_target.delete(0, "end")
            self.task_comment.delete("1.0", "end")
            
            # Оновлюємо список завдань
            self.refresh_tasks()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create task:\n{e}")
            
    def assign_task(self, task_id: str):
        """Призначити завдання агенту"""
        try:
            response = requests.post(f"{self.coord_url}/tasks/assign/{task_id}", timeout=5)
            response.raise_for_status()
            
            result = response.json()
            messagebox.showinfo(
                "Success",
                f"Task assigned!\n"
                f"Profile: {result.get('profile_id')}\n"
                f"Agent: {result.get('node_id', '')[:8]}"
            )
            
            self.refresh_tasks()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to assign task:\n{e}")
            
    def run(self):
        """Запустити GUI"""
        self.root.mainloop()


if __name__ == '__main__':
    app = CoordinatorGUI()
    app.run()
