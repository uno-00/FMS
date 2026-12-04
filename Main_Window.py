# Main_Window.py (Enhanced Version)
import tkinter as tk
from tkinter import ttk, messagebox
import hashlib
import configparser
import os
import pyodbc
import session
import sys
import hmac
import time
import socket
from PIL import Image, ImageTk

from DashboardForm import DashboardForm
from User_Management import UserManagementForm
from DataLists import DataLists
from BudgetForm import BudgetForm
from ClientForm import ClientForm
from About_Us import AboutUsApp
from splash import show_splash
from login_form import LoginForm
from DisbursementForm import DisbursementForm
from active_users import show_active_users_window
from FaceRegistrationForm import FaceRegistrationForm
from inbox import MessagesWindow
# from messaging_app import MessagingFrame, get_connection
from messaging_app import MessagingFrame, get_connection, get_user_chats, count_unread, get_user_id_by_username
import bcrypt
from SuperAdminView import RoleManagementView
import threading
from allotmentlistForm import AllotmentListForm
from cao_main import CaoWindow
import customtkinter as ctk

# def get_connection():
#         config = configparser.ConfigParser()

#         if not os.path.exists("config.ini"):
#             raise FileNotFoundError("Missing config.ini")

#         config.read("config.ini")

#         server = config["database"]["server"]
#         database = config["database"]["database"]

#         # print("SERVER:", server)
#         # print("DATABASE:", database)    
            
#         conn_str = (
#             "DRIVER={ODBC Driver 17 for SQL Server};"
#             f"SERVER={server};"
#             f"DATABASE={database};"
#             "Trusted_Connection=yes;"
#             "TrustServerCertificate=yes;"
#             "Encrypt=yes;"
#             "Connection Timeout=15;"
#         )

#         return pyodbc.connect(conn_str)

def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

def get_connection():
    config = configparser.ConfigParser()
    if not os.path.exists("config.ini"):
        raise FileNotFoundError("Missing config.ini")
    config.read("config.ini")

    server = config["database"]["server"]
    database = config["database"]["database"]
    uid = config["database"]["uid"]
    pwd = config["database"]["pwd"]

    try:
        local_ips = socket.gethostbyname_ex(socket.gethostname())[2]
        if server.split(",")[0] in local_ips:
            pass
    except Exception:
        pass  

    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
        #f"SERVER={server};DATABASE={database};Trusted_Connection=yes;"
        # "Network=DBMSSOCN;"
        # "Encrypt=no;"
        #"TrustServerCertificate=yes;"
        "Connection Timeout=30;"
    )

    return pyodbc.connect(conn_str)


class Tooltip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tipwindow = None
        self.id = None
        widget.bind("<Enter>", self.enter)
        widget.bind("<Leave>", self.leave)

    def enter(self, event=None):
        self.schedule()

    def leave(self, event=None):
        self.unschedule()
        self.hidetip()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(500, self.showtip)

    def unschedule(self):
        id = self.id
        self.id = None
        if id:
            self.widget.after_cancel(id)

    def showtip(self, event=None):
        if self.tipwindow:
            return

        x, y, _, _ = self.widget.bbox("insert") if self.widget.winfo_ismapped() else (0, 0, 0, 0)
        x = x + self.widget.winfo_rootx() + 25
        y = y + self.widget.winfo_rooty() + 20

        self.tipwindow = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)

        label = tk.Label(
            tw, text=self.text, justify='left', wraplength=250,
            background="#ffffe0", relief="solid", borderwidth=1,
            font=("Segoe UI", 9), padx=5, pady=2
        )
        label.pack(ipadx=1)

        tw.update_idletasks()
        screen_width = self.widget.winfo_screenwidth()
        tooltip_width = tw.winfo_reqwidth()

        if x + tooltip_width > screen_width:
            x = screen_width - tooltip_width - 10

        tw.geometry(f"+{x}+{y}")

    def hidetip(self):
        tw = self.tipwindow
        self.tipwindow = None
        if tw:
            tw.destroy()

class InactivityTimer:
    def __init__(self, root, timeout_ms, callback):
        self.root = root
        self.timeout = timeout_ms
        self.callback = callback
        self.job = None
        self.reset()
        root.bind_all("<Any-KeyPress>", self.reset)
        root.bind_all("<Any-Button>", self.reset)

    def reset(self, event=None):
        if self.job:
            self.root.after_cancel(self.job)
        self.job = self.root.after(self.timeout, self.callback)
        
class NotificationPanel(tk.Toplevel):
    def __init__(self, gui_parent, conn, current_user, parent=None, anchor_widget=None):
        super().__init__(gui_parent)
        self.conn = conn
        self.current_user = current_user
        self.parent = parent
        self.show_all_notifications = False
        self.show_all_messages = False
        self.show_all_support = False

        self.overrideredirect(True)
        self.configure(bg="#ecf0f1", highlightthickness=1, highlightbackground="#1c2a38")

        panel_w, panel_h = 400, 420

        if anchor_widget is not None:
            bell_right = anchor_widget.winfo_rootx() + anchor_widget.winfo_width()
            by = anchor_widget.winfo_rooty() + anchor_widget.winfo_height()
            x = bell_right - panel_w
            y = by + 5
            self.geometry(f"{panel_w}x{panel_h}+{x}+{y}")
        else:
            self.geometry(f"{panel_w}x{panel_h}")

        # header
        header = ctk.CTkFrame(self, fg_color="#1c2a38", corner_radius=0, height=44)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(header, text="🔔 Notifications", font=("Segoe UI", 14, "bold"),
                     text_color="white").pack(side="left", padx=14)

        ctk.CTkButton(header, text="✕", width=28, height=28, fg_color="transparent",
                      hover_color="#3d566e", text_color="white", font=("Segoe UI", 12),
                      command=self.destroy).pack(side="right", padx=8)

        # scrollable card list
        self.cards_frame = ctk.CTkScrollableFrame(self, fg_color="#ecf0f1")
        self.cards_frame.pack(fill="both", expand=True, padx=6, pady=6)

        self.load_notifications()
        self.lift()
        self.focus_force()
        
        self.cards_frame.bind("<Enter>", self._on_panel_enter)
        self.cards_frame.bind("<Leave>", self._on_panel_leave)

    def _on_panel_enter(self, event=None):
        self.cards_frame._parent_canvas.bind_all(
            "<MouseWheel>",
            lambda e: self.cards_frame._parent_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        )

    def _on_panel_leave(self, event=None):
        self.cards_frame._parent_canvas.bind_all("<MouseWheel>", self.cards_frame._mouse_wheel_all)
        
    def display_notifications(self):
        for widget in self.cards_frame.winfo_children():
            widget.destroy()

        chat_rows = self.notification_data["chat_rows"]
        rows = self.notification_data["rows"]

        visible_count = 2

        numeric_user_id = get_user_id_by_username(
            self.conn,
            self.current_user
        )

        if chat_rows:
            ctk.CTkLabel( self.cards_frame, text="Messages", text_color="#5a5f68", font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=4, pady=(4, 2))

            visible_chats = (
                chat_rows
                if self.show_all_messages
                else chat_rows[:visible_count]
            )

            for r, unread in visible_chats:

                display_name = self._resolve_chat_display_name(r, numeric_user_id)

                self.build_chat_card(r.chat_id, display_name, r.message_text, r.created_at, unread)

            # Only show if MORE than 2
            if len(chat_rows) > visible_count:
                if self.show_all_messages:
                    message_button_text = "Show less"
                else:
                    message_button_text = "See more messages"

                ctk.CTkButton(self.cards_frame, text=message_button_text, command=self.toggle_messages, fg_color="transparent", text_color="#1976d2", hover_color="#dce9f7", border_width=0, height=26, font=("Segoe UI", 10, "bold")).pack(fill="x", padx=4, pady=(2, 6))

        if rows:

            ctk.CTkLabel(self.cards_frame, text="Support Inbox", text_color="#5a5f68", font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=4, pady=(8, 2))
            visible_rows = (rows if self.show_all_support else rows[:visible_count])
            for row in visible_rows:
                self.build_card(row)

            # Only show if MORE than 2
            if len(rows) > visible_count:
                button_text = "Show less"
                if not self.show_all_support:
                    button_text = "See more support"
                ctk.CTkButton(self.cards_frame, text=button_text, command=self.toggle_support, fg_color="transparent", text_color="#1976d2", hover_color="#dce9f7", border_width=0, height=26, font=("Segoe UI", 10, "bold")).pack(fill="x", padx=4, pady=(2, 6))
            
    def toggle_messages(self):
        self.show_all_messages = not self.show_all_messages
        self.display_notifications()


    def toggle_support(self):
        self.show_all_support = not self.show_all_support
        self.display_notifications()

    # def load_notifications(self):
    #     for w in self.cards_frame.winfo_children():
    #         w.destroy()

    #     cursor = self.conn.cursor()
    #     try:
    #         cursor.execute("""
    #             SELECT m.id, m.parent_message_id, m.table_name, m.record_id,
    #                    s.name AS sender_name, r.name AS recipient_name,
    #                    m.message, m.created_at, m.status
    #             FROM Messages m
    #             JOIN dbo.Users s ON m.sender = s.user_id
    #             JOIN dbo.Users r ON m.recipient = r.user_id
    #             WHERE m.recipient = ? AND m.status = 'Pending'
    #             ORDER BY m.created_at DESC
    #         """, (self.current_user,))
    #         rows = cursor.fetchall()
    #     finally:
    #         cursor.close()

    #     if not rows:
    #         empty = ctk.CTkFrame(self.cards_frame, fg_color="transparent")
    #         empty.pack(expand=True, pady=40)
    #         ctk.CTkLabel(empty, text="🎉", font=("Segoe UI", 28)).pack()
    #         ctk.CTkLabel(empty, text="You're all caught up!", text_color="#8a8f98",
    #                      font=("Segoe UI", 11)).pack(pady=(6, 0))
    #         return

    #     for row in rows:
    #         self.build_card(row)


