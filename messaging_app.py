# messaging_app.py
"""
Messaging UI (embeddable Frame) for Fund Monitoring System.

- Uses session.current_user / session.user_data as primary source of logged-in user info.
- For standalone testing you may pass username, role, full_name, or initial_user_id.
- Non-admins cannot switch "View as" — they only see their own threads.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc
import configparser
import os
import socket
import datetime
import session  # use your app's session (provided by Main_Window)
from typing import Optional
import configparser
import os
import pyodbc
import customtkinter as ctk

# ---------------- DB connection helper (kept local to avoid circular import) ----------------
def get_connection():
    config = configparser.ConfigParser()
    if not os.path.exists("config.ini"):
        raise FileNotFoundError("Missing config.ini")
    config.read("config.ini")

    server = config["database"]["server"]
    database = config["database"]["database"]
    uid = config["database"]["uid"]
    pwd = config["database"]["pwd"]

    # If the SQL server is the same machine, prefer loopback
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
        "Connection Timeout=5;"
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


# ---------------- ensure tables ----------------
def ensure_tables(conn):
    cursor = conn.cursor()
    try:
        cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[AppChats]') AND type in (N'U'))
        BEGIN
            CREATE TABLE dbo.AppChats (
                chat_id INT IDENTITY(1,1) PRIMARY KEY,
                chat_name NVARCHAR(200) NULL,
                is_group BIT NOT NULL DEFAULT 0,
                created_by INT NOT NULL,
                created_at DATETIME DEFAULT GETDATE(),
                is_read BIT DEFAULT 0,
                read_at DATETIME NULL
            );
        END
        """)
        cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[AppChatMembers]') AND type in (N'U'))
        BEGIN
            CREATE TABLE dbo.AppChatMembers (
                id INT IDENTITY(1,1) PRIMARY KEY,
                chat_id INT NOT NULL,
                user_id INT NOT NULL,
                CONSTRAINT FK_AppChatMembers_AppChats FOREIGN KEY (chat_id) REFERENCES dbo.AppChats(chat_id)
            );
        END
        """)
        cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[AppMessages]') AND type in (N'U'))
        BEGIN
            CREATE TABLE dbo.AppMessages (
                message_id INT IDENTITY(1,1) PRIMARY KEY,
                chat_id INT NOT NULL,
                sender_id INT NOT NULL,
                message_text NTEXT NULL,
                created_at DATETIME DEFAULT GETDATE(),
                status NVARCHAR(20) DEFAULT 'sent',
                CONSTRAINT FK_AppMessages_AppChats FOREIGN KEY (chat_id) REFERENCES dbo.AppChats(chat_id)
            );
        END
        """)
        conn.commit()
    finally:
        cursor.close()


# ---------------- DB helpers ----------------
def get_all_users(conn):
    """Return all users rows (id, name, user_id, user_type)."""
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, name, user_id, user_type FROM dbo.users ORDER BY name")
        return cursor.fetchall()
    finally:
        cursor.close()


def get_personnel(conn, exclude_user_id: Optional[int] = None):
    cursor = conn.cursor()
    try:
        if exclude_user_id:
            cursor.execute("SELECT id, name FROM dbo.users WHERE id != ? ORDER BY name", (exclude_user_id,))
        else:
            cursor.execute("SELECT id, name FROM dbo.users ORDER BY name")
        return cursor.fetchall()
    finally:
        cursor.close()


def get_user_id_by_username(conn, username: str) -> Optional[int]:
    """Resolve login username (users.user_id) to numeric users.id. Returns None if not found."""
    if not username:
        return None
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM dbo.users WHERE user_id = ?", (username,))
        r = cursor.fetchone()
        return int(r[0]) if r else None
    finally:
        cursor.close()


def get_user_chats(conn, user_id: int):
    """
    Returns rows: chat_id, chat_name, is_group, message_text, created_at (last message)
    Only chats where the given numeric users.id is a member (AppChatMembers.user_id).
    """
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT 
                c.chat_id,
                c.chat_name,
                c.is_group,
                m.message_text,
                m.created_at
            FROM dbo.AppChats AS c
            JOIN dbo.AppChatMembers AS cm 
                ON cm.chat_id = c.chat_id
            LEFT JOIN (
                SELECT chat_id, MAX(created_at) AS last_at
                FROM dbo.AppMessages
                GROUP BY chat_id
            ) AS lm 
                ON lm.chat_id = c.chat_id
            LEFT JOIN dbo.AppMessages AS m 
                ON m.chat_id = c.chat_id AND m.created_at = lm.last_at
            WHERE cm.user_id = ?
            ORDER BY COALESCE(m.created_at, c.created_at) DESC;
        """, (user_id,))
        return cursor.fetchall()
    finally:
        cursor.close()


def create_chat(conn, creator_id, member_ids, chat_name=None, is_group=False):
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO dbo.AppChats (chat_name, is_group, created_by)
            VALUES (?, ?, ?)
        """, (chat_name, 1 if is_group else 0, creator_id))
        conn.commit()

        cursor.execute("SELECT CAST(IDENT_CURRENT('dbo.AppChats') AS INT)")
        row = cursor.fetchone()
        chat_id = row[0] if row else None

        if not chat_id:
            raise ValueError("Failed to retrieve chat_id after insert.")

        for uid in set(member_ids):
            if uid is not None:
                cursor.execute(
                    "INSERT INTO dbo.AppChatMembers (chat_id, user_id) VALUES (?, ?)",
                    (chat_id, uid)
                )

        conn.commit()
        return chat_id

    except Exception as e:
        conn.rollback()
        print("Error creating chat:", e)
        return None

    finally:
        cursor.close()


def find_one2one_chat(conn, user_a, user_b):
    cursor = conn.cursor()
    try:
        cursor.execute("""
        SELECT c.chat_id
        FROM dbo.AppChats c
        WHERE c.is_group = 0
          AND EXISTS (SELECT 1 FROM dbo.AppChatMembers cm WHERE cm.chat_id = c.chat_id AND cm.user_id = ?)
          AND EXISTS (SELECT 1 FROM dbo.AppChatMembers cm WHERE cm.chat_id = c.chat_id AND cm.user_id = ?)
          AND (
              SELECT COUNT(*) FROM dbo.AppChatMembers cm2 WHERE cm2.chat_id = c.chat_id
          ) = 2
        """, (user_a, user_b))
        row = cursor.fetchone()
        return int(row[0]) if row else None
    finally:
        cursor.close()


def get_chat_messages(conn, chat_id, after_message_id=None):
    cursor = conn.cursor()
    try:
        sql = """
            SELECT message_id, sender_id, message_text, created_at, status
            FROM dbo.AppMessages
            WHERE chat_id = ?
        """
        params = [chat_id]
        if after_message_id:
            sql += " AND message_id > ?"
            params.append(after_message_id)
        sql += " ORDER BY created_at ASC"
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


def send_message(conn, chat_id, sender_id, text):
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO dbo.AppMessages (chat_id, sender_id, message_text, status) VALUES (?, ?, ?, ?)",
            (chat_id, sender_id, text, "sent")
        )
        conn.commit()
    finally:
        cursor.close()


def mark_messages_read(conn, chat_id, reader_id):
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE dbo.AppMessages
            SET status = 'read'
            WHERE chat_id = ? AND sender_id <> ? AND status <> 'read'
        """, (chat_id, reader_id))
        conn.commit()
    finally:
        cursor.close()


def count_unread(conn, chat_id, for_user_id):
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT COUNT(*) FROM dbo.AppMessages
            WHERE chat_id = ? AND sender_id <> ? AND status <> 'read'
        """, (chat_id, for_user_id))
        row = cursor.fetchone()
        return int(row[0]) if row else 0
    finally:
        cursor.close()


