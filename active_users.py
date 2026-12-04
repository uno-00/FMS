import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc
import configparser
from datetime import datetime


    # --- Database Connection ---
def get_connection():
        config = configparser.ConfigParser()
        config.read("config.ini")
        server = config["database"]["server"]
        database = config["database"]["database"]
        uid = config["database"]["uid"]
        pwd = config["database"]["pwd"]
        return pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
            #f"SERVER={server};DATABASE={database};Trusted_Connection=yes;"
        )

def show_active_users_window(parent=None, dark_mode=False):
    is_dark_mode = tk.BooleanVar(value=dark_mode)

    # Theme Colors
    bg_color = "#2c3e50" if is_dark_mode.get() else "#ecf0f1"
    fg_color = "#ecf0f1" if is_dark_mode.get() else "#2c3e50"
    entry_bg = "#3a3a3a" if is_dark_mode.get() else "white"
    entry_fg = "white" if is_dark_mode.get() else "black"
    selected_bg = "#3a3a3a" if is_dark_mode.get() else "#d6eaf8"
    tree_bg = "#2b2b2b" if is_dark_mode.get() else "#ffffff"
    tree_fg = "#f0f0f0" if is_dark_mode.get() else "#000000"
    heading_bg = "#1f1f1f" if is_dark_mode.get() else "#2980b9"
    heading_fg = "white"

    def fetch_active_users():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.name, a.LastActive, a.IsActive
            FROM UserActivity a
            JOIN users u ON a.UserID = u.user_id
        """)
        users = cursor.fetchall()
        conn.close()
        return users

    def center_window(win, width=540, height=500):
        win.update_idletasks()
        x = (win.winfo_screenwidth() // 2) - (width // 2)
        y = (win.winfo_screenheight() // 2) - (height // 2)
        win.geometry(f"{width}x{height}+{x}+{y}")

    def refresh_tree():
        search_term = search_var.get().lower()
        users = fetch_active_users()
        if sort_mode.get() == "online":
            users.sort(key=lambda x: (-int(x[2]), x[0].lower()))
        else:
            users.sort(key=lambda x: x[0].lower())

        tree.delete(*tree.get_children())

        tree.tag_configure("online", foreground="#27ae60")
        tree.tag_configure("offline", foreground="#c0392b")

        for name, last_active, is_active in users:
            is_active = int(is_active)  # make sure it’s an int

            if search_term in name.lower():
                if is_active:
                    status_text = "Online"
                    tag = "online"
                else:
                    status_text = f"Last Active: {last_active.strftime('%Y-%m-%d %H:%M:%S')}"
                    tag = "offline"

                tree.insert("", "end", values=("●", name, status_text), tags=(tag,))

    def update_durations():
        for item_id, last_active in active_user_rows.items():
            if last_active:
                delta = datetime.now() - last_active
                seconds = int(delta.total_seconds())
                hours, remainder = divmod(seconds, 3600)
                minutes, seconds = divmod(remainder, 60)
                if hours > 0:
                    duration = f"Active - {hours}h {minutes}m"
                elif minutes > 0:
                    duration = f"Active - {minutes}m {seconds}s"
                else:
                    duration = f"Active - {seconds}s"
                tree.set(item_id, column="StatusText", value=duration)
        win.after(1000, update_durations)

    def toggle_sort():
        if sort_mode.get() == "online":
            sort_mode.set("alpha")
            sort_btn.config(text="Sort: A–Z")
        else:
            sort_mode.set("online")
            sort_btn.config(text="Sort: Online First")
        refresh_tree()

    def on_main_focus_attempt(event=None):
        if win.winfo_exists():
            win.lift()
            win.focus_force()
            messagebox.showwarning("Access Blocked", "Please close the Active Users window first.")

    # --- Window Setup ---
    win = tk.Toplevel(parent)
    win.title("🧍 Active Users")
    win.configure(bg=bg_color)
    center_window(win)
    win.resizable(False, False)

    if parent:
        parent.bind("<FocusIn>", on_main_focus_attempt)
        win.transient(parent)
        win.grab_set()
        parent.attributes("-disabled", True)
        def on_close():
            parent.attributes("-disabled", False)
            parent.unbind("<FocusIn>")
            win.destroy()
        win.protocol("WM_DELETE_WINDOW", on_close)

    sort_mode = tk.StringVar(value="online")
    search_var = tk.StringVar()
    active_user_rows = {}

    # --- Header ---
    header = tk.Frame(win, bg=heading_bg, height=50)
    header.pack(fill="x")
    tk.Label(header, text="🧍 Active Users", bg=heading_bg, fg=heading_fg,
             font=("Segoe UI", 15, "bold")).pack(side="left", padx=15, pady=10)

    # --- Controls ---
    control = tk.Frame(win, bg=bg_color)
    control.pack(fill="x", padx=15, pady=(10, 0))

    tk.Label(control, text="Search:", bg=bg_color, fg=fg_color, font=("Segoe UI", 10)).pack(side="left", padx=(0, 5))
    search_entry = tk.Entry(control, textvariable=search_var, width=25, relief="flat",
                            bg=entry_bg, fg=entry_fg, insertbackground=entry_fg,
                            highlightthickness=1, highlightbackground=entry_fg)
    search_entry.pack(side="left", padx=(0, 15))
    search_entry.bind("<KeyRelease>", lambda e: refresh_tree())

    sort_btn = tk.Button(control, text="⇅ Sort: Online First", command=toggle_sort,
                         bg=entry_bg, fg=entry_fg, relief="flat",
                         activebackground=selected_bg, activeforeground=entry_fg)
    sort_btn.pack(side="right", padx=(5, 0))

    refresh_btn = tk.Button(control, text="⟳ Refresh", command=refresh_tree,
                            bg=entry_bg, fg=entry_fg, relief="flat",
                            activebackground=selected_bg, activeforeground=entry_fg)
    refresh_btn.pack(side="right", padx=(5, 10))

    # --- Treeview Frame ---
    frame = tk.Frame(win, bg=bg_color, bd=2, relief="groove")
    frame.pack(fill="both", expand=True, padx=15, pady=15)

    scrollbar = ttk.Scrollbar(frame)
    scrollbar.pack(side="right", fill="y")

    style = ttk.Style()

    style.configure("Treeview",
                    background=tree_bg,
                    foreground=tree_fg,
                    rowheight=28,
                    fieldbackground=tree_bg,
                    font=("Segoe UI", 12))
    style.configure("Treeview.Heading",
                    background=heading_bg,
                    foreground=heading_fg,
                    font=("Segoe UI", 12, "bold"))
    style.map("Treeview",
              background=[("selected", selected_bg)],
              foreground=[("selected", tree_fg)])

    tree = ttk.Treeview(frame,
                        columns=("StatusIcon", "Name", "StatusText"),
                        show="headings",
                        yscrollcommand=scrollbar.set,
                        height=15)
    tree.heading("StatusIcon", text="")
    tree.heading("Name", text="Name")
    tree.heading("StatusText", text="Status")
    tree.column("StatusIcon", width=30, anchor="center")
    tree.column("Name", width=200, anchor="w")
    tree.column("StatusText", width=270, anchor="w")
    tree.pack(side="left", fill="both", expand=True)
    scrollbar.config(command=tree.yview)

    # --- Legend ---
    legend = tk.Frame(win, bg=bg_color)
    legend.pack(fill="x", padx=15, pady=(0, 10))
    tk.Label(legend, text="● Online", fg="#27ae60", bg=bg_color, font=("Segoe UI", 9)).pack(side="left", padx=(0, 10))
    tk.Label(legend, text="● Offline", fg="#c0392b", bg=bg_color, font=("Segoe UI", 9)).pack(side="left")

    # --- Start ---
    win.after(100, refresh_tree)
    win.after(1000, update_durations)