#FOR PRIVATE MESSAGES
    # def load_notifications(self):
    #     for w in self.cards_frame.winfo_children():
    #         w.destroy()

    #     cursor = self.conn.cursor()
    #     try:
    #         cursor.execute("""
    #             SELECT m.id, m.parent_message_id, m.table_name, m.record_id,
    #                    s.name AS sender_name, r.name AS recipient_name,
    #                    m.message, m.created_at, m.status
    #             FROM Messages m
    #             JOIN dbo.Users s ON m.sender = s.user_id
    #             JOIN dbo.Users r ON m.recipient = r.user_id
    #             WHERE m.recipient = ? AND m.status = 'Pending'
    #             ORDER BY m.created_at DESC
    #         """, (self.current_user,))
    #         rows = cursor.fetchall()
    #     finally:
    #         cursor.close()

    #     chat_rows = []
    #     numeric_user_id = get_user_id_by_username(self.conn, self.current_user)
    #     if numeric_user_id:
    #         try:
    #             for r in get_user_chats(self.conn, numeric_user_id):
    #                 unread = count_unread(self.conn, r.chat_id, numeric_user_id)
    #                 if unread:
    #                     chat_rows.append((r, unread))
    #         except Exception as e:
    #             print("Failed to load chat notifications:", e)

    #     if not rows and not chat_rows:
    #         empty = ctk.CTkFrame(self.cards_frame, fg_color="transparent")
    #         empty.pack(expand=True, pady=40)
    #         ctk.CTkLabel(empty, text="🎉", font=("Segoe UI", 28)).pack()
    #         ctk.CTkLabel(empty, text="You're all caught up!", text_color="#8a8f98",
    #                      font=("Segoe UI", 11)).pack(pady=(6, 0))
    #         return

    #     if chat_rows:
    #         ctk.CTkLabel(self.cards_frame, text="Messages", text_color="#5a5f68",
    #                      font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=4, pady=(4, 2))
    #         for r, unread in chat_rows:
    #             display_name = self._resolve_chat_display_name(r, numeric_user_id)
    #             self.build_chat_card(r.chat_id, display_name, r.message_text, r.created_at, unread)

    #     if rows:
    #         if chat_rows:
    #             ctk.CTkLabel(self.cards_frame, text="Support Inbox", text_color="#5a5f68",
    #                          font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=4, pady=(8, 2))
    #         for row in rows:
    #             self.build_card(row)
    
    def load_notifications(self):
        for w in self.cards_frame.winfo_children():
            w.destroy()

        cursor = self.conn.cursor()

        try:
            cursor.execute("""
                SELECT m.id, m.parent_message_id, m.table_name, m.record_id,
                    s.name AS sender_name, r.name AS recipient_name,
                    m.message, m.created_at, m.status
                FROM Messages m
                JOIN dbo.Users s ON m.sender = s.user_id
                JOIN dbo.Users r ON m.recipient = r.user_id
                WHERE m.recipient = ? AND m.status = 'Pending'
                ORDER BY m.created_at DESC
            """, (self.current_user,))

            rows = cursor.fetchall()

        finally:
            cursor.close()

        chat_rows = []

        numeric_user_id = get_user_id_by_username(
            self.conn,
            self.current_user
        )

        if numeric_user_id:
            try:
                for r in get_user_chats(
                    self.conn,
                    numeric_user_id
                ):
                    unread = count_unread(
                        self.conn,
                        r.chat_id,
                        numeric_user_id
                    )

                    if unread:
                        chat_rows.append((r, unread))

            except Exception as e:
                print("Failed to load chat notifications:", e)
        if not rows and not chat_rows:

            empty = ctk.CTkFrame(self.cards_frame, fg_color="transparent")
            empty.pack(expand=True, pady=40)

            ctk.CTkLabel(empty, text="🎉", font=("Segoe UI", 28)).pack()
            ctk.CTkLabel(empty, text="You're all caught up!", text_color="#8a8f98", font=("Segoe UI", 11)).pack(pady=(6, 0))
            return

        self.notification_data = {
            "chat_rows": chat_rows,
            "rows": rows
        }
        self.display_notifications()


#FOR PRIVATE MESSAGES

    def _resolve_chat_display_name(self, r, numeric_user_id):
        if r.is_group:
            return r.chat_name or f"Group {r.chat_id}"
        if r.chat_name:
            return r.chat_name
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT user_id FROM dbo.AppChatMembers WHERE chat_id = ?", (r.chat_id,))
            members = [m.user_id for m in cursor.fetchall()]
            other = [m for m in members if m != numeric_user_id]
            if other:
                cursor.execute("SELECT name FROM dbo.users WHERE id = ?", (other[0],))
                rr = cursor.fetchone()
                return rr[0] if rr else f"User {other[0]}"
            return f"Chat {r.chat_id}"
        finally:
            cursor.close()

    def build_chat_card(self, chat_id, display_name, message_text, created_at, unread_count):
        card = ctk.CTkFrame(self.cards_frame, fg_color="#ffffff", corner_radius=6,
                             border_width=1, border_color="#4a4a4a")
        card.pack(fill="x", padx=4, pady=(3,3))

        top_row = ctk.CTkFrame(card, fg_color="transparent", height=30)
        top_row.pack(fill="x", padx=8, pady=(6, 2))
        top_row.pack_propagate(False)
        

        initial = (display_name or "?")[0].upper()
        ctk.CTkLabel(top_row, text=initial, width=30, height=30, corner_radius=6,
                     fg_color="#1976d2", text_color="white",
                     font=("Segoe UI", 8, "bold")).pack(side="left")

        name_col = ctk.CTkFrame(top_row, fg_color="transparent")
        name_col.pack(side="left", fill="x", expand=True, padx=(8, 0))

        ctk.CTkLabel(name_col, text=display_name, fg_color="#ffffff", text_color="#000000",
                     font=("Calibri", 13, "bold"), height=16, anchor="w").pack(fill="x")

        ctk.CTkLabel(name_col, text=f"{unread_count} unread", fg_color="#ffffff", text_color="#5a5f68",
                     font=("Calibri", 11), anchor="w", height=14).pack(fill="x")

        #messages
        msg_preview = message_text or ""
        msg_preview = msg_preview if len(msg_preview) <= 90 else msg_preview[:90] + "..."
        ctk.CTkLabel(card, text=msg_preview, fg_color="#ffffff", text_color="#000000", wraplength=330,
                     font=("Calibri", 12), anchor="w", justify="left", height=18).pack(fill="x", padx=8, pady=(3, 4))

        #display date
        display_date = created_at.strftime("%b %d, %Y • %I:%M %p") if hasattr(created_at, "strftime") else str(created_at)
        ctk.CTkLabel(card, text=display_date, fg_color="#ffffff", text_color="#5a5f68",
                     font=("Calibri", 12), anchor="w", height=16).pack(fill="x", padx=8, pady=(0, 5))

        btn_frame = ctk.CTkFrame(card, fg_color="#ffffff", height=22)
        btn_frame.pack(fill="x", padx=6, pady=(0, 3))

        ctk.CTkButton(btn_frame, text="Open", command=self.open_full_messages,
                      fg_color="#ffffff", border_width=2, border_color="#1976d2",
                      text_color="#1976d2", hover_color="#e8f0fe",
                      corner_radius=4, width=65, height=24,
                      font=("Segoe UI", 11)).pack(side="left")

    def open_full_messages(self):
        if self.parent and hasattr(self.parent, "notebook") and hasattr(self.parent, "tabs"):
            messages_tab = self.parent.tabs.get("💬 Messages")
            if messages_tab is not None:
                self.parent.notebook.select(messages_tab)
        self.destroy()
# FOR PRIVATE MESSAGES



