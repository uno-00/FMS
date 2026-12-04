import pyodbc
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry  # type: ignore
from datetime import datetime, date
from ttkthemes import ThemedTk  # type: ignore
import csv
import os
import configparser
import decimal
from decimal import Decimal, InvalidOperation
import session
import socket
from audit_log import log_audit_event

# For report generation
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle, SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.styles import ParagraphStyle
from charset_normalizer import from_path
 
from reporting import ReportDialog
import configparser
import os
import pyodbc
import time
import customtkinter as ctk
import re


# BUDGET UTILIZATION MODULE


TABLE_HEIGHT = 8

def parse_amount(val):
    """Parse currency string to Decimal safely."""
    try:
        return Decimal(str(val).replace(",", "").replace("₱", "").strip())
    except (InvalidOperation, ValueError):
        return Decimal('0')

def format_amount(val):
    """Format float to currency string with comma."""
    try:
        return f"{float(val):,.2f}"
    except Exception:
        return "0.00"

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

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            IF OBJECT_ID('allotments', 'U') IS NULL
            CREATE TABLE allotments (
                id INT IDENTITY(1,1) PRIMARY KEY,
                date_created DATE,
                division_office NVARCHAR(100),
                funding_source NVARCHAR(100),
                project_description NVARCHAR(255),
                uacs_code NVARCHAR(50),
                uacs_description NVARCHAR(255),
                allotment_amount DECIMAL(18,2),
                remarks NVARCHAR(MAX)
            );
        """)
        cursor.execute("""
            IF OBJECT_ID('obligations', 'U') IS NULL
            CREATE TABLE obligations (
                id INT IDENTITY(1,1) PRIMARY KEY,
                allotment_id INT,
                date_created DATE,
                en_no NVARCHAR(100),
                ors_burs_no NVARCHAR(100),
                payee NVARCHAR(255),
                particulars NVARCHAR(MAX),
                amount DECIMAL(18,2),
                remarks NVARCHAR(MAX),
                centrally_managed NVARCHAR(10),
                FOREIGN KEY (allotment_id) REFERENCES allotments(id)
            );
        """)
        cursor.execute("""
            IF OBJECT_ID('disbursements', 'U') IS NULL
            CREATE TABLE disbursements (
                id INT IDENTITY(1,1) PRIMARY KEY,
                obligation_id INT,
                date_created DATE,
                dv_no NVARCHAR(100),
                particulars NVARCHAR(MAX),
                amount DECIMAL(18,2),
                remarks NVARCHAR(MAX),
                FOREIGN KEY (obligation_id) REFERENCES obligations(id)
            );
        """)
        conn.commit()
    finally:
        cursor.close()
        conn.close()

class TreeviewCellTooltip:
    def __init__(self, tree, column_id, get_text, delay=50, wraplength=450):
        self.tree = tree
        self.column_id = column_id
        self.get_text = get_text
        self.delay = delay
        self.wraplength = wraplength
        self.tip = None
        self._after_id = None
        self._current = None

        tree.bind("<Motion>", self._on_motion, add="+")
        tree.bind("<Leave>", self._hide, add="+")
        tree.bind("<ButtonPress>", self._hide, add="+")
        tree.bind("<MouseWheel>", self._hide, add="+")
        tree.bind("<Destroy>", self._hide, add="+")

    def _on_motion(self, event):
        row = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)

        if not row or col != self.column_id:
            self._hide()
            return

        if row == self._current:
            if self.tip:
                self.tip.geometry(f"+{event.x_root + 15}+{event.y_root + 15}")
            return

        self._hide()
        self._current = row
        self._after_id = self.tree.after(
            self.delay, lambda: self._show(row, event.x_root, event.y_root)
        )

    def _show(self, row, x_root, y_root):
        self._after_id = None
        text = self.get_text(row)
        if not text:
            return
        self.tip = tk.Toplevel(self.tree)
        self.tip.wm_overrideredirect(True)
        self.tip.attributes("-topmost", True)
        tk.Label(
            self.tip, text=text, justify="left", anchor="w",
            bg="#ffffe0", fg="#000000", relief="solid", borderwidth=1,
            font=("Calibri", 12), wraplength=self.wraplength, padx=8, pady=4
        ).pack()
        self.tip.geometry(f"+{x_root + 15}+{y_root + 15}")

    def _hide(self, event=None):
        if self._after_id:
            try:
                self.tree.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        if self.tip:
            try:
                self.tip.destroy()
            except Exception:
                pass
            self.tip = None
        self._current = None



class AutocompleteCombobox(ttk.Combobox):
    def set_completion_list(self, completion_list):
        self._completion_list = sorted(completion_list, key=str.lower)
        self.configure(values=self._completion_list)
        self.bind('<KeyRelease>', self._on_keyrelease)
        self._after_id = None  # Timer ID for delay

    def _on_keyrelease(self, event):
        # Ignore navigation keys
        if event.keysym in ("BackSpace", "Left", "Right", "Up", "Down", "Return", "Tab", "Shift_L", "Shift_R", "Control_L", "Control_R"):
            return

        # Cancel previous scheduled filter if exists
        if self._after_id:
            self.after_cancel(self._after_id)

        # Schedule filter after 300ms (adjust delay as needed)
        self._after_id = self.after(500, self._filter_values)

    def _filter_values(self):
        typed = self.get()
        cursor_position = self.index(tk.INSERT)

        # Auto-select if exact match (case-insensitive)
        for item in self._completion_list:
            if typed.lower() == item.lower():
                self.set(item)
                self.icursor(len(item))
                return

        # Substring matching
        matching = [item for item in self._completion_list if typed.lower() in item.lower()]

        # Update dropdown values
        self.configure(values=matching or self._completion_list)

        # Restore typed text
        self.delete(0, tk.END)
        self.insert(0, typed)
        self.icursor(cursor_position)

        # Open dropdown if matches exist
        if matching:
            self.event_generate('<Down>')


class ObligationForm(tk.Frame): 
    def __init__(self, parent, connection=None, dark_mode=False):
        bg_color = "#2c3e50" if dark_mode else "#f0f0f0"
        super().__init__(parent, bg=bg_color)
        self.bg = bg_color
        self.fg = "white" if dark_mode else "black"
        self.dark_mode = dark_mode
        self.connection = connection  # store the DB connection if needed
        
        # Color scheme
        self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
        self.fg = "#ecf0f1" if dark_mode else "#2c3e50"
        self.entry_bg = "#34495e" if dark_mode else "white"
        self.entry_fg = "#ecf0f1" if dark_mode else "black"
        self.tree_bg = "#2c3e50" if dark_mode else "white"
        self.tree_fg = "#ecf0f1" if dark_mode else "black"
        self.sel_bg = "#9370DB"
        self.sel_fg = "#ffffff"

        self.configure(bg=self.bg)
        create_tables()
        self.conn = get_connection()

        self.columns = ["Date Created", "Division", "Funding Source", "Project Description",
                        "UACS Code", "UACS Description", "Amount", "Remarks"]


        # Columns for obligations Treeview
        self.OBLIGATION_COLUMNS = [
            "Obligation Date",
            "MFO_PAP",
            "EN No",
            "ORS/BURS No",
            "Payee",
            "Obligation Particulars",
            "Obligation Amount",
            "Obligation Remarks",
            "Centrally Managed"  # ✅ new column
        ]

        self.filter_vars = {}
        self.obligation_filters = {}
        self.disbursement_filters = {}
        self.selected_allotment_id = None
        self.selected_obligation_id = None
        
        #FOR FILTERING AND PAGINATION
        self.allotment_current_page = 0        
        self.obligation_current_page = 0
        
        #FOR NEXT AND PREV DATA QUERY ONLY
        self._nav_only = False

        self.setup_treeview_style()

        # --- Wrapper to hold scrollable canvas and footer ---
        wrapper = tk.Frame(self, bg=self.bg)
        wrapper.pack(fill="both", expand=True)

        # --- Scrollable Canvas ---
        self.canvas = tk.Canvas(wrapper, borderwidth=0, highlightthickness=0, bg=self.bg)
        self.v_scroll_main = tk.Scrollbar(wrapper, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.v_scroll_main.set)

        self.v_scroll_main.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.main_frame = tk.Frame(self.canvas, bg=self.bg)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.main_frame, anchor="nw")

        self.main_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))

        # --- Top Bar ---
        # topbar = tk.Frame(self.main_frame, bg=self.bg)
        # topbar.pack(fill="x", pady=(5, 0))
        # tk.Button(topbar, text="🔄 Refresh", bg="#3A7BD5", fg="white", command=self.refresh_program).pack(side="right", padx=10)

        # --- Load widgets ---
        self.create_widgets()
        self.create_obligations_section()
        self.create_disbursement_section()
        self.load_allotments()

        # --- Fixed Footer (outside scrollable area) ---
        self.footer_frame = tk.Frame(self, bg=self.bg, height=30)
        self.footer_frame.pack(side="bottom", fill="x")

        self.available_var = tk.StringVar()
        self.available_obligation_var = tk.StringVar()

        tk.Label(self.footer_frame, textvariable=self.available_obligation_var, font=("Arial", 12, "bold"),
                 bg=self.bg, fg=self.fg).pack(side='right', padx=20)
        tk.Label(self.footer_frame, textvariable=self.available_var, font=("Arial", 12, "bold"),
                 bg=self.bg, fg=self.fg).pack(side='right', padx=20)

        self.update_available_label(0)
        self.update_available_obligation_label(0)


    def setup_treeview_style(self):
        style = ttk.Style()
        style.configure("Treeview",
                        background=self.tree_bg,
                        foreground=self.tree_fg,
                        fieldbackground=self.tree_bg,
                        rowheight=25,
                        font=("Helvetica", 9))
        style.map("Treeview",
                  background=[("selected", self.sel_bg)],
                  foreground=[("selected", self.sel_fg)])
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"), background="#3A7BD5", foreground="white")

    def center_window(self, window, width, height, top_offset=50):
        window.update_idletasks()
        x = (window.winfo_screenwidth() - width) // 2
        y = int(window.winfo_screenheight() * 0.15)
        window.geometry(f"{width}x{height}+{x}+{y}")

    def refresh_program(self):
        self.load_allotments()
        if self.selected_allotment_id:
            self.load_obligations()
            if self.selected_obligation_id:
                self.load_disbursements()


    #FILTER FROM ALLOTMENT FORM 
    def fetch_dropdown_values(self):
        cursor = self.conn.cursor()

        # Offices
        cursor.execute("SELECT office_name FROM offices ORDER BY office_name")
        self.office_list = [row[0] for row in cursor.fetchall()]

        # Funding Sources
        cursor.execute("SELECT source FROM funding_sources ORDER BY source")
        self.funding_source_list = [row[0] for row in cursor.fetchall()]

        # UACS
        cursor.execute("SELECT code, description FROM uacs ORDER BY code")
        uacs_rows = cursor.fetchall()
        self.uacs_list = [f"{code} - {desc}" for code, desc in uacs_rows]
        cursor.close()


    # --- Multiline popup helper ---
    def open_multiline_entry(self, parent, initial_text=""):
        top = tk.Toplevel(parent)
        top.title("Edit Text")
        text = tk.Text(top, width=50, height=5)
        text.pack(padx=10, pady=10)
        text.insert("1.0", initial_text)
        result = {"value": None}
        def ok():
            result["value"] = text.get("1.0", tk.END).strip()
            top.destroy()
        tk.Button(top, text="✅ OK", command=ok, bg="#27ae60", fg="white").pack(pady=(0,10))
        top.grab_set()
        top.wait_window()
        return result["value"]

    def _edit_multiline(self, entries, field):
        old = entries[field].var.get() if hasattr(entries[field], "var") else ""
        val = self.open_multiline_entry(entries[field], old)
        entries[field].var.set(val)


    def create_widgets(self):
        allotment_controls = tk.Frame(self.main_frame, bg=self.bg)
        allotment_controls.pack(fill='x', padx=10, pady=5)

        # topbar = tk.Frame(self.main_frame, bg=self.bg)
        # topbar.pack(fill="x", pady=(5, 0))
        tk.Button(allotment_controls, text="🔄 Refresh", bg="#3A7BD5", fg="white", command=self.refresh_program).pack(side="right", padx=10)

        ctk.CTkButton(
            allotment_controls,
            text="➕ Add Allotment",
            command=self.open_add_allotment,
            fg_color="#2563EB",
            hover_color="#306BEC",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)

        ctk.CTkButton(
            allotment_controls,
            text="🗑️ Delete Selected",
            command=self.delete_selected_allotments,
            fg_color="#DC2626",
            hover_color="#E23131",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)
    
        ctk.CTkButton(
            allotment_controls,
            text="📂 Import",
            command=self.import_allotments,
            fg_color="#2563EB",
            hover_color="#366FEA",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)
       
        ctk.CTkButton(
            allotment_controls,
            text="💾 Export",
            command=self.import_allotments,
            fg_color="#2563EB",
            hover_color="#366FEA",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(
            allotment_controls,
            text="🧹 Clear Filters",
            command=self.clear_allotment_filters,
            fg_color="#6B7280",
            hover_color="#767B85",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(
            allotment_controls,
            text="📊 Generate Report",
            command=lambda: ReportDialog(self, self.conn).show(),
            fg_color="#3A7BD5",
            hover_color="#005A9E",
            text_color="white",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)


        # --- Allotment Filters ---
        filter_frame = tk.Frame(self.main_frame, bg=self.bg)
        filter_frame.pack(fill='x', padx=10, pady=5)

        tk.Label(filter_frame, text="Date From", bg=self.bg, fg=self.fg, font=("Segoe UI", 9)).grid(row=0, column=0, padx=2, sticky="w")
        tk.Label(filter_frame, text="Date To", bg=self.bg, fg=self.fg, font=("Segoe UI", 9)).grid(row=0, column=1, padx=2, sticky="w")

        self.date_from = DateEntry(filter_frame, width=12, font=("Segoe UI", 9))
        self.date_from.grid(row=1, column=0, padx=2)

        self.date_to = DateEntry(filter_frame, width=12, font=("Segoe UI", 9))
        self.date_to.grid(row=1, column=1, padx=2)

        self.date_from.set_date(datetime.today().replace(month=1, day=1))
        self.date_to.set_date(datetime.today())

        self.date_from.bind("<<DateEntrySelected>>", lambda e: self.load_allotments(reset_page=True))
        self.date_to.bind("<<DateEntrySelected>>", lambda e: self.load_allotments(reset_page=True))
        
        self.date_from.bind("<Return>", lambda e: self.load_allotments(reset_page=True))
        self.date_to.bind("<Return>", lambda e: self.load_allotments(reset_page=True))

        for i, col in enumerate(self.columns[1:], 2):
            tk.Label(filter_frame, text=col, bg=self.bg, fg=self.fg, font=("Segoe UI", 9)).grid(row=0, column=i, padx=2, sticky="w")
            var = tk.StringVar()
            entry = tk.Entry(filter_frame, textvariable=var, width=25, bg="white", fg="black", font=("Segoe UI", 9), relief="solid", bd=1)
            entry.grid(row=1, column=i, padx=2)
            var.trace_add("write", lambda *_, c=col: self.load_allotments())
            self.filter_vars[col] = var
            
        # --- Allotment Table ---
        table_frame = tk.Frame(self.main_frame, bg=self.bg)
        table_frame.pack(fill='both', expand=False, padx=10, pady=5)

        self.allotment_total_var = tk.StringVar(value="Total: ₱0.00")
        tk.Label(table_frame, textvariable=self.allotment_total_var, font=("Segoe UI ", 13, "bold"), bg=self.bg, fg=self.fg).grid(row=0, column=1, sticky='e', padx=5)

        v_scroll = tk.Scrollbar(table_frame, orient="vertical")
        h_scroll = tk.Scrollbar(table_frame, orient="horizontal")
        
        #PAGINATION
        # self.page_info_var = tk.StringVar(value="Page 1 of 1")
        # tk.Button(table_frame, text="◀ Prev", command=self.prev_page, bg="#3A7BD5", fg="white").grid(row=0, column=2, padx=5)
        # tk.Button(table_frame, text="Next ▶", command=self.next_page, bg="#3A7BD5", fg="white").grid(row=0, column=3, padx=5)
        # tk.Label(table_frame, textvariable=self.page_info_var, font=("Segoe UI", 13, "bold"), bg=self.bg, fg=self.fg).grid(row=0, column=0, sticky='w', padx=10)

        style = tk.ttk.Style()
        #ALLOTMENT TREEVIEW
        style.configure("allotment.Treeview",background="#f5f5f5",foreground="#000000",rowheight=30,font=("Calibri", 13),borderwidth=0,relief="flat",fieldbackground="#f5f5f5")
        style.configure("allotment.Treeview.Heading",background="#000066",foreground="white",font=("Calibri", 14, "bold"),relief="flat",padding=(0, 8))

        self.allotment_tree_columns = self.columns + ["Audit Trail"]
        self.tree = tk.ttk.Treeview(
            table_frame,    
            style="allotment.Treeview",
            columns=self.allotment_tree_columns,
            show='headings',
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set,
            height=TABLE_HEIGHT,
            selectmode="extended"
        )
        self.tree.bind("<<TreeviewSelect>>", self.on_allotment_select)
        self.tree.grid(row=1, column=0, columnspan=3, sticky='nsew')
        v_scroll.config(command=self.tree.yview)
        h_scroll.config(command=self.tree.xview)
        v_scroll.grid(row=1, column=3, sticky='ns')
        h_scroll.grid(row=2, column=0, columnspan=3, sticky='ew')
        table_frame.grid_rowconfigure(1, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        for col in self.allotment_tree_columns:
            self.tree.heading(col, text=col, anchor="w")
            self.tree.column(col, width=120, anchor="w")
        self.tree.column("Audit Trail", width=110, anchor="center", stretch=False)

        self.tree.bind("<Double-1>", self.edit_allotment)
        self.tree.bind("<ButtonRelease-1>", self.on_allotment_tree_click)

        pagination_frame = tk.Frame(self.main_frame, bg=self.bg)
        pagination_frame.pack(fill='x', padx=10, pady=(0,10))
        
        pagination_frame.grid_columnconfigure(0, weight=1)
        
        #INFO
        self.record_info_var = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(pagination_frame, textvariable=self.record_info_var, font=("Segoe UI", 10, "bold"), bg=self.bg, fg=self.fg).grid(row=0, column=0, sticky='w')
        
        #COntrols 
        right_frame = tk.Frame(pagination_frame, bg=self.bg)
        right_frame.grid(row=0, column=1, sticky='e')
        
        self.allotment_page_info = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.allotment_page_info, font=("Segoe UI", 10, "bold"), bg=self.bg, fg=self.fg).pack(side="left", padx=3)
        
        self.allotment_prev_btn = tk.Button(right_frame, text="◀ Previous", command=self.allotment_prev_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.allotment_prev_btn.pack(side="left", padx=3)
        self.allotment_next_btn = tk.Button(right_frame, text="Next ▶", command=self.allotment_next_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.allotment_next_btn.pack(side="left", padx=3)

    def create_obligations_section(self):
        self.obligation_frame = tk.LabelFrame(self.main_frame, text="Obligations", bg=self.bg, fg=self.fg)
        self.obligation_frame.pack(fill="x", padx=10, pady=3)

        # --- Controls ---
        controls_frame = tk.Frame(self.obligation_frame, bg=self.bg)
        controls_frame.pack(fill='x', padx=5, pady=2)

        # button_style = {
        #     "bg": "#3A7BD5",
        #     "fg": "white",
        #     "activebackground": "#005A9E",
        #     "activeforeground": "white",
        #     "relief": "flat"
        # }

        # tk.Button(controls_frame, text="➕ Add Obligation", command=self.add_obligation, **button_style).pack(side="left", padx=3)
        # tk.Button(controls_frame, text="🗑️ Delete Selected", command=self.delete_selected_obligation, **button_style).pack(side="left", padx=3)
        # tk.Button(controls_frame, text="📂 Import", command=self.import_obligations, **button_style).pack(side="left", padx=3)
        # tk.Button(controls_frame, text="💾 Export", command=self.export_obligations, **button_style).pack(side="left", padx=3)
        # tk.Button(controls_frame, text="🧹 Clear Filters", command=self.clear_obligation_filters, **button_style).pack(side="left", padx=3)
        
        # tk.Button(
        #     controls_frame,
        #     text="➕ Add Obligation",
        #     command=self.add_obligation,
        #     bg="#2563EB",
        #     fg="white",
        #     activebackground="#1D4ED8",
        #     activeforeground="white",
        #     relief="flat",
        #     bd=0,
        #     font=("Segoe UI", 10, "bold"),
        #     padx=14,
        #     pady=2,
        #     cursor="hand2"
        # ).pack(side="left", padx=4)
        
        ctk.CTkButton(
            controls_frame,
            text="➕ Add Obligation",
            command=self.add_obligation,
            fg_color="#2563EB",
            hover_color="#306BEC",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)
        
        # tk.Button(
        #     controls_frame,
        #     text="🗑️ Delete Selected",
        #     command=self.delete_selected_obligation,
        #     bg="#DC2626",
        #     fg="white",
        #     activebackground="#B91C1C",
        #     activeforeground="white",
        #     relief="flat",
        #     bd=0,
        #     font=("Segoe UI", 10, "bold"),
        #     padx=14,
        #     pady=2,
        #     cursor="hand2"
        # ).pack(side="left", padx=4)
        
        ctk.CTkButton(
            controls_frame, 
            text="🗑️ Delete Selected",
            command=self.delete_selected_obligation,
            fg_color="#DC2626",
            hover_color="#DF3535",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)
        
        # tk.Button(controls_frame,
        #           text="📂 Import",
        #           command=self.import_obligations,
        #           bg="#2563EB",
        #           fg="white",
        #           activebackground="#1D4ED8",
        #           activeforeground="white",
        #           relief="flat",
        #           bd=0,
        #           font=("Segoe UI", 10, "bold"),
        #           padx=14,
        #           pady=2,
        #           cursor="hand2"
        # ).pack(side="left", padx=4)
        
        ctk.CTkButton(
            controls_frame, 
            text="📂 Import",
            command=self.import_obligations,
            fg_color="#2563EB",
            hover_color="#2F6BED",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)
        
        # tk.Button(
        #     controls_frame,
        #     text="💾 Export",
        #     command=self.export_obligations,
        #     bg="#2563EB",
        #     fg="white",
        #     activebackground="#1D4ED8",
        #     activeforeground="white",
        #     relief="flat",
        #     bd=0,
        #     font=("Segoe UI", 10, "bold"),
        #     padx=14,
        #     pady=2,
        #     cursor="hand2"
        # ).pack(side="left", padx=4)
        
        ctk.CTkButton(
            controls_frame, 
            text="💾 Export",
            command=self.export_obligations,
            fg_color="#2563EB",
            hover_color="#316AE5",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)

        # tk.Button(
        #     controls_frame,
        #     text="🧹 Clear Filters",
        #     command=self.clear_obligation_filters,
        #     bg="#6B7280",             
        #     fg="white",
        #     activebackground="#4B5563",
        #     activeforeground="white",
        #     relief="flat",
        #     bd=0,
        #     font=("Segoe UI", 10, "bold"),
        #     padx=14,
        #     pady=2,
        #     cursor="hand2"
        # ).pack(side="left", padx=4)
        
        ctk.CTkButton(
            controls_frame,
            text="🧹 Clear Filters",
            command=self.clear_obligation_filters,
            fg_color="#6B7280",
            hover_color="#757B85",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8
        ).pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(
            controls_frame,
            text="Duplicate Obligation",
            command=self.duplicate_obligated,
            fg_color="#17a2b8",
            hover_color="#128a9c",
            font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=8,
        ).pack(side="left", padx=5, pady=5)


        self.obligation_total_var = tk.StringVar(value="Total: ₱0.00")
        tk.Label(controls_frame, textvariable=self.obligation_total_var,
                 font=("Segoe UI", 13, "bold"), bg=self.bg, fg=self.fg).pack(side="right", padx=(20, 8))

        # --- Filters ---
        filter_frame = tk.Frame(self.obligation_frame, bg=self.bg)
        filter_frame.pack(fill='x', padx=5, pady=2)

        self.obligation_filters = {}

        for i, col in enumerate(self.OBLIGATION_COLUMNS):
            tk.Label(filter_frame, text=col, bg=self.bg, fg=self.fg, font=("Segoe UI", 9)).grid(row=0, column=i, padx=2, sticky="w")
            var = tk.StringVar()
            entry = tk.Entry(filter_frame, textvariable=var, width=25, font=("Segoe UI", 9), relief="solid", bd=1)
            entry.grid(row=1, column=i, padx=2)
            var.trace_add("write", lambda *_, c=col: self.load_obligations())
            self.obligation_filters[col] = var

        # --- Treeview Table ---
        table_frame = tk.Frame(self.obligation_frame, bg=self.bg)
        table_frame.pack(fill='x', padx=0, pady=0)

        v_scroll = ttk.Scrollbar(table_frame, orient="vertical")
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal")
        
        
        #OBLIGATIONS TREEVIEW 
        style = tk.ttk.Style()
        
        style.configure("obligation.Treeview", background="#f5f5f5",foreground="#000000", rowheight=30, font=("Calibri", 13), borderwidth=0, relief="flat", fieldbackground="#f5f5f5")
        style.configure("obligation.Treeview.Heading",background="#000066",foreground="white", font=("Calibri", 14, "bold"),relief="flat", padding=(0, 8))
        
        
        self.obligation_tree_columns = self.OBLIGATION_COLUMNS + ["Audit Trail"]
        self.obligation_tree = ttk.Treeview(
            table_frame,
            style="obligation.Treeview",
            columns=self.obligation_tree_columns,
            show='headings',
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set,
            height=TABLE_HEIGHT,
            selectmode="extended"
        )
        self.obligation_tree.grid(row=0, column=0, sticky='nsew')
        v_scroll.config(command=self.obligation_tree.yview)
        h_scroll.config(command=self.obligation_tree.xview)
        v_scroll.grid(row=0, column=1, sticky='ns')
        h_scroll.grid(row=1, column=0, sticky='ew')

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        for col in self.obligation_tree_columns:
            self.obligation_tree.heading(col, text=col, anchor="w")
            self.obligation_tree.column(col, width=120, anchor="w", stretch=True)

        self.obligation_tree.column("MFO_PAP", width=100, anchor="w", stretch=False)
        self.obligation_tree.column("Obligation Date", width=110, anchor="w", stretch=False)
        self.obligation_tree.column("EN No", width=90, anchor="w", stretch=False)
        self.obligation_tree.column("Payee", width=120, anchor="w", stretch=False)
        self.obligation_tree.column("Obligation Particulars", width=180, anchor="w", stretch=True)
        self.obligation_tree.column("Audit Trail", width=120, anchor="center", stretch=False)

        self.obligation_tree.bind("<Double-1>", self.on_obligation_double_click)
        self.obligation_tree.bind("<<TreeviewSelect>>", self.on_obligation_select)
        self.obligation_tree.bind("<ButtonRelease-1>", self.on_obligation_tree_click)
        
        pagination_frame = tk.Frame(self.obligation_frame, bg=self.bg)
        pagination_frame.pack(fill='x', padx=10, pady=(0,10))
        pagination_frame.grid_columnconfigure(0, weight=1)
        
        #INFO
        self.obligation_record_info_var = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(pagination_frame, textvariable=self.obligation_record_info_var, font=("Segoe UI", 10, "bold"), bg=self.bg, fg=self.fg).grid(row=0, column=0, sticky='w')
        
        #COntrols 
        right_frame = tk.Frame(pagination_frame, bg=self.bg)
        right_frame.grid(row=0, column=1, sticky='e')
        
        self.obligation_page_info_var = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.obligation_page_info_var, font=("Segoe UI", 10, "bold"), bg=self.bg, fg=self.fg).pack(side="left", padx=3)
        
        self.obligation_prev_btn = tk.Button(right_frame, text="◀ Previous", command=self.obligation_prev_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.obligation_prev_btn.pack(side="left", padx=3)
        self.obligation_next_btn = tk.Button(right_frame, text="Next ▶", command=self.obligation_next_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.obligation_next_btn.pack(side="left", padx=3)

    def create_disbursement_section(self):
        columns = ["Date Created", "DV No", "Particulars", "Amount", "Remarks"]
        self.disbursement_frame = tk.LabelFrame(self.main_frame, text="Disbursements", bg=self.bg, fg=self.fg)
        self.disbursement_frame.pack(fill="x", padx=10, pady=3)

        # --- Table Frame & Total ---
        table_frame = tk.Frame(self.disbursement_frame, bg=self.bg)
        table_frame.pack(fill='x', padx=0, pady=0)

        self.disbursement_total_var = tk.StringVar(value="Total: ₱0.00")
        tk.Label(table_frame, textvariable=self.disbursement_total_var, font=("Segoe UI", 13, "bold"),
                 bg=self.bg, fg=self.fg).grid(row=0, column=0, sticky="e", padx=10, pady=(0, 2), columnspan=2)

        #
        for col in columns:
            var = tk.StringVar()
            self.disbursement_filters[col] = var 

        # --- Table ---
        v_scroll = ttk.Scrollbar(table_frame, orient="vertical")
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal")
        
        
        #DISBURSEMENTS TREEVIEW
        style = tk.ttk.Style()
        
        style.configure("disbursement.Treeview", background="#f5f5f5",foreground="#000000",rowheight=30, font=("Calibri", 13), borderwidth=0, relief="flat",fieldbackground="#f5f5f5")
        style.configure("disbursement.Treeview.Heading", background="#000066", foreground="white", font=("Calibri", 14, "bold"), relief="flat", padding=(0, 8))
        
        

        self.disbursement_tree = ttk.Treeview(
            table_frame,
            style="disbursement.Treeview",
            columns=columns,
            show='headings',
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set,
            height=TABLE_HEIGHT,
            selectmode="extended"
        )
        self.disbursement_tree.grid(row=1, column=0, sticky='nsew')
        v_scroll.config(command=self.disbursement_tree.yview)
        h_scroll.config(command=self.disbursement_tree.xview)
        v_scroll.grid(row=1, column=1, sticky='ns')
        h_scroll.grid(row=2, column=0, sticky='ew')

        table_frame.grid_rowconfigure(1, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        for col in columns:
            self.disbursement_tree.heading(col, text=col, anchor="w")
            self.disbursement_tree.column(col, width=120, anchor="w")

        self.disbursement_tree.bind("<Double-1>", self.on_disbursement_double_click)


    # -
    def clear_allotment_filters(self):
        self.date_from.set_date(datetime.today().replace(month=1, day=1))
        self.date_to.set_date(datetime.today())
        for var in self.filter_vars.values():
            var.set("")
        self.load_allotments()

    def clear_obligation_filters(self):
        for var in self.obligation_filters.values():
            var.set("")
        self.load_obligations()

    def clear_disbursement_filters(self):
        for var in self.disbursement_filters.values():
            var.set("")
        self.load_disbursements()

    # ---- Allotment Functions ----
    #FIRST LOAD_ALLOTMENTS CODE
    # def load_allotments(self):
    #     self.tree.delete(*self.tree.get_children())
    #     query = "SELECT * FROM allotments"
    #     cursor = self.conn.cursor()
    #     cursor.execute(query)
    #     rows = cursor.fetchall()
    #     total_amt = 0
    #     for row in rows:
    #         id_, date, div, fs, proj, code, desc, amt, rem = row
    #         date_str = date.strftime('%Y-%m-%d') if date else ""
    #         from_date = self.date_from.get_date()
    #         to_date = self.date_to.get_date()
    #         try:
    #             date_obj = datetime.strptime(str(date_str), "%Y-%m-%d").date()
    #         except Exception:
    #             continue
    #         if not (from_date <= date_obj <= to_date):
    #             continue
    #         match = True
    #         data = {
    #             "Date Created": date_str, "Division": div, "Funding Source": fs, "Project Description": proj,
    #             "UACS Code": code, "UACS Description": desc, "Amount": f"{amt:,.2f}", "Remarks": rem or ""
    #         }
    #         for col, var in self.filter_vars.items():
    #             val = var.get().strip()
    #             if val:
    #                 content = str(data[col])
    #                 if val.startswith("<"):
    #                     try:
    #                         if not float(content.replace(',', '').replace('₱', '')) < float(val[1:]):
    #                             match = False
    #                     except Exception:
    #                         match = False
    #                 elif val.startswith(">"):
    #                     try:
    #                         if not float(content.replace(',', '').replace('₱', '')) > float(val[1:]):
    #                             match = False
    #                     except Exception:
    #                         match = False
    #                 elif val.startswith("\"") and val.endswith("\""):
    #                     if val[1:-1].lower() != content.lower():
    #                         match = False
    #                 else:
    #                     if val.lower() not in content.lower():
    #                         match = False
    #         if match:
    #             values = [date_str, div, fs, proj, code, desc, f"{amt:,.2f}", rem or ""]
    #             self.tree.insert('', 'end', iid=str(id_), values=values)
    #             try:
    #                 if amt is not None:
    #                     total_amt += float(amt)
    #             except Exception:
    #                 pass
    #     cursor.close()
    #     self.allotment_total_var.set(f"Total: ₱{total_amt:,.2f}")
    
    
        
    def load_allotments(self, reset_page=False):
        self.tree.delete(*self.tree.get_children())

        cursor = self.conn.cursor()

        start_date = self.date_from.get_date()
        end_date = self.date_to.get_date()
        
        where_clauses = []
        query_params = []

        #filter
        where_clauses.append("CAST(date_created AS DATE) BETWEEN ? AND ?")
        query_params.append(start_date)
        query_params.append(end_date)

        column_mapping = {
            "Date Created": "date_created",
            "Division": "division_office",
            "Funding Source": "funding_source",
            "Project Description": "project_description",
            "UACS Code": "uacs_code",
            "UACS Description": "uacs_description",
            "Amount": "allotment_amount",
            "Remarks": "remarks"
        }

        filters_active = False

        #filters
        for column_label, filter_var in self.filter_vars.items():

            filter_value = filter_var.get().strip()

            if not filter_value:
                continue

            filters_active = True  

            database_column = column_mapping[column_label]

            # LESS THAN
            if filter_value.startswith("<"):
                try:
                    number_value = float(filter_value[1:])
                    where_clauses.append(f"{database_column} < ?")
                    query_params.append(number_value)
                except Exception:
                    pass

            # GREATER THAN
            elif filter_value.startswith(">"):
                try:
                    number_value = float(filter_value[1:])
                    where_clauses.append(f"{database_column} > ?")
                    query_params.append(number_value)
                except Exception:
                    pass

            # EXACT MATCH
            elif filter_value.startswith("\"") and filter_value.endswith("\""):
                exact_value = filter_value[1:-1]
                where_clauses.append(f"{database_column} = ?")
                query_params.append(exact_value)

            # LIKE SEARCH
            else:
                if database_column == "uacs_code":
                    where_clauses.append(f"{database_column} LIKE ?")
                    query_params.append(f"{filter_value}%")
                else:
                    where_clauses.append(f"{database_column} LIKE ?")
                    query_params.append(f"%{filter_value}%")

        # reset only when searching/filtering
        if reset_page:
            self.allotment_current_page = 0

        if len(where_clauses) > 0:
            where_sql = "WHERE " + " AND ".join(where_clauses)
        else:
            where_sql = ""
            
        count_allotment = f"""SELECT COUNT(*) FROM allotments {where_sql} """
        
        # cursor.execute(count_allotment, query_params)
        # total_records = cursor.fetchone()[0]

        # self.last_total_records = total_records

        if not self._nav_only:
            cursor.execute(count_allotment, query_params)
            total_records = cursor.fetchone()[0]
            self.last_total_records = total_records
        else:
            total_records = self.last_total_records

        # pagination validation
        page_size = 8
        total_pages = max(1, (total_records + page_size - 1) // page_size)

        # FIX INVALID PAGE
        if self.allotment_current_page >= total_pages:
            self.allotment_current_page = total_pages - 1

        if self.allotment_current_page < 0:
            self.allotment_current_page = 0

        sum_query = f"""
            SELECT ISNULL(SUM(allotment_amount), 0)
            FROM allotments
            {where_sql}
        """
        # cursor.execute(sum_query, query_params)
        # total_amount = cursor.fetchone()[0]

        if not self._nav_only:
            cursor.execute(sum_query, query_params)
            total_amount = cursor.fetchone()[0]
        else:
            try:
                total_amount = self._last_total_amount
            except:
                cursor.execute(sum_query, query_params)
                total_amount = cursor.fetchone()[0]
                self._last_total_amount = total_amount

        # paginate data
        offset_value = self.allotment_current_page * page_size

        data_query = f"""
            SELECT
                id,
                date_created,
                division_office,
                funding_source,
                project_description,
                uacs_code,
                uacs_description,
                allotment_amount,
                remarks
            FROM allotments
            {where_sql}
            ORDER BY allotment_amount DESC
            OFFSET ? ROWS FETCH NEXT 8 ROWS ONLY
        """

        cursor.execute(data_query, query_params + [offset_value])
        rows = cursor.fetchall()

        print("ROWS RETURNED:", len(rows))

        for row in rows:

            record_id = row[0]
            date_created = row[1]
            division = row[2]
            funding_source = row[3]
            project_description = row[4]
            uacs_code = row[5]
            uacs_description = row[6]
            amount = row[7]
            remarks = row[8]

            date_string = date_created.strftime('%Y-%m-%d') if date_created else ""
            formatted_amount = f"{amount:,.2f}" if amount else "0.00"
            
            self.tree.insert(
                "",
                "end",
                iid=str(record_id),
                values=[
                    date_string,
                    division,
                    funding_source,
                    project_description,
                    uacs_code,
                    uacs_description,
                    formatted_amount,
                    remarks or "",
                    "🕘 View"
                ]
            )

        cursor.close()

        # pagination 
        if total_pages < 1:
            total_pages = 1

        start_record = (self.allotment_current_page * page_size) + 1
        end_record = (self.allotment_current_page + 1) * page_size

        if end_record > total_records:
            end_record = total_records

        self.allotment_page_info.set(f"Page {self.allotment_current_page + 1} of {total_pages}")

        if total_records == 0:
            self.record_info_var.set("Showing 0–0 of 0")
        else:
            self.record_info_var.set(f"Showing {start_record}–{end_record} of {total_records}")

        self.allotment_total_var.set(f"Total: ₱{float(total_amount):,.2f}")
        
        print("TOTAL RECORDS:", total_records)
        print("TOTAL PAGES:", total_pages)
        print("OFFSET VALUE:", offset_value)


    def allotment_next_page(self):

        total_records = getattr(self, "last_total_records", 0)
        total_pages = max(1, (total_records + 8 - 1) // 8)

        if self.allotment_current_page + 1 < total_pages:
            self.allotment_current_page += 1
            self._nav_only = True
            self.load_allotments(reset_page=False)
            self._nav_only = False


    def allotment_prev_page(self):
        if self.allotment_current_page > 0:
            self.allotment_current_page -= 1
            self._nav_only = True
            self.load_allotments(reset_page=False)
            self._nav_only = False       
            
            
    def open_add_allotment(self):
        self.fetch_dropdown_values()
        self._open_allotment_form()

    def edit_allotment(self, event):
        if self.tree.identify_column(event.x) == f"#{len(self.allotment_tree_columns)}":
            return
        selected_items = self.tree.selection()
        if not selected_items:
            return
        allotment_id = self.tree.focus()
        allotment_values = self.tree.item(allotment_id, "values")
        self.fetch_dropdown_values()
        self._open_allotment_form(allotment_id, allotment_values)
 
    def on_allotment_tree_click(self, event):
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        if self.tree.identify_column(event.x) != f"#{len(self.allotment_tree_columns)}":
            return
        clicked_allotment_id = self.tree.identify_row(event.y)
        if not clicked_allotment_id:
            return
        self.open_audit_trail("Budget Utilization - Allotment Table", clicked_allotment_id)

    def open_audit_trail(self, table_name, record_id, record_label="Allotment", audit_field_names=None):
        try:
            audit_cursor = self.conn.cursor()
            audit_cursor.execute(
                "SELECT * FROM audit_trail WHERE table_name = ? AND record_id = ?",
                (table_name, str(record_id))
            )
            audit_rows = audit_cursor.fetchall()
            audit_column_names = [column[0] for column in audit_cursor.description]
            audit_column_types = [column[1] for column in audit_cursor.description]
            audit_cursor.close()
        except Exception as error:
            messagebox.showerror("Error", f"Failed to load audit trail: {error}")
            return

        timestamp_column_index = next(
            (position for position, column_type in enumerate(audit_column_types)
             if column_type in (datetime, date)),
            None
        )
        column_index_by_name = {name: position for position, name in enumerate(audit_column_names)}

        if timestamp_column_index is not None:
            audit_rows.sort(
                key=lambda audit_row: audit_row[timestamp_column_index] or datetime.min,
                reverse=True
            )
        elif "id" in column_index_by_name:
            audit_rows.sort(
                key=lambda audit_row: audit_row[column_index_by_name["id"]],
                reverse=True
            )

        # ---- Helpers ----
        if audit_field_names is None:
            audit_field_names = [
                "Date Created", "Division", "Funding Source", "Project Description",
                "UACS Code", "UACS Description", "Amount", "Remarks"
            ]
        field_names_pattern = "|".join(re.escape(field_name) for field_name in audit_field_names)
        next_field_lookahead = rf"(?=; (?:{field_names_pattern}): '|$)"

        def parse_audit_details(details_text):
            details_text = details_text or ""
            details_text = re.sub(
                rf"^Reference [^:]+: '.*?'; (?=(?:{field_names_pattern}): '|No field changes)",
                "", details_text, count=1, flags=re.S
            )
            update_matches = re.findall(
                rf"({field_names_pattern}): '(.*?)' -> '(.*?)'{next_field_lookahead}",
                details_text, re.S
            )
            if update_matches:
                return [(field_name, old_value, new_value)
                        for field_name, old_value, new_value in update_matches]
            snapshot_matches = re.findall(
                rf"({field_names_pattern}): '(.*?)'{next_field_lookahead}",
                details_text, re.S
            )
            return [(field_name, "", field_value) for field_name, field_value in snapshot_matches]

        def format_audit_value(field_name, raw_value):
            if raw_value == "":
                return "—"
            if field_name in ("Amount", "Obligation Amount"):
                try:
                    return f"₱{float(raw_value.replace(',', '')):,.2f}"
                except Exception:
                    return raw_value
            return raw_value.replace("\n", " ")

        action_display_labels = {"CREATE": "Created", "UPDATE": "Updated", "DELETE": "Deleted"}

        # ---- Window ----
        audit_window = ctk.CTkToplevel(self)
        audit_window.title("Audit Trail")
        audit_window.resizable(False, False)
        audit_window.transient(self)
        self.center_window(audit_window, 950, 650)
        audit_window.after(50, audit_window.grab_set)

        header_frame = ctk.CTkFrame(audit_window, fg_color="#185FA5", corner_radius=0, height=56)
        header_frame.pack(fill="x", side="top")
        header_frame.pack_propagate(False)
        ctk.CTkLabel(
            header_frame, text=f"Audit Trail  •  {record_label} ID {record_id}",
            font=ctk.CTkFont(size=20, weight="bold"), text_color="white",
        ).pack(side="left", padx=20)

        audit_style = ttk.Style()
        audit_style.configure("audit.Treeview", rowheight=28, font=("Calibri", 12))
        audit_style.configure("audit.Treeview.Heading", background="#000066", foreground="white",
                              font=("Calibri", 13, "bold"), relief="flat")

        section_label_font = ctk.CTkFont(family="Calibri", size=14, weight="bold")

        # ---- Top: history list ----
        ctk.CTkLabel(audit_window, text="History", font=section_label_font, anchor="w").pack(
            fill="x", padx=20, pady=(12, 0))
        history_frame = tk.Frame(audit_window)
        history_frame.pack(fill="x", padx=20, pady=(4, 5))

        history_columns = ["Date/Time", "User", "Action", "Summary"]
        history_tree = ttk.Treeview(history_frame, columns=history_columns, show="headings",
                                    style="audit.Treeview", height=7)
        history_scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=history_tree.yview)
        history_tree.configure(yscrollcommand=history_scrollbar.set)
        history_tree.grid(row=0, column=0, sticky="nsew")
        history_scrollbar.grid(row=0, column=1, sticky="ns")
        history_frame.grid_columnconfigure(0, weight=1)

        history_column_widths = {"Date/Time": 190, "User": 200, "Action": 100, "Summary": 420}
        for column_name in history_columns:
            history_tree.heading(column_name, text=column_name, anchor="w")
            history_tree.column(column_name, width=history_column_widths[column_name], anchor="w")

        history_tree.tag_configure("CREATE", background="#e8f5e9")
        history_tree.tag_configure("UPDATE", background="#fff8e1")
        history_tree.tag_configure("DELETE", background="#fdecea")

        # ---- Bottom: before/after table ----
        ctk.CTkLabel(audit_window, text="What Changed", font=section_label_font, anchor="w").pack(
            fill="x", padx=20, pady=(8, 0))
        changes_frame = tk.Frame(audit_window)
        changes_frame.pack(fill="both", expand=True, padx=20, pady=(4, 5))

        change_columns = ["Field", "Before", "After"]
        changes_tree = ttk.Treeview(changes_frame, columns=change_columns, show="headings",
                                    style="audit.Treeview", height=7)
        changes_scrollbar = ttk.Scrollbar(changes_frame, orient="vertical", command=changes_tree.yview)
        changes_tree.configure(yscrollcommand=changes_scrollbar.set)
        changes_tree.grid(row=0, column=0, sticky="nsew")
        changes_scrollbar.grid(row=0, column=1, sticky="ns")
        changes_frame.grid_rowconfigure(0, weight=1)
        changes_frame.grid_columnconfigure(0, weight=1)

        change_column_widths = {"Field": 180, "Before": 340, "After": 340}
        for column_name, column_width in change_column_widths.items():
            changes_tree.heading(column_name, text=column_name, anchor="w")
            changes_tree.column(column_name, width=column_width, anchor="w")

        # ---- Fill history list ----
        parsed_changes_by_row = {}
        summary_by_row = {}
        for row_number, audit_row in enumerate(audit_rows):
            row_iid = str(row_number)
            timestamp_text = audit_row[timestamp_column_index] if timestamp_column_index is not None else ""
            if isinstance(timestamp_text, datetime):
                timestamp_text = timestamp_text.strftime("%b %d, %Y  %I:%M %p")

            action_code = str(audit_row[column_index_by_name["action_name"]] or "").upper()
            field_changes = parse_audit_details(audit_row[column_index_by_name["details"]])
            parsed_changes_by_row[row_iid] = (action_code, field_changes)

            if action_code == "UPDATE":
                if field_changes:
                    summary_text = "Changed: " + ", ".join(
                        field_name for field_name, _, _ in field_changes)
                else:
                    summary_text = "No field changes"
            elif action_code == "CREATE":
                summary_text = f"New {record_label.lower()} created"
            elif action_code == "DELETE":
                summary_text = f"{record_label} deleted"
            else:
                summary_text = ""

            summary_by_row[row_iid] = summary_text
            
            history_tree.insert("", "end", iid=row_iid, tags=(action_code,), values=[
                timestamp_text,
                audit_row[column_index_by_name["user_full_name"]] or "",
                action_display_labels.get(action_code, action_code),
                summary_text
            ])

        def on_history_row_selected(_event):
            selected_history_rows = history_tree.selection()
            changes_tree.delete(*changes_tree.get_children())
            if not selected_history_rows:
                return
            action_code, field_changes = parsed_changes_by_row[selected_history_rows[0]]
            if not field_changes:
                changes_tree.insert("", "end", values=["No field changes", "", ""])
                return
            for field_name, old_value, new_value in field_changes:
                if action_code == "DELETE":
                    changes_tree.insert("", "end", values=[
                        field_name, format_audit_value(field_name, new_value), "—"])
                elif action_code == "CREATE":
                    changes_tree.insert("", "end", values=[
                        field_name, "—", format_audit_value(field_name, new_value)])
                else:
                    changes_tree.insert("", "end", values=[
                        field_name,
                        format_audit_value(field_name, old_value),
                        format_audit_value(field_name, new_value)])

        history_tree.bind("<<TreeviewSelect>>", on_history_row_selected)
        TreeviewCellTooltip(
            history_tree,
            "#4",
            lambda iid: summary_by_row.get(iid, "")
        )
        if audit_rows:
            history_tree.selection_set("0")
        else:
            changes_tree.insert("", "end", values=[f"No audit records found for this {record_label.lower()}.", "", ""])

        footer_frame = ctk.CTkFrame(audit_window, fg_color="transparent")
        footer_frame.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkButton(footer_frame, text="Close", width=100, command=audit_window.destroy).pack(side="right")
        
    # ---- Allotment Form with Multiline Remarks ----
    # def _open_allotment_form(self, id_=None, values=None):
    #     window = tk.Toplevel(self)
    #     window.title("Edit Allotment" if id_ else "Add Allotment")
    #     self.center_window(window, 750, 500)

    #     fields = [
    #         "Date Created", "Division", "Funding Source", "Project Description",
    #         "UACS Code", "UACS Description", "Amount", "Remarks"
    #     ]
    #     field_to_col = {
    #         "Date Created": 0,
    #         "Division": 1,
    #         "Funding Source": 2,
    #         "Project Description": 3,
    #         "UACS Code": 4,
    #         "UACS Description": 5,
    #         "Amount": 6,
    #         "Remarks": 7,
    #     }



    #     entries = {}
    #     for i, field in enumerate(fields):
    #         ttk.Label(window, text=field).grid(row=i, column=0, sticky="nw", padx=10, pady=5)  # "nw" for top-left alignment

    #         if field == "Date Created":
    #             entry = DateEntry(window, width=37)
    #             if values:
    #                 entry.set_date(datetime.strptime(values[0], "%Y-%m-%d"))
    #             entry.grid(row=i, column=1, padx=10, pady=5, sticky="w")

    #         elif field in ("Remarks", "Project Description"):
    #             entry = tk.Text(window, width=29, height=3)
    #             if values:
    #                 entry.insert("1.0", values[field_to_col[field]] or "")
    #             entry.grid(row=i, column=1, padx=10, pady=5, sticky="w")

    #         elif field == "Division":
    #             entry = AutocompleteCombobox(window, width=37)
    #             entry.set_completion_list(self.office_list)
    #             if values:
    #                 entry.set(values[field_to_col[field]])
    #             entry.grid(row=i, column=1, padx=10, pady=5, sticky="w")

    #         elif field == "Funding Source":
    #             entry = AutocompleteCombobox(window, width=37)
    #             entry.set_completion_list(self.funding_source_list)
    #             if values:
    #                 entry.set(values[field_to_col[field]])
    #             entry.grid(row=i, column=1, padx=10, pady=5, sticky="w")

    #         elif field == "UACS Code":
    #             entry = AutocompleteCombobox(window, width=37)
    #             entry.set_completion_list(self.uacs_list)
    #             if values:
    #                 code = values[field_to_col[field]]
    #                 for item in self.uacs_list:
    #                     if item.startswith(code + " "):
    #                         entry.set(item)
    #                         break
    #             entry.grid(row=i, column=1, padx=10, pady=5, sticky="w")

    #         elif field == "UACS Description":
    #             entry = ttk.Entry(window, width=38, state="readonly")
    #             if values:
    #                 entry.config(state="normal")
    #                 entry.insert(0, values[field_to_col[field]])
    #                 entry.config(state="readonly")
    #             entry.grid(row=i, column=1, padx=10, pady=5, sticky="w")

    #         else:
    #             entry = ttk.Entry(window, width=38)
    #             if values:
    #                 entry.insert(0, values[field_to_col[field]])
    #             entry.grid(row=i, column=1, padx=10, pady=5, sticky="w")

    #         entries[field] = entry

    #     # Bind UACS selection to update description
    #     def on_uacs_select(event):
    #         selected = entries["UACS Code"].get()
    #         if " - " in selected:
    #             _, desc = selected.split(" - ", 1)
    #             entries["UACS Description"].config(state="normal")
    #             entries["UACS Description"].delete(0, tk.END)
    #             entries["UACS Description"].insert(0, desc.strip())
    #             entries["UACS Description"].config(state="readonly")

    #     entries["UACS Code"].bind("<<ComboboxSelected>>", on_uacs_select)

    #     def get_field_value(field):
    #         if field in ("Remarks", "Project Description"):
    #             return entries[field].get("1.0", tk.END).strip()
    #         elif field == "Date Created":
    #             return entries[field].get_date()
    #         else:
    #             return entries[field].get().strip()

    #     def save():
    #         try:
    #             # 🧾 Fetch typed values
    #             division = get_field_value("Division").strip()
    #             funding = get_field_value("Funding Source").strip()
    #             uacs_combined = get_field_value("UACS Code").strip()
    #             uacs_description = get_field_value("UACS Description").strip()

    #             # 🧠 Advanced validation (case-insensitive match)
    #             if division.lower() not in [item.lower() for item in self.office_list]:
    #                 messagebox.showwarning("Invalid Entry", f"Division '{division}' is not in the list.")
    #                 return
    #             if funding.lower() not in [item.lower() for item in self.funding_source_list]:
    #                 messagebox.showwarning("Invalid Entry", f"Funding Source '{funding}' is not in the list.")
    #                 return
    #             if uacs_combined.lower() not in [item.lower() for item in self.uacs_list]:
    #                 messagebox.showwarning("Invalid Entry", f"UACS Code '{uacs_combined}' is not in the list.")
    #                 return

    #             # ✅ Extract UACS code only (e.g., from "123456 - Something")
    #             uacs_code = uacs_combined.split(" - ")[0].strip()

    #             cursor = self.conn.cursor()
    #             if id_:
    #                 cursor.execute("""
    #                     UPDATE allotments SET date_created=?, division_office=?, funding_source=?, project_description=?,
    #                         uacs_code=?, uacs_description=?, allotment_amount=?, remarks=? WHERE id=?
    #                 """, (
    #                     get_field_value("Date Created"),
    #                     division,
    #                     funding,
    #                     get_field_value("Project Description"),
    #                     uacs_code,
    #                     uacs_description,
    #                     float(get_field_value("Amount").replace(",", "")),
    #                     get_field_value("Remarks"),
    #                     id_
    #                 ))
    #                 messagebox.showinfo("Success", "✅ Allotment updated successfully!")
    #             else:
    #                 cursor.execute("""
    #                     INSERT INTO allotments (date_created, division_office, funding_source, project_description,
    #                         uacs_code, uacs_description, allotment_amount, remarks)
    #                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    #                 """, (
    #                     get_field_value("Date Created"),
    #                     division,
    #                     funding,
    #                     get_field_value("Project Description"),
    #                     uacs_code,
    #                     uacs_description,
    #                     float(get_field_value("Amount").replace(",", "")),
    #                     get_field_value("Remarks")
    #                 ))
    #                 #messagebox.showinfo("Success", "✅ Allotment added successfully!")
    #                 messagebox.showinfo("Success", "Added Successfully! Please Review!")
    #             self.conn.commit()
    #             window.destroy()
    #             self.load_allotments()
    #         except Exception as e:
    #             messagebox.showerror("Error", f"Failed to save: {e}")

    #     ttk.Button(window, text="Save", command=save).grid(row=len(fields), column=0, columnspan=2, pady=10)
    
    def _open_allotment_form(self, id_=None, values=None):
        window = ctk.CTkToplevel(self)
        window.withdraw()
        window.title("Edit Allotment" if id_ else "Add Allotment")
        window.resizable(False, False)
        window.transient(self)

        fields = [
            "Date Created", "Division", "Funding Source", "Project Description",
            "UACS Code", "UACS Description", "Amount", "Remarks"
        ]
        field_to_col = {
            "Date Created": 0, "Division": 1, "Funding Source": 2,
            "Project Description": 3, "UACS Code": 4, "UACS Description": 5,
            "Amount": 6, "Remarks": 7,
        }

        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_label = ("Segoe UI", 10)
        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        label_font = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")

        # ---------- Header ----------
        header = ctk.CTkFrame(window, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(
            title_box, text="Edit Allotment" if id_ else "Add Allotment",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title_box,
            text="Update the allotment details below" if id_
                 else "Fill in the details to record a new allotment",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#D6E6F5", anchor="w",
        ).pack(fill="x")

        # ---------- Footer frame (dapat mauna sa body) ----------
        footer = ctk.CTkFrame(window, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        # ---------- Body ----------
        content_frame = ctk.CTkScrollableFrame(window, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(14, 0))

        details_card = ctk.CTkFrame(
            content_frame, fg_color=COLOR_CARD, corner_radius=10,
            border_width=1, border_color=COLOR_CARD_BORDER,
        )
        details_card.pack(fill="x", padx=8)
        ctk.CTkLabel(details_card, text="Allotment Details", font=font_title,
                     text_color=COLOR_TEXT, anchor="w").pack(fill="x", padx=18, pady=(16, 4))
        ctk.CTkFrame(details_card, height=2, width=36, fg_color=COLOR_PRIMARY, corner_radius=1).pack(
            anchor="w", padx=18, pady=(0, 6))

        body = ctk.CTkFrame(details_card, fg_color="transparent")
        body.pack(fill="x", padx=10, pady=(0, 12))
        body.grid_columnconfigure(0, weight=1, uniform="form")
        body.grid_columnconfigure(1, weight=1, uniform="form")

        entries = {}

        def add_field(field, row, col, colspan=1, widget_factory=None):
            wrapper = ctk.CTkFrame(body, fg_color="transparent")
            wrapper.grid(row=row, column=col, columnspan=colspan, sticky="nsew", padx=8, pady=6)
            ctk.CTkLabel(wrapper, text=field, font=label_font,
                         text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
            widget = widget_factory(wrapper)
            if isinstance(widget, tk.Text):
                widget.pack(fill="x")
            else:
                widget.pack(fill="x", ipady=3)
            entries[field] = widget

        def make_text(parent, initial=""):
            w = tk.Text(
                parent, font=font_label, height=3, wrap="word",
                relief="solid", borderwidth=1, padx=6, pady=5,
                highlightthickness=1, highlightbackground="#C9D1DB", highlightcolor=COLOR_PRIMARY,
            )
            w.insert("1.0", initial or "")
            return w

        def make_date(parent):
            w = DateEntry(parent, width=27, font=font_label,
                          background=COLOR_PRIMARY, foreground="white", borderwidth=1,
                          date_pattern="yyyy-mm-dd")
            if values:
                w.set_date(datetime.strptime(values[0], "%Y-%m-%d"))
            return w
        add_field("Date Created", 0, 0, widget_factory=make_date)

        def make_division(parent):
            w = AutocompleteCombobox(parent, font=font_label)
            w.set_completion_list(self.office_list)
            if values:
                w.set(values[field_to_col["Division"]])
            return w
        add_field("Division", 0, 1, widget_factory=make_division)

        def make_funding(parent):
            w = AutocompleteCombobox(parent, font=font_label)
            w.set_completion_list(self.funding_source_list)
            if values:
                w.set(values[field_to_col["Funding Source"]])
            return w
        add_field("Funding Source", 1, 0, widget_factory=make_funding)

        def make_uacs_code(parent):
            w = AutocompleteCombobox(parent, font=font_label)
            w.set_completion_list(self.uacs_list)
            if values:
                code = values[field_to_col["UACS Code"]]
                for item in self.uacs_list:
                    if item.startswith(code + " "):
                        w.set(item)
                        break
            return w
        add_field("UACS Code", 1, 1, widget_factory=make_uacs_code)

        def make_uacs_desc(parent):
            w = ttk.Entry(parent, font=font_label)
            if values:
                w.insert(0, values[field_to_col["UACS Description"]] or "")
            w.configure(state="readonly")
            return w
        add_field("UACS Description", 2, 0, widget_factory=make_uacs_desc)

        def make_amount(parent):
            w = ttk.Entry(parent, font=font_label)
            if values:
                w.insert(0, values[field_to_col["Amount"]])
            return w
        add_field("Amount", 2, 1, widget_factory=make_amount)

        def make_proj_desc(parent):
            return make_text(parent, values[field_to_col["Project Description"]] if values else "")
        add_field("Project Description", 3, 0, colspan=2, widget_factory=make_proj_desc)

        def make_remarks(parent):
            return make_text(parent, values[field_to_col["Remarks"]] if values else "")
        add_field("Remarks", 4, 0, colspan=2, widget_factory=make_remarks)

        tab_order = [entries[f] for f in fields]

        def make_tab_handler(next_widget):
            def handler(event):
                next_widget.focus_set()
                return "break"
            return handler

        for idx, widget in enumerate(tab_order):
            if idx + 1 < len(tab_order):
                widget.bind("<Tab>", make_tab_handler(tab_order[idx + 1]))
                
        def forward_scroll(event):
            content_frame._parent_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"

        for combo_field in ("Division", "Funding Source", "UACS Code"):
            entries[combo_field].bind("<MouseWheel>", forward_scroll)        

        def on_uacs_select(event):
            selected = entries["UACS Code"].get()
            if " - " in selected:
                _, desc = selected.split(" - ", 1)
                entries["UACS Description"].configure(state="normal")
                entries["UACS Description"].delete(0, "end")
                entries["UACS Description"].insert(0, desc.strip())
                entries["UACS Description"].configure(state="readonly")

        entries["UACS Code"].bind("<<ComboboxSelected>>", on_uacs_select)

        def get_field_value(field):
            if field in ("Remarks", "Project Description"):
                return entries[field].get("1.0", "end").strip()
            elif field == "Date Created":
                return entries[field].get_date()
            else:
                return entries[field].get().strip()

        def save():
            try:
                division = get_field_value("Division").strip()
                funding = get_field_value("Funding Source").strip()
                uacs_combined = get_field_value("UACS Code").strip()
                uacs_description = get_field_value("UACS Description").strip()

                if division.lower() not in [item.lower() for item in self.office_list]:
                    messagebox.showwarning("Invalid Entry", f"Division '{division}' is not in the list.")
                    return
                if funding.lower() not in [item.lower() for item in self.funding_source_list]:
                    messagebox.showwarning("Invalid Entry", f"Funding Source '{funding}' is not in the list.")
                    return
                if uacs_combined.lower() not in [item.lower() for item in self.uacs_list]:
                    messagebox.showwarning("Invalid Entry", f"UACS Code '{uacs_combined}' is not in the list.")
                    return

                uacs_code = uacs_combined.split(" - ")[0].strip()

                cursor = self.conn.cursor()
                
                #old values
                old_allotment_values = {}
                if id_:
                    cursor.execute("""
                        SELECT date_created, division_office, funding_source, project_description,
                            uacs_code, uacs_description, allotment_amount, remarks
                        FROM allotments WHERE id=?
                    """, (id_,))
                    old_allotment_row = cursor.fetchone()
                    if old_allotment_row is not None:
                        old_allotment_values["Date Created"] = str(old_allotment_row[0] or "")
                        old_allotment_values["Division"] = str(old_allotment_row[1] or "").strip()
                        old_allotment_values["Funding Source"] = str(old_allotment_row[2] or "").strip()
                        old_allotment_values["Project Description"] = str(old_allotment_row[3] or "").strip()
                        old_allotment_values["UACS Code"] = str(old_allotment_row[4] or "").strip()
                        old_allotment_values["UACS Description"] = str(old_allotment_row[5] or "").strip()
                        old_allotment_values["Amount"] = f"{Decimal(str(old_allotment_row[6] or 0)):.2f}"
                        old_allotment_values["Remarks"] = str(old_allotment_row[7] or "").strip()
                        #end old values

                if id_:
                    cursor.execute("""
                        UPDATE allotments SET date_created=?, division_office=?, funding_source=?, project_description=?,
                            uacs_code=?, uacs_description=?, allotment_amount=?, remarks=? WHERE id=?
                    """, (
                        get_field_value("Date Created"),
                        division,
                        funding,
                        get_field_value("Project Description"),
                        uacs_code,
                        uacs_description,
                        float(get_field_value("Amount").replace(",", "")),
                        get_field_value("Remarks"),
                        id_
                    ))
                    messagebox.showinfo("Success", "✅ Allotment updated successfully!")
                else:
                    cursor.execute("""
                        INSERT INTO allotments (date_created, division_office, funding_source, project_description,
                             uacs_code, uacs_description, allotment_amount, remarks)
                        OUTPUT INSERTED.id
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        get_field_value("Date Created"),
                        division,
                        funding,
                        get_field_value("Project Description"),
                        uacs_code,
                        uacs_description,
                        float(get_field_value("Amount").replace(",", "")),
                        get_field_value("Remarks")
                    ))
                    new_allotment_id = cursor.fetchone()[0]
                    messagebox.showinfo("Success", "Added Successfully! Please Review!")
                self.conn.commit()

                if id_:
                    audit_action_name = "UPDATE"
                else:
                    audit_action_name = "CREATE"
                logged_in_user_account_id = session.user_data["id"]
                logged_in_user_full_name = session.user_data["name"]

                new_allotment_values = {
                    "Date Created": str(get_field_value("Date Created") or ""),
                    "Division": str(division or "").strip(),
                    "Funding Source": str(funding or "").strip(),
                    "Project Description": str(get_field_value("Project Description") or "").strip(),
                    "UACS Code": str(uacs_code or "").strip(),
                    "UACS Description": str(uacs_description or "").strip(),
                    "Amount": f"{Decimal(get_field_value('Amount').replace(',', '')):.2f}",
                    "Remarks": str(get_field_value("Remarks") or "").strip(),
                }

                audit_detail_lines = []
                if id_:
                    allotment_record_id = str(id_)
                    for field_name, new_text in new_allotment_values.items():
                        old_text = old_allotment_values.get(field_name, "")
                        if old_text != new_text:
                            audit_detail_lines.append(f"{field_name}: '{old_text}' -> '{new_text}'")
                    if len(audit_detail_lines) == 0:
                        audit_details = "No field changes"
                    else:
                        audit_details = "; ".join(audit_detail_lines)
                    reference_project_description = old_allotment_values.get("Project Description", "")
                    if reference_project_description == "":
                        reference_project_description = new_allotment_values["Project Description"]
                    audit_details = f"Reference Project Description: '{reference_project_description}'; " + audit_details
                else:
                    allotment_record_id = str(new_allotment_id)
                    for field_name, new_text in new_allotment_values.items():
                        audit_detail_lines.append(f"{field_name}: '{new_text}'")
                    audit_details = "; ".join(audit_detail_lines)

                try:
                    log_audit_event(
                        self.conn,
                        logged_in_user_account_id,
                        logged_in_user_full_name,
                        audit_action_name,
                        "Budget Utilization - Allotment Table",
                        record_id=allotment_record_id,
                        details=audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
                window.destroy()
                self.load_allotments()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}")

        ctk.CTkButton(
            button_frame, text="Cancel", fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            command=window.destroy,
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            button_frame, text="Save", fg_color="#1D9E75", hover_color="#17805e",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=save,
        ).pack(side="right")

        window.update_idletasks()
        popup_width, popup_height = 760, 660
        main_window = self.winfo_toplevel()
        main_window.update_idletasks()
        x = max(0, main_window.winfo_rootx() + (main_window.winfo_width() - popup_width) // 2)
        y = max(0, main_window.winfo_rooty() + (main_window.winfo_height() - popup_height) // 2)
        window.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        window.deiconify()
        window.after(50, window.grab_set)

        return entries

    def delete_selected_allotments(self):
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showinfo("Delete", "No rows selected.")
            return

        cursor = self.conn.cursor()

        # Check for dependencies
        for item in selected_items:
            cursor.execute("SELECT COUNT(*) FROM obligations WHERE allotment_id=?", (item,))
            if cursor.fetchone()[0] > 0:
                messagebox.showwarning("Delete", "Cannot delete: Obligations exist for this Allotment.")
                cursor.close()
                return

        # Confirm deletion
        if not messagebox.askyesno("Confirm", f"Delete {len(selected_items)} selected record(s)?"):
            cursor.close()
            return

        # old values
        deleted_allotment_details = {}
        for item in selected_items:
            cursor.execute("""
                SELECT date_created, division_office, funding_source, project_description,
                       uacs_code, uacs_description, allotment_amount, remarks
                FROM allotments WHERE id=?
            """, (item,))
            snapshot_row = cursor.fetchone()
            if snapshot_row is not None:
                deleted_allotment_details[item] = (
                    f"Date Created: '{snapshot_row[0] or ''}'; "
                    f"Division: '{snapshot_row[1] or ''}'; "
                    f"Funding Source: '{snapshot_row[2] or ''}'; "
                    f"Project Description: '{snapshot_row[3] or ''}'; "
                    f"UACS Code: '{snapshot_row[4] or ''}'; "
                    f"UACS Description: '{snapshot_row[5] or ''}'; "
                    f"Amount: '{Decimal(str(snapshot_row[6] or 0)):.2f}'; "
                    f"Remarks: '{snapshot_row[7] or ''}'"
                )
            else:
                deleted_allotment_details[item] = ""
                #old values end 

        # Delete records
        for item in selected_items:
            cursor.execute("DELETE FROM allotments WHERE id=?", (item,))
        
        self.conn.commit()
        cursor.close()
        
        logged_in_user_account_id = session.user_data["id"]
        logged_in_user_full_name = session.user_data["name"]

        try:
            for deleted_item in selected_items:
                log_audit_event(
                    self.conn,
                    logged_in_user_account_id,
                    logged_in_user_full_name,
                    "DELETE",
                    "Budget Utilization - Allotment Table",
                    record_id=str(deleted_item),
                    details=deleted_allotment_details.get(deleted_item, "")
                )
        except Exception as audit_error:
            print("AUDIT LOG ERROR:", audit_error)

        messagebox.showinfo("Success", f"🗑️ {len(selected_items)} allotment record(s) deleted successfully!")
        
        self.load_allotments()

    # def on_allotment_select(self, event):
    #     selected = self.tree.selection()
    #     if not selected:
    #         self.selected_allotment_id = None
    #         self.obligation_tree.delete(*self.obligation_tree.get_children())
    #         self.selected_obligation_id = None
    #         self.disbursement_tree.delete(*self.disbursement_tree.get_children())
    #         self.update_available_label(0)
    #         self.update_available_obligation_label(0)
    #         return
    #     self.selected_allotment_id = int(selected[0])
    #     self.after(10, self.load_obligations)
    #     self.selected_obligation_id = None
    #     self.disbursement_tree.delete(*self.disbursement_tree.get_children())
        
    #     print(self.selected_allotment_id)
    
    def on_allotment_select(self, event):
        selected = self.tree.selection()
        if not selected:
            self.selected_allotment_id = None
            self.obligation_tree.delete(*self.obligation_tree.get_children())
            self.selected_obligation_id = None
            self.disbursement_tree.delete(*self.disbursement_tree.get_children())
            self.update_available_label(0)
            self.update_available_obligation_label(0)
            return
        
        self.selected_allotment_id = int(selected[0])
        
        self.selected_obligation_id = None
        self.obligation_tree.delete(*self.obligation_tree.get_children())
        self.disbursement_tree.delete(*self.disbursement_tree.get_children())
        self.update_available_label(0)           
        self.update_available_obligation_label(0) 
        
        self.after(10, self.load_obligations)

        print(self.selected_allotment_id)


    # ---- Obligation Functions ----
    #OBLIGATIONS TABLE
    # def load_obligations(self):
    #     # Clear Treeview
    #     self.obligation_tree.delete(*self.obligation_tree.get_children())

    #     if not self.selected_allotment_id:
    #         self.update_available_label(0)
    #         self.update_available_obligation_label(0)
    #         self.obligation_total_var.set(f"Total: ₱0.00")
    #         return

    #     cursor = self.conn.cursor()

    #     # Include centrally_managed in the SELECT
    #     cursor.execute("""
    #         SELECT
    #             o.date_created AS obligation_date,
    #             m.MFO_PAP,
    #             o.en_no,
    #             o.ors_burs_no,
    #             o.payee,
    #             o.particulars AS obligation_particulars,
    #             o.amount AS obligation_amount,
    #             o.remarks AS obligation_remarks,
    #             o.centrally_managed,
    #             o.id AS obligation_id
    #         FROM obligations o
    #         LEFT JOIN obligation_mfo m ON o.id = m.obligation_id
    #         WHERE o.allotment_id = ?
    #         ORDER BY o.date_created, o.en_no
    #     """, (self.selected_allotment_id,))

    #     total = Decimal('0')
    #     filtered_ids = []

    #     for row in cursor.fetchall():
    #         vals = [
    #             row.obligation_date,
    #             row.MFO_PAP or "",
    #             row.en_no or "",
    #             row.ors_burs_no or "",
    #             row.payee or "",
    #             row.obligation_particulars or "",
    #             f"{float(row.obligation_amount):,.2f}" if row.obligation_amount is not None else "0.00",
    #             row.obligation_remarks or "",
    #             row.centrally_managed or ""   # ✅ Added field
    #         ]

    #         # Apply filters (unchanged)
    #         match = True
    #         for idx, col in enumerate(self.OBLIGATION_COLUMNS):
    #             filter_val = self.obligation_filters[col].get().strip() if col in self.obligation_filters else ""
    #             content = str(vals[idx])
    #             if filter_val:
    #                 if idx == 6:  # Amount column
    #                     try:
    #                         content_num = float(content.replace(",", "").replace("₱", ""))
    #                         if filter_val.startswith("<") and not content_num < float(filter_val[1:]):
    #                             match = False
    #                         elif filter_val.startswith(">") and not content_num > float(filter_val[1:]):
    #                             match = False
    #                         elif not filter_val.startswith(("<", ">")) and filter_val.lower() not in content.lower():
    #                             match = False
    #                     except Exception:
    #                         match = False
    #                 else:
    #                     if filter_val.lower() not in content.lower():
    #                         match = False

    #         if match:
    #             self.obligation_tree.insert('', 'end', iid=row.obligation_id, values=vals)
    #             try:
    #                 total += Decimal(str(row.obligation_amount)) if row.obligation_amount is not None else Decimal('0')
    #                 filtered_ids.append(row.obligation_id)
    #             except Exception:
    #                 pass

    #     self.obligation_total_var.set(f"Total: ₱{total:,.2f}")

    #     # Compute remaining allotment
    #     cursor.execute("SELECT allotment_amount FROM allotments WHERE id = ?", (self.selected_allotment_id,))
    #     allotment_row = cursor.fetchone()
    #     allotment_amount = Decimal(str(allotment_row[0])) if allotment_row else Decimal('0')
    #     remaining = allotment_amount - total
    #     self.update_available_label(remaining)

    #     # Compute available obligations
    #     available_obligation = Decimal('0')
    #     for oid in filtered_ids:
    #         cursor.execute("SELECT amount FROM obligations WHERE id = ?", (oid,))
    #         ob_row = cursor.fetchone()
    #         obligation_amount = Decimal(str(ob_row[0])) if ob_row and ob_row[0] is not None else Decimal('0')

    #         cursor.execute("SELECT SUM(amount) FROM disbursements WHERE obligation_id = ?", (oid,))
    #         disb_row = cursor.fetchone()
    #         disbursed = Decimal(str(disb_row[0])) if disb_row and disb_row[0] is not None else Decimal('0')

    #         available_obligation += obligation_amount - disbursed

    #     self.update_available_obligation_label(available_obligation)
    #     cursor.close()


    # def load_obligations(self):

    #     self.obligation_tree.delete(*self.obligation_tree.get_children())
        
    #     #selection allotment
    #     if not self.selected_allotment_id:

    #         self.update_available_label(0)
    #         self.update_available_obligation_label(0)
    #         self.obligation_total_var.set("Total: ₱0.00")
    #         return

    #     cursor = self.conn.cursor()

    #     #condition only
    #     where_clauses = ["o.allotment_id = ?"]
    #     query_params = [self.selected_allotment_id]


    #     #mapping
    #     column_mapping = {

    #         "Obligation Amount": "o.amount",
    #         "Obligation Date": "o.date_created",
    #         "MFO_PAP": "m.MFO_PAP",
    #         "EN No": "o.en_no",
    #         "ORS/BURS No": "o.ors_burs_no",
    #         "Payee": "o.payee",
    #         "Obligation Particulars": "o.particulars",
    #         "Obligation Remarks": "o.remarks",
    #         "Centrally Managed": "o.centrally_managed"
    #     }

    #     filters_active = False
        
    #     #filters
    #     for column_label, filter_var in self.obligation_filters.items():

    #         filter_value = filter_var.get().strip()

    #         # SKIP EMPTY FILTER
    #         if not filter_value:
    #             continue
            
    #         filters_active = True

    #         #get db column
    #         if column_label not in column_mapping:
    #             continue

    #         database_column = column_mapping[column_label]

    #         if filter_value.startswith("<"):

    #             try:
    #                 number_value = float(filter_value[1:])

    #                 where_clauses.append(f"{database_column} < ?")
    #                 query_params.append(number_value)

    #             except Exception:
    #                 pass

    #         elif filter_value.startswith(">"):

    #             try:
    #                 number_value = float(filter_value[1:])

    #                 where_clauses.append(f"{database_column} > ?")
    #                 query_params.append(number_value)

    #             except Exception:
    #                 pass

    #         elif filter_value.startswith("\"") and filter_value.endswith("\""):

    #             exact_value = filter_value[1:-1]

    #             where_clauses.append(f"{database_column} = ?")
    #             query_params.append(exact_value)

    #         else:

    #             where_clauses.append(f"{database_column} LIKE ?")
    #             query_params.append(f"%{filter_value}%")
                
    #     if filters_active:
    #         self.obligation_current_page = 0

    #     # where_sql = "WHERE " + " AND ".join(where_clauses)
    #     if where_clauses:
    #         where_sql = "WHERE " + " AND ".join(where_clauses)
    #     else:
    #         where_sql = ""

    #     #Fetch total Records obligations
    #     count_obligations = f"""
    #         SELECT COUNT(*)
    #         FROM obligations o
    #         LEFT JOIN obligation_mfo m
    #             ON o.id = m.obligation_id
    #         {where_sql}
    #     """

    #     cursor.execute(count_obligations, query_params)

    #     total_records = cursor.fetchone()[0]

    #     #Store
    #     self.last_obligation_total_records = total_records

    #     #obligation amount
    #     total_query = f"""
    #         SELECT ISNULL(SUM(o.amount), 0)
    #         FROM obligations o
    #         LEFT JOIN obligation_mfo m
    #             ON o.id = m.obligation_id
    #         {where_sql}
    #     """

    #     cursor.execute(total_query, query_params)

    #     total_amount = cursor.fetchone()[0]

    #     #pagination
    #     page_size = 20

    #     offset_value = self.obligation_current_page * page_size

    #     #paginated data
    #     data_query = f"""
    #         SELECT
    #             o.date_created,
    #             m.MFO_PAP,
    #             o.en_no,
    #             o.ors_burs_no,
    #             o.payee,
    #             o.particulars,
    #             o.amount,
    #             o.remarks,
    #             o.centrally_managed,
    #             o.id
    #         FROM obligations o
    #         LEFT JOIN obligation_mfo m
    #             ON o.id = m.obligation_id
    #         {where_sql}
    #         ORDER BY o.date_created, o.en_no, o.id
    #         OFFSET ? ROWS
    #         FETCH NEXT 20 ROWS ONLY
    #     """

    #     cursor.execute(data_query, query_params + [offset_value])

    #     rows = cursor.fetchall()

    #     #fetch display rows
    #     for row in rows:

    #         obligation_date = row[0]
    #         mfo_pap = row[1]
    #         en_no = row[2]
    #         ors_burs_no = row[3]
    #         payee = row[4]
    #         particulars = row[5]
    #         amount = row[6]
    #         remarks = row[7]
    #         centrally_managed = row[8]
    #         obligation_id = row[9]

    #         if amount:
    #             formatted_amount = f"{float(amount):,.2f}"
    #         else:
    #             formatted_amount = "0.00"

    #         #insert treeview
    #         self.obligation_tree.insert(

    #             "",
    #             "end",
    #             iid=obligation_id,

    #             values=[
    #                 obligation_date,
    #                 mfo_pap or "",
    #                 en_no or "",
    #                 ors_burs_no or "",
    #                 payee or "",
    #                 particulars or "",
    #                 formatted_amount,
    #                 remarks or "",
    #                 centrally_managed or ""
    #             ]
    #         )

    #     cursor.close()

    #     #total obligation
    #     self.obligation_total_var.set(
    #         f"Total: ₱{float(total_amount):,.2f}"
    #     )

    #     #remaining balance
    #     cursor = self.conn.cursor()

    #     cursor.execute(
    #         """
    #         SELECT allotment_amount
    #         FROM allotments
    #         WHERE id = ?
    #         """,
    #         (self.selected_allotment_id,)
    #     )

    #     allotment_row = cursor.fetchone()

    #     if allotment_row:
    #         allotment_amount = Decimal(str(allotment_row[0]))
    #     else:
    #         allotment_amount = Decimal('0')

    #     remaining_balance = allotment_amount - Decimal(str(total_amount))

    #     self.update_available_label(remaining_balance)

    #     cursor.close()

    #     #total pages 
    #     total_pages = (total_records + page_size - 1) // page_size

    #     if total_pages < 1:
    #         total_pages = 1

    #     #records range
    #     start_record = (self.obligation_current_page * page_size) + 1

    #     end_record = (self.obligation_current_page + 1) * page_size

    #     if end_record > total_records:
    #         end_record = total_records

    #     #page info
    #     self.obligation_page_info_var.set(
    #         f"Page {self.obligation_current_page + 1} of {total_pages}"
    #     )

    #     #record info showing 1-1 of 18
    #     if total_records == 0:

    #         self.obligation_record_info_var.set(
    #             "Showing 0–0 of 0"
    #         )

    #     else:

    #         self.obligation_record_info_var.set(
    #             f"Showing {start_record}–{end_record} of {total_records}"
    #         )


    # def obligation_next_page(self):
        
    #     total_records = self.last_obligation_total_records
    #     total_pages = max(1, (total_records + 20 - 1) // 20)

    #     if self.obligation_current_page + 1 < total_pages:
    #         self.obligation_current_page += 1
    #         self.load_obligations()


    # def obligation_prev_page(self):
    #     if self.obligation_current_page > 0:
    #         self.obligation_current_page -= 1
    #         self.load_obligations()
            
    def load_obligations(self, reset_page=False):

        self.obligation_tree.delete(*self.obligation_tree.get_children())
        
        #selection allotment
        if not self.selected_allotment_id:

            self.update_available_label(0)
            self.update_available_obligation_label(0)
            self.obligation_total_var.set("Total: ₱0.00")
            return

        cursor = self.conn.cursor()

        #condition only
        where_clauses = ["o.allotment_id = ?"]
        query_params = [self.selected_allotment_id]

        #mapping
        column_mapping = {

            "Obligation Amount": "o.amount",
            "Obligation Date": "o.date_created",
            "MFO_PAP": "m.MFO_PAP",
            "EN No": "o.en_no",
            "ORS/BURS No": "o.ors_burs_no",
            "Payee": "o.payee",
            "Obligation Particulars": "o.particulars",
            "Obligation Remarks": "o.remarks",
            "Centrally Managed": "o.centrally_managed"
        }

        filters_active = False
        
        #filters
        for column_label, filter_var in self.obligation_filters.items():

            filter_value = filter_var.get().strip()

            # SKIP EMPTY FILTER
            if not filter_value:
                continue
            
            filters_active = True

            #get db column
            if column_label not in column_mapping:
                continue

            database_column = column_mapping[column_label]

            if filter_value.startswith("<"):

                try:
                    number_value = float(filter_value[1:])

                    where_clauses.append(f"{database_column} < ?")
                    query_params.append(number_value)

                except Exception:
                    pass

            elif filter_value.startswith(">"):

                try:
                    number_value = float(filter_value[1:])

                    where_clauses.append(f"{database_column} > ?")
                    query_params.append(number_value)

                except Exception:
                    pass

            elif filter_value.startswith("\"") and filter_value.endswith("\""):

                exact_value = filter_value[1:-1]

                where_clauses.append(f"{database_column} = ?")
                query_params.append(exact_value)

            else:

                where_clauses.append(f"{database_column} LIKE ?")
                query_params.append(f"%{filter_value}%")

        # reset only when searching/filtering
        if filters_active and reset_page:
            self.obligation_current_page = 0

        if where_clauses:
            where_sql = "WHERE " + " AND ".join(where_clauses)
        else:
            where_sql = ""

        #Fetch total Records obligations
        count_obligations = f"""
            SELECT COUNT(*)
            FROM obligations o
            LEFT JOIN obligation_mfo m
                ON o.id = m.obligation_id
            {where_sql}
        """

        cursor.execute(count_obligations, query_params)

        total_records = cursor.fetchone()[0]

        #Store
        self.last_obligation_total_records = total_records

        # pagination validation
        page_size = 8
        total_pages = max(1, (total_records + page_size - 1) // page_size)

        #
        if self.obligation_current_page >= total_pages:
            self.obligation_current_page = total_pages - 1

        if self.obligation_current_page < 0:
            self.obligation_current_page = 0

        #obligation amount
        total_query = f"""
            SELECT ISNULL(SUM(o.amount), 0)
            FROM obligations o
            LEFT JOIN obligation_mfo m
                ON o.id = m.obligation_id
            {where_sql}
        """

        cursor.execute(total_query, query_params)

        total_amount = cursor.fetchone()[0]

        #pagination
        offset_value = self.obligation_current_page * page_size

        #paginated data
        data_query = f"""
            SELECT
                o.date_created,
                m.MFO_PAP,
                o.en_no,
                o.ors_burs_no,
                o.payee,
                o.particulars,
                o.amount,
                o.remarks,
                o.centrally_managed,
                o.id
            FROM obligations o
            LEFT JOIN obligation_mfo m
                ON o.id = m.obligation_id
            {where_sql}
            ORDER BY o.date_created, o.en_no, o.id
            OFFSET ? ROWS
            FETCH NEXT 8 ROWS ONLY
        """

        cursor.execute(data_query, query_params + [offset_value])

        rows = cursor.fetchall()

        #fetch display rows
        for row in rows:

            obligation_date = row[0]
            mfo_pap = row[1]
            en_no = row[2]
            ors_burs_no = row[3]
            payee = row[4]
            particulars = row[5]
            amount = row[6]
            remarks = row[7]
            centrally_managed = row[8]
            obligation_id = row[9]

            if amount:
                formatted_amount = f"{float(amount):,.2f}"
            else:
                formatted_amount = "0.00"

            #insert treeview
            self.obligation_tree.insert(

                "",
                "end",
                iid=obligation_id,

                values=[
                    obligation_date,
                    mfo_pap or "",
                    en_no or "",
                    ors_burs_no or "",
                    payee or "",
                    particulars or "",
                    formatted_amount,
                    remarks or "",
                    centrally_managed or "",
                    "🕘 View"
                ]
            )

        cursor.close()

        #total obligation
        self.obligation_total_var.set(
            f"Total: ₱{float(total_amount):,.2f}"
        )

        #remaining balance
        cursor = self.conn.cursor()

        cursor.execute(
            """
            SELECT allotment_amount
            FROM allotments
            WHERE id = ?
            """,
            (self.selected_allotment_id,)
        )

        allotment_row = cursor.fetchone()

        if allotment_row:
            allotment_amount = Decimal(str(allotment_row[0]))
        else:
            allotment_amount = Decimal('0')

        remaining_balance = allotment_amount - Decimal(str(total_amount))

        self.update_available_label(remaining_balance)

        cursor.close()

        #total pages 
        if total_pages < 1:
            total_pages = 1

        #records range
        start_record = (self.obligation_current_page * page_size) + 1

        end_record = (self.obligation_current_page + 1) * page_size

        if end_record > total_records:
            end_record = total_records

        #page info
        self.obligation_page_info_var.set(
            f"Page {self.obligation_current_page + 1} of {total_pages}"
        )

        #record info showing 1-1 of 18
        if total_records == 0:

            self.obligation_record_info_var.set("Showing 0–0 of 0")

        else:

            self.obligation_record_info_var.set(f"Showing {start_record}–{end_record} of {total_records}")


    def obligation_next_page(self):
        
        total_records = self.last_obligation_total_records
        total_pages = max(1, (total_records + 8 - 1) // 8)

        if self.obligation_current_page + 1 < total_pages:
            self.obligation_current_page += 1
            self.load_obligations()


    def obligation_prev_page(self):

        if self.obligation_current_page > 0:
            self.obligation_current_page -= 1
            self.load_obligations()        
            
    def duplicate_obligated(self):
            selected = self.obligation_tree.selection()
            if not selected:
                messagebox.showinfo("Duplicate Obligation", "Select an obligation first.")
                return

            obligation_id = int(selected[0])

            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM obligations WHERE id=?", (obligation_id,))
            row = cursor.fetchone()
            columns = [col[0] for col in cursor.description]

            cursor.execute("SELECT MFO_PAP FROM obligation_mfo WHERE obligation_id=?", (obligation_id,))
            mfo_row = cursor.fetchone()
            cursor.close()

            if not row:
                messagebox.showerror("Error", "Obligation not found.")
                return

            row_dict = {col: row[idx] for idx, col in enumerate(columns)}
            row_dict.pop("id", None)  # drop id so the form treats this as a NEW record, not an edit
            row_dict["MFO_PAP"] = mfo_row[0] if mfo_row and mfo_row[0] else ""

            self.open_obligation_form("Add Obligation (Duplicate)", row=row_dict)

    def add_obligation(self):
        if not self.selected_allotment_id:
            messagebox.showinfo("Add Obligation", "Select an allotment first.")
            return
        self.open_obligation_form("Add Obligation")
        
            
    def on_obligation_double_click(self, event):
        if self.is_obligation_audit_column_clicked(event):
            return
        try:
            selected_item = self.obligation_tree.focus()
            if not selected_item:
                return

            obligation_id = int(selected_item)  # Treeview iid is now the ID

            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM obligations WHERE id=?", (obligation_id,))
            row = cursor.fetchone()
            columns = [col[0] for col in cursor.description]
            cursor.close()

            if row:
                row_dict = {col: row[idx] for idx, col in enumerate(columns)}
                self.open_obligation_form("Edit Obligation", row=row_dict)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load obligation: {e}")
            
    
    def is_obligation_audit_column_clicked(self, event):
        clicked_column_id = self.obligation_tree.identify_column(event.x)
        audit_trail_column_id = f"#{len(self.obligation_tree_columns)}"
        return clicked_column_id == audit_trail_column_id

    def on_obligation_tree_click(self, event):
        clicked_region = self.obligation_tree.identify_region(event.x, event.y)
        if clicked_region != "cell":
            return
        if not self.is_obligation_audit_column_clicked(event):
            return

        clicked_obligation_id = self.obligation_tree.identify_row(event.y)
        if not clicked_obligation_id:
            return

        obligation_field_names = [
            "Obligation Date", "MFO_PAP", "EN No", "ORS/BURS No", "Payee",
            "Obligation Particulars", "Obligation Amount", "Obligation Remarks",
            "Centrally Managed"
        ]
        self.open_audit_trail(
            "Budget Utilization - Obligation Table",
            clicked_obligation_id,
            record_label="Obligation",
            audit_field_names=obligation_field_names
        )
    
    
    def on_obligation_select(self, event):
        selected = self.obligation_tree.selection()
        if not selected:
            self.selected_obligation_id = None
            self.disbursement_tree.delete(*self.disbursement_tree.get_children())
            return
        self.selected_obligation_id = int(selected[0])
        self.after(10, self.load_disbursements)
        # self.load_disbursements()

    def delete_selected_obligation(self):
        selected_items = self.obligation_tree.selection()
        if not selected_items:
            messagebox.showinfo("Delete", "No obligation selected.")
            return

        cursor = self.conn.cursor()
        try:
            # First, check if any selected obligation has disbursements
            for oid in selected_items:
                cursor.execute("SELECT COUNT(*) FROM disbursements WHERE obligation_id=?", (oid,))
                if cursor.fetchone()[0] > 0:
                    messagebox.showwarning(
                        "Delete",
                        f"Cannot delete Obligation ID {oid}: Disbursements exist."
                    )
                    return

            # Confirm deletion
            if not messagebox.askyesno("Confirm", f"Delete {len(selected_items)} selected obligation(s)?"):
                return

            #old values
            deleted_obligation_details = {}
            for oid in selected_items:
                cursor.execute("""
                    SELECT o.allotment_id, o.date_created, m.MFO_PAP, o.en_no, o.ors_burs_no, o.payee,
                           o.particulars, o.amount, o.remarks, o.centrally_managed
                    FROM obligations o
                    LEFT JOIN obligation_mfo m ON o.id = m.obligation_id
                    WHERE o.id=?
                """, (oid,))
                snapshot_row = cursor.fetchone()
                if snapshot_row is not None:
                    deleted_obligation_details[oid] = (
                        f"Allotment ID: '{snapshot_row[0] or ''}'; "
                        f"Obligation Date: '{snapshot_row[1] or ''}'; "
                        f"MFO_PAP: '{snapshot_row[2] or ''}'; "
                        f"EN No: '{snapshot_row[3] or ''}'; "
                        f"ORS/BURS No: '{snapshot_row[4] or ''}'; "
                        f"Payee: '{snapshot_row[5] or ''}'; "
                        f"Obligation Particulars: '{snapshot_row[6] or ''}'; "
                        f"Obligation Amount: '{Decimal(str(snapshot_row[7] or 0)):.2f}'; "
                        f"Obligation Remarks: '{snapshot_row[8] or ''}'; "
                        f"Centrally Managed: '{snapshot_row[9] or ''}'"
                    )
                else:
                    deleted_obligation_details[oid] = ""
                    #old values end

            # Delete related rows in obligation_mfo first, then obligations
            for oid in selected_items:
                cursor.execute("DELETE FROM obligation_mfo WHERE obligation_id=?", (oid,))
                cursor.execute("DELETE FROM obligations WHERE id=?", (oid,))

            self.conn.commit()
            
            logged_in_user_account_id = session.user_data["id"]
            logged_in_user_full_name = session.user_data["name"]
    
            try:
                for deleted_item in selected_items:
                    log_audit_event(
                        self.conn,
                        logged_in_user_account_id,
                        logged_in_user_full_name,
                        "DELETE",
                        "Budget Utilization - Obligation Table",
                        record_id=str(deleted_item),
                        details=deleted_obligation_details.get(deleted_item, "")
                    )
            except Exception as audit_error:
                print("AUDIT LOG ERROR:", audit_error)

            messagebox.showinfo(
                "Success",
                f"🗑️ {len(selected_items)} obligation record(s) deleted successfully!"
            )

            # Refresh Treeview and related controls
            self.load_obligations()
            self.selected_obligation_id = None
            self.disbursement_tree.delete(*self.disbursement_tree.get_children())

        finally:
            cursor.close()

    # ---- Obligation Form with Multiline Particulars and Remarks ----
    # def open_obligation_form(self, title, row=None):
    #     window = tk.Toplevel(self)
    #     window.title(title)
    #     self.center_window(window, 420, 400)

    #     fields = [
    #         "Obligation Date", "MFO_PAP", "EN No", "ORS/BURS No", "Payee",
    #         "Obligation Particulars", "Obligation Amount", "Obligation Remarks",
    #         "Centrally Managed"  # ✅ new field
    #     ]

    #     field_to_key = {
    #         "Obligation Date": "date_created",
    #         "EN No": "en_no",
    #         "ORS/BURS No": "ors_burs_no",
    #         "Payee": "payee",
    #         "Obligation Particulars": "particulars",
    #         "Obligation Amount": "amount",
    #         "Obligation Remarks": "remarks",
    #         "Centrally Managed": "centrally_managed"
    #     }

    #     entries = {}

    #     cursor = self.conn.cursor()
    #     cursor.execute("SELECT PAP_MFO FROM PAP_MFO ORDER BY PAP_MFO")
    #     mfo_options = [r[0] for r in cursor.fetchall()]

    #     cursor.execute("SELECT payee_name FROM payees ORDER BY payee_name")
    #     payee_options = [r[0] for r in cursor.fetchall()]

    #     mfo_current = ""
    #     if row and row.get("id"):
    #         cursor.execute("SELECT MFO_PAP FROM obligation_mfo WHERE obligation_id=?", (row["id"],))
    #         mfo_row = cursor.fetchone()
    #         if mfo_row and mfo_row[0]:
    #             mfo_current = mfo_row[0]
    #         elif row and row.get("MFO_PAP"):
    #             mfo_current = row["MFO_PAP"]

    #     for i, field in enumerate(fields):
    #         ttk.Label(window, text=field).grid(row=i, column=0, padx=10, pady=5, sticky="w")
    #         key = field_to_key.get(field)

    #         if field == "Obligation Date":
    #             entry = DateEntry(window, width=37)
    #             if row and key in row:
    #                 date_value = row[key]
    #                 if isinstance(date_value, str):
    #                     try:
    #                         date_value = datetime.strptime(date_value, "%Y-%m-%d").date()
    #                     except:
    #                         date_value = datetime.today().date()
    #                 elif isinstance(date_value, datetime):
    #                     date_value = date_value.date()
    #                 entry.set_date(date_value)
    #             entry.grid(row=i, column=1, padx=10, pady=5)

    #         elif field == "MFO_PAP":
    #             # Use your custom AutocompleteCombobox
    #             entry = AutocompleteCombobox(window, width=37)
    #             entry.grid(row=i, column=1, padx=10, pady=5)

    #             # Attach the list of MFO options
    #             entry.set_completion_list(mfo_options)

    #             # Set current value if editing an existing row
    #             if mfo_current:
    #                 entry.set(mfo_current)

    #         elif field == "Payee":
    #             # Use your custom AutocompleteCombobox
    #             entry = AutocompleteCombobox(window, width=37)
    #             entry.grid(row=i, column=1, padx=10, pady=5)

    #             # Attach the list of payee options
    #             entry.set_completion_list(payee_options)

    #             # Set current value if editing
    #             if row and key in row and row[key]:
    #                 entry.set(row[key])

    #         elif field in ["Obligation Particulars", "Obligation Remarks"]:
    #             entry = tk.Text(window, width=30, height=3)
    #             if row and key in row and row[key]:
    #                 entry.insert("1.0", row[key])
    #             entry.grid(row=i, column=1, padx=10, pady=5)

    #         elif field == "Centrally Managed":
    #             entry = ttk.Combobox(window, width=37, state="readonly", values=["Yes", ""])
    #             if row and row.get("centrally_managed"):
    #                 entry.set(row["centrally_managed"])
    #             else:
    #                 entry.set("")
    #             entry.grid(row=i, column=1, padx=10, pady=5)

    #         else:
    #             entry = ttk.Entry(window, width=40)
    #             if row and key in row and row[key] is not None:
    #                 value = row[key]
    #                 if field == "Obligation Amount":
    #                     try:
    #                         value = f"{float(value):,.2f}"
    #                     except:
    #                         value = "0.00"
    #                 entry.insert(0, value)
    #             entry.grid(row=i, column=1, padx=10, pady=5)

    #         entries[field] = entry
    
    def open_obligation_form(self, title, row=None):
        window = ctk.CTkToplevel(self)
        window.withdraw()
        window.title(title)
        window.resizable(False, False)
        window.transient(self)

        fields = [
            "Obligation Date", "MFO_PAP", "EN No", "ORS/BURS No", "Payee",
            "Obligation Particulars", "Obligation Amount", "Obligation Remarks",
            "Centrally Managed" 
        ]

        field_to_key = {
            "Obligation Date": "date_created",
            "EN No": "en_no",
            "ORS/BURS No": "ors_burs_no",
            "Payee": "payee",
            "Obligation Particulars": "particulars",
            "Obligation Amount": "amount",
            "Obligation Remarks": "remarks",
            "Centrally Managed": "centrally_managed"
        }

        entries = {}

        cursor = self.conn.cursor()
        cursor.execute("SELECT PAP_MFO FROM PAP_MFO ORDER BY PAP_MFO")
        mfo_options = [r[0] for r in cursor.fetchall()]

        cursor.execute("SELECT payee_name FROM payees ORDER BY payee_name")
        payee_options = [r[0] for r in cursor.fetchall()]

        mfo_current = ""
        if row and row.get("id"):
            cursor.execute("SELECT MFO_PAP FROM obligation_mfo WHERE obligation_id=?", (row["id"],))
            mfo_row = cursor.fetchone()
            if mfo_row and mfo_row[0]:
                mfo_current = mfo_row[0]
            elif row and row.get("MFO_PAP"):
                mfo_current = row["MFO_PAP"]

        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_label = ("Segoe UI", 10)
        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        label_font = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")

        is_edit_mode = row is not None and row.get("id") is not None

        # ---------- Header ----------
        header = ctk.CTkFrame(window, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(
            title_box, text=title,
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title_box,
            text="Update the obligation details below" if is_edit_mode
                 else "Fill in the details to record an obligation for the selected allotment",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#D6E6F5", anchor="w",
        ).pack(fill="x")

        footer = ctk.CTkFrame(window, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        # ---------- Body ----------
        content_frame = ctk.CTkScrollableFrame(window, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(14, 0))

        details_card = ctk.CTkFrame(
            content_frame, fg_color=COLOR_CARD, corner_radius=10,
            border_width=1, border_color=COLOR_CARD_BORDER,
        )
        details_card.pack(fill="x", padx=8)
        ctk.CTkLabel(details_card, text="Obligation Details", font=font_title,
                     text_color=COLOR_TEXT, anchor="w").pack(fill="x", padx=18, pady=(16, 4))
        ctk.CTkFrame(details_card, height=2, width=36, fg_color=COLOR_PRIMARY, corner_radius=1).pack(
            anchor="w", padx=18, pady=(0, 6))

        body = ctk.CTkFrame(details_card, fg_color="transparent")
        body.pack(fill="x", padx=10, pady=(0, 12))
        body.grid_columnconfigure(0, weight=1, uniform="form")
        body.grid_columnconfigure(1, weight=1, uniform="form")

        def add_field(field, row_pos, col, colspan=1, widget_factory=None):
            wrapper = ctk.CTkFrame(body, fg_color="transparent")
            wrapper.grid(row=row_pos, column=col, columnspan=colspan, sticky="nsew", padx=8, pady=6)
            ctk.CTkLabel(wrapper, text=field, font=label_font,
                         text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
            widget = widget_factory(wrapper)
            if isinstance(widget, tk.Text):
                widget.pack(fill="x")
            else:
                widget.pack(fill="x", ipady=3)
            entries[field] = widget
            return widget

        def make_text(parent, initial=""):
            w = tk.Text(
                parent, font=font_label, height=3, wrap="word",
                relief="solid", borderwidth=1, padx=6, pady=5,
                highlightthickness=1, highlightbackground="#C9D1DB", highlightcolor=COLOR_PRIMARY,
            )
            w.insert("1.0", initial or "")
            return w

        def make_date(parent):
            key = field_to_key.get("Obligation Date")
            w = DateEntry(parent, width=27, font=font_label,
                          background=COLOR_PRIMARY, foreground="white", borderwidth=1,
                          date_pattern="yyyy-mm-dd")
            if row and key in row:
                date_value = row[key]
                if isinstance(date_value, str):
                    try:
                        date_value = datetime.strptime(date_value, "%Y-%m-%d").date()
                    except:
                        date_value = datetime.today().date()
                elif isinstance(date_value, datetime):
                    date_value = date_value.date()
                w.set_date(date_value)
            return w
        add_field("Obligation Date", 0, 0, widget_factory=make_date)

        def make_mfo(parent):
            w = AutocompleteCombobox(parent, font=font_label)
            w.set_completion_list(mfo_options)
            if mfo_current:
                w.set(mfo_current)
            return w
        add_field("MFO_PAP", 0, 1, widget_factory=make_mfo)

        def make_en_no(parent):
            key = field_to_key.get("EN No")
            w = ttk.Entry(parent, font=font_label)
            if row and key in row and row[key] is not None:
                w.insert(0, row[key])
            return w
        add_field("EN No", 1, 0, widget_factory=make_en_no)

        def make_ors_burs(parent):
            key = field_to_key.get("ORS/BURS No")
            w = ttk.Entry(parent, font=font_label)
            if row and key in row and row[key] is not None:
                w.insert(0, row[key])
            return w
        add_field("ORS/BURS No", 1, 1, widget_factory=make_ors_burs)

        def make_payee(parent):
            key = field_to_key.get("Payee")
            w = AutocompleteCombobox(parent, font=font_label)
            w.set_completion_list(payee_options)
            if row and key in row and row[key]:
                w.set(row[key])
            return w
        add_field("Payee", 2, 0, widget_factory=make_payee)

        def make_amount(parent):
            key = field_to_key.get("Obligation Amount")
            w = ttk.Entry(parent, font=font_label)
            if row and key in row and row[key] is not None:
                value = row[key]
                try:
                    value = f"{float(value):,.2f}"
                except:
                    value = "0.00"
                w.insert(0, value)
            return w
        add_field("Obligation Amount", 2, 1, widget_factory=make_amount)

        def make_centrally_managed(parent):
            w = ttk.Combobox(parent, state="readonly", values=["Yes", ""], font=font_label)
            if row and row.get("centrally_managed"):
                w.set(row["centrally_managed"])
            else:
                w.set("")
            return w
        add_field("Centrally Managed", 3, 0, widget_factory=make_centrally_managed)

        def make_particulars(parent):
            key = field_to_key.get("Obligation Particulars")
            return make_text(parent, row[key] if row and key in row and row[key] else "")
        add_field("Obligation Particulars", 4, 0, colspan=2, widget_factory=make_particulars)

        def make_remarks(parent):
            key = field_to_key.get("Obligation Remarks")
            return make_text(parent, row[key] if row and key in row and row[key] else "")
        add_field("Obligation Remarks", 5, 0, colspan=2, widget_factory=make_remarks)
        
        tab_order = [entries[f] for f in fields]

        def make_tab_handler(next_widget):
            def handler(event):
                next_widget.focus_set()
                return "break"
            return handler

        for idx, widget in enumerate(tab_order):
            if idx + 1 < len(tab_order):
                widget.bind("<Tab>", make_tab_handler(tab_order[idx + 1]))

        def forward_scroll(event):
            content_frame._parent_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"

        for combo_field in ("MFO_PAP", "Payee", "Centrally Managed"):
            entries[combo_field].bind("<MouseWheel>", forward_scroll)
    

        def get_field_value(f):
            if f in ["Obligation Particulars", "Obligation Remarks"]:
                return entries[f].get("1.0", tk.END).strip()
            elif f == "Obligation Date":
                return entries[f].get_date()
            else:
                return entries[f].get().strip()

        def on_save():
            try:
                cursor = self.conn.cursor()
                is_edit = row is not None and row.get("id") is not None
                new_amount = Decimal(get_field_value("Obligation Amount").replace(",", ""))

                # Prevent over-allotment
                if is_edit:
                    cursor.execute("SELECT SUM(amount) FROM obligations WHERE allotment_id=? AND id<>?",
                                   (self.selected_allotment_id, row["id"]))
                else:
                    cursor.execute("SELECT SUM(amount) FROM obligations WHERE allotment_id=?",
                                   (self.selected_allotment_id,))
                current_total = cursor.fetchone()[0] or Decimal('0')
                total_after = current_total + new_amount

                cursor.execute("SELECT allotment_amount FROM allotments WHERE id=?", (self.selected_allotment_id,))
                allotment_amount = cursor.fetchone()[0] or 0
                if total_after > allotment_amount:
                    messagebox.showerror("Error", "Total obligations exceed the allotment amount.")
                    cursor.close()
                    return

                centrally_managed = get_field_value("Centrally Managed") or None

                #new add for old_values
                old_obligation_values = {}
                if is_edit:
                    cursor.execute("""
                        SELECT date_created, en_no, ors_burs_no, payee, particulars, amount, remarks, centrally_managed
                        FROM obligations WHERE id=?
                    """, (row["id"],))
                    old_obligation_row = cursor.fetchone()
                    if old_obligation_row is not None:
                        old_obligation_values["Obligation Date"] = str(old_obligation_row[0] or "")
                        old_obligation_values["EN No"] = str(old_obligation_row[1] or "").strip()
                        old_obligation_values["ORS/BURS No"] = str(old_obligation_row[2] or "").strip()
                        old_obligation_values["Payee"] = str(old_obligation_row[3] or "").strip()
                        old_obligation_values["Obligation Particulars"] = str(old_obligation_row[4] or "").strip()
                        old_obligation_values["Obligation Amount"] = f"{Decimal(str(old_obligation_row[5] or 0)):.2f}"
                        old_obligation_values["Obligation Remarks"] = str(old_obligation_row[6] or "").strip()
                        old_obligation_values["Centrally Managed"] = str(old_obligation_row[7] or "").strip()

                    cursor.execute("SELECT MFO_PAP FROM obligation_mfo WHERE obligation_id=?", (row["id"],))
                    old_mfo_row = cursor.fetchone()
                    if old_mfo_row is not None:
                        old_obligation_values["MFO_PAP"] = str(old_mfo_row[0] or "").strip()
                    else:
                        old_obligation_values["MFO_PAP"] = ""
                    #end

                if is_edit:
                    cursor.execute("""
                        UPDATE obligations
                        SET date_created=?, en_no=?, ors_burs_no=?, payee=?, particulars=?, amount=?, remarks=?, centrally_managed=?
                        WHERE id=?
                    """, (
                        get_field_value("Obligation Date"),
                        get_field_value("EN No"),
                        get_field_value("ORS/BURS No"),
                        get_field_value("Payee"),
                        get_field_value("Obligation Particulars"),
                        new_amount,
                        get_field_value("Obligation Remarks"),
                        centrally_managed,
                        row["id"]
                    ))
                    obligation_id = row["id"]
                else:
                    cursor.execute("""
                        INSERT INTO obligations 
                        (allotment_id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks, centrally_managed)
                        OUTPUT INSERTED.id
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        self.selected_allotment_id,
                        get_field_value("Obligation Date"),
                        get_field_value("EN No"),
                        get_field_value("ORS/BURS No"),
                        get_field_value("Payee"),
                        get_field_value("Obligation Particulars"),
                        new_amount,
                        get_field_value("Obligation Remarks"),
                        centrally_managed
                    ))
                    row2 = cursor.fetchone()
                    obligation_id = row2[0]

                # Update MFO table
                mfo_value = get_field_value("MFO_PAP")
                if is_edit:
                    cursor.execute("SELECT COUNT(*) FROM obligation_mfo WHERE obligation_id=?", (obligation_id,))
                    if cursor.fetchone()[0] > 0:
                        cursor.execute("UPDATE obligation_mfo SET MFO_PAP=? WHERE obligation_id=?", (mfo_value, obligation_id))
                    else:
                        cursor.execute("INSERT INTO obligation_mfo (obligation_id, MFO_PAP) VALUES (?, ?)", (obligation_id, mfo_value))
                else:
                    cursor.execute("INSERT INTO obligation_mfo (obligation_id, MFO_PAP) VALUES (?, ?)", (obligation_id, mfo_value))

                self.conn.commit()
                cursor.close()
                
                if is_edit:
                    audit_action_name = "UPDATE"
                else:
                    audit_action_name = "CREATE"
                    
                logged_in_user_account_id = session.user_data["id"]
                logged_in_user_full_name = session.user_data["name"]
                    
                new_obligation_values = {
                    "Obligation Date": str(get_field_value("Obligation Date") or ""),
                    "MFO_PAP": str(mfo_value or "").strip(),
                    "EN No": str(get_field_value("EN No") or "").strip(),
                    "ORS/BURS No": str(get_field_value("ORS/BURS No") or "").strip(),
                    "Payee": str(get_field_value("Payee") or "").strip(),
                    "Obligation Particulars": str(get_field_value("Obligation Particulars") or "").strip(),
                    "Obligation Amount": f"{new_amount:.2f}",
                    "Obligation Remarks": str(get_field_value("Obligation Remarks") or "").strip(),
                    "Centrally Managed": str(centrally_managed or "").strip(),
                }

                audit_detail_lines = []
                if is_edit:
                    for field_name, new_text in new_obligation_values.items():
                        old_text = old_obligation_values.get(field_name, "")
                        if old_text != new_text:
                            audit_detail_lines.append(f"{field_name}: '{old_text}' -> '{new_text}'")
                    if len(audit_detail_lines) == 0:
                        audit_details = "No field changes"
                    else:
                        audit_details = "; ".join(audit_detail_lines)
                    reference_ors_number = old_obligation_values.get("ORS/BURS No", "")
                    if reference_ors_number == "":
                        reference_ors_number = new_obligation_values["ORS/BURS No"]
                    audit_details = f"Reference ORS Number: '{reference_ors_number}'; " + audit_details
                else:
                    for field_name, new_text in new_obligation_values.items():
                        audit_detail_lines.append(f"{field_name}: '{new_text}'")
                    audit_details = "; ".join(audit_detail_lines)

                try:
                    log_audit_event(
                        self.conn,
                        logged_in_user_account_id,
                        logged_in_user_full_name,
                        audit_action_name,
                        "Budget Utilization - Obligation Table",
                        record_id=str(obligation_id),
                        details=audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
                
                
                window.destroy()
                self.load_obligations()
                messagebox.showinfo("Success", "✅ Obligation saved successfully!")

            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}")

        ctk.CTkButton(
            button_frame, text="Cancel", fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            command=window.destroy,
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            button_frame, text="Save", fg_color="#1D9E75", hover_color="#17805e",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=on_save,
        ).pack(side="right")

        window.update_idletasks()
        popup_width, popup_height = 760, 700
        main_window = self.winfo_toplevel()
        main_window.update_idletasks()
        x = max(0, main_window.winfo_rootx() + (main_window.winfo_width() - popup_width) // 2)
        y = max(0, main_window.winfo_rooty() + (main_window.winfo_height() - popup_height) // 2)
        window.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        window.deiconify()
        window.after(50, window.grab_set)

    # ---- Disbursement Functions ----
    #DISBURSEMENTS
    def load_disbursements(self):
        self.disbursement_tree.delete(*self.disbursement_tree.get_children())
        if not self.selected_obligation_id:
            self.disbursement_total_var.set(f"Total: ₱0.00")
            return
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM disbursements WHERE obligation_id = ?", (self.selected_obligation_id,))
        total = 0
        columns = ["Date Created", "DV No", "Particulars", "Amount", "Remarks"]
        for row in cursor.fetchall():
            amount_str = row[5]
            try:
                amount_val = float(amount_str)
                formatted_amount = f"{amount_val:,.2f}"
            except (TypeError, ValueError):
                amount_val = 0.0
                formatted_amount = "0.00"
            vals = [row[2], row[3], row[4], formatted_amount, row[6]]
            match = True
            for idx, col in enumerate(columns):
                val = self.disbursement_filters[col].get().strip()
                content = str(vals[idx])
                if val:
                    if idx == 3:  # Amount
                        try:
                            content_num = float(content.replace(",", "").replace("₱", ""))
                        except Exception:
                            content_num = 0.0
                        if val.startswith("<"):
                            try:
                                if not content_num < float(val[1:]):
                                    match = False
                            except Exception:
                                match = False
                        elif val.startswith(">"):
                            try:
                                if not content_num > float(val[1:]):
                                    match = False
                            except Exception:
                                match = False
                        else:
                            if val.lower() not in content.lower():
                                match = False
                    else:
                        if val.lower() not in content.lower():
                            match = False
            if match:
                self.disbursement_tree.insert('', 'end', iid=row[0], values=vals)
                try:
                    total += amount_val
                except Exception:
                    pass
        self.disbursement_total_var.set(f"Total: ₱{total:,.2f}")
        cursor.execute("SELECT amount FROM obligations WHERE id = ?", (self.selected_obligation_id,))
        obligation_row = cursor.fetchone()
        obligation_amount = float(obligation_row[0]) if (obligation_row and obligation_row[0] is not None) else 0
        # Get the sum of disbursements
        cursor.execute("SELECT SUM(amount) FROM disbursements WHERE obligation_id = ?", (self.selected_obligation_id,))
        disb_row = cursor.fetchone()
        disbursed = float(disb_row[0]) if (disb_row and disb_row[0] is not None) else 0
        available_obligation = obligation_amount - disbursed
        self.update_available_obligation_label(available_obligation)
        cursor.close()

    def add_disbursement(self):
        if not self.selected_obligation_id:
            messagebox.showinfo("Add Disbursement", "Select an obligation first.")
            return
        self.open_disbursement_form("Add Disbursement", self.save_new_disbursement)

    def save_new_disbursement(self, window, entries):
        try:
            cursor = self.conn.cursor()
            # Validation: disbursement total must not exceed obligation amount
            cursor.execute("SELECT SUM(amount) FROM disbursements WHERE obligation_id=?", (self.selected_obligation_id,))
            current_total = cursor.fetchone()[0]
            current_total = float(current_total) if current_total is not None else 0.0
            new_amount = float(entries["Amount"].get().replace(",", ""))
            total_after = current_total + new_amount

            cursor.execute("SELECT amount FROM obligations WHERE id=?", (self.selected_obligation_id,))
            obligation_amount = cursor.fetchone()[0] or 0

            if total_after > obligation_amount:
                messagebox.showerror("Error", "Total disbursements exceed the obligation amount. Entry not saved.")
                cursor.close()
                return

            cursor.execute("""
                INSERT INTO disbursements (obligation_id, date_created, dv_no, particulars, amount, remarks)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (self.selected_obligation_id,
                 entries["Date Created"].get_date(),
                 entries["DV No"].get(),
                 entries["Particulars"].get("1.0", tk.END).strip(),
                 new_amount,
                 entries["Remarks"].get("1.0", tk.END).strip())
            )
            self.conn.commit()
            window.destroy()
            self.load_disbursements()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save: {e}")
        
    def on_disbursement_double_click(self, event):
        item = self.disbursement_tree.selection()
        if not item:
            return
        did = int(item[0])

        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM disbursements WHERE id = ?", (did,))
        row = cursor.fetchone()
        cursor.close()

        self.open_disbursement_form("Disbursement", row=row, remarks_only=True)

    def delete_selected_disbursement(self):
        selected_items = self.disbursement_tree.selection()
        if not selected_items:
            messagebox.showinfo("Delete", "No disbursement selected.")
            return
        if not messagebox.askyesno("Confirm", f"Delete {len(selected_items)} selected disbursement(s)?"):
            return
        cursor = self.conn.cursor()
        for did in selected_items:
            cursor.execute("DELETE FROM disbursements WHERE id = ?", (did,))
        self.conn.commit()
        self.load_disbursements()

    # ---- Disbursement Form with Multiline Particulars and Remarks ----
    # def open_disbursement_form(self, title, save_func=None, row=None, remarks_only=False):
    #     window = tk.Toplevel(self)
    #     window.title(title)
    #     self.center_window(window, 380, 250)

    #     fields = ["Date Created", "DV No", "Particulars", "Amount", "Remarks"]
    #     field_to_col = {
    #         "Date Created": 2,
    #         "DV No": 3,
    #         "Particulars": 4,
    #         "Amount": 5,
    #         "Remarks": 6,
    #     }
    #     entries = {}

    #     for i, field in enumerate(fields):
    #         label = ttk.Label(window, text=field)
    #         label.grid(row=i, column=0, padx=10, pady=5, sticky="w")

    #         is_editable = not remarks_only or field == "Remarks"

    #         if field == "Date Created":
    #             entry = DateEntry(window, width=37, state="readonly" if not is_editable else "normal")
    #             if row:
    #                 entry.set_date(row[field_to_col[field]])
    #             entry.grid(row=i, column=1, padx=10, pady=5)

    #         elif field in ["Particulars", "Remarks"]:
    #             entry = tk.Text(window, width=30, height=3)
    #             if row:
    #                 value = row[field_to_col[field]]
    #                 if value is not None:
    #                     entry.insert("1.0", value)
    #             entry.grid(row=i, column=1, padx=10, pady=5)
    #             if not is_editable:
    #                 entry.config(state="disabled")

    #         else:
    #             entry = ttk.Entry(window, width=40)
    #             if row:
    #                 value = row[field_to_col[field]]
    #                 if field == "Amount":
    #                     try:
    #                         value = f"{float(value):,.2f}"
    #                     except Exception:
    #                         value = value or "0.00"
    #                 entry.insert(0, value)
    #             entry.grid(row=i, column=1, padx=10, pady=5)
    #             if not is_editable:
    #                 entry.config(state="readonly")

    #         entries[field] = entry

    #     def get_field_value(field):
    
    def open_disbursement_form(self, title, save_func=None, row=None, remarks_only=False):
        window = ctk.CTkToplevel(self)
        window.withdraw()
        window.title(title)
        window.resizable(False, False)
        window.transient(self)

        fields = ["Date Created", "DV No", "Particulars", "Amount", "Remarks"]
        field_to_col = {
            "Date Created": 2,
            "DV No": 3,
            "Particulars": 4,
            "Amount": 5,
            "Remarks": 6,
        }
        entries = {}

        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_label = ("Segoe UI", 10)
        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        label_font = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")

        # ---------- Header ----------
        header = ctk.CTkFrame(window, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(
            title_box, text=title,
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title_box,
            text="Update the remarks for this disbursement" if remarks_only
                 else "Fill in the details to record a disbursement for the selected obligation",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#D6E6F5", anchor="w",
        ).pack(fill="x")

        if remarks_only:
            ctk.CTkLabel(
                header, text="  Limited access: remarks only  ",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color=COLOR_PRIMARY, fg_color="white", corner_radius=12, height=26,
            ).pack(side="right", padx=24)
            
        footer = ctk.CTkFrame(window, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        content_frame = ctk.CTkScrollableFrame(window, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(14, 0))

        details_card = ctk.CTkFrame(
            content_frame, fg_color=COLOR_CARD, corner_radius=10,
            border_width=1, border_color=COLOR_CARD_BORDER,
        )
        details_card.pack(fill="x", padx=8)
        ctk.CTkLabel(details_card, text="Disbursement Details", font=font_title,
                     text_color=COLOR_TEXT, anchor="w").pack(fill="x", padx=18, pady=(16, 4))
        ctk.CTkFrame(details_card, height=2, width=36, fg_color=COLOR_PRIMARY, corner_radius=1).pack(
            anchor="w", padx=18, pady=(0, 6))

        body = ctk.CTkFrame(details_card, fg_color="transparent")
        body.pack(fill="x", padx=10, pady=(0, 12))
        body.grid_columnconfigure(0, weight=1, uniform="form")
        body.grid_columnconfigure(1, weight=1, uniform="form")

        def add_field(field, row_pos, col, colspan=1, widget_factory=None):
            wrapper = ctk.CTkFrame(body, fg_color="transparent")
            wrapper.grid(row=row_pos, column=col, columnspan=colspan, sticky="nsew", padx=8, pady=6)
            ctk.CTkLabel(wrapper, text=field, font=label_font,
                         text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
            widget = widget_factory(wrapper)
            if isinstance(widget, tk.Text):
                widget.pack(fill="x")
            else:
                widget.pack(fill="x", ipady=3)
            entries[field] = widget

        def make_text(parent, initial="", editable=True):
            w = tk.Text(
                parent, font=font_label, height=3, wrap="word",
                relief="solid", borderwidth=1, padx=6, pady=5,
                highlightthickness=1, highlightbackground="#C9D1DB", highlightcolor=COLOR_PRIMARY,
            )
            w.insert("1.0", initial or "")
            if not editable:
                w.configure(state="disabled", bg="#EEF1F5")
            return w

        def make_date(parent):
            is_editable = not remarks_only or "Date Created" == "Remarks"
            w = DateEntry(parent, width=27, font=font_label,
                          background=COLOR_PRIMARY, foreground="white", borderwidth=1,
                          date_pattern="yyyy-mm-dd",
                          state="readonly" if not is_editable else "normal")
            if row:
                w.set_date(row[field_to_col["Date Created"]])
            return w
        add_field("Date Created", 0, 0, widget_factory=make_date)

        def make_dv_no(parent):
            is_editable = not remarks_only or "DV No" == "Remarks"
            w = ttk.Entry(parent, font=font_label)
            if row:
                w.insert(0, row[field_to_col["DV No"]] or "")
            if not is_editable:
                w.configure(state="readonly")
            return w
        add_field("DV No", 0, 1, widget_factory=make_dv_no)

        def make_amount(parent):
            is_editable = not remarks_only or "Amount" == "Remarks"
            w = ttk.Entry(parent, font=font_label)
            if row:
                value = row[field_to_col["Amount"]]
                try:
                    value = f"{float(value):,.2f}"
                except Exception:
                    value = value or "0.00"
                w.insert(0, value)
            if not is_editable:
                w.configure(state="readonly")
            return w
        add_field("Amount", 1, 0, widget_factory=make_amount)

        def make_particulars(parent):
            is_editable = not remarks_only or "Particulars" == "Remarks"
            return make_text(parent, row[field_to_col["Particulars"]] if row else "", is_editable)
        add_field("Particulars", 2, 0, colspan=2, widget_factory=make_particulars)

        def make_remarks(parent):
            is_editable = not remarks_only or "Remarks" == "Remarks"
            return make_text(parent, row[field_to_col["Remarks"]] if row else "", is_editable)
        add_field("Remarks", 3, 0, colspan=2, widget_factory=make_remarks)

        tab_order = [entries[f] for f in fields if not remarks_only or f == "Remarks"]

        def make_tab_handler(next_widget):
            def handler(event):
                next_widget.focus_set()
                return "break"
            return handler

        for idx, widget in enumerate(tab_order):
            if idx + 1 < len(tab_order):
                widget.bind("<Tab>", make_tab_handler(tab_order[idx + 1]))

        def get_field_value(field):
            if field in ["Particulars", "Remarks"]:
                return entries[field].get("1.0", tk.END).strip()
            elif field == "Date Created":
                return entries[field].get_date()
            else:
               return entries[field].get().strip()

        def on_save():
            try:
                #old values
                cursor = self.conn.cursor()
                is_edit = row is not None

                old_disbursement_values = {}
                if is_edit:
                    cursor.execute("""
                        SELECT date_created, dv_no, particulars, amount, remarks
                        FROM disbursements WHERE id=?
                    """, (row[0],))
                    old_disbursement_row = cursor.fetchone()
                    if old_disbursement_row is not None:
                        old_disbursement_values["Date Created"] = str(old_disbursement_row[0] or "")
                        old_disbursement_values["DV No"] = str(old_disbursement_row[1] or "").strip()
                        old_disbursement_values["Particulars"] = str(old_disbursement_row[2] or "").strip()
                        old_disbursement_values["Amount"] = f"{Decimal(str(old_disbursement_row[3] or 0)):.2f}"
                        old_disbursement_values["Remarks"] = str(old_disbursement_row[4] or "").strip()
                        #old values end

                #orig
                if remarks_only:
                    cursor.execute("UPDATE disbursements SET remarks = ? WHERE id = ?", (
                        get_field_value("Remarks"),
                        row[0]
                    ))
                else:
                    # full update logic here (as you had it)
                    new_amount = float(get_field_value("Amount").replace(",", ""))

                    # Validate total amount
                    if is_edit:
                        cursor.execute("SELECT SUM(amount) FROM disbursements WHERE obligation_id=? AND id<>?", (self.selected_obligation_id, row[0]))
                    else:
                        cursor.execute("SELECT SUM(amount) FROM disbursements WHERE obligation_id=?", (self.selected_obligation_id,))
                    current_total = cursor.fetchone()[0]
                    current_total = float(current_total) if current_total else 0.0
                    total_after = current_total + new_amount

                    cursor.execute("SELECT amount FROM obligations WHERE id=?", (self.selected_obligation_id,))
                    obligation_amount = float(cursor.fetchone()[0] or 0.0)

                    if total_after > obligation_amount:
                        messagebox.showerror("Error", "Total disbursements exceed the obligation amount.")
                        return

                    if is_edit:
                        cursor.execute("""
                            UPDATE disbursements
                            SET date_created=?, dv_no=?, particulars=?, amount=?, remarks=?
                            WHERE id=?
                        """, (
                            get_field_value("Date Created"),
                            get_field_value("DV No"),
                            get_field_value("Particulars"),
                            new_amount,
                            get_field_value("Remarks"),
                            row[0]
                        ))
                        success_message = "✅ Obligation updated successfully!"
                    else:
                        cursor.execute("""
                            INSERT INTO disbursements (obligation_id, date_created, dv_no, particulars, amount, remarks)
                            OUTPUT INSERTED.id
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            self.selected_obligation_id,
                            get_field_value("Date Created"),
                            get_field_value("DV No"),
                            get_field_value("Particulars"),
                            new_amount,
                            get_field_value("Remarks")
                        ))
                        new_disbursement_id = cursor.fetchone()[0]

                self.conn.commit()
                
                #for audit trail
                if is_edit:
                    audit_action_name = "UPDATE"
                    disbursement_record_id = str(row[0])
                else:
                    audit_action_name = "CREATE"
                    disbursement_record_id = str(new_disbursement_id)
                logged_in_user_account_id = session.user_data["id"]
                logged_in_user_full_name = session.user_data["name"]

                if remarks_only:
                    new_disbursement_values = {
                        "Remarks": str(get_field_value("Remarks") or "").strip(),
                    }
                else:
                    new_disbursement_values = {
                        "Date Created": str(get_field_value("Date Created") or ""),
                        "DV No": str(get_field_value("DV No") or "").strip(),
                        "Particulars": str(get_field_value("Particulars") or "").strip(),
                        "Amount": f"{Decimal(str(new_amount)):.2f}",
                        "Remarks": str(get_field_value("Remarks") or "").strip(),
                    }

                audit_detail_lines = []
                if is_edit:
                    for field_name, new_text in new_disbursement_values.items():
                        old_text = old_disbursement_values.get(field_name, "")
                        if old_text != new_text:
                            audit_detail_lines.append(f"{field_name}: '{old_text}' -> '{new_text}'")
                    if len(audit_detail_lines) == 0:
                        audit_details = "No field changes"
                    else:
                        audit_details = "; ".join(audit_detail_lines)
                else:
                    for field_name, new_text in new_disbursement_values.items():
                        audit_detail_lines.append(f"{field_name}: '{new_text}'")
                    audit_details = "; ".join(audit_detail_lines)

                disbursement_parent_ors_number = ""
                ors_lookup_cursor = self.conn.cursor()
                ors_lookup_cursor.execute("SELECT ors_burs_no FROM obligations WHERE id = ?", (self.selected_obligation_id,))
                ors_lookup_row = ors_lookup_cursor.fetchone()
                ors_lookup_cursor.close()
                if ors_lookup_row is not None:
                    disbursement_parent_ors_number = str(ors_lookup_row[0] or "").strip()
                audit_details = f"Reference ORS Number: '{disbursement_parent_ors_number}'; " + audit_details

                try:
                    log_audit_event(
                        self.conn,
                        logged_in_user_account_id,
                        logged_in_user_full_name,
                        audit_action_name,
                        "Budget Utilization - Disbursement Table",
                        record_id=disbursement_record_id,
                        details=audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
                #end audit trail
                
                window.destroy()    
                self.load_disbursements()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}")
                
        ctk.CTkButton(
            button_frame, text="Cancel", fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            command=window.destroy,
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            button_frame, text="Save", fg_color="#1D9E75", hover_color="#17805e",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=on_save,
        ).pack(side="right")

        window.update_idletasks()
        popup_width, popup_height = 760, 620
        main_window = self.winfo_toplevel()
        main_window.update_idletasks()
        x = max(0, main_window.winfo_rootx() + (main_window.winfo_width() - popup_width) // 2)
        y = max(0, main_window.winfo_rooty() + (main_window.winfo_height() - popup_height) // 2)
        window.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        window.deiconify()
        window.after(50, window.grab_set)
    
    # ---- Import/Export Functions ----
    def import_allotments(self):
        file_path = filedialog.askopenfilename(title="Import Allotments", filetypes=[("CSV files", "*.csv")])
        if not file_path:
            return

        try:
            # Detect encoding
            detected = from_path(file_path).best()
            encoding = detected.encoding if detected else "utf-8"

            with open(file_path, newline="", encoding=encoding) as csvfile:
                reader = csv.DictReader(csvfile)
                cursor = self.conn.cursor()
                for row in reader:
                    cursor.execute("""
                        INSERT INTO allotments (date_created, division_office, funding_source, project_description,
                            uacs_code, uacs_description, allotment_amount, remarks)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        row["Date Created"],
                        row["Division"],
                        row["Funding Source"],
                        row["Project Description"],
                        row["UACS Code"],
                        row["UACS Description"],
                        float(row["Amount"].replace(",", "")),
                        row["Remarks"]
                    ))
                self.conn.commit()

                #audit trail
                try:
                    log_audit_event(
                        self.conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "IMPORT",
                        "Budget Utilization - Allotment Table",
                        record_id=None,
                        details=f"Imported allotments from: '{file_path}'"
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

            self.load_allotments()
            messagebox.showinfo("Import", "Allotments imported successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to import allotments: {e}")

    def export_allotments(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not file_path:
            return
        try:
            with open(file_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(self.columns)
                for iid in self.tree.get_children():
                    writer.writerow(self.tree.item(iid)["values"])

                #audit trail
                try:
                    log_audit_event(
                        self.conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "EXPORT",
                        "Budget Utilization - Allotment Table",
                        record_id=None,
                        details=f"Exported allotments to: '{file_path}'"
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

            messagebox.showinfo("Export", "Allotments exported successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export allotments: {e}")

    # --- Import / Export ---
    def import_obligations(self):
        file_path = filedialog.askopenfilename(
            title="Import Obligations",
            filetypes=[("CSV files", "*.csv")]
        )
        if not file_path or not self.selected_allotment_id:
            return

        try:
            with open(file_path, newline="", encoding="utf-8-sig", errors="replace") as csvfile:
                reader = csv.DictReader(csvfile)
                cursor = self.conn.cursor()

                for row in reader:
                    if not any(row.values()):
                        continue

                    # Parse amount safely
                    amount_str = str(row.get("Obligation Amount", "")).replace(",", "").replace("₱", "").strip()
                    try:
                        amount = float(amount_str)
                    except ValueError:
                        amount = 0.0

                    centrally_managed = row.get("Centrally Managed", "").strip() or None

                    # 1️⃣ Insert into obligations with OUTPUT INSERTED.id
                    cursor.execute("""
                        INSERT INTO obligations (
                            allotment_id,
                            date_created,
                            en_no,
                            ors_burs_no,
                            payee,
                            particulars,
                            amount,
                            remarks,
                            centrally_managed
                        )
                        OUTPUT INSERTED.id
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        self.selected_allotment_id,
                        row.get("Obligation Date"),
                        row.get("EN No"),
                        row.get("ORS/BURS No"),
                        row.get("Payee"),
                        row.get("Obligation Particulars"),
                        amount,
                        row.get("Obligation Remarks"),
                        centrally_managed
                    ))

                    # 2️⃣ Get the newly inserted obligation_id
                    obligation_id = cursor.fetchone()[0]

                    # 3️⃣ Insert MFO_PAP into obligation_mfo if present
                    mfo_pap_value = row.get("MFO_PAP")
                    if mfo_pap_value:
                        cursor.execute("""
                            INSERT INTO obligation_mfo (obligation_id, mfo_pap)
                            VALUES (?, ?)
                        """, (obligation_id, mfo_pap_value))

                # 4️⃣ Commit all changes
                self.conn.commit()

                #audit trail
                try:
                    log_audit_event(
                        self.conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "IMPORT",
                        "Obligations Table",
                        record_id=None,
                        details=f"Imported obligations from: '{file_path}'"
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

            # 5️⃣ Reload Treeview
            self.load_obligations()
            messagebox.showinfo("Import", "Obligations imported successfully.")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to import obligations:\n{e}")

    def export_obligations(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )
        if not file_path:
            return

        try:
            with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)

                # No duplicate column
                writer.writerow(self.OBLIGATION_COLUMNS)

                for iid in self.obligation_tree.get_children():
                    values = self.obligation_tree.item(iid)["values"]
                    writer.writerow(values)

                #audit trail
                try:
                    log_audit_event(
                        self.conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "EXPORT",
                        "Obligations Table",
                        record_id=None,
                        details=f"Exported obligations to: '{file_path}'"
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

            messagebox.showinfo("Export", "Obligations exported successfully.")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to export obligations:\n{e}")

    def import_disbursements(self):
        file_path = filedialog.askopenfilename(title="Import Disbursements", filetypes=[("CSV files", "*.csv")])
        if not file_path or not self.selected_obligation_id:
            return
        try:
            with open(file_path, newline="", encoding="utf-8") as csvfile:
                reader = csv.DictReader(csvfile)
                cursor = self.conn.cursor()
                for row in reader:
                    cursor.execute("""
                        INSERT INTO disbursements (obligation_id, date_created, dv_no, particulars, amount, remarks)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        self.selected_obligation_id,
                        row["Date Created"],
                        row["DV No"],
                        row["Particulars"],
                        float(row["Amount"].replace(",", "")),
                        row["Remarks"]
                    ))
                self.conn.commit()
            self.load_disbursements()
            messagebox.showinfo("Import", "Disbursements imported successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to import disbursements: {e}")

    def export_disbursements(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not file_path:
            return
        try:
            columns = ["Date Created", "DV No", "Particulars", "Amount", "Remarks"]
            with open(file_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(columns)
                for iid in self.disbursement_tree.get_children():
                    writer.writerow(self.disbursement_tree.item(iid)["values"])

            messagebox.showinfo("Export", "Disbursements exported successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export disbursements: {e}")

    # ---- Available Labels Update ----
    def update_available_label(self, remaining):
        self.available_var.set(f"Available Allotment: ₱{remaining:,.2f}")

    def update_available_obligation_label(self, remaining):
        self.available_obligation_var.set(f"Unpaid Obligation: ₱{remaining:,.2f}")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Budget Section Interface")
    root.state('zoomed')  # or use: root.geometry("1200x700")
    root.resizable(False, False)

    main_frame = ObligationForm(root)
    main_frame.pack(fill='both', expand=True)

    root.mainloop()