# ---------------- UI: Messaging Frame ----------------
class MessagingFrame(tk.Frame):
    """
    MessagingFrame(master, conn=None, username=None, role=None, full_name=None, initial_user_id=None)
    - Primarily uses session.current_user/session.user_data for identity.
    - Optional args are fallback for standalone testing.
    """
    def __init__(self, master, conn=None, username=None, role=None, full_name=None, initial_user_id=None, **kwargs):
        super().__init__(master, **kwargs)

        # ✅ ADD THESE TWO LINES HERE:
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Use session as primary identity source
        self.session_user = getattr(session, "current_user", None) or {}
        self.session_user_data = getattr(session, "user_data", None) or {}

        # Resolve identity: priority -> session > kwargs (fallback)
        self.passed_username = username
        self.passed_role = role
        self.passed_full_name = full_name

        # DB connection
        self.conn = conn or get_connection()
        ensure_tables(self.conn)

        # user id priority:
        # 1. resolve numeric id from session.user_data if possible (we expect session to carry users.user_id (login) or numeric id)
        # 2. resolve by passed username (login) -> numeric id
        # 3. fallback to initial_user_id
        self.user_id = None

        # If session.user_data contains numeric 'id' use it; otherwise, try to resolve login name
        if isinstance(self.session_user_data, dict):
            # prefer numeric id
            if self.session_user_data.get("id"):
                self.user_id = int(self.session_user_data.get("id"))
            else:
                # attempt to resolve via user_id (login name) present in session_user_data or session_user
                login_name = self.session_user_data.get("user_id") or self.session_user.get("user_id")
                if login_name:
                    try:
                        resolved = get_user_id_by_username(self.conn, login_name)
                        if resolved:
                            self.user_id = resolved
                    except Exception:
                        self.user_id = None

        # If not resolved yet, try passed username
        if not self.user_id and self.passed_username:
            try:
                self.user_id = get_user_id_by_username(self.conn, self.passed_username)
            except Exception:
                self.user_id = None

        # fallback to initial_user_id (useful for standalone testing)
        if not self.user_id and initial_user_id:
            try:
                self.user_id = int(initial_user_id)
            except Exception:
                self.user_id = initial_user_id

        # Resolve role and name (prefer session.user_data)
        self.role = (self.session_user_data.get("user_type")
                     or self.session_user_data.get("role")
                     or self.session_user.get("user_type")
                     or self.session_user.get("role")
                     or self.passed_role
                     or "")

        self.full_name = (self.session_user_data.get("name")
                          or self.session_user.get("name")
                          or self.passed_full_name
                          or "")

        self.is_admin = str(self.role).strip().lower() == "administrator"

        # UI state
        self.current_chat_id = None
        self.current_chat_members = []
        self.auto_refresh_ms = 2500
        self._refresh_job = None

        self._chat_search_after = None
        self.chat_search_delay_ms = 250

        # Build UI
        self.build_top_bar()
        self.build_main_split()

        # IMPORTANT: load user dropdown first (creates self.users_map) BEFORE any select_user_by_id calls
        self.populate_user_dropdown()

        # Now we can select current user id safely (users_map exists)
        if self.user_id:
            self.select_user_by_id(self.user_id)

        # Start periodic unread check
        self.after(1000, self.refresh_unread_count)

    # Top bar
    # def build_top_bar(self):
    #     top = tk.Frame(self, pady=6, bg="#f0f0f0")
    #     top.pack(fill="x")

    #     self.user_label_var = tk.StringVar(value="Not logged in")
    #     tk.Label(top, textvariable=self.user_label_var, font=("Segoe UI", 10)).pack(side="left", padx=(6, 12))

    #     self.user_combo_var = tk.StringVar()

    #     # Admins get the "View as" combobox; non-admins see their name & role label instead
    #     if self.is_admin:
    #         tk.Label(top, text="View as:", font=("Segoe UI", 9)).pack(side="left")
    #         self.user_combo = ttk.Combobox(top, textvariable=self.user_combo_var, state="readonly", width=30)
    #         self.user_combo.pack(side="left", padx=(6, 12))
    #         self.user_combo.bind("<<ComboboxSelected>>", lambda e: self.on_user_selected())
    #     else:
    #         label_text = f"{self.full_name} ({self.role})" if self.full_name else f"Role: {self.role or 'User'}"
    #         tk.Label(top, text=label_text, font=("Segoe UI", 9), bg="#f0f0f0").pack(side="left", padx=(6,12))

    #     # --- Toggle Members Switch ---
    #     style = ttk.Style()
    #     style.configure(
    #         "Toggle.TCheckbutton",
    #         font=("Segoe UI", 9),
    #         background="#f0f0f0",
    #         foreground="#333",
    #         focuscolor="",
    #         indicatormargin=6,
    #     )
    #     style.map(
    #         "Toggle.TCheckbutton",
    #         background=[("active", "#e0e0e0"), ("selected", "#1976d2")],
    #         foreground=[("selected", "white")],
    #     )

    #     self.show_members_var = tk.BooleanVar(value=True)
    #     self.toggle_members_btn = ttk.Checkbutton(
    #         top,
    #         text="👥 Members",
    #         style="Toggle.TCheckbutton",
    #         variable=self.show_members_var,
    #         command=self.toggle_members_panel,
    #     )
    #     self.toggle_members_btn.pack(side="right", padx=6)

    #     self.new_group_btn = tk.Button(top, text="+ New Chat", command=self.new_group_flow, bg="#1976d2", fg="white")
    #     self.new_group_btn.pack(side="right", padx=8)

    #     self.refresh_btn = tk.Button(top, text="Refresh", command=self.manual_refresh)
    #     self.refresh_btn.pack(side="right", padx=6)
    
    
    def build_top_bar(self):
        top = ctk.CTkFrame(self, fg_color="#f0f0f0")
        top.pack(fill="x", pady=6)

        self.user_label_var = tk.StringVar(value="Not logged in")
        ctk.CTkLabel(
            top, textvariable=self.user_label_var,
            font=("Segoe UI", 12), text_color="#000000", fg_color="transparent"
        ).pack(side="left", padx=(6, 12))

        self.user_combo_var = tk.StringVar()

        # Admins get the "View as" combobox; non-admins see their name & role label instead
        if self.is_admin:
            ctk.CTkLabel(
                top, text="View as:", font=("Segoe UI", 11), fg_color="transparent"
            ).pack(side="left")
            self.user_combo = ctk.CTkComboBox(
                top, variable=self.user_combo_var, state="readonly", width=220
            )
            self.user_combo.pack(side="left", padx=(6, 12))
            self.user_combo.bind("<<ComboboxSelected>>", lambda e: self.on_user_selected())
        else:
            label_text = f"{self.full_name} ({self.role})" if self.full_name else f"Role: {self.role or 'User'}"
            ctk.CTkLabel(
                top, text=label_text, font=("Segoe UI", 12), fg_color="#f0f0f0"
            ).pack(side="left", padx=(6, 12))

        # --- Toggle Members Switch ---
        self.show_members_var = tk.BooleanVar(value=True)
        self.toggle_members_btn = ctk.CTkSwitch(
            top,
            text="👥 Members",
            font=("Segoe UI", 12),
            variable=self.show_members_var,
            command=self.toggle_members_panel,
            progress_color="#1976d2",
        )
        self.toggle_members_btn.pack(side="right", padx=6)

        self.new_group_btn = ctk.CTkButton(
            top, text="+ New Chat", command=self.new_group_flow,
            fg_color="#1976d2", hover_color="#125a9c", text_color="white"
        )
        self.new_group_btn.pack(side="right", padx=8)

        self.refresh_btn = ctk.CTkButton(
            top, text="Refresh", command=self.manual_refresh,
            fg_color="#1976d2", hover_color="#125a9c", text_color="white"
        )
        self.refresh_btn.pack(side="right", padx=6)

#     def build_main_split(self):
#         main = tk.Frame(self, bg="#ffffff")
#         main.pack(fill="both", expand=True)  # ✅ use pack, not grid