#Support Inbox
    def build_card(self, row):
        card = ctk.CTkFrame(self.cards_frame, fg_color="#ffffff", corner_radius=6, border_width=1, border_color="#4a4a4a")
        card.pack(fill="x", padx=4, pady=(3, 3))

        top_row = ctk.CTkFrame(card, fg_color="transparent", height=26)
        top_row.pack(fill="x", padx=8, pady=(5, 2))
        top_row.pack_propagate(False)

        initial = (row.sender_name or "?")[0].upper()

        ctk.CTkLabel(top_row, text=initial, width=30, height=30, corner_radius=6, fg_color="#1976d2", text_color="white", font=("Segoe UI", 10, "bold")).pack(side="left")
        
        name_col = ctk.CTkFrame(top_row, fg_color="transparent")
        name_col.pack(side="left", fill="x", expand=True, padx=(8, 0))

        ctk.CTkLabel(name_col, text=row.sender_name, fg_color="#ffffff", text_color="#000000", font=("Calibri", 13, "bold"), anchor="w", height=16).pack(fill="x")
        ctk.CTkLabel(name_col, text=f"to {row.recipient_name}", fg_color="#ffffff", text_color="#5a5f68", font=("Calibri", 11), anchor="w", height=14).pack(fill="x")

        #message preview
        msg_text = row.message if len(row.message) <= 90 else row.message[:90] + "..."
        ctk.CTkLabel(card, text=msg_text, fg_color="#ffffff", text_color="#000000", wraplength=330, font=("Calibri", 12), anchor="w", justify="left").pack(fill="x", padx=8, pady=(3, 4))

        display_date = (row.created_at.strftime("%b %d, %Y • %I:%M %p") if hasattr(row.created_at, "strftime") else str(row.created_at))

        ctk.CTkLabel(card, text=display_date, fg_color="#ffffff", text_color="#5a5f68", font=("Calibri", 12), anchor="w", height=16).pack(fill="x", padx=8, pady=(0, 5))

        btn_frame = ctk.CTkFrame(card, fg_color="#ffffff", height=26)
        btn_frame.pack(fill="x", padx=8, pady=(0, 6))
        btn_frame.pack_propagate(False)

        ctk.CTkButton(btn_frame, text="Open", command=self.open_full_inbox, fg_color="#ffffff", border_width=2, border_color="#1976d2", text_color="#1976d2", hover_color="#e8f0fe", corner_radius=4, width=65, height=24, font=("Segoe UI", 11)).pack(side="left")
    
    
    def open_full_inbox(self):
        if self.parent and hasattr(self.parent, "show_inbox"):
            self.parent.show_inbox()
        self.withdraw()

    def resolve_notification(self, message_id):
        cursor = self.conn.cursor()
        try:
            root_id = self._find_root_id(cursor, message_id)
            thread_ids = self._get_thread_ids(cursor, root_id)
            placeholders = ",".join("?" for _ in thread_ids)
            cursor.execute(
                f"UPDATE Messages SET status='Resolved' WHERE id IN ({placeholders})",
                thread_ids
            )
            self.conn.commit()
        finally:
            cursor.close()

        self.load_notifications()
        if self.parent and hasattr(self.parent, "refresh_notification_badge"):
            self.parent.refresh_notification_badge()

    def _find_root_id(self, cursor, message_id):
        cursor.execute("SELECT parent_message_id FROM Messages WHERE id = ?", (message_id,))
        row = cursor.fetchone()
        if row and row.parent_message_id:
            return self._find_root_id(cursor, row.parent_message_id)
        return message_id

    def _get_thread_ids(self, cursor, message_id):
        ids = [message_id]
        cursor.execute("SELECT id FROM Messages WHERE parent_message_id = ?", (message_id,))
        children = [r.id for r in cursor.fetchall()]
        for cid in children:
            ids += self._get_thread_ids(cursor, cid)
        return ids



