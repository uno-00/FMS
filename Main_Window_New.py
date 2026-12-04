# Main_Window.py (Merged: Classic features + Chrome-like tabs)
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
import inspect

# Import your real modules (assumed to exist in project)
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
import configparser
import os
import pyodbc

# --------------------------
# Utility: resource path for PyInstaller packaging
# --------------------------
def resource_path(relative_path):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

# --------------------------
# Database connection
# --------------------------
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
            server = "127.0.0.1,1433"
    except Exception:
        pass

    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
        #f"SERVER={server};DATABASE={database};Trusted_Connection=yes;"
        # "Network=DBMSSOCN;"
        # "Encrypt=no;"
        # "TrustServerCertificate=yes;"
        "Connection Timeout=3;"
    )

    return pyodbc.connect(conn_str)

# def get_connection():
#     config = configparser.ConfigParser()

#     if not os.path.exists("config.ini"):
#         raise FileNotFoundError("Missing config.ini")

#     config.read("config.ini")

#     server = config["database"]["server"]
#     database = config["database"]["database"]

#     conn_str = (
#         "DRIVER={ODBC Driver 17 for SQL Server};"
#         f"SERVER={server};"
#         f"DATABASE={database};"
#         "Trusted_Connection=yes;"
#         "TrustServerCertificate=yes;"
#         "Encrypt=yes;"
#         "Connection Timeout=5;"
#     )

#     return pyodbc.connect(conn_str)