#         # Grid config for 3 panels
#         main.grid_rowconfigure(0, weight=1)
#         main.grid_columnconfigure(0, weight=0)  # left (chat list)
#         main.grid_columnconfigure(1, weight=1)  # center (chat messages)
#         main.grid_columnconfigure(2, weight=0)  # right (members)
        
#         # Left pane
#         self.left_pane = tk.Frame(main, bg="#f7f7f7", width=320)
#         self.left_pane.grid(row=0, column=0, sticky="nsew")
#         self.left_pane.pack_propagate(False)

#         # Search box section
#         left_top = tk.Frame(self.left_pane, bg="#f7f7f7", pady=8)
#         left_top.pack(fill="x", padx=8)
#         self.chat_search_var = tk.StringVar()
#         self.chat_search_entry = tk.Entry(left_top, textvariable=self.chat_search_var, font=("Segoe UI", 10))
#         self.chat_search_entry.pack(fill="x")
#         self.chat_search_entry.bind("<KeyRelease>", lambda e: self.on_chat_search_change())
#         self.chat_search_entry.bind("<Return>", lambda e: None)

#         # Scrollable chat list area
#         self.chat_list_frame = tk.Frame(self.left_pane, bg="#f7f7f7")
#         self.chat_list_frame.pack(fill="both", expand=True, padx=4, pady=(6, 4))

#         # Canvas + Scrollbar
#         self.chat_list_canvas = tk.Canvas(self.chat_list_frame, bg="#f7f7f7", highlightthickness=0)
#         self.chat_list_scroll = ttk.Scrollbar(self.chat_list_frame, orient="vertical", command=self.chat_list_canvas.yview)
#         self.chat_list_canvas.configure(yscrollcommand=self.chat_list_scroll.set)

#         self.chat_list_scroll.pack(side="right", fill="y")
#         self.chat_list_canvas.pack(side="left", fill="both", expand=True)

#         # Inner frame
#         self.chat_list_inner = tk.Frame(self.chat_list_canvas, bg="#f7f7f7")
#         self.chat_list_window = self.chat_list_canvas.create_window((0, 0), window=self.chat_list_inner, anchor="nw")

#         # --- Bind events for resizing ---
#         def _on_frame_configure(event):
#             self.chat_list_canvas.configure(scrollregion=self.chat_list_canvas.bbox("all"))

#         def _on_canvas_configure(event):
#             # match inner width to canvas width
#             canvas_width = event.width
#             self.chat_list_canvas.itemconfig(self.chat_list_window, width=canvas_width)

#         self.chat_list_inner.bind("<Configure>", _on_frame_configure)
#         self.chat_list_canvas.bind("<Configure>", _on_canvas_configure)

#         # --- Enable Mousewheel Scrolling ---
# ##        def _on_mousewheel(event):
# ##            self.chat_list_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
# ##
# ##        self.chat_list_canvas.bind_all("<MouseWheel>", _on_mousewheel)

#         self.chat_list_canvas.pack(side="left", fill="both", expand=True)
#         self.chat_list_scroll.pack(side="right", fill="y")

#         # Right pane
#         self.right_pane = tk.Frame(main, bg="#ffffff")
#         self.right_pane.grid(row=0, column=1, sticky="nsew", padx=(8, 8), pady=8)

#         # ✅ Make right pane’s internal grid stretchable
#         self.right_pane.grid_rowconfigure(1, weight=1)   # messages_wrap expands
#         self.right_pane.grid_columnconfigure(0, weight=1)

#         # Build chat area inside right pane
#         self.build_chat_area(self.right_pane)

#         # ---- Bind right_pane resize to adjust canvas ----
#         self.right_pane.bind("<Configure>", lambda e: self._on_canvas_resize())

#         # 👉 NEW: Third Pane – Members list
#         self.members_pane = tk.Frame(main, bg="#f9f9f9", width=220)
#         self.members_pane.grid(row=0, column=2, sticky="nsew")
#         self.members_pane.pack_propagate(False)