class TabbedForm(tk.Tk):
    def __init__(self, user):
        super().__init__()
        from AppLauncher import APP_VERSION  # Import the version
        self.title(f"Fund Monitoring System v {APP_VERSION}")
        self.dark_mode = self.load_dark_mode()
        self.dark_mode_var = tk.BooleanVar(value=self.dark_mode)
        self.configure(bg="#2c3e50" if self.dark_mode else "#ecf0f1")
        self.state("zoomed")
        self.default_size = (1060, 650)
        self.minsize(*self.default_size)
        self.bind("<Configure>", self.on_configure)

        self.conn = get_connection()

        session.current_user = user
        session.user_data = user
        session.user_office = user.get("office", "N/A")
        session.user_role = user.get("role") or user.get("user_type") or "User"
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.user = user
        self.user_name = user.get("name", "User")
        self.user_type = user.get("user_type", "User")

        self.setup_styles()
        self.apply_dark_mode_styles()
        self.build_top_bar()
        self.build_marquee()
        self.build_tabs()
        # self.inactivity = InactivityTimer(self, 15*60*1000, self.auto_logout)
        self.inactivty = InactivityTimer(self, 15*60*1000, self.auto_logout)
        self.heartbeat()
        self.refresh_notification_badge()


    def load_dark_mode(self):
        config = configparser.ConfigParser()
        if os.path.exists("settings.ini"):
            config.read("settings.ini")
            return config.getboolean("theme", "dark_mode", fallback=False)
        return False

    def save_dark_mode(self):
        config = configparser.ConfigParser()
        config["theme"] = {"dark_mode": str(self.dark_mode)}
        with open("settings.ini", "w") as f:
            config.write(f)

    # def auto_logout(self):
    #     messagebox.showinfo("Logged Out", "Session expired due to inactivity.")
    #     self.logout()
    
    
    def auto_logout(self):
        messagebox.showinfo("Logged Out", "Session expired due to inactivity.")
        self.logout(auto=True)

    def apply_dark_mode_styles(self):
        bg = "#2c3e50" if self.dark_mode else "#ecf0f1"
        fg = "#ecf0f1" if self.dark_mode else "#2c3e50"

        self.configure(bg=bg)

        style = ttk.Style()
        if self.dark_mode:
            style.configure("TNotebook", background="#2c3e50")
            style.configure("TNotebook.Tab", background="#34495e", foreground="white")
            style.map("TNotebook.Tab", background=[("selected", "#1abc9c")])
            style.configure("Treeview", background="#34495e", foreground="white", fieldbackground="#34495e")
            style.configure("Treeview.Heading", background="#2c3e50", foreground="white")
            style.map("Treeview",
                      background=[('selected', '#b39ddb')],
                      foreground=[('selected', 'white')])
        else:
            style.configure("TNotebook", background="#ecf0f1")
            style.configure("TNotebook.Tab", background="#bdc3c7", foreground="#2c3e50")
            style.map("TNotebook.Tab", background=[("selected", "#ffffff")])
            style.configure("Treeview", background="#f9f9f9", foreground="#333333", fieldbackground="#f9f9f9")
            style.configure("Treeview.Heading", background="#34495e", foreground="white")

    def toggle_dark_mode(self):
        self.dark_mode = self.dark_mode_var.get()
        self.save_dark_mode()

        bg = "#2c3e50" if self.dark_mode else "#ecf0f1"
        fg = "#ecf0f1" if self.dark_mode else "#2c3e50"

        self.configure(bg=bg)
        self.title_label.configure(bg=bg, fg=fg)

        style = ttk.Style()
        if self.dark_mode:
            style.configure("TNotebook", background="#2c3e50")
            style.configure("TNotebook.Tab", background="#34495e", foreground="white")
            style.map("TNotebook.Tab", background=[("selected", "#1abc9c")])
            style.configure("Treeview", background="#34495e", foreground="white", fieldbackground="#34495e")
            style.configure("Treeview.Heading", background="#2c3e50", foreground="white")
        else:
            style.configure("TNotebook", background="#ecf0f1")
            style.configure("TNotebook.Tab", background="#bdc3c7", foreground="#2c3e50")
            style.map("TNotebook.Tab", background=[("selected", "#ffffff")])
            style.configure("Treeview", background="#f9f9f9", foreground="#333333", fieldbackground="#f9f9f9")
            style.configure("Treeview.Heading", background="#34495e", foreground="white")

        for widget in self.winfo_children():
            if isinstance(widget, ttk.Notebook):
                widget.destroy()
        self.build_tabs()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("default")

        # Button Styles
        style.configure("Green.TButton",
                        background="#2e8b57", 
                        foreground="white",
                        padding=6,
                        font=("Segoe UI", 10, "bold"),
                        borderwidth=0)
        style.map("Green.TButton",
                  background=[("active", "#3cb371")],
                  relief=[("pressed", "flat")])

        style.configure("Red.TButton",
                        background="#a94442",  # Less harsh red
                        foreground="white",
                        padding=6,
                        font=("Segoe UI", 10, "bold"),
                        borderwidth=0)
        style.map("Red.TButton",
                  background=[("active", "#d9534f")],
                  relief=[("pressed", "flat")])

        # Treeview Base
        style.configure("Treeview",
                        background="#f9f9f9",  # Off-white for less glare
                        foreground="#333333",  # Softer text
                        rowheight=28,
                        fieldbackground="#f9f9f9",
                        font=("Segoe UI", 9),
                        borderwidth=0)

        # Treeview Header
        style.configure("Treeview.Heading",
                        background="#34495e",  # Dark slate blue
                        foreground="white",
                        font=('Segoe UI Semibold', 10),
                        relief="flat")
        style.map("Treeview.Heading",
                  background=[('active', '#3c5d7c')])

        # Treeview Selected Row
        style.map("Treeview",
                  background=[('selected', '#d6eaf8')],
                  foreground=[('selected', '#000000')])

        style.configure("TNotebook",
                        background="#ecf0f1",  # match main bg
                        tabmargins=[5, 5, 5, 0])

        style.configure("TNotebook.Tab",
                        background="#bdc3c7",   # soft gray
                        foreground="#2c3e50",
                        padding=[10, 5],
                        font=('Segoe UI', 10, 'bold'))

        style.map("TNotebook.Tab",
                  background=[("selected", "#ffffff")],
                  foreground=[("selected", "#2c3e50")])
        

    def on_configure(self, event):
        # Handle only when switching from maximized to normal
        if self.state() == "normal" and not hasattr(self, "_restored"):
            default_w, default_h = self.default_size
            self.geometry(f"{default_w}x{default_h}")
            self.center_window(default_w, default_h)
            self._restored = True  # mark so it only applies once

    def center_window(self, width, height):
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = int((screen_width / 2) - (width / 2))
        y = int((screen_height / 2) - (height / 2))
        self.geometry(f"{width}x{height}+{x}+{y}")


    def build_top_bar(self):
        top_bar = tk.Frame(self, bg="#2c3e50", height=40)
        top_bar.pack(fill="x", side="top")

        self.title_label = tk.Label(top_bar,
            text="National Museum of the Philippines - Fund Monitoring System",
            fg="white", bg="#2c3e50",
            font=("Segoe UI", 15, "bold")
        )
        self.title_label.pack(side="left", padx=10, pady=5)

        menu_button = tk.Menubutton(
            top_bar,
            text=self.user_name + "  ▾",
            bg="#2c3e50", fg="white",
            font=("Segoe UI", 12, "bold"), relief="flat",
            activebackground="#34495e", activeforeground="white",
            bd=0, padx=12, pady=6,
            highlightthickness=1,
            highlightbackground="#3d566e",
            highlightcolor="#3498db"
        )
        #Tooltip(menu_button, "Click to access options: Toggle Dark Mode, View Active Users, etc.")

        menu = tk.Menu(
            menu_button, tearoff=0,
            bg="white", fg="#2c3e50",
            font=("Segoe UI", 13),
            activebackground="#3498db", activeforeground="white",
            bd=0, relief="flat"
        )
        menu.add_checkbutton(label="🌙 Dark Mode", onvalue=True, offvalue=False,
                            variable=self.dark_mode_var, command=self.toggle_dark_mode)

        menu.add_command(
            label="👥 View Active Users",
            command=lambda: show_active_users_window(parent=self, dark_mode=self.dark_mode)
        )

        # ADD THIS NEW MENU ITEM FOR FACE REGISTRATION
        ##menu.add_command(label="Register/Change Face Log In", command=lambda: FaceRegistrationForm(master=self))
        menu.add_command(label="🔄 Refresh", command=self.refresh_tabs)
        menu.add_separator()
        menu.add_command(label="✉ Support Inbox", command=self.show_inbox)
        menu.add_separator()
        menu.add_command(label="🔒 Change Password", command=self.change_password)
        menu.add_command(label=" 🚪 Logout", command=self.logout)
        
        self.user_menu_open = False

        def toggle_user_menu(event=None):

            if self.user_menu_open:
                # CLOSE MENU
                menu.unpost()
                self.user_menu_open = False

            else:
                # OPEN MENU
                x = menu_button.winfo_rootx()
                y = menu_button.winfo_rooty() + menu_button.winfo_height()

                menu.post(x, y)

                self.user_menu_open = True

        # Don't use the default Menubutton menu behavior
        menu_button.config(menu="")

        # Use our own toggle
        menu_button.bind("<Button-1>", toggle_user_menu)

        menu_button.pack(side="right", padx=10, pady=5)

        menu_button["menu"] = menu
        menu_button.pack(side="right", padx=10, pady=5)
        

        notif_frame = tk.Frame(top_bar, bg="#2c3e50")
        notif_frame.pack(side="right", padx=(0,8), pady=5)
        
        self.notif_bell = tk.Label(
            notif_frame,
            text="🔔",
            bg="#2c3e50", fg="white",
            font=("Segoe UI Emoji", 15),
            cursor="hand2"
        )
        self.notif_bell.pack(side="left")
        Tooltip(self.notif_bell, "Notifications")
        self.notif_bell.bind("<Enter>", lambda e: self.notif_bell.config(bg="#3d566e"), add="+")
        self.notif_bell.bind("<Leave>", lambda e: self.notif_bell.config(bg="#2c3e50"), add="+")
        self.notif_bell.bind("<Button-1>", lambda e: self.show_notification_panel())
        self.bind_all("<Button-1>", self._on_global_click, add="+")
        
        self.notif_badge = tk.Label(
            notif_frame,
            text="",
            bg="#e74c3c", fg="white",
            font=("Segoe UI", 7, "bold"),
            width=2
        )
        
        # Start the color-changing animation
        self.color_index = 0
        self.title_colors = ["#ecf0f1", "#f1c40f", "#1abc9c", "#e67e22", "#9b59b6"]
        self.animate_title_color()

    def animate_title_color(self):
        # Change the text color of the title label
        new_color = self.title_colors[self.color_index]
        self.title_label.config(fg=new_color)

        # Update index and loop
        self.color_index = (self.color_index + 1) % len(self.title_colors)
        self.after(2000, self.animate_title_color)  # Repeat every 3 seconds

    def build_marquee(self):
        bg_color = "#2c3e50" if self.dark_mode else "white"
        text_color = "#ecf0f1" if self.dark_mode else "#2980b9"

        marquee_frame = tk.Frame(self, bg=bg_color)
        marquee_frame.pack(fill="x")

        marquee_canvas = tk.Canvas(marquee_frame, height=20, bg=bg_color, highlightthickness=0)
        marquee_canvas.pack(fill="x")

        scroll_text = f"   Welcome 👋 , {self.user_name}! You are now logged in as {self.user_type}.   "
        text_id = marquee_canvas.create_text(
            400, 10,
            text=scroll_text,
            anchor="w",
            fill=text_color,
            font=("Segoe UI", 11, "bold")
        )

        # Adjust colors to match light/dark themes
        colors = (
            ["#f1c40f", "#1abc9c", "#3498db", "#9b59b6", "#e67e22", "#e74c3c"]
            if not self.dark_mode else
            ["#f39c12", "#2ecc71", "#3498db", "#9b59b6", "#1abc9c", "#ecf0f1"]
        )
        color_index = [0]

        def scroll():
            x1, y1, x2, y2 = marquee_canvas.bbox(text_id)
            if x2 < 0:
                marquee_canvas.coords(text_id, marquee_canvas.winfo_width(), 10)
            else:
                marquee_canvas.move(text_id, -3, 0)
            marquee_canvas.after(30, scroll)

        def change_color():
            marquee_canvas.itemconfig(text_id, fill=colors[color_index[0]])
            color_index[0] = (color_index[0] + 1) % len(colors)
            marquee_canvas.after(300, change_color)

        scroll()
        change_color()
     
     