# --------------------------
# Small UI helpers
# --------------------------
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
        id_ = self.id
        self.id = None
        if id_:
            self.widget.after_cancel(id_)

    def showtip(self, event=None):
        if self.tipwindow:
            return
        try:
            x, y, _, _ = self.widget.bbox("insert") if self.widget.winfo_ismapped() else (0, 0, 0, 0)
        except Exception:
            x, y = 0, 0
        x = x + self.widget.winfo_rootx() + 25
        y = y + self.widget.winfo_rooty() + 20

        tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        label = tk.Label(
            tw, text=self.text, justify="left", wraplength=250,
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
        self.tipwindow = tw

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
            try:
                self.root.after_cancel(self.job)
            except Exception:
                pass
        self.job = self.root.after(self.timeout, self.callback)

# --------------------------
def construct_component(cls, gui_parent=None, conn=None, dark_mode=False, current_user=None, **extra_kwargs):
    sig = inspect.signature(cls.__init__)
    params = list(sig.parameters.keys())[1:]  # skip self

    args = []
    kwargs = {}

    for p in params:
        low = p.lower()
        if low in ("parent", "master", "gui_parent"):
            args.append(gui_parent)
        elif low in ("conn", "connection"):
            args.append(conn)
        elif low in ("current_user", "user", "user_id"):
            args.append(current_user)
        elif low in ("dark_mode", "theme"):
            # many of your forms accept this as keyword
            kwargs[p] = dark_mode
        elif p in extra_kwargs:
            kwargs[p] = extra_kwargs[p]
        else:
            # not found → leave default
            pass

    # Call class with mixed positional + keyword
    return cls(*args, **kwargs)

# --------------------------
# Chrome-like Notebook that supports multiple tabs and quick close
# --------------------------
class ChromeLikeNotebook(ttk.Notebook):
    def __init__(self, parent, conn, dark_mode=False):
        super().__init__(parent)
        self.parent = parent
        self.conn = conn
        self.dark_mode = dark_mode
        self.pack(fill="both", expand=True)
        self.tabs_opened = {}  # mapping title -> list of tab frames (if you want to track)

        # close on middle click
        self.bind("<Button-2>", self._on_middle_click)
        # bind Ctrl+W on the containing root for convenience
        parent.bind_all("<Control-w>", self._on_ctrl_w)

        # Start with homepage tab
        self.open_homepage()

    # Add tab that attempts to instantiate frame_class intelligently
    def add_tab(self, title, frame_class, bring_to_front=True, **extra_kwargs):
        """
        frame_class can be a Frame subclass or a Toplevel constructor.
        If it creates a Frame, we add it as a notebook tab. If it creates a Toplevel we keep reference.
        """
        # Try constructing component
        try:
            comp = construct_component(frame_class, gui_parent=self, conn=self.conn, dark_mode=self.dark_mode, **extra_kwargs)
        except Exception as e:
            # Fallback: try creating with fewer args
            try:
                comp = frame_class(self)
            except Exception as e2:
                messagebox.showerror("Module Error", f"Failed to open module {title}:\n{e}\n{e2}")
                return

        # If comp is a tk.Frame or derived: add as tab
        if isinstance(comp, (tk.Frame, ttk.Frame)):
            self.add(comp, text=title)
            if bring_to_front:
                self.select(comp)
            # track
            self.tabs_opened.setdefault(title, []).append(comp)
        else:
            # Might be a Toplevel window; show and keep reference
            # We'll store it in tabs_opened to avoid GC
            self.tabs_opened.setdefault(title, []).append(comp)
            # If it's Toplevel, ensure it's shown and brought to front
            try:
                comp.deiconify()
                comp.lift()
            except Exception:
                pass

    def _on_middle_click(self, event):
        try:
            tab_idx = self.index(f"@{event.x},{event.y}")
            self.forget(tab_idx)
        except Exception:
            pass

    def _on_ctrl_w(self, event):
        try:
            cur = self.index("current")
            if cur >= 0:
                self.forget(cur)
        except Exception:
            pass

    def open_homepage(self):
        # Destroy any existing homepage tab with this ID (optional)
        # build homepage frame
        frame = tk.Frame(self, bg="#2c3e50" if self.dark_mode else "#f0f0f0")
        tk.Label(frame, text="🏡 Home", font=("Segoe UI", 20, "bold"),
                 bg=frame["bg"], fg="#ecf0f1" if self.dark_mode else "#2c3e50").pack(pady=16)

        modules = [
            ("Dashboard", DashboardForm),
            ("User Management", UserManagementForm),
            ("Data Lists", DataLists),
            ("Disbursement", DisbursementForm),
            ("Budget", BudgetForm),
            ("Client", ClientForm),
            ("Face Registration", FaceRegistrationForm),
            ("Inbox", MessagesWindow),
            ("Active Users", show_active_users_window),
            ("About Us", AboutUsApp),
        ]

        btn_frame = tk.Frame(frame, bg=frame["bg"])
        btn_frame.pack(pady=10)
        for idx, (title, cls) in enumerate(modules):
            b = tk.Button(btn_frame, text=title, width=20, height=2,
                          command=lambda t=title, c=cls: self.add_tab(t, c))
            b.grid(row=idx // 3, column=idx % 3, padx=10, pady=10)

        self.add(frame, text="Home")
        self.select(frame)

# --------------------------
# Main Application window with top bar + menu and the ChromeLikeNotebook
# --------------------------
class TabbedApp(tk.Tk):
    def __init__(self, user, dark_mode=False):
        super().__init__()
        from AppLauncher import APP_VERSION  # optional; import if present
        self.user = user or {}
        session.current_user = user
        session.user_data = user
        session.user_office = user.get("office", "N/A")
        session.user_role = user.get("role") or user.get("user_type") or "User"

        self.title(f"Status of Fund Monitoring System - v{getattr(self, 'APP_VERSION', '1.0')}")
        self.dark_mode = dark_mode or self.load_dark_mode()
        self.configure(bg="#2c3e50" if self.dark_mode else "#ecf0f1")
        self.state("zoomed")
        self.default_size = (1000, 650)
        self.minsize(*self.default_size)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        try:
            self.conn = get_connection()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            self.conn = None

        # top bar and menu
        self.setup_styles()
        self.build_top_bar()

        # Add marquee
        self.build_marquee()

        # Notebook
        self.notebook = ChromeLikeNotebook(self, conn=self.conn, dark_mode=self.dark_mode)

        # Activity tracking
        self.inactivity = InactivityTimer(self, 15 * 60 * 1000, self.auto_logout)  # 15 minutes
        self.heartbeat()

        # Keep reference for Toplevel windows like inbox
        self._external_windows = {}

    # Theme persistence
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

    # Styles
    def setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("default")
        except Exception:
            pass

        style.configure("Green.TButton", foreground="white", padding=6, font=("Segoe UI", 10, "bold"))
        style.configure("Red.TButton", foreground="white", padding=6, font=("Segoe UI", 10, "bold"))

        style.configure("Treeview", rowheight=24, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI Semibold", 10))

    # Top bar and menu
    def build_top_bar(self):
        top_bar = tk.Frame(self, bg="#2c3e50", height=48)
        top_bar.pack(fill="x", side="top")

        self.title_label = tk.Label(top_bar, text="National Museum of the Philippines - Status of Fund Monitoring System",
                                    fg="white", bg="#2c3e50", font=("Segoe UI", 12, "bold"))
        self.title_label.pack(side="left", padx=10, pady=8)

        menu_button = tk.Menubutton(top_bar, text=(self.user.get("name", "User") + " ▼"),
                                    bg="#2c3e50", fg="white", font=("Segoe UI", 10, "bold"),
                                    relief="flat", activebackground="#34495e")
        Tooltip(menu_button, "Click to access options: Toggle Dark Mode, View Active Users, etc.")

        # Build menu
        menu = tk.Menu(menu_button, tearoff=0)
        # Dark mode checkbutton
        self.dark_mode_var = tk.BooleanVar(value=self.dark_mode)
        menu.add_checkbutton(label="Dark Mode", onvalue=True, offvalue=False,
                             variable=self.dark_mode_var, command=self.toggle_dark_mode)

        # Open modules from menu with callable tab launcher
        module_menu = tk.Menu(menu, tearoff=0)
        modules = [
            ("Dashboard", DashboardForm),
            ("User Management", UserManagementForm),
            ("Data Lists", DataLists),
            ("Disbursement", DisbursementForm),
            ("Budget", BudgetForm),
            ("Client", ClientForm),
            ("Face Registration", FaceRegistrationForm),
            ("Inbox", MessagesWindow),
            ("Active Users", show_active_users_window),
            ("About Us", AboutUsApp),
        ]
        for title, cls in modules:
            module_menu.add_command(label=title, command=lambda t=title, c=cls: self.notebook.add_tab(t, c))
        menu.add_cascade(label="Open Module", menu=module_menu)

        menu.add_command(label="Refresh Tabs", command=self.refresh_tabs)
        menu.add_separator()
        menu.add_command(label="Support Inbox", command=self.show_inbox)
        menu.add_command(label="Register/Change Face Log In", command=lambda: self.notebook.add_tab("Face Registration", FaceRegistrationForm))
        menu.add_separator()
        menu.add_command(label="Change Password", command=self.change_password)
        menu.add_command(label="Logout", command=self.logout)

        menu_button["menu"] = menu
        menu_button.pack(side="right", padx=10, pady=6)

    def toggle_dark_mode(self):
        self.dark_mode = self.dark_mode_var.get()
        self.save_dark_mode()
        bg = "#2c3e50" if self.dark_mode else "#ecf0f1"
        fg = "#ecf0f1" if self.dark_mode else "#2c3e50"
        self.configure(bg=bg)
        self.title_label.configure(bg=bg, fg=fg)
        # Rebuild notebook with theme flag
        # simple approach: destroy and recreate notebook
        try:
            self.notebook.destroy()
        except Exception:
            pass
        self.notebook = ChromeLikeNotebook(self, conn=self.conn, dark_mode=self.dark_mode)

    # Marquee
    def build_marquee(self):
        bg_color = "#2c3e50" if self.dark_mode else "white"
        text_color = "#ecf0f1" if self.dark_mode else "#2980b9"
        marquee_frame = tk.Frame(self, bg=bg_color)
        marquee_frame.pack(fill="x")
        marquee_canvas = tk.Canvas(marquee_frame, height=18, bg=bg_color, highlightthickness=0)
        marquee_canvas.pack(fill="x")
        scroll_text = f"   Welcome 👋 , {self.user.get('name', 'User')}! You are now logged in as {self.user.get('user_type','User')}.   "
        text_id = marquee_canvas.create_text(400, 10, text=scroll_text, anchor="w", fill=text_color, font=("Segoe UI", 10, "bold"))

        colors = ["#f1c40f", "#1abc9c", "#3498db", "#9b59b6"] if not self.dark_mode else ["#f39c12", "#2ecc71", "#3498db", "#ecf0f1"]
        color_idx = [0]

        def scroll():
            try:
                x1, y1, x2, y2 = marquee_canvas.bbox(text_id)
            except Exception:
                x1, x2 = 0, 0
            if x2 < 0:
                marquee_canvas.coords(text_id, marquee_canvas.winfo_width(), 10)
            else:
                marquee_canvas.move(text_id, -3, 0)
            marquee_canvas.after(30, scroll)

        def change_color():
            try:
                marquee_canvas.itemconfig(text_id, fill=colors[color_idx[0]])
                color_idx[0] = (color_idx[0] + 1) % len(colors)
            finally:
                marquee_canvas.after(300, change_color)

        scroll()
        change_color()

    # --------------------------
    # Inbox handling (supports both Frame-based and Toplevel)
    # --------------------------
    def show_inbox(self):
        # If already opened and is a Toplevel, focus it
        existing = self._external_windows.get("Inbox")
        if existing is not None:
            try:
                if isinstance(existing, tk.Toplevel):
                    existing.lift()
                    existing.focus_force()
                    return
            except Exception:
                pass

        # Try to construct MessagesWindow via generic constructor helper
        try:
            mw = construct_component(MessagesWindow, gui_parent=self, conn=self.conn, dark_mode=self.dark_mode, current_user=session.user_data.get("user_id"))
        except Exception as e:
            messagebox.showerror("Inbox Error", f"Failed to open inbox:\n{e}")
            return

        # If it's a Frame -> add as tab
        if isinstance(mw, (tk.Frame, ttk.Frame)):
            self.notebook.add_tab("Inbox", lambda parent, conn, dark_mode=False: mw)
            return

        # Else assume Toplevel
        self._external_windows["Inbox"] = mw

        def on_close():
            try:
                mw.destroy()
            except Exception:
                pass
            self._external_windows.pop("Inbox", None)

        try:
            mw.protocol("WM_DELETE_WINDOW", on_close)
        except Exception:
            # If not Toplevel-like, ignore
            pass

    # --------------------------
    # Password change (kept from old code)
    # --------------------------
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
                conn = get_connection()
                cursor = conn.cursor()
                user_id = session.current_user.get("user_id")

                # NOTE: This mirrors the original logic (plaintext). Ideally, hash & salt should be used.
                cursor.execute("SELECT password FROM dbo.users WHERE user_id = ?", (user_id,))
                row = cursor.fetchone()
                if not row or row[0] != current_pw:
                    messagebox.showerror("Error", "Current password is incorrect.", parent=popup)
                    return

                cursor.execute("UPDATE dbo.users SET password = ? WHERE user_id = ?", (new_pw, user_id))
                conn.commit()
                messagebox.showinfo("Success", "Password changed successfully!", parent=popup)
                popup.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to change password:\n{str(e)}", parent=popup)

        popup = tk.Toplevel(self)
        popup.title("Change Password")
        popup.geometry("380x280")
        popup.configure(bg="#ecf0f1" if not self.dark_mode else "#2c3e50")
        popup.resizable(False, False)
        popup.grab_set()
        popup.bind("<Escape>", lambda e: popup.destroy())

        popup.update_idletasks()
        screen_width = popup.winfo_screenwidth()
        screen_height = popup.winfo_screenheight()
        x = (screen_width // 2) - (380 // 2)
        y = (screen_height // 2) - (280 // 2)
        popup.geometry(f"+{x}+{y}")

        frame = tk.Frame(popup, bg=popup["bg"])
        frame.pack(fill="both", expand=True, padx=25, pady=20)

        def create_password_field(parent, label_text):
            tk.Label(parent, text=label_text, bg=parent["bg"], anchor="w").pack(fill="x", pady=(0, 2))
            entry_frame = tk.Frame(parent, bg=parent["bg"])
            entry_frame.pack(fill="x", pady=(0, 10))

            entry = tk.Entry(entry_frame, show="*")
            entry.pack(side="left", fill="x", expand=True)

            def toggle():
                entry.config(show="" if entry.cget("show") == "*" else "*")
                btn.config(text="👁️" if entry.cget("show") == "*" else "🙈")

            btn = tk.Button(entry_frame, text="👁️", width=3, command=toggle, bg=parent["bg"], bd=0)
            btn.pack(side="right")

            return entry

        current_entry = create_password_field(frame, "Current Password:")
        new_entry = create_password_field(frame, "New Password:")
        confirm_entry = create_password_field(frame, "Confirm New Password:")

        button_frame = tk.Frame(frame, bg=frame["bg"])
        button_frame.pack(fill="x", pady=(5, 0))

        ttk.Button(button_frame, text="✔ Confirm", style="Green.TButton", command=submit).pack(side="left", expand=True, fill="x", padx=(0, 5))
        ttk.Button(button_frame, text="✖ Cancel", style="Red.TButton", command=popup.destroy).pack(side="right", expand=True, fill="x", padx=(5, 0))

    # --------------------------
    # Tab refresh helper
    # --------------------------
    def refresh_tabs(self):
        # A simple refresh: re-create notebook (you can instead implement per-tab refresh)
        try:
            self.notebook.destroy()
        except Exception:
            pass
        self.notebook = ChromeLikeNotebook(self, conn=self.conn, dark_mode=self.dark_mode)

    # --------------------------
    # Heartbeat & activity tracking
    # --------------------------
    def heartbeat(self):
        try:
            user_id = session.current_user.get("user_id")
            if user_id:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE UserActivity
                    SET LastActive = GETDATE(), IsActive = 1
                    WHERE UserID = ?
                """, (user_id,))
                conn.commit()
                cursor.close()
                conn.close()
        except Exception as e:
            # non-fatal
            print("Heartbeat failed:", e)
        finally:
            # schedule next heartbeat
            self.after(30000, self.heartbeat)  # every 30 seconds

    def mark_user_inactive(self, user_id):
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE UserActivity
                SET IsActive = 0, LastActive = GETDATE()
                WHERE UserID = ?
            """, (user_id,))
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            print("Logout tracking failed:", e)

    def auto_logout(self):
        messagebox.showinfo("Logged Out", "Session expired due to inactivity.", parent=self)
        self.logout()

    # --------------------------
    # Logout & close
    # --------------------------
    def logout(self):
        if messagebox.askyesno("Logout", "Are you sure you want to logout?", parent=self):
            current_user_id = session.current_user.get("user_id") if session.current_user else None
            if current_user_id:
                self.mark_user_inactive(current_user_id)
            # destroy main window and re-launch login
            try:
                self.destroy()
            except Exception:
                pass

            root = tk.Tk()
            root.withdraw()

            def relaunch_main(user):
                root.destroy()
                app = TabbedApp(user)
                app.mainloop()

            login = LoginForm(master=root, on_success=relaunch_main)
            login.grab_set()
            root.mainloop()

    def on_close(self):
        try:
            user_id = session.current_user.get("user_id") if session.current_user else None
            if user_id:
                self.mark_user_inactive(user_id)
        except Exception as e:
            print("Failed to mark inactive on close:", e)
        finally:
            try:
                self.destroy()
            except Exception:
                pass

    # --------------------------
    # Parent helper methods (kept from old)
    # --------------------------
    def get_parent_allotment_id(self, obligation_id):
        if not self.conn:
            return None
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT allotment_id FROM Obligations WHERE id = ?", (obligation_id,))
            row = cursor.fetchone()
            return row.allotment_id if row else None
        finally:
            cursor.close()

    def get_parent_obligation_id(self, disbursement_id):
        if not self.conn:
            return None
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT obligation_id FROM Disbursements WHERE id = ?", (disbursement_id,))
            row = cursor.fetchone()
            return row.obligation_id if row else None
        finally:
            cursor.close()

    def select_allotment(self, record_id, load_parents=False):
        if not self.conn:
            messagebox.showwarning("No Connection", "Database connection not available.")
            return
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM Allotments WHERE id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"Allotment {record_id} not found.")
                return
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
        if not self.conn:
            messagebox.showwarning("No Connection", "Database connection not available.")
            return
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM Obligations WHERE id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"Obligation {record_id} not found.")
                return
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
            if load_parents:
                parent_allot_id = getattr(row, "allotment_id", None)
                if parent_allot_id:
                    self.select_allotment(parent_allot_id)
        finally:
            cursor.close()

    def select_disbursement(self, record_id, load_parents=False):
        if not self.conn:
            messagebox.showwarning("No Connection", "Database connection not available.")
            return
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM Disbursements WHERE id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"Disbursement {record_id} not found.")
                return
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
            if load_parents:
                parent_obli_id = getattr(row, "obligation_id", None)
                if parent_obli_id:
                    self.select_obligation(parent_obli_id, load_parents=True)
        finally:
            cursor.close()

# --------------------------
# App start + splash + login orchestration
# --------------------------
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
            except Exception:
                logo_label.config(text="[Error loading logo]", fg="red")
        else:
            logo_label.config(text="[LOGO HERE]", fg="gray", font=("Segoe UI", 12))

    tk.Label(splash_root, text="National Museum Fund Monitoring System",
             font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack()
    tk.Label(splash_root, text="Loading, please wait...",
             font=("Segoe UI", 10), bg="white", fg="#7f8c8d").pack(pady=(5, 10))

    progress = ttk.Progressbar(splash_root, orient="horizontal", length=300, mode="determinate")
    progress.pack(pady=(10, 20))
    progress["maximum"] = 100

    def update_progress(i=0):
        if i <= 100:
            progress["value"] = i
            splash_root.after(12, lambda: update_progress(i + 1))
        else:
            splash_root.destroy()
            show_login()

    def show_login():
        root = tk.Tk()
        root.withdraw()

        def launch_main(user):
            root.destroy()
            app = TabbedApp(user)
            app.mainloop()

        login = LoginForm(master=root, on_success=launch_main)
        # If your LoginForm returns user dict via on_success callback that triggers launch_main
        login.grab_set()
        root.mainloop()

    splash_root.after(0, load_logo)
    splash_root.after(0, lambda: update_progress(0))
    splash_root.mainloop()

if __name__ == "__main__":
    start_app()