#         self.build_members_panel(self.members_pane)
        
        
    def build_main_split(self):
        BG_LEFT = "#F1F5F9"
        BG_RIGHT = "#FFFFFF"
        BG_MEMBERS = "#F8FAFC"
        BORDER="black"

        main = ctk.CTkFrame(self, fg_color=BG_RIGHT)
        main.pack(fill="both", expand=True)  

        # Grid config for 3 panels
        main.grid_rowconfigure(0, weight=1)
        main.grid_columnconfigure(0, weight=0)  # left (chat list)
        main.grid_columnconfigure(1, weight=1)  # center (chat messages)
        main.grid_columnconfigure(2, weight=0)  # right (members)

        # Left pane
        self.left_pane = ctk.CTkFrame(main, fg_color=BG_LEFT, width=320, corner_radius=0)
        self.left_pane.grid(row=0, column=0, sticky="nsew")
        self.left_pane.pack_propagate(False)

        # Search box section
        left_top = ctk.CTkFrame(self.left_pane, fg_color=BG_LEFT)
        left_top.pack(fill="x", padx=12, pady=(12, 8))
        self.chat_search_var = tk.StringVar()
        self.chat_search_entry = ctk.CTkEntry(
            left_top, textvariable=self.chat_search_var, font=("Segoe UI", 11),
            placeholder_text="🔍  Search chats...", corner_radius=10, height=36,
            border_color=BORDER, fg_color="#FFFFFF",
        )
        self.chat_search_entry.pack(fill="x")
        self.chat_search_entry.bind("<KeyRelease>", lambda e: self.on_chat_search_change())
        self.chat_search_entry.bind("<Return>", lambda e: None)

        # Scrollable chat list area
        self.chat_list_frame = ctk.CTkFrame(self.left_pane, fg_color=BG_LEFT)
        self.chat_list_frame.pack(fill="both", expand=True, padx=6, pady=(2, 6))

        # Canvas + Scrollbar
        self.chat_list_canvas = tk.Canvas(self.chat_list_frame, bg=BG_LEFT, highlightthickness=0)
        self.chat_list_scroll = ctk.CTkScrollbar(
            self.chat_list_frame, orientation="vertical",
            command=self.chat_list_canvas.yview, button_color="#CBD5E1",
            button_hover_color="#94A3B8",
        )
        self.chat_list_canvas.configure(yscrollcommand=self.chat_list_scroll.set)

        self.chat_list_scroll.pack(side="right", fill="y")
        self.chat_list_canvas.pack(side="left", fill="both", expand=True)

        # Inner frame   
        self.chat_list_inner = ctk.CTkFrame(self.chat_list_canvas, fg_color=BG_LEFT)
        self.chat_list_window = self.chat_list_canvas.create_window((0, 0), window=self.chat_list_inner, anchor="nw")

        # --- Bind events for resizing ---
        def _on_frame_configure(event):
            self.chat_list_canvas.configure(scrollregion=self.chat_list_canvas.bbox("all"))

        def _on_canvas_configure(event):
            # match inner width to canvas width
            canvas_width = event.width
            self.chat_list_canvas.itemconfig(self.chat_list_window, width=canvas_width)

        self.chat_list_inner.bind("<Configure>", _on_frame_configure)
        self.chat_list_canvas.bind("<Configure>", _on_canvas_configure)

        # --- Enable Mousewheel Scrolling ---
    ##        def _on_mousewheel(event):
    ##            self.chat_list_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    ##
    ##        self.chat_list_canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self.chat_list_canvas.pack(side="left", fill="both", expand=True)
        self.chat_list_scroll.pack(side="right", fill="y")

        # Right pane
        self.right_pane = ctk.CTkFrame(main, fg_color=BG_RIGHT)
        self.right_pane.grid(row=0, column=1, sticky="nsew", padx=(8, 8), pady=8)

        # ✅ Make right pane's internal grid stretchable
        self.right_pane.grid_rowconfigure(1, weight=1)   # messages_wrap expands
        self.right_pane.grid_columnconfigure(0, weight=1)

        # Build chat area inside right pane
        self.build_chat_area(self.right_pane)

        # ---- Bind right_pane resize to adjust canvas ----
        self.right_pane.bind("<Configure>", lambda e: self._on_canvas_resize())

        # 👉 Third Pane – Members list
        self.members_pane = ctk.CTkFrame(main, fg_color=BG_MEMBERS, width=220)
        self.members_pane.grid(row=0, column=2, sticky="nsew")
        self.members_pane.pack_propagate(False)

        self.build_members_panel(self.members_pane)
        
        

    def build_chat_area(self, parent):
        # ---- Header ----
        header = tk.Frame(parent, bg="#f5f5f5", height=56)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)

        # Chat title
        self.chat_title_lbl = tk.Label(
            header,
            text="Select a chat",
            font=("Segoe UI", 12, "bold"),
            bg="#f5f5f5"
        )
        self.chat_title_lbl.pack(side="left", padx=12)

        # Delete button (Admin only)
        if self.role == "Administrator":
            self.delete_chat_btn = tk.Button(
                header,
                text="🗑️ Delete",
                command=self.delete_conversation,
                bg="#f44336",
                fg="white",
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                cursor="hand2"
            )
            self.delete_chat_btn.pack(side="right", padx=8, pady=4)

        # Add member button
        self.add_member_btn = tk.Button(header, text="Add Member", command=self.add_member_dialog)
        self.add_member_btn.pack(side="right", padx=12)
        self.add_member_btn.config(state="disabled")

        # ---- Messages area (scrollable) ----
        messages_wrap = tk.Frame(parent, bg="#ffffff")
        messages_wrap.grid(row=1, column=0, sticky="nsew", pady=(6,0))
        parent.grid_rowconfigure(1, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        # Canvas + scrollbar using grid
        self.msg_canvas = tk.Canvas(messages_wrap, bg="#ffffff", highlightthickness=0)
        self.msg_scroll = ttk.Scrollbar(messages_wrap, orient="vertical", command=self.msg_canvas.yview)
        self.msg_canvas.configure(yscrollcommand=self.msg_scroll.set)

        self.msg_canvas.grid(row=0, column=0, sticky="nsew")
        self.msg_scroll.grid(row=0, column=1, sticky="ns")
        messages_wrap.grid_rowconfigure(0, weight=1)
        messages_wrap.grid_columnconfigure(0, weight=1)

        # Inner frame for messages
        self.msg_frame = tk.Frame(self.msg_canvas, bg="#ffffff")
        self.msg_window = self.msg_canvas.create_window((0,0), window=self.msg_frame, anchor="nw")

        # ---- Bottom spacer ----
        self.bottom_spacer = tk.Frame(self.msg_frame, height=0, bg="#ffffff")
        self.bottom_spacer.pack(fill="x")  # bottom of msg_frame

        # Bind resize after spacer exists
        self.msg_frame.bind("<Configure>", lambda e: self.msg_canvas.configure(scrollregion=self.msg_canvas.bbox("all")))
        self.msg_canvas.bind("<Configure>", self._on_canvas_resize)

        # Bind canvas resize to update wraplength and scroll
        self.msg_canvas.bind("<Configure>", self._on_canvas_resize)

        # ---- Typing label ----
        self.typing_label = tk.Label(parent, text="", fg="#888", bg="#ffffff", font=("Segoe UI", 9, "italic"))
        self.typing_label.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 4))

        # ---- Input frame ----
        input_frame = tk.Frame(parent, bg="#f0f0f0")
        input_frame.grid(row=3, column=0, sticky="ew")
        input_frame.grid_columnconfigure(0, weight=1)

        self.entry_text = tk.Text(input_frame, height=3, wrap="word")
        self.entry_text.grid(row=0, column=0, sticky="ew", padx=(8, 6), pady=8)
        self.entry_text.bind("<Return>", self._on_enter_pressed)
        self.entry_text.bind("<Shift-Return>", lambda e: None)

        send_btn = tk.Button(input_frame, text="Send ▶", width=10, bg="#4caf50", fg="white", command=lambda: self.on_send(self.entry_text.get("1.0", "end-1c")))
        send_btn.grid(row=0, column=1, padx=(0, 8), pady=8)
        
    # ---- Helper method for responsive wraplength ----
    def _on_canvas_resize(self, event=None):
        canvas_width = self.msg_canvas.winfo_width()

        for container in self.msg_frame.winfo_children():
            if container is self.bottom_spacer:
                continue
            for inner in container.winfo_children():
                for lbl in inner.winfo_children():
                    if isinstance(lbl, tk.Label) and lbl.winfo_exists():
                        lbl.configure(wraplength=canvas_width - 80)

        # Adjust bottom spacer
        bottom_height = self.typing_label.winfo_height() + self.entry_text.winfo_height() + 12
        if hasattr(self, "bottom_spacer") and self.bottom_spacer.winfo_exists():
            self.bottom_spacer.configure(height=bottom_height)

        # Scroll to bottom
        self.msg_canvas.update_idletasks()
        self.msg_canvas.yview_moveto(1.0)


    def build_members_panel(self, parent):
        header = tk.Label(parent, text="👥 Members", bg="#eaeaea",
                          font=("Segoe UI", 10, "bold"), anchor="w", padx=10, pady=6)
        header.pack(fill="x")

        # Scrollable list
        frame = tk.Frame(parent, bg="#f9f9f9")
        frame.pack(fill="both", expand=True)

        canvas = tk.Canvas(frame, bg="#f9f9f9", highlightthickness=0)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self.members_inner = tk.Frame(canvas, bg="#f9f9f9")
        canvas.create_window((0, 0), window=self.members_inner, anchor="nw")

        # Auto adjust scroll region
        self.members_inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    def toggle_members_panel(self):
        """Show or hide the members panel completely."""
        if hasattr(self, "members_pane"):
            if self.members_pane.winfo_ismapped():
                # Currently visible → collapse it
                self.members_pane.grid_remove()
                self.toggle_members_btn.configure(text="👥 Members ◂")  # change arrow direction
            else:
                # Currently hidden → show again
                self.members_pane.grid(row=0, column=2, sticky="nsew")
                self.toggle_members_btn.configure(text="👥 Members ▸")

    # ---------- Left chat list ----------
    def on_chat_search_change(self):
        if self._chat_search_after:
            self.after_cancel(self._chat_search_after)
        self._chat_search_after = self.after(self.chat_search_delay_ms, self.populate_chat_list)

    # def populate_chat_list(self):
    #     for w in self.chat_list_inner.winfo_children():
    #         w.destroy()

    #     if not self.user_id:
    #         tk.Label(self.chat_list_inner, text="No user selected", bg="#f7f7f7").pack(padx=8, pady=8)
    #         return

    #     q = (self.chat_search_var.get() or "").strip().lower()

    #     try:
    #         rows = get_user_chats(self.conn, self.user_id)
    #         for r in rows:
    #             cid = r.chat_id
    #             is_group = bool(r.is_group)
    #             cname = r.chat_name

    #             display_name = ""
    #             if is_group:
    #                 display_name = cname or f"Group {cid}"
    #             else:
    #                 if cname:
    #                     display_name = cname
    #                 else:
    #                     cursor = self.conn.cursor()
    #                     try:
    #                         cursor.execute("SELECT user_id FROM dbo.AppChatMembers WHERE chat_id = ?", (cid,))
    #                         members = [m.user_id for m in cursor.fetchall()]
    #                         other = [m for m in members if m != self.user_id]
    #                         if other:
    #                             cursor.execute("SELECT name FROM dbo.users WHERE id = ?", (other[0],))
    #                             rr = cursor.fetchone()
    #                             display_name = rr[0] if rr else f"User {other[0]}"
    #                         else:
    #                             display_name = f"Chat {cid}"
    #                     finally:
    #                         cursor.close()

    #             preview = (r.message_text or "")
    #             preview = (preview[:40] + "...") if len(preview) > 40 else preview

    #             unread = count_unread(self.conn, cid, self.user_id)

    #             item_text = f"{display_name}"
    #             item_sub = f"{preview}" if preview else ""

    #             if q and q not in display_name.lower() and q not in item_sub.lower():
    #                 continue

    #             frame = tk.Frame(self.chat_list_inner, bg="#ffffff", bd=0, relief="flat")
    #             frame.pack(fill="x", pady=4, padx=6)

    #             left = tk.Frame(frame, bg="#ffffff")
    #             left.pack(side="left", fill="both", expand=True)

    #             name_lbl = tk.Label(left, text=item_text, anchor="w", bg="#ffffff", font=("Segoe UI", 10, "bold"))
    #             name_lbl.pack(fill="x")

    #             sub_lbl = tk.Label(left, text=item_sub, anchor="w", bg="#ffffff", font=("Segoe UI", 9), fg="#666")
    #             sub_lbl.pack(fill="x")

    #             right = tk.Frame(frame, bg="#ffffff")
    #             right.pack(side="right", padx=4)


    #             # Add delete button for admins
    #             if self.role == "Administrator":
    #                 del_btn = tk.Button(
    #                     right, text="🗑️", command=lambda c=cid: self.confirm_delete_chat(c),
    #                     bg="#ffffff", bd=0, cursor="hand2", font=("Segoe UI", 10)
    #                 )
    #                 del_btn.pack(side="right", padx=(4, 0))
                
    #             if unread:
    #                 unread_lbl = tk.Label(right, text=str(unread), bg="#d9534f", fg="white", font=("TkDefaultFont", 9, "bold"), padx=6, pady=2)
    #                 unread_lbl.pack()

    #             frame.bind("<Button-1>", lambda e, cid=cid: self.open_chat(cid))
    #             left.bind("<Button-1>", lambda e, cid=cid: self.open_chat(cid))
    #             name_lbl.bind("<Button-1>", lambda e, cid=cid: self.open_chat(cid))
    #             sub_lbl.bind("<Button-1>", lambda e, cid=cid: self.open_chat(cid))

    #     except Exception as e:
    #         print("Failed to populate chat list:", e)
    #         tk.Label(self.chat_list_inner, text="Failed to load chats", bg="#f7f7f7").pack(padx=8, pady=8)
    
    def populate_chat_list(self):
        for w in self.chat_list_inner.winfo_children():
            w.destroy()

        ACCENT = "#1976d2"
        BORDER = "#E2E8F0"
        BORDER_HOVER = "#99D8CF"
        CARD_BG = "#FFFFFF"
        CARD_BG_HOVER = "#ECFDF9"
        TEXT_DARK = "#111827"
        TEXT_MUTED = "#6B7280"

        if not self.user_id:
            ctk.CTkLabel(self.chat_list_inner, text="No user selected",
                        fg_color="transparent", text_color=TEXT_MUTED).pack(padx=8, pady=8)
            return

        q = (self.chat_search_var.get() or "").strip().lower()

        try:
            rows = get_user_chats(self.conn, self.user_id)
            for r in rows:
                cid = r.chat_id
                is_group = bool(r.is_group)
                cname = r.chat_name

                display_name = ""
                if is_group:
                    display_name = cname or f"Group {cid}"
                else:
                    if cname:
                        display_name = cname
                    else:
                        cursor = self.conn.cursor()
                        try:
                            cursor.execute("SELECT user_id FROM dbo.AppChatMembers WHERE chat_id = ?", (cid,))
                            members = [m.user_id for m in cursor.fetchall()]
                            other = [m for m in members if m != self.user_id]
                            if other:
                                cursor.execute("SELECT name FROM dbo.users WHERE id = ?", (other[0],))
                                rr = cursor.fetchone()
                                display_name = rr[0] if rr else f"User {other[0]}"
                            else:
                                display_name = f"Chat {cid}"
                        finally:
                            cursor.close()

                preview = (r.message_text or "")
                preview = (preview[:40] + "...") if len(preview) > 40 else preview

                unread = count_unread(self.conn, cid, self.user_id)

                item_text = f"{display_name}"
                item_sub = f"{preview}" if preview else ""

                if q and q not in display_name.lower() and q not in item_sub.lower():
                    continue

                # ---- Card ----
                frame = ctk.CTkFrame(
                    self.chat_list_inner, fg_color=CARD_BG, border_width=1,
                    border_color=BORDER, corner_radius=8, height=54
                )
                frame.pack(fill="x", pady=2, padx=8)
                frame.pack_propagate(False)

                row = ctk.CTkFrame(frame, fg_color="transparent")
                row.pack(fill="both", expand=True, padx=8, pady=4)

                # Avatar circle (initial letter)
                initial = (display_name[0] if display_name else "?").upper()
                avatar = ctk.CTkLabel(
                    row, text=initial, width=33, height=33, corner_radius=1,
                    fg_color=ACCENT, text_color="white", font=("Segoe UI Semibold", 10)
                )
                avatar.pack(side="left", padx=(0, 8))

                left = ctk.CTkFrame(row, fg_color="transparent")
                left.pack(side="left", fill="both", expand=True)

                name_lbl = ctk.CTkLabel(left, text=item_text, anchor="w", font=("Calibri", 15, "bold"), text_color=TEXT_DARK, height=15)
                name_lbl.pack(fill="x")

                sub_lbl = ctk.CTkLabel(left, text=item_sub, anchor="w", font=("Calibri", 13), text_color=TEXT_MUTED, height=13)
                sub_lbl.pack(fill="x")

                right = ctk.CTkFrame(row, fg_color="transparent")
                right.pack(side="right", padx=(4, 0))

                # Admin delete button
                if self.role == "Administrator":
                    del_btn = ctk.CTkButton(
                        right, text="🗑️", width=22, height=22,
                        fg_color="transparent", hover_color="#FEE2E2",
                        text_color=TEXT_MUTED, font=("Segoe UI", 9),
                        command=lambda c=cid: self.confirm_delete_chat(c),
                    )
                    del_btn.pack(side="right", padx=(4, 0))

                if unread:
                    unread_lbl = ctk.CTkLabel(
                        right, text=str(unread), fg_color="#EF4444", text_color="white",
                        corner_radius=9, width=18, height=18, font=("Segoe UI Semibold", 8)
                    )
                    unread_lbl.pack(side="right")

                # ---- Hover + click behavior ----
                def _on_enter(e, f=frame):
                    f.configure(fg_color=CARD_BG_HOVER, border_color=BORDER_HOVER)

                def _on_leave(e, f=frame):
                    f.configure(fg_color=CARD_BG, border_color=BORDER)

                clickable = [frame, row, left, name_lbl, sub_lbl, avatar]
                for w in clickable:
                    w.bind("<Button-1>", lambda e, cid=cid: self.open_chat(cid))
                    w.bind("<Enter>", _on_enter)
                    w.bind("<Leave>", _on_leave)

        except Exception as e:
            print("Failed to populate chat list:", e)
            ctk.CTkLabel(self.chat_list_inner, text="Failed to load chats",
                        fg_color="transparent", text_color="#EF4444").pack(padx=8, pady=8)

    def confirm_delete_chat(self, chat_id):
        confirm = messagebox.askyesno("Delete Conversation",
                                      "Are you sure you want to permanently delete this conversation?")
        if not confirm:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM dbo.AppMessages WHERE chat_id = ?", (chat_id,))
            cursor.execute("DELETE FROM dbo.AppChatMembers WHERE chat_id = ?", (chat_id,))
            cursor.execute("DELETE FROM dbo.AppChats WHERE chat_id = ?", (chat_id,))
            self.conn.commit()
            cursor.close()

            messagebox.showinfo("Deleted", "Conversation deleted successfully.")
            self.populate_chat_list()  # refresh chat list
            if self.current_chat_id == chat_id:
                self.clear_messages_display()
                self.chat_title_lbl.config(text="No chat selected")
                self.current_chat_id = None
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete conversation:\n{e}")

    # ---------- user dropdown ----------
    def populate_user_dropdown(self):
        """
        Build self.users_map (key -> id) and set the combobox values for admins.
        For non-admins we still build users_map for lookups, but we do not expose the combobox.
        """
        try:
            users = get_all_users(self.conn)
            self.users_map = {}
            display = []
            for u in users:
                # u: (id, name, user_id, user_type)
                key = f"{u.id} | {u.name}"
                display.append(key)
                self.users_map[key] = u.id

            if self.is_admin:
                # show choices
                self.user_combo['values'] = display
                if display:
                    # select current user if known, otherwise first one
                    if self.user_id:
                        for k, v in self.users_map.items():
                            if v == self.user_id:
                                self.user_combo.set(k)
                                break
                    else:
                        self.user_combo.current(0)
                        self.user_id = self.users_map[self.user_combo.get()]
                    uid, name = self.user_id, self.user_combo.get().split("|", 1)[1].strip()
                    self.user_label_var.set(f"👤 {name}")
                else:
                    messagebox.showwarning("No users", "No users found in dbo.users table.")
            else:
                # Non-admin: ensure user_id exists from session/fallback, then set label
                if not self.user_id:
                    # try matching passed full_name or session name
                    target_name = self.full_name or self.session_user_data.get("name")
                    if target_name:
                        for u in users:
                            if str(u.name).strip().lower() == str(target_name).strip().lower():
                                self.user_id = u.id
                                break
                # fallback to first user for dev/test if nothing found
                if not self.user_id and users:
                    self.user_id = users[0].id
                if self.user_id:
                    name_label = next((u.name for u in users if u.id == self.user_id), str(self.user_id))
                    self.user_label_var.set(f"👤 {name_label}")
                else:
                    self.user_label_var.set("Not logged in")

            # populate chats for current user
            if self.user_id:
                self.populate_chat_list()
        except Exception as e:
            messagebox.showerror("Database error", f"Failed to load users:\n{e}")

    def on_user_selected(self):
        sel = self.user_combo.get()
        if not sel:
            return
        self.user_id = self.users_map.get(sel)
        name = sel.split("|", 1)[1].strip()
        self.user_label_var.set(f"👤 {name}")
        self.current_chat_id = None
        self.clear_messages_display()
        self.chat_title_lbl.config(text="Select a chat")
        self.populate_chat_list()

    def select_user_by_id(self, uid):
        """
        Programmatically select a user (works for admin; non-admin just updates label).
        Ensure self.users_map exists before calling this.
        """
        # safe-guard: if users_map not built yet, build it
        if not hasattr(self, "users_map"):
            self.populate_user_dropdown()

        if self.is_admin:
            for k, v in self.users_map.items():
                if v == uid:
                    self.user_combo.set(k)
                    self.user_id = uid
                    name = k.split("|", 1)[1].strip()
                    self.user_label_var.set(f"👤 {name}")
                    break
        else:
            self.user_id = uid
            # attempt to set name label
            name_lbl = None
            for k, v in self.users_map.items():
                if v == uid:
                    name_lbl = k.split("|", 1)[1].strip()
                    break
            self.user_label_var.set(f"👤 {name_lbl or uid}")


    def refresh_unread_count(self):
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) 
                FROM AppMessages m
                JOIN AppChatMembers cm ON m.chat_id = cm.chat_id
                WHERE cm.user_id = ? 
                  AND m.sender_id <> ? 
                  AND m.status <> 'read'
            """, (self.user_id, self.user_id))
            unread_count = cursor.fetchone()[0]
            cursor.close()
        except Exception as e:
            print("Failed to refresh unread count:", e)
            unread_count = 0

        # Notify parent (Main_Window)
        if hasattr(self.master.master, 'update_messages_badge'):
            self.master.master.update_messages_badge(unread_count)

        # Schedule next refresh
        self.after(5000, self.refresh_unread_count)

    # ---------- Chat view ----------
    def open_or_create_one2one(self, other_user_id):
        if not self.user_id:
            messagebox.showwarning("Select user", "Choose the current user first.")
            return
        chat_id = find_one2one_chat(self.conn, self.user_id, other_user_id)
        if chat_id is None:
            chat_id = create_chat(self.conn, self.user_id, [self.user_id, other_user_id], chat_name=None, is_group=False)
        if chat_id:
            self.open_chat(chat_id)

    def open_chat(self, chat_id):
        self.current_chat_id = int(chat_id)

        # ✅ ADD THESE LINES
        self._displayed_message_ids = set()
        self.clear_messages_display()

        self.load_chat_info()
        self.load_messages(scroll_to_bottom=True, preserve_scroll=False)
        mark_messages_read(self.conn, self.current_chat_id, self.user_id)
        self.populate_chat_list()

        members = self.get_members_for_chat(self.current_chat_id)
        self.update_members_list(members)

        self.schedule_refresh()

    def get_members_for_chat(self, chat_id):
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT u.id, u.name, u.user_type
                FROM dbo.AppChatMembers cm
                INNER JOIN dbo.users u ON u.id = cm.user_id
                WHERE cm.chat_id = ?
            """, (chat_id,))
            rows = cursor.fetchall()

            members = [{"id": r.id, "name": r.name, "user_type": r.user_type} for r in rows]
            return members

        except Exception as e:
            print(f"⚠️ Error in get_members_for_chat: {e}")
            return []

    def update_members_list(self, members):
        for widget in self.members_pane.winfo_children():
            widget.destroy()

        tk.Label(
            self.members_pane,
            text="👥 Members",
            font=("Segoe UI", 10, "bold"),
            bg="#f0f0f0"
        ).pack(pady=(5, 10))

        for m in members:
            name = m["name"]
            role = m["user_type"]

            # 👇 Add "(You)" beside current user's name
            if m["id"] == self.user_id:
                name += " (You)"

            lbl = tk.Label(
                self.members_pane,
                text=f"{name}\n({role})",
                bg="white",
                anchor="w",
                justify="left",
                padx=8,
                pady=4,
                relief="groove"
            )
            lbl.pack(fill="x", padx=5, pady=2)


    def load_chat_info(self):
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT chat_id, chat_name, is_group FROM dbo.AppChats WHERE chat_id = ?", (self.current_chat_id,))
            row = cursor.fetchone()
            if not row:
                self.chat_title_lbl.config(text="(Unknown chat)")
                self.current_chat_members = []
                self.add_member_btn.config(state="disabled")
                return
            chat_name = row.chat_name if row.chat_name else ("Group Chat" if row.is_group else None)
            cursor.execute("SELECT user_id FROM dbo.AppChatMembers WHERE chat_id = ?", (self.current_chat_id,))
            members = [r.user_id for r in cursor.fetchall()]
            self.current_chat_members = members
            pretty_name = chat_name
            if not row.is_group:
                other = [m for m in members if m != self.user_id]
                if other:
                    cursor.execute("SELECT name FROM dbo.users WHERE id = ?", (other[0],))
                    rr = cursor.fetchone()
                    pretty_name = rr[0] if rr else f"User {other[0]}"
                else:
                    pretty_name = "Direct Chat"
            self.chat_title_lbl.config(text=pretty_name)
            self.add_member_btn.config(state="normal" if row.is_group else "disabled")
        finally:
            cursor.close()

    def clear_messages_display(self):
        for w in self.msg_frame.winfo_children():
            w.destroy()

    def add_message_widget(self, sender_id, text, created_at, status="sent"):
        is_me = (sender_id == self.user_id)

        # Outer container for spacing
        container = tk.Frame(self.msg_frame, bg="#ffffff")
        container.pack(fill="x", pady=6, padx=8)

        # Inner frame for alignment
        inner = tk.Frame(container, bg="#ffffff")
        inner.pack(anchor="e" if is_me else "w")

        # Sender name (only for others)
        sender_name = "" if is_me else self.get_user_name(sender_id)
        if sender_name:
            tk.Label(inner, text=sender_name, font=("TkDefaultFont", 9, "bold"),
                     bg="#ffffff", fg="#1976d2").pack(anchor="w")

        # Bubble color
        bubble_bg = "#dcf8c6" if is_me else "#f1f0f0"
        side = "right" if is_me else "left"

        # Message label with dynamic wraplength
        lbl = tk.Label(inner, text=text, justify="left", bg=bubble_bg,
                       bd=0, padx=10, pady=8)
        lbl.pack(side=side, fill="x", expand=True)

        # Timestamp + status
        ts = created_at.strftime("%Y-%m-%d %H:%M") if hasattr(created_at, "strftime") else str(created_at)
        status_text = ""
        if is_me:
            if status == "read":
                status_text = "✅✅"
            elif status == "sent":
                status_text = "✅"
        meta = f"{ts} {status_text}"
        tk.Label(inner, text=meta, font=("TkDefaultFont", 8), bg="#ffffff", fg="#666").pack(side=side, padx=(6, 0))

        # ---- Responsive wrap ----
        def update_wraplength(event=None):
            lbl.configure(wraplength=self.msg_canvas.winfo_width() - 100)  # leave some padding

        # Bind to canvas resize
        self.msg_canvas.bind("<Configure>", update_wraplength)
        update_wraplength()  # initial call

        # Scroll to bottom
        self.msg_canvas.update_idletasks()
        self.msg_canvas.yview_moveto(1.0)

    def get_user_name(self, uid):
        if not hasattr(self, "users_map") or not self.users_map:
            self.populate_user_dropdown()
        for key, id_ in self.users_map.items():
            if id_ == uid:
                return key.split("|",1)[1].strip()
        return f"User {uid}"

    def load_messages(self, scroll_to_bottom=False, preserve_scroll=True):
        if not self.current_chat_id:
            return

        if not hasattr(self, "_displayed_message_ids"):
            self._displayed_message_ids = set()

        # Keep current scroll position
        try:
            current_y = self.msg_canvas.yview()[0]
        except Exception:
            current_y = 1.0

        rows = get_chat_messages(self.conn, self.current_chat_id, after_message_id=max(self._displayed_message_ids, default=0))

        for r in rows:
            if r.message_id in self._displayed_message_ids:
                continue
            self._displayed_message_ids.add(r.message_id)
            self.add_message_widget(r.sender_id, r.message_text or "", r.created_at, r.status)

        self.msg_canvas.update_idletasks()
        self.msg_canvas.configure(scrollregion=self.msg_canvas.bbox("all"))

        if scroll_to_bottom:
            self.msg_canvas.yview_moveto(1.0)
        elif preserve_scroll:
            self.msg_canvas.yview_moveto(current_y)


    # ---------- Admin-only: Delete Conversation ----------
    def delete_conversation(self):
        if self.role != "Administrator":
            messagebox.showwarning("Access Denied", "Only administrators can delete conversations.")
            return

        if not self.current_chat_id:
            messagebox.showinfo("No chat selected", "Please open a conversation first.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            "Are you sure you want to permanently delete this conversation and all its messages?"
        )
        if not confirm:
            return

        try:
            cursor = self.conn.cursor()
            # Delete messages first (foreign key dependency)
            cursor.execute("DELETE FROM dbo.AppMessages WHERE chat_id = ?", (self.current_chat_id,))
            # Then delete chat members
            cursor.execute("DELETE FROM dbo.AppChatMembers WHERE chat_id = ?", (self.current_chat_id,))
            # Finally delete the chat itself
            cursor.execute("DELETE FROM dbo.AppChats WHERE chat_id = ?", (self.current_chat_id,))
            self.conn.commit()
            cursor.close()

            messagebox.showinfo("Deleted", "Conversation deleted successfully.")
            self.current_chat_id = None
            self.clear_messages_display()
            self.chat_title_lbl.config(text="No chat selected")
            self.populate_chat_list()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete conversation:\n{e}")

    # ---------- send ----------
    def _on_enter_pressed(self, event):
        if event.state & 0x0001:  # Shift is pressed
            self.entry_text.insert(tk.INSERT, "\n")
            return "break"
        else:
            message = self.entry_text.get("1.0", "end-1c").strip()
            if message:
                self.on_send(message)
            self.entry_text.delete("1.0", tk.END)
            return "break"

    def on_send(self, message=None):
        # If no message passed, read from entry_text
        if message is None:
            message = self.entry_text.get("1.0", "end").strip()
            self.entry_text.delete("1.0", "end")

        if not message:
            return
        if not self.current_chat_id:
            messagebox.showwarning("No chat", "Select a chat first.")
            return

        try:
            send_message(self.conn, self.current_chat_id, self.user_id, message)
            if getattr(self, "typing_label", None):
                self.typing_label.config(text="")

            self.load_messages(scroll_to_bottom=True, preserve_scroll=False)
            self.populate_chat_list()

            # Scroll to bottom after sending
            self.msg_canvas.update_idletasks()
            self.msg_canvas.yview_moveto(1.0)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to send message:\n{e}")

    def on_typing(self):
        if not getattr(self, "typing_label", None):
            return
        self.typing_label.config(text="📝 You are typing...")
        if hasattr(self, "_typing_clear_job"):
            self.after_cancel(self._typing_clear_job)
        self._typing_clear_job = self.after(2000, lambda: self.typing_label.config(text=""))

    # ---------- refreshing ----------
    def schedule_refresh(self):
        if self._refresh_job:
            self.after_cancel(self._refresh_job)
        self._refresh_job = self.after(self.auto_refresh_ms, self._auto_refresh)

    def _auto_refresh(self):
        try:
            if self.current_chat_id:
                self.load_messages(scroll_to_bottom=False, preserve_scroll=True)
            self.populate_chat_list()
        finally:
            self.schedule_refresh()

    def manual_refresh(self):
        if self.current_chat_id:
            self.load_messages()
        self.populate_chat_list()

    def full_refresh(self):
        self.populate_user_dropdown()
        self.populate_chat_list()
        if self.current_chat_id:
            self.load_messages()

    # ---------- dialogs ----------
    def new_group_flow(self):
        dlg = NewGroupDialog(self, self.conn, self.user_id)
        self.wait_window(dlg)
        created = getattr(dlg, "created_chat_id", None)
        if created:
            self.populate_chat_list()
            self.open_chat(created)

    def add_member_dialog(self):
        if not self.current_chat_id:
            messagebox.showwarning("No chat", "Open a chat first.")
            return
        dlg = AddMemberDialog(self, self.conn, self.user_id, self.current_chat_id)
        self.wait_window(dlg)
        if getattr(dlg, "changed", False):
            self.load_chat_info()
            self.load_messages()
            self.populate_chat_list()

    def on_close(self):
        if self._refresh_job:
            self.after_cancel(self._refresh_job)
            self._refresh_job = None
        try:
            self.conn.close()
        except Exception:
            pass
        self.destroy()