#ORIG     
    # def build_tabs(self):
    #     user = session.user_data
    #     tab_permissions = {
    #         "User_Management": user.get("User_Management", "no"),
    #         "Data_Lists": user.get("Data_Lists", "no"),
    #         "Fund_Monitoring": user.get("Fund_Monitoring", "no"),
    #         "Budget_Staff_Interface": user.get("Budget_Staff_Interface", "no"),
    #         "Accounting_Staff_Interface": user.get("Accounting_Staff_Interface", "no"),
    #         "Client_User_Interface": user.get("Client_User_Interface", "no"),
    #         "About_Us": user.get("About_Us", "no"),
    #     }
    #     normalized = {k: str(v).strip().lower() for k, v in tab_permissions.items()}

    #     notebook = ttk.Notebook(self)
    #     notebook.pack(fill='both', expand=True)

    #     if normalized.get("Fund_Monitoring") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="📊 Dashboard")
    #         DashboardForm(tab, get_connection(), dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("User_Management") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="👥 User Management")
    #         UserManagementForm(tab, dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("Data_Lists") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="📄 Data Lists")
    #         DataLists(tab, dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("Budget_Staff_Interface") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="🗂 Budget UI")
    #         BudgetForm(tab, get_connection(), dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("Accounting_Staff_Interface") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="📊 Disbursement UI")
    #         DisbursementForm(tab, get_connection, dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("Client_User_Interface") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="📁 Client UI")
    #         ClientForm(tab, get_connection(), dark_mode=self.dark_mode).pack(fill='both', expand=True)


    #     if normalized.get("About_Us") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="ℹ️ About Us")
    #         AboutUsApp(tab, user, dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     show_messages_tab = True
    #     if show_messages_tab:
    #         tab = ttk.Frame(notebook)

    #         # Determine insert index for Messages tab
    #         about_index = notebook.index("end") if normalized.get("About_Us") not in ("yes", "true", "1") else notebook.index("end") - 1
            
    #         # Insert tab normally
    #         notebook.insert(about_index, tab, text="💬 Messages")
    #         self.messages_tab_index = about_index  # store index for updates

    #         try:
    #             conn_for_messages = get_connection()
    #         except Exception as e:
    #             tk.Label(tab, text=f"Failed to open messaging (DB error): {e}").pack(fill='both', expand=True)
    #         else:
    #             from messaging_app import MessagingFrame

    #             # Retrieve logged-in user info from session
    #             user_id = session.user_data.get("id") if session.user_data else None  # <-- numeric ID!
    #             username = session.user_data.get("username") if session.user_data else None
    #             role = session.user_data.get("role") if session.user_data else None
    #             full_name = session.user_data.get("full_name") if session.user_data else None

    #             # Ensure user_id is int
    #             if user_id is not None:
    #                 user_id = int(user_id)

    #             # Initialize MessagingFrame
    #             msg_frame = MessagingFrame(
    #                 tab,
    #                 conn=conn_for_messages,
    #                 username=username,
    #                 role=role,
    #                 full_name=full_name
    #             )
    #             msg_frame.pack(fill="both", expand=True)

    #             # 🔔 Function to refresh unread count
    #             import winsound
    #             from winotify import Notification, audio

    #             previous_unread_count = [0]
    #             last_sender = [None]

    #             def update_unread_count():
    #                 try:
    #                     if user_id is None:
    #                         return

    #                     cursor = conn_for_messages.cursor()
    #                     # ✅ Use only tables you already have (AppMessages, AppChatMembers)
    #                     # This version does not depend on AppUsers or Chats
    #                     cursor.execute("""
    #                         SELECT 
    #                             COUNT(*) AS unread_count,
    #                             MAX(CASE WHEN m.status IS NULL OR m.status <> 'read' THEN m.sender_id END) AS last_sender_id,
    #                             MAX(m.chat_id) AS last_chat_id
    #                         FROM AppMessages m
    #                         JOIN AppChatMembers cm ON m.chat_id = cm.chat_id
    #                         WHERE cm.user_id = ?
    #                         AND m.sender_id <> ?
    #                         AND (m.status IS NULL OR m.status <> 'read')
    #                     """, (user_id, user_id))
    #                     row = cursor.fetchone()
    #                     count = row[0] if row else 0
    #                     sender_id = row[1]
    #                     chat_id = row[2]

    #                     # 🧭 Update tab label
    #                     tab_label = f"💬 Messages ({count})" if count > 0 else "💬 Messages"
    #                     notebook.tab(self.messages_tab_index, text=tab_label)

    #                     # --- Determine sender name and chat name (optional lookup) ---
    #                     sender_name = None
    #                     chat_name = None
    #                     if sender_id:
    #                         try:
    #                             cursor.execute("SELECT name FROM dbo.Users WHERE id = ?", (sender_id,))
    #                             sr = cursor.fetchone()
    #                             sender_name = sr[0] if sr else "Someone"
    #                         except:
    #                             sender_name = "Someone"

    #                     # Check if chat is group or individual
    #                     if chat_id:
    #                         try:
    #                             cursor.execute("SELECT is_group, chat_name FROM dbo.Chats WHERE chat_id = ?", (chat_id,))
    #                             cr = cursor.fetchone()
    #                             if cr:
    #                                 is_group, chat_name = cr
    #                                 if is_group and chat_name:
    #                                     chat_name = chat_name.strip()
    #                         except:
    #                             chat_name = None

    #                     # 🔔 Show notification if new unread messages
    #                     if count > previous_unread_count[0]:
    #                         if chat_name:
    #                             title = f"{sender_name or 'Someone'} sent a message in {chat_name}"
    #                         else:
    #                             title = f"{sender_name or 'Someone'} sent you a message"

    #                         msg = f"You have {count} unread message(s)."
    #                         toast = Notification(
    #                             app_id="Fund Monitoring System",
    #                             title=title,
    #                             msg=msg,
    #                             duration="short"
    #                         )
    #                         toast.set_audio(audio.IM, loop=False)
    #                         toast.show()

    #                         # Play distinct system sound
    #                         winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)

    #                     previous_unread_count[0] = count
    #                     last_sender[0] = sender_name

    #                 except Exception as e:
    #                     print("Failed to fetch unread messages:", e)

    #                 finally:
    #                     cursor.close()
    #                     tab.after(10000, update_unread_count)

    #             # Start the loop
    #             update_unread_count()

    #             # Optional: refresh immediately when user clicks the tab
    #             notebook.bind("<<NotebookTabChanged>>", lambda e: update_unread_count())

        
            

    # def build_tabs(self):
    #     user = session.user_data
    #     tab_permissions = {
    #         "User_Management": user.get("User_Management", "no"),
    #         "Data_Lists": user.get("Data_Lists", "no"),
    #         "Fund_Monitoring": user.get("Fund_Monitoring", "no"),
    #         "Budget_Staff_Interface": user.get("Budget_Staff_Interface", "no"),
    #         "Accounting_Staff_Interface": user.get("Accounting_Staff_Interface", "no"),
    #         "Client_User_Interface": user.get("Client_User_Interface", "no"),
    #         "About_Us": user.get("About_Us", "no"),
    #     }
    #     normalized = {k: str(v).strip().lower() for k, v in tab_permissions.items()}

    #     notebook = ttk.Notebook(self)
    #     notebook.pack(fill='both', expand=True)

    #     if normalized.get("Fund_Monitoring") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="📊 Dashboard")
    #         DashboardForm(tab, get_connection(), dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("User_Management") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="👥 User Management")
    #         UserManagementForm(tab, dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("Data_Lists") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="📄 Data Lists")
    #         DataLists(tab, dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("Budget_Staff_Interface") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="🗂 Budget UI")
    #         BudgetForm(tab, get_connection(), dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("Accounting_Staff_Interface") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="📊 Disbursement UI")
    #         DisbursementForm(tab, get_connection, dark_mode=self.dark_mode).pack(fill='both', expand=True)

    #     if normalized.get("Client_User_Interface") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="📁 Client UI")
    #         ClientForm(tab, get_connection(), dark_mode=self.dark_mode).pack(fill='both', expand=True)


    #     if normalized.get("About_Us") in ("yes", "true", "1"):
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="ℹ️ About Us")
    #         AboutUsApp(tab, user, dark_mode=self.dark_mode).pack(fill='both', expand=True)
            
    #         #get based user_type in users table to access   
    #     user_type = (session.user_data.get("user_type" or "").strip().lower())
    #     if user_type == "super admin":
    #         tab = ttk.Frame(notebook)
    #         notebook.add(tab, text="Admin")
            
    #         RoleManagementView(tab).pack(fill="both", expand=True)

    #     show_messages_tab = True
    #     if show_messages_tab:
    #         tab = ttk.Frame(notebook)

    #         # Determine insert index for Messages tab
    #         about_index = notebook.index("end") if normalized.get("About_Us") not in ("yes", "true", "1") else notebook.index("end") - 1
            
    #         # Insert tab normally
    #         notebook.insert(about_index, tab, text="💬 Messages")
    #         self.messages_tab_index = about_index  # store index for updates

    #         try:
    #             conn_for_messages = get_connection()
    #         except Exception as e:
    #             tk.Label(tab, text=f"Failed to open messaging (DB error): {e}").pack(fill='both', expand=True)
    #         else:
    #             from messaging_app import MessagingFrame

    #             # Retrieve logged-in user info from session
    #             user_id = session.user_data.get("id") if session.user_data else None  # <-- numeric ID!
    #             username = session.user_data.get("username") if session.user_data else None
    #             role = session.user_data.get("role") if session.user_data else None
    #             full_name = session.user_data.get("full_name") if session.user_data else None

    #             # Ensure user_id is int
    #             if user_id is not None:
    #                 user_id = int(user_id)

    #             # Initialize MessagingFrame
    #             msg_frame = MessagingFrame(
    #                 tab,
    #                 conn=conn_for_messages,
    #                 username=username,
    #                 role=role,
    #                 full_name=full_name
    #             )
    #             msg_frame.pack(fill="both", expand=True)

    #             # 🔔 Function to refresh unread count
    #             import winsound
    #             from winotify import Notification, audio

    #             previous_unread_count = [0]
    #             last_sender = [None]

    #             def update_unread_count():
    #                 try:
    #                     if user_id is None:
    #                         return

    #                     cursor = conn_for_messages.cursor()
    #                     # ✅ Use only tables you already have (AppMessages, AppChatMembers)
    #                     # This version does not depend on AppUsers or Chats
    #                     cursor.execute("""
    #                         SELECT 
    #                             COUNT(*) AS unread_count,
    #                             MAX(CASE WHEN m.status IS NULL OR m.status <> 'read' THEN m.sender_id END) AS last_sender_id,
    #                             MAX(m.chat_id) AS last_chat_id
    #                         FROM AppMessages m
    #                         JOIN AppChatMembers cm ON m.chat_id = cm.chat_id
    #                         WHERE cm.user_id = ?
    #                           AND m.sender_id <> ?
    #                           AND (m.status IS NULL OR m.status <> 'read')
    #                     """, (user_id, user_id))
    #                     row = cursor.fetchone()
    #                     count = row[0] if row else 0
    #                     sender_id = row[1]
    #                     chat_id = row[2]

    #                     # 🧭 Update tab label
    #                     tab_label = f"💬 Messages ({count})" if count > 0 else "💬 Messages"
    #                     notebook.tab(self.messages_tab_index, text=tab_label)

    #                     # --- Determine sender name and chat name (optional lookup) ---
    #                     sender_name = None
    #                     chat_name = None
    #                     if sender_id:
    #                         try:
    #                             cursor.execute("SELECT name FROM dbo.Users WHERE id = ?", (sender_id,))
    #                             sr = cursor.fetchone()
    #                             sender_name = sr[0] if sr else "Someone"
    #                         except:
    #                             sender_name = "Someone"

    #                     # Check if chat is group or individual
    #                     if chat_id:
    #                         try:
    #                             cursor.execute("SELECT is_group, chat_name FROM dbo.Chats WHERE chat_id = ?", (chat_id,))
    #                             cr = cursor.fetchone()
    #                             if cr:
    #                                 is_group, chat_name = cr
    #                                 if is_group and chat_name:
    #                                     chat_name = chat_name.strip()
    #                         except:
    #                             chat_name = None

    #                     # 🔔 Show notification if new unread messages
    #                     if count > previous_unread_count[0]:
    #                         if chat_name:
    #                             title = f"{sender_name or 'Someone'} sent a message in {chat_name}"
    #                         else:
    #                             title = f"{sender_name or 'Someone'} sent you a message"

    #                         msg = f"You have {count} unread message(s)."
    #                         toast = Notification(
    #                             app_id="Fund Monitoring System",
    #                             title=title,
    #                             msg=msg,
    #                             duration="short"
    #                         )
    #                         toast.set_audio(audio.IM, loop=False)
    #                         toast.show()

    #                         # Play distinct system sound
    #                         winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)

    #                     previous_unread_count[0] = count
    #                     last_sender[0] = sender_name

    #                 except Exception as e:
    #                     print("Failed to fetch unread messages:", e)

    #                 finally:
    #                     cursor.close()
    #                     tab.after(10000, update_unread_count)

    #             # Start the loop
    #             update_unread_count()

    #             # Optional: refresh immediately when user clicks the tab
    #             notebook.bind("<<NotebookTabChanged>>", lambda e: update_unread_count())
    