# ---------------- Dialogs ----------------
class NewGroupDialog(tk.Toplevel):
    def __init__(self, master, conn, current_user):
        super().__init__(master)
        self.title("New Chat")
        self.geometry("420x520")
        self.conn = conn
        self.current_user = current_user
        self.created_chat_id = None
        self.transient(master)
        self.grab_set()

        # Chat type selection
        # tk.Label(self, text="Chat type:").pack(anchor="w", padx=8, pady=(8,2))
        # self.chat_type_var = tk.StringVar(value="group")
        # rb_frame = tk.Frame(self)
        # rb_frame.pack(anchor="w", padx=8)
        # tk.Radiobutton(rb_frame, text="Group", variable=self.chat_type_var, value="group", command=self.toggle_name_entry).pack(side="left")
        # tk.Radiobutton(rb_frame, text="1-on-1", variable=self.chat_type_var, value="individual", command=self.toggle_name_entry).pack(side="left")
        
        ctk.CTkLabel(self, text="Chat Type:").pack(anchor='w', padx=8, pady=(8,2))
        self.chat_type_var = ctk.StringVar(value="group")
        rb_frame = ctk.CTkFrame(self, fg_color="transparent")
        rb_frame.pack(anchor="w", padx=8)
        ctk.CTkRadioButton(rb_frame, text="Group", variable=self.chat_type_var, value="group", command=self.toggle_name_entry).pack(side="left")
        ctk.CTkRadioButton(rb_frame, text="1-on-1", variable=self.chat_type_var, value="individual", command=self.toggle_name_entry).pack(side="left", padx=(10,0))
        

        # tk.Label(self, text="Group name (required for group):").pack(anchor="w", padx=8, pady=(8,2))
        # self.name_entry = tk.Entry(self)
        # self.name_entry.pack(fill="x", padx=8)
        
        ctk.CTkLabel(self, text="Group name (required for group):").pack(anchor="w", padx=8, pady=(8,2))
        self.name_entry = ctk.CTkEntry(self)
        self.name_entry.pack(fill="x", padx=8)

        # tk.Label(self, text="Select recipients (press Ctrl + click for multi-selection):").pack(anchor="w", padx=8, pady=(8,2))
        # self.users_listbox = tk.Listbox(self, selectmode="extended", height=18)
        # self.users_listbox.pack(fill="both", expand=True, padx=8, pady=6)
        
        ctk.CTkLabel(self, text="Select recipients (press Ctrl + click for multi-selection):").pack(anchor="w", padx=8, pady=(8,2))
        self.users_listbox = tk.Listbox(self, selectmode="extended", height=18)
        self.users_listbox.pack(fill="both", expand=True, padx=8, pady=6)

        # people = get_personnel(self.conn, exclude_user_id=None)
        # self.user_map = {}  # maps listbox index → user_id
        # for p in people:
        #     if p.id == self.current_user:
        #         continue
        #     idx = self.users_listbox.size()
        #     self.users_listbox.insert("end", p.name)
        #     self.user_map[idx] = p.id

        # btn_frame = tk.Frame(self)
        # btn_frame.pack(fill="x", pady=8)
        # tk.Button(btn_frame, text="Create Chat", command=self.on_create, bg="#1976d2", fg="white").pack(side="left", padx=8)
        # tk.Button(btn_frame, text="Cancel", command=self.destroy).pack(side="right", padx=8)
        
        people = get_personnel(self.conn, exclude_user_id=None)
        self.user_map = {}  # maps listbox index → user_id
        for p in people:
            if p.id == self.current_user:
                continue
            idx = self.users_listbox.size()
            self.users_listbox.insert("end", p.name)
            self.user_map[idx] = p.id

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", pady=8)
        ctk.CTkButton(btn_frame, text="Create Chat", command=self.on_create, fg_color="#1976d2", hover_color="#145a94", text_color="white").pack(side="left", padx=8)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy, fg_color="transparent", border_width=1, text_color=("gray10", "gray90")).pack(side="right", padx=8)


        self.toggle_name_entry()  # adjust initial state
        self.center_window()
        

    def toggle_name_entry(self):
        if self.chat_type_var.get() == "individual":
            self.name_entry.configure(state="disabled")
        else:
            self.name_entry.configure(state="normal")
            
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")        

    def on_create(self):
        chat_type = self.chat_type_var.get()
        name = self.name_entry.get().strip() if chat_type == "group" else None

        sels = self.users_listbox.curselection()
        if not sels:
            messagebox.showwarning("No recipients", "Please select at least one recipient.")
            return

        members = [self.user_map[i] for i in sels]
        if self.current_user not in members:
            members.append(self.current_user)

        if chat_type == "individual":
            if len(members) != 2:
                messagebox.showwarning("Invalid selection", "Choose only 1 Recipient.")
                return
            other = [m for m in members if m != self.current_user][0]
            one2one = find_one2one_chat(self.conn, self.current_user, other)
            if one2one is None:
                one2one = create_chat(self.conn, self.current_user, members, chat_name=None, is_group=False)
            self.created_chat_id = one2one
            self.destroy()
            return

        # Group chat
        if not name:
            messagebox.showwarning("Missing name", "Please enter a group name.")
            return
        if len(members) < 3:
            messagebox.showwarning("Too few members", "A group requires at least 3 members (including you).")
            return

        try:
            chat_id = create_chat(self.conn, self.current_user, members, chat_name=name, is_group=True)
            self.created_chat_id = chat_id
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create group:\n{e}")