#LOADING ONLY NO THREAD
    def build_tabs(self):
        user = session.user_data
        self.load_locks = {}
        self.thread_pool = {}

        tab_permissions = {
            "User_Management": user.get("User_Management", "no"),
            "Data_Lists": user.get("Data_Lists", "no"),
            "Fund_Monitoring": user.get("Fund_Monitoring", "no"),
            "Budget_Staff_Interface": user.get("Budget_Staff_Interface", "no"),
            "Accounting_Staff_Interface": user.get("Accounting_Staff_Interface", "no"),
            "Client_User_Interface": user.get("Client_User_Interface", "no"),
            "About_Us": user.get("About_Us", "no"),
            "Allotment_List": user.get("Allotment_List", "no")
        }

        normalized = {k: str(v).strip().lower() for k, v in tab_permissions.items()}

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill='both', expand=True)

        self.tabs = {}
        self.loaded = {}

        def add_tab(name):
            tab = ttk.Frame(self.notebook)
            self.notebook.add(tab, text=name)

            lbl = tk.Label(tab, text="Loading Please wait...", font=("Segoe UI", 15, "bold"), fg="#000000")
            #lbl.pack(expand=True)
            lbl.place(relx=0.5, rely=0.5, anchor="center")
            
            
            self.tabs[name] = tab
            self.loaded[name] = False
            self.load_locks[name] = False
            return tab

        if normalized.get("Fund_Monitoring") in ("yes", "true", "1"):
            add_tab("📊 Dashboard")

        if normalized.get("User_Management") in ("yes", "true", "1"):
            add_tab("👥 User Management")

        if normalized.get("Data_Lists") in ("yes", "true", "1"):
            add_tab("📄 Data Lists")

        if normalized.get("Budget_Staff_Interface") in ("yes", "true", "1"):
            add_tab("🗂 Budget UI")

        if normalized.get("Accounting_Staff_Interface") in ("yes", "true", "1"):
            add_tab("📊 Disbursement UI")

        if normalized.get("Client_User_Interface") in ("yes", "true", "1"):
            add_tab("📁 Client UI")
            
        if normalized.get("Allotment_List") in ("yes", "true", "1"):
            add_tab("📋 Division Allotments")

        add_tab("💬 Messages")
        
        if normalized.get("About_Us") in ("yes", "true", "1"):
            add_tab("ℹ️ About Us")
        

        user_type = (session.user_data.get("user_type") or "").strip().lower()
        if user_type == "super admin":
            add_tab("Admin")

        def load_tab(name, loader):
            if self.loaded[name] or self.load_locks[name]:
                return

            self.load_locks[name] = True

            def process():
                conn = None
                try:
                    conn = get_connection()
                    result = loader(conn)

                    def render():
                        try:
                            if self.winfo_exists():
                                tab = self.tabs[name]

                                for w in tab.winfo_children():
                                    w.destroy()

                                result(tab)
                                self.loaded[name] = True
                        except Exception as e:
                            import traceback
                            traceback.print_exc()
                            print(f"[{name}] Render error: {e}")
                        finally:
                            self.load_locks[name] = False

                    self.after(0, render)

                except Exception as e:
                    print(f"[{name}] Loader error: {e}")
                    self.load_locks[name] = False
                    if conn:
                        try:
                            conn.close()
                        except:
                            pass
                finally:
                    if conn and self.loaded[name]:
                        try:
                            conn.close()
                        except:
                            pass

            # self.after(10, process)
            self.update_idletasks()
            self.after(100, process)
            # def process = worker
            # thread = threading.Thread(target=worker, daemon=True)
            # self.thread_pool[name] = thread
            # thread.start()

        def dashboard_loader(conn):
            return lambda tab: DashboardForm(tab, conn, dark_mode=self.dark_mode).pack(fill='both', expand=True)

        def user_loader(conn):
            return lambda tab: UserManagementForm(tab, dark_mode=self.dark_mode).pack(fill='both', expand=True)

        def data_loader(conn):
            return lambda tab: DataLists(tab, dark_mode=self.dark_mode).pack(fill='both', expand=True)

        def budget_loader(conn):
            return lambda tab: BudgetForm(tab, conn, dark_mode=self.dark_mode).pack(fill='both', expand=True)

        def disbursement_loader(conn):
            return lambda tab: DisbursementForm(tab, conn, dark_mode=self.dark_mode).pack(fill='both', expand=True)
        
        def allotment_list_loader(conn):
            return lambda tab: AllotmentListForm(tab).pack(fill="both", expand=True)
            
        def client_loader(conn):
            return lambda tab: ClientForm(tab, conn, dark_mode=self.dark_mode).pack(fill='both', expand=True)

        def about_loader(conn):
            return lambda tab: AboutUsApp(tab, user, dark_mode=self.dark_mode).pack(fill='both', expand=True)

        def admin_loader(conn):
            return lambda tab: RoleManagementView(tab).pack(fill="both", expand=True)

        def messages_loader(conn):
            return lambda tab: MessagingFrame(tab, conn=conn, username=session.user_data.get("username"), role=session.user_data.get("role"), full_name=session.user_data.get("full_name")).pack(fill="both", expand=True)
        
        # def on_tab_change(event):
        #     tab_name = event.widget.tab(event.widget.select(), "text")

        #     loaders = {
        #         "📊 Dashboard": dashboard_loader,
        #         "👥 User Management": user_loader,
        #         "📄 Data Lists": data_loader,
        #         "🗂 Budget UI": budget_loader,
        #         "📊 Disbursement UI": disbursement_loader,
        #         "📁 Client UI": client_loader,
        #         "💬 Messages": messages_loader,      
        #         "ℹ️ About Us": about_loader,
        #         "Admin": admin_loader,
        #     }

        #     loader = loaders.get(tab_name)
        #     if loader:
        #         load_tab(tab_name, loader)

        # self.notebook.bind("<<NotebookTabChanged>>", on_tab_change)
        
        
        loaders = {
                "📊 Dashboard": dashboard_loader,
                "👥 User Management": user_loader,
                "📄 Data Lists": data_loader,
                "🗂 Budget UI": budget_loader,
                "📊 Disbursement UI": disbursement_loader,
                "📁 Client UI": client_loader,
                "📋 Division Allotments": allotment_list_loader, 
                "💬 Messages": messages_loader,     
                "ℹ️ About Us": about_loader,
                "Admin": admin_loader
            }

        def on_tab_change(event):
            tab_name = event.widget.tab(event.widget.select(), "text")
            loader = loaders.get(tab_name)
            if loader:
                load_tab(tab_name, loader)

        self.notebook.bind("<<NotebookTabChanged>>", on_tab_change)

        if self.notebook.tabs():
            first_name = self.notebook.tab(self.notebook.select(), "text")
            first_loader = loaders.get(first_name)
            if first_loader:
                load_tab(first_name, first_loader)

    def show_inbox(self):
        if getattr(self, 'messages_window', None) is not None and self.messages_window.winfo_exists():
            self.messages_window.focus()
            return

        try:
            conn = get_connection()
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))
            return
        
        self.messages_window = MessagesWindow(
            gui_parent=self,          
            conn=conn,                
            current_user=session.user_data.get("user_id"),
            parent=self               
        )

        def on_close():
            self.messages_window.destroy()
            self.messages_window = None

        self.messages_window.protocol("WM_DELETE_WINDOW", on_close)

        self.messages_window.lift()
        self.messages_window.after(100, self.messages_window.lift)
        self.messages_window.focus_force()
        
    def _on_global_click(self, event):
        panel = getattr(self, 'notification_panel', None)
        if panel is None or not panel.winfo_exists():
            return
        if event.widget == self.notif_bell:
            return  
        try:
            px, py = panel.winfo_rootx(), panel.winfo_rooty()
            pw, ph = panel.winfo_width(), panel.winfo_height()
            if px <= event.x_root <= px + pw and py <= event.y_root <= py + ph:
                return
        except tk.TclError:
            return
        panel.destroy()
        
        
    def show_notification_panel(self):
        if getattr(self, 'notification_panel', None) is not None and self.notification_panel.winfo_exists():
            self.notification_panel.destroy()
            self.notification_panel = None
            return

        try:
            conn = get_connection()
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))
            return

        self.notification_panel = NotificationPanel(
            gui_parent=self,
            conn=conn,
            current_user=session.user_data.get("user_id"),
            parent=self,
            anchor_widget=self.notif_bell
        )

        def on_close():
            self.notification_panel = None

        self.notification_panel.bind("<Destroy>", lambda e: on_close())



    def change_password(self):
        def submit():
            current_pw = current_entry.get()
            new_pw = new_entry.get()
            confirm_pw = confirm_entry.get()
            

            if not (current_pw and new_pw and confirm_pw):
                messagebox.showwarning("Incomplete", "All fields are required.", parent=popup)
                return
            if new_pw != confirm_pw:
                messagebox.showerror("Mismatch", "New password and confirm password do not match.", parent=popup)
                return
            
        
            try:
                # conn = get_connection()
                # cursor = conn.cursor()
                cursor = self.conn.cursor()
                user_id = session.current_user.get("user_id")

                # ✅ Check if current password matches the stored (plaintext) password
                cursor.execute("SELECT password FROM dbo.users WHERE user_id = ?", (user_id,))
                row = cursor.fetchone()
            
                # if not row or row[0] != current_pw:
                #     messagebox.showerror("Error", "Current password is incorrect.", parent=popup)
                #     return
                
                
                #ORIG
                # stored_hash = row[0]
                
                # if not bcrypt.checkpw(current_pw.encode(), stored_hash.encode()):
                #    messagebox.showerror("Failed", "Current Password Incorrect")
                #    return 
                
                stored_hash = row[0] or ""

                if stored_hash.startswith(("$2a$", "$2b$", "$2y$")):
                    password_ok = bcrypt.checkpw(current_pw.encode(), stored_hash.encode())
                else:
                    password_ok = (current_pw == stored_hash)   # legacy plaintext

                if not password_ok:
                    messagebox.showerror("Failed", "Current Password Incorrect", parent=popup)
                    return
                
                new_hash = bcrypt.hashpw(new_pw.encode(), bcrypt.gensalt()).decode()

                # ✅ Update password directly (plaintext)
                cursor.execute("UPDATE dbo.users SET password = ? WHERE user_id = ?", (new_hash, user_id))
                self.conn.commit()
                messagebox.showinfo("Success", "Password changed successfully!", parent=popup)
                popup.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to change password:\n{str(e)}", parent=popup)

        popup = tk.Toplevel(self)
        popup.title("Change Password")
        popup.geometry("380x280")
        popup.configure(bg="#ecf0f1")
        popup.resizable(False, False)
        popup.grab_set()
        popup.bind("<Escape>", lambda e: popup.destroy())

        popup.update_idletasks()
        screen_width = popup.winfo_screenwidth()
        screen_height = popup.winfo_screenheight()
        x = (screen_width // 2) - (380 // 2)
        y = (screen_height // 2) - (280 // 2)
        popup.geometry(f"+{x}+{y}")

        frame = tk.Frame(popup, bg="#ecf0f1")
        frame.pack(fill="both", expand=True, padx=25, pady=20)

        def create_password_field(parent, label_text):
            tk.Label(parent, text=label_text, bg="#ecf0f1", anchor="w").pack(fill="x", pady=(0, 2))
            entry_frame = tk.Frame(parent, bg="#ecf0f1")
            entry_frame.pack(fill="x", pady=(0, 10))

            entry = tk.Entry(entry_frame, show="*")
            entry.pack(side="left", fill="x", expand=True)

            def toggle():
                entry.config(show="" if entry.cget("show") == "*" else "*")
                btn.config(text="👁️" if entry.cget("show") == "*" else "🙈")

            btn = tk.Button(entry_frame, text="👁️", width=3, command=toggle, bg="#ecf0f1", bd=0)
            btn.pack(side="right")

            return entry

        current_entry = create_password_field(frame, "Current Password:")
        new_entry = create_password_field(frame, "New Password:")
        confirm_entry = create_password_field(frame, "Confirm New Password:")

        button_frame = tk.Frame(frame, bg="#ecf0f1")
        button_frame.pack(fill="x", pady=(5, 0))

        ttk.Button(button_frame, text="✔ Confirm", style="Green.TButton", command=submit).pack(side="left", expand=True, fill="x", padx=(0, 5))
        ttk.Button(button_frame, text="✖ Cancel", style="Red.TButton", command=popup.destroy).pack(side="right", expand=True, fill="x", padx=(5, 0))

    
    # def refresh_tabs(self):
    #     try:
    #         notebook = None

    #         for widget in self.winfo_children():
    #             if isinstance(widget, ttk.Notebook):
    #                 notebook = widget
    #                 break

    #         if not notebook:
    #             return

    #         for tab in notebook.tabs():
    #             notebook.forget(tab)

    #         self.build_tabs()

    #     except Exception as e:
    #         print("Refresh failed:", e)
    
    def refresh_tabs(self):
        try:
            if hasattr(self, "notebook") and self.notebook.winfo_exists():
                self.notebook.destroy()

            self.tabs.clear()
            self.loaded.clear()
            self.load_locks.clear()

            self.build_tabs()

        except Exception as e:
            print("Refresh failed:", e)

           #orig 
    # def refresh_notification_badge(self):
    #     try:
    #         recipient_login = session.user_data.get("user_id") if session.user_data else None
    #         if recipient_login:
    #             cursor = self.conn.cursor()
    #             cursor.execute("""
    #                 SELECT COUNT(*) FROM Messages
    #                 WHERE recipient = ? AND status = 'Pending'
    #             """, (recipient_login,))
    #             count = cursor.fetchone()[0]
    #             cursor.close()
    #         else:
    #             count = 0
    #     except Exception as e:
    #         print("Notification badge refresh failed:", e)
    #         count = 0

    #     if count > 0:
    #         self.notif_badge.config(text=str(count) if count < 100 else "99+")
    #         self.notif_badge.place(relx=1.0, rely=-0.1, anchor="ne")
    #     else:
    #         self.notif_badge.place_forget()

    #     self.after(10000, self.refresh_notification_badge)

    #PRIVATE MESSAGES
    def refresh_notification_badge(self):
        try:
            recipient_login = session.user_data.get("user_id") if session.user_data else None
            if recipient_login:
                cursor = self.conn.cursor()
                cursor.execute("""
                    SELECT COUNT(*) FROM Messages
                    WHERE recipient = ? AND status = 'Pending'
                """, (recipient_login,))
                count = cursor.fetchone()[0]
                cursor.close()

                from messaging_app import get_user_id_by_username
                numeric_user_id = get_user_id_by_username(self.conn, recipient_login)
                if numeric_user_id:
                    cursor = self.conn.cursor()
                    cursor.execute("""
                        SELECT COUNT(DISTINCT m.chat_id) FROM AppMessages m
                        JOIN AppChatMembers cm ON m.chat_id = cm.chat_id
                        WHERE cm.user_id = ? AND m.sender_id <> ? AND m.status <> 'read'
                    """, (numeric_user_id, numeric_user_id))
                    count += cursor.fetchone()[0]
                    cursor.close()
            else:
                count = 0
        except Exception as e:
            print("Notification badge refresh failed:", e)
            count = 0

        if count > 0:
            self.notif_badge.config(text=str(count) if count < 100 else "99+")
            self.notif_badge.place(relx=1.0, rely=-0.1, anchor="ne")
        else:
            self.notif_badge.place_forget()

        self.after(10000, self.refresh_notification_badge)

    def heartbeat(self):
        try:
            user_id = session.current_user.get("user_id")
            if user_id:
                # conn = get_connection()
                # cursor = conn.cursor()
                cursor = self.conn.cursor()
                cursor.execute("""
                    UPDATE UserActivity
                    SET LastActive = GETDATE(), IsActive = 1
                    WHERE UserID = ?
                """, (user_id,))
                self.conn.commit()
        except Exception as e:
            print("Heartbeat failed:", e)

        # Run every 30 seconds
        self.after(30000, self.heartbeat)



    def mark_user_inactive(self, user_id):
        try:
            # conn = get_connection()
            # cursor = conn.cursor()
            cursor = self.conn.cursor()
            cursor.execute("""
                UPDATE UserActivity
                SET IsActive = 0, LastActive = GETDATE()
                WHERE UserID = ?
            """, (user_id,))
            self.conn.commit()
            self.conn.close()
        except Exception as e:
            print("Logout tracking failed:", e)

    # def logout(self):
    #     if messagebox.askyesno("Logout", "Are you sure you want to logout?", parent=self):
    #         current_user_id = session.current_user.get("user_id")
    #         self.mark_user_inactive(current_user_id)  # ✅ Mark as offline

    #         self.destroy()
    #         root = tk.Tk()
    #         root.withdraw()

    #         def relaunch_main(user):
    #             root.destroy()
    #             app = TabbedForm(user)
    #             app.mainloop()

    #         LoginForm(master=root, on_success=relaunch_main).mainloop()
    
    def logout(self, auto=False):
        # if auto or messagebox.askyesno("Logout", "Are you sure you want to logout?", parent=self):

            current_user_id = session.current_user.get("user_id")
            self.mark_user_inactive(current_user_id)

            self.destroy()
            root = tk.Tk()
            root.withdraw()

            def relaunch_main(user):
                root.destroy()
                is_cao = str(user.get("Chief_Administrative_Officer", "0")).strip().lower() in ("yes", "true", "1")

                if is_cao:
                    app = CaoWindow(user)
                else:
                    app = TabbedForm(user)
                app.mainloop()

            LoginForm(master=root, on_success=relaunch_main).mainloop()

    def on_close(self):
        try:
            user_id = session.current_user.get("user_id")
            if user_id:
                self.mark_user_inactive(user_id)  # ✅ FIXED
        except Exception as e:
            print("Failed to mark inactive on close:", e)
        finally:
            self.destroy()

    # --- Parent helper methods ---
    def get_parent_allotment_id(self, obligation_id):
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT allotment_id FROM Obligations WHERE id = ?", (obligation_id,))
            row = cursor.fetchone()
            return row.allotment_id if row else None
        finally:
            cursor.close()

    def get_parent_obligation_id(self, disbursement_id):
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT obligation_id FROM Disbursements WHERE id = ?", (disbursement_id,))
            row = cursor.fetchone()
            return row.obligation_id if row else None
        finally:
            cursor.close()


    def select_allotment(self, record_id, load_parents=False):
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM Allotments WHERE id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"Allotment {record_id} not found.")
                return

            # Safely populate widgets
            if hasattr(self, "allotment_name_entry"):
                self.allotment_name_entry.delete(0, tk.END)
                self.allotment_name_entry.insert(0, getattr(row, "project_description", ""))

            if hasattr(self, "allotment_amount_entry"):
                self.allotment_amount_entry.delete(0, tk.END)
                self.allotment_amount_entry.insert(0, getattr(row, "allotment_amount", 0))

            if hasattr(self, "allotment_date_entry"):
                self.allotment_date_entry.delete(0, tk.END)
                date_val = getattr(row, "date_created", None)
                self.allotment_date_entry.insert(0, date_val.strftime("%Y-%m-%d") if date_val else "")

        finally:
            cursor.close()


    def select_obligation(self, record_id, load_parents=False):
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM Obligations WHERE id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"Obligation {record_id} not found.")
                return

            # Safely populate widgets
            if hasattr(self, "obligation_name_entry"):
                self.obligation_name_entry.delete(0, tk.END)
                self.obligation_name_entry.insert(0, getattr(row, "particulars", ""))

            if hasattr(self, "obligation_amount_entry"):
                self.obligation_amount_entry.delete(0, tk.END)
                self.obligation_amount_entry.insert(0, getattr(row, "amount", 0))

            if hasattr(self, "obligation_date_entry"):
                self.obligation_date_entry.delete(0, tk.END)
                date_val = getattr(row, "date_created", None)
                self.obligation_date_entry.insert(0, date_val.strftime("%Y-%m-%d") if date_val else "")

            # Load parent allotment if requested
            if load_parents:
                parent_allot_id = getattr(row, "allotment_id", None)
                if parent_allot_id:
                    self.select_allotment(parent_allot_id)

        finally:
            cursor.close()


    def select_disbursement(self, record_id, load_parents=False):
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM Disbursements WHERE id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"Disbursement {record_id} not found.")
                return

            # Safely populate widgets
            if hasattr(self, "disbursement_name_entry"):
                self.disbursement_name_entry.delete(0, tk.END)
                self.disbursement_name_entry.insert(0, getattr(row, "particulars", ""))

            if hasattr(self, "disbursement_amount_entry"):
                self.disbursement_amount_entry.delete(0, tk.END)
                self.disbursement_amount_entry.insert(0, getattr(row, "amount", 0))

            if hasattr(self, "disbursement_date_entry"):
                self.disbursement_date_entry.delete(0, tk.END)
                date_val = getattr(row, "date_created", None)
                self.disbursement_date_entry.insert(0, date_val.strftime("%Y-%m-%d") if date_val else "")

            # Load parent obligation and allotment if requested
            if load_parents:
                parent_obli_id = getattr(row, "obligation_id", None)
                if parent_obli_id:
                    self.select_obligation(parent_obli_id, load_parents=True)

        finally:
            cursor.close()



def start_app():
    splash_root = tk.Tk()
    splash_root.overrideredirect(True)
    splash_root.configure(bg="white")

    width, height = 420, 300
    x = (splash_root.winfo_screenwidth() - width) // 2
    y = (splash_root.winfo_screenheight() - height) // 2
    splash_root.geometry(f"{width}x{height}+{x}+{y}")

    logo_label = tk.Label(splash_root, bg="white")
    logo_label.pack(pady=(20, 10))

    def load_logo():
        logo_path = resource_path(os.path.join("logo", "FMS.png"))
        if os.path.exists(logo_path):
            try:
                img = Image.open(logo_path).resize((180, 120))
                logo = ImageTk.PhotoImage(img)
                logo_label.config(image=logo)
                logo_label.image = logo
            except Exception as e:
                logo_label.config(text="[Error loading logo]", fg="red")
        else:
            logo_label.config(text="[LOGO HERE]", fg="gray", font=("Segoe UI", 12))

    tk.Label(splash_root, text="NMP Fund Monitoring System",
             font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack()
    tk.Label(splash_root, text="Loading, please wait...",
             font=("Segoe UI", 10), bg="white", fg="#7f8c8d").pack(pady=(5, 10))

    progress = ttk.Progressbar(splash_root, orient="horizontal", length=300, mode="determinate")
    progress.pack(pady=(10, 20))
    progress["maximum"] = 100

    def update_progress(i=0):
        if i <= 100:
            progress["value"] = i
            splash_root.after(15, lambda: update_progress(i + 1))
        else:
            splash_root.destroy()
            show_login()

    def show_login():
        root = tk.Tk()
        root.withdraw()

        def launch_main(user):
            for w in root.winfo_children():
                w.destroy()
            root.destroy()
            
            is_cao = str(user.get("Chief_Administrative_Officer", "0")).strip().lower() in ("yes", "true", "1")
            
            if is_cao:
                app = CaoWindow(user)
            else:
                app = TabbedForm(user)
            
            app.mainloop()

        login = LoginForm(master=root, on_success=launch_main)
        login.grab_set()
        root.mainloop()

    splash_root.after(0, load_logo)
    splash_root.after(0, lambda: update_progress(0))
    splash_root.mainloop()

if __name__ == "__main__":
    start_app()