class AddMemberDialog(tk.Toplevel):
    def __init__(self, master, conn, current_user, chat_id):
        super().__init__(master)
        self.title("Add Members")
        self.geometry("360x360")
        self.conn = conn
        self.current_user = current_user
        self.chat_id = chat_id
        self.changed = False
        self.transient(master)
        self.grab_set()

        # --- UI Header ---
        tk.Label(self, text="Search and select members to add:").pack(anchor="w", padx=8, pady=(8,2))

        # --- Search Entry ---
        search_frame = tk.Frame(self)
        search_frame.pack(fill="x", padx=8, pady=(0, 4))
        tk.Label(search_frame, text="🔍").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(search_frame, textvariable=self.search_var)
        self.search_entry.pack(side="left", fill="x", expand=True)
        self.search_var.trace_add("write", self.on_search_change)

        # --- Listbox ---
        self.listbox = tk.Listbox(self, selectmode="extended")
        self.listbox.pack(fill="both", expand=True, padx=8, pady=4)

        # --- Fetch Data ---
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT user_id FROM dbo.AppChatMembers WHERE chat_id = ?", (chat_id,))
            existing = [r.user_id for r in cursor.fetchall()]
        finally:
            cursor.close()

        # Store available users
        self.all_users = [u for u in get_personnel(conn) if u.id not in existing and u.id != current_user]
        self.filtered_users = list(self.all_users)
        self.user_map = {}
        self.populate_listbox()

        # --- Buttons ---
        btn_frame = tk.Frame(self)
        btn_frame.pack(fill="x", pady=8)
        tk.Button(btn_frame, text="Add Selected", command=self.on_add, bg="#4caf50", fg="white").pack(side="left", padx=8)
        tk.Button(btn_frame, text="Cancel", command=self.destroy).pack(side="right", padx=8)

        # For delayed search
        self.search_after_id = None

    def populate_listbox(self):
        """Populate the listbox with filtered users"""
        self.listbox.delete(0, "end")
        self.user_map.clear()
        for i, u in enumerate(self.filtered_users):
            self.listbox.insert("end", u.name)
            self.user_map[i] = u.id

    def on_search_change(self, *args):
        """Trigger delayed filtering"""
        if self.search_after_id:
            self.after_cancel(self.search_after_id)
        self.search_after_id = self.after(400, self.apply_filter)  # 400 ms delay

    def apply_filter(self):
        """Apply filter to user list"""
        keyword = self.search_var.get().strip().lower()
        if keyword:
            self.filtered_users = [u for u in self.all_users if keyword in u.name.lower()]
        else:
            self.filtered_users = list(self.all_users)
        self.populate_listbox()

    def on_add(self):
        sels = self.listbox.curselection()
        if not sels:
            messagebox.showwarning("No selection", "Please select at least one user to add.")
            return

        members_to_add = [self.user_map[i] for i in sels]

        cursor = self.conn.cursor()
        try:
            for uid in members_to_add:
                cursor.execute(
                    "INSERT INTO dbo.AppChatMembers (chat_id, user_id) VALUES (?, ?)",
                    (self.chat_id, uid)
                )
            self.conn.commit()
            self.changed = True
            messagebox.showinfo("Success", "Member(s) added successfully.")
            self.destroy()
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Error", f"Failed to add members:\n{e}")
        finally:
            cursor.close()

# ---------------- Run standalone ----------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Messaging App")
    root.geometry("900x600")

    conn = get_connection()
    # For standalone testing: pass initial_user_id or username
    app = MessagingFrame(root, conn=conn, username=None, role=None, full_name=None, initial_user_id=None)
    app.pack(fill="both", expand=True)

    root.mainloop()

