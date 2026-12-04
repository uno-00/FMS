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
import webbrowser
import session
import socket
import threading
from CTkMessagebox import CTkMessagebox

import configparser
import os
import pyodbc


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

import customtkinter as ctk


TABLE_HEIGHT = 8
ALLOTMENT_TABLE_HEIGHT = 8

POPUP_PRIMARY = "#185FA5"
POPUP_CARD = ("#F5F7FA", "#2b2b2b")
POPUP_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
POPUP_MUTED = ("#5F6B7A", "#9aa4b2")
POPUP_TEXT = ("#1F2933", "#EDEDED")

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

    # Detect if this machine is the SQL Server itself
    try:
        local_ips = socket.gethostbyname_ex(socket.gethostname())[2]
        if server.split(",")[0] in local_ips:
            # Use loopback for fastest local connection
            server = "127.0.0.1,1433"
    except Exception:
        pass  # Fallback to original server if detection fails

    # Force TCP/IP network library to skip named pipes and IPv6 delays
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



#BUDGET UTILIZATION PAGE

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
#         "Encrypt=no;"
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


class AutocompleteCombobox(ttk.Combobox):
    def set_completion_list(self, completion_list):
        self._completion_list = sorted(completion_list, key=str.lower)
        self.configure(values=self._completion_list)
        self.bind('<KeyRelease>', self._on_keyrelease)

    def _on_keyrelease(self, event):
        if event.keysym in ("BackSpace", "Left", "Right", "Up", "Down", "Return", "Tab", "Shift_L", "Shift_R", "Control_L", "Control_R"):
            return

        typed = self.get()
        cursor_position = self.index(tk.INSERT)

        # Auto-select if exact match (case-insensitive)
        for item in self._completion_list:
            if typed.lower() == item.lower():
                self.set(item)
                self.icursor(len(item))
                return

        # Don't reset the whole list every keystroke (this causes flickering and focus issues)
        # Instead, update dropdown and keep typed text
        matching = [item for item in self._completion_list if typed.lower() in item.lower()]
        self.configure(values=matching or self._completion_list)

        # Re-set the typed text so it doesn't get overwritten
        self.delete(0, tk.END)
        self.insert(0, typed)
        self.icursor(cursor_position)

        # Re-open dropdown only if matches exist
        if matching:
            self.event_generate('<Down>')


class Client_User(tk.Frame):  # ✅ switch to tk.Frame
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

        self.office_list = [session.user_office]  # Only the logged-in user's office
        self.fetch_all_dropdown_values()
        uacs_display_list = ["All"] + [f"{code} - {desc}" for code, desc in self.uacs_mapping.items()]



        self.columns = ["Date Created", "Division", "Funding Source", "Project Description",
                        "UACS Code", "UACS Description", "Amount", "Remarks"]

        self.filter_vars = {}
        self.obligation_filters = {}
        self.disbursement_filters = {}
        self.selected_allotment_id = None
        self.selected_obligation_id = None
        self.selected_disbursement_id = None
        self._loading_dependents = False

        # Background thread management
        self._bg_load_thread = None
        self._bg_load_cancelled = False

        # Cached footer values to avoid repeated DB queries
        self._cached_available_allotment = 0.0
        self._cached_unpaid_obligation = 0.0
        self._footer_cache_valid = False

        self.allotment_view_current_page = 0
        self.allotment_page_size = 8

        self.setup_treeview_style()

        self.header_frame = tk.Frame(self, bg=self.bg, height=50)
        self.header_frame.pack(side="top", fill="x")

        button_style = {
            "bg": "#3A7BD5",
            "fg": "white",
            "activebackground": "#005A9E",
            "activeforeground": "white",
            "relief": "flat"
        }
        # Left Filters
        filter_frame = tk.Frame(self.header_frame, bg=self.bg)
        filter_frame.pack(side="left", padx=5)
        
        #Filter and Label Design Template
        
        self.FILTER_FONT = ("Segoe UI", 10)
        self.FILTER_LABEL_FONT = ("Segoe UI", 10, "bold")
        self.FILTER_ACCENT = "#004A77"

        filter_style = ttk.Style()
        filter_style.theme_use("default")

        filter_style.configure(
            "Filter.TCombobox",
            fieldbackground="white",
            background="white",
            foreground="#222222",
            borderwidth=1,
            relief="flat",
            arrowsize=14,
            padding=4,
        )
        filter_style.map(
            "Filter.TCombobox",
            fieldbackground=[("readonly", "white")],
            bordercolor=[("focus", self.FILTER_ACCENT), ("!focus", "#cccccc")],
        )
        

        # Fetch available years
        self.year_list = self.fetch_available_years()
        if not self.year_list:
            self.year_list = [str(datetime.now().year)]
            

        #YEAR FILTER
        tk.Label(filter_frame, text="Year", bg=self.bg, fg="#000000", font=self.FILTER_LABEL_FONT)\
            .grid(row=0, column=0, padx=(5, 2), pady=5, sticky="w")
        self.year_var = tk.StringVar(value=str(datetime.now().year))
        year_combo = ttk.Combobox(
            filter_frame, textvariable=self.year_var, values=self.year_list,
            width=4, state="readonly", style="Filter.TCombobox", font=self.FILTER_FONT
        )
        year_combo.grid(row=0, column=1, padx=(0, 14), pady=5, sticky="w")
        year_combo.bind("<<ComboboxSelected>>", self.apply_filters)

        # Division Filter
        tk.Label(filter_frame, text="Division", bg=self.bg, fg="#000000", font=self.FILTER_LABEL_FONT)\
            .grid(row=0, column=2, padx=(5, 2), pady=5, sticky="w")
        self.division_var = tk.StringVar(value=session.user_office)
        division_combo = ttk.Combobox(
            filter_frame, textvariable=self.division_var, values=self.office_list,
            width=20, state="readonly", style="Filter.TCombobox", font=self.FILTER_FONT
        )
        division_combo.grid(row=0, column=3, padx=(0, 14), pady=5, sticky="w")

        # Funding Source Filter
        tk.Label(filter_frame, text="Funding Source", bg=self.bg, fg="#000000", font=self.FILTER_LABEL_FONT)\
            .grid(row=0, column=4, padx=(5, 2), pady=5, sticky="w")
        self.funding_var = tk.StringVar(value="All")
        funding_sources = ["All"] + self.funding_source_list
        funding_combo = ttk.Combobox(
            filter_frame, textvariable=self.funding_var, values=funding_sources,
            width=20, state="readonly", style="Filter.TCombobox", font=self.FILTER_FONT
        )
        funding_combo.grid(row=0, column=5, padx=(0, 14), pady=5, sticky="w")
        funding_combo.bind("<<ComboboxSelected>>", self.apply_filters)        
        tk.Label(filter_frame, text="UACS", bg=self.bg, fg="#000000", font=self.FILTER_LABEL_FONT)\
            .grid(row=0, column=6, padx=(5,2), pady=5, sticky="w")
            
        self.uacs_search_entry = ctk.CTkEntry(filter_frame,width=200,height=25,corner_radius=5,  placeholder_text="Search UACS Code or Description...", font=("Calibri", 12, "bold"), placeholder_text_color="#555555", fg_color="white", border_color="black", border_width=2, text_color="#1a1a1a")
        self.uacs_search_entry.grid(row=0, column=7, padx=(0,10), pady=5, sticky="w")
        self.uacs_filter_after_id = None
        self.uacs_search_entry.bind("<KeyRelease>", self.on_uacs_filter_key_realease)
                
        report_btn = ctk.CTkButton(self.header_frame, text="Generate Report", command=lambda: ReportDialog(self, self.conn).show(), font=("Segoe UI", 12, "bold"), width=120, height=32, corner_radius=8, fg_color="#7F8C8D", hover_color="#6C7A7B", text_color="white",)
        report_btn.pack(side="right", padx=3, pady=3)
        
        view_btn = ctk.CTkButton(
            self.header_frame,
            text="View Sheet",
            command=self.open_selected_sheet,
            font=("Segoe UI", 12, "bold"),
            width=120,
            height=32,
            corner_radius=8,
            fg_color="#7F8C8D",
            hover_color="#6C7A7B",
            text_color="white",
        )
        view_btn.pack(side="right", padx=3, pady=3)
        
        self.tag_button = ctk.CTkButton(
            self.header_frame,
            text="Add Message",
            command=self.tag_message,
            width=120,
            height=32, 
            corner_radius=8,
            fg_color="#7F8C8D",
            hover_color="#6C7A7B",
            text_color="white",
            font=("Segoe UI", 12, "bold")
        )
        self.tag_button.pack(side="right", padx=3, pady=3)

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
        self.canvas.bind("<Configure>", self._on_canvas_configure)


        #ORIG CODE
        # self.create_widgets()
        # self.create_obligations_section()
        # self.create_disbursement_section()
        # self.apply_filters()
        #END
        
        #DRILLDOWN
        self.create_widgets()
        self.apply_filters()
        #DRILLDOWN END

        #
        self.footer_frame = tk.Frame(self, bg=self.bg, height=30)
        self.footer_frame.pack(side="bottom", fill="x")

        self.available_var = tk.StringVar(value="Available Allotment: ₱0.00")    
        self.available_obligation_var = tk.StringVar(value="Unpaid Obligation: ₱0.00")

        center_frame = tk.Frame(self.footer_frame, bg=self.bg)
        center_frame.pack(side="top", expand=True)


        tk.Label(center_frame, textvariable=self.available_obligation_var, font=("Segoe UI", 15, "bold"), bg=self.bg, fg="#000000", anchor="center").pack(side='left', padx=20)
        tk.Label(center_frame, text="|", font=("Segoe UI", 15, "bold"), bg=self.bg, fg="#000000").pack(side="left")
        tk.Label(center_frame, textvariable=self.available_var,font=("Segoe UI", 15, "bold"), bg=self.bg, fg="#000000", anchor="center").pack(side='left', padx=20)
        
        #DRILLDOWN 
        self._build_client_popup()
        #DRILLDOWN
        
    def fetch_available_years(self):
        """Fetch distinct years from the allotments table (based on date_created column)."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT DISTINCT YEAR(date_created) AS year FROM allotments ORDER BY year DESC")
            years = [str(row[0]) for row in cursor.fetchall() if row[0] is not None]
            cursor.close()
            return years
        except Exception as e:
            print(f"Error fetching years: {e}")
            return []


    def fetch_all_dropdown_values(self):
        """Fetch distinct values for all dropdown columns, including combined UACS mapping."""
        try:
            cursor = self.conn.cursor()

            # Division/Office list (default to session.user_office)
            self.office_list = [session.user_office]

            # Funding Source list
            cursor.execute("""
                SELECT DISTINCT funding_source
                FROM allotments
                WHERE funding_source IS NOT NULL AND funding_source <> ''
            """)
            self.funding_source_list = sorted([row[0] for row in cursor.fetchall()])

            # --- Combined UACS Code + Description ---
            cursor.execute("""
                SELECT DISTINCT uacs_code, uacs_description
                FROM allotments
                WHERE uacs_code IS NOT NULL AND uacs_code <> ''
                  AND uacs_description IS NOT NULL AND uacs_description <> ''
                ORDER BY uacs_code
            """)
            uacs_rows = cursor.fetchall()
            self.uacs_mapping = {row[0]: row[1] for row in uacs_rows}

            # Prepare display list for the combobox
            self.uacs_display_list = ["All"] + [f"{code} - {desc}" for code, desc in self.uacs_mapping.items()]

            cursor.close()
        except Exception as e:
            print(f"Error fetching dropdown values: {e}")
            self.funding_source_list = []
            self.uacs_mapping = {}
            self.uacs_display_list = ["All"]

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

    # def apply_filters(self, event=None):
    #     selected_year = self.year_var.get()
    #     selected_division = self.division_var.get()
    #     selected_funding = self.funding_var.get()
    #     selected_uacs = self.uacs_var.get()  # <-- new combined filter

    #     if selected_funding == "All":
    #         selected_funding = None  # No funding filter

    #     if selected_uacs == "All":
    #         selected_uacs_code = None
    #         selected_uacs_desc = None
    #     else:
    #         selected_uacs_code, selected_uacs_desc = selected_uacs.split(" - ", 1)

    #     self.load_allotments(
    #         year=selected_year if selected_year else None,
    #         division=selected_division if selected_division else None,
    #         funding=selected_funding,
    #         uacs_code=selected_uacs_code,
    #         uacs_description=selected_uacs_desc
    #     )
    
    def apply_filters(self, event=None):
        selected_year = self.year_var.get()
        selected_division = self.division_var.get()
        selected_funding = self.funding_var.get()
        uacs_search = self.uacs_search_entry.get().strip()
        
        if selected_funding == "All":
            selected_funding = None
            
        self.allotment_view_current_page = 0
        
        self.load_allotments(
            year=selected_year if selected_year else None,
            division=selected_division if selected_division else None, 
            funding=selected_funding,
            uacs_search=uacs_search if uacs_search else None
        )

    def on_filter_keyrelease(self, event):
        # Cancel previous scheduled filter
        if self.filter_after_id:
            self.after_cancel(self.filter_after_id)
        # Schedule a new filter after 300ms
        self.filter_after_id = self.after(300, self.apply_obligation_filter)
        
    def on_uacs_filter_key_realease(self, event):
        if self.uacs_filter_after_id:
            self.after_cancel(self.uacs_filter_after_id)
        self.uacs_filter_after_id = self.after(300, self.apply_filters)
        
    # def apply_obligation_filter(self):
    #     if not self.selected_allotment_id:
    #         return

    #     search_text = self.filter_entry.get().strip()
    #     field = self.obligation_filter_field.get()
    #     if not field:
    #         return
        
    #     self.current_filter_text = search_text
    #     self.current_filter_field = field
    #     self.obligation_view_current_page = 0  # reset to page 1
    #     self.load_obligations()

    #     # Map dropdown fields to DB column names
    #     field_to_db_col = {
    #         "EN No": "en_no",
    #         "ORS/BURS No": "ors_burs_no",
    #         "Payee": "payee",
    #         "Particulars": "particulars",
    #         "Amount": "amount",
    #         "Remarks": "remarks"
    #     }

    #     db_col = field_to_db_col.get(field)
    #     if not db_col:
    #         return

    #     cursor = self.conn.cursor()
    #     page_size = 8

    #     try:
    #         # --- Count filtered records ---
    #         count_query = f"""
    #             SELECT COUNT(*) 
    #             FROM obligations 
    #             WHERE allotment_id = ? AND {db_col} LIKE ?
    #         """
    #         cursor.execute(count_query, (self.selected_allotment_id, f"%{search_text}%"))
    #         total_records = cursor.fetchone()[0]

    #         # --- Compute total pages ---
    #         total_pages = max(1, (total_records + page_size - 1) // page_size)

    #         # --- Validate current page ---
    #         if not hasattr(self, 'obligation_view_current_page'):
    #             self.obligation_view_current_page = 0
    #         if self.obligation_view_current_page >= total_pages:
    #             self.obligation_view_current_page = total_pages - 1
    #         if self.obligation_view_current_page < 0:
    #             self.obligation_view_current_page = 0

    #         offset = self.obligation_view_current_page * page_size

    #         # --- Fetch filtered rows with pagination ---
    #         query = f"""
    #             SELECT id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks
    #             FROM obligations
    #             WHERE allotment_id = ? AND {db_col} LIKE ?
    #             ORDER BY date_created
    #             OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
    #         """
    #         cursor.execute(query, (self.selected_allotment_id, f"%{search_text}%", offset, page_size))
    #         rows = cursor.fetchall()

    #         # --- Clear Treeview ---
    #         self.obligation_tree.delete(*self.obligation_tree.get_children())
    #         total = Decimal('0')

    #         for row in rows:
    #             vals = [
    #                 row[1],  # date_created
    #                 row[2],  # en_no
    #                 row[3],  # ors_burs_no
    #                 row[4],  # payee
    #                 row[5],  # particulars
    #                 f"{Decimal(str(row[6])):,.2f}" if row[6] is not None else "0.00",
    #                 row[7]   # remarks
    #             ]

    #             if self.obligation_tree.exists(row[0]):
    #                 self.obligation_tree.delete(row[0])

    #             self.obligation_tree.insert('', 'end', iid=row[0], values=vals)

    #             # Update total
    #             if row[6] is not None:
    #                 total += Decimal(str(row[6]))

    #         self.obligation_total_var.set(f"Total: ₱{total:,.2f}")

    #         # --- Page info for UI ---
    #         start_record = (self.obligation_view_current_page * page_size) + 1
    #         end_record = start_record + len(rows) - 1
    #         if total_records == 0:
    #             start_record = 0
    #             end_record = 0

    #         if hasattr(self, 'obligation_client_record'):
    #             self.obligation_client_record.set(f"Showing {start_record}–{end_record} of {total_records}")

    #         if hasattr(self, 'obligation_page_info'):
    #             self.obligation_page_info.set(f"Page {self.obligation_view_current_page + 1} of {total_pages}")

    #     except Exception as e:
    #         messagebox.showerror("Error", f"Failed to apply filter: {e}")
    #     finally:
    #         cursor.close()
    
    def _clear_filter_placeholder(self, event=None):
        if self.filter_entry.get() == self.filter_placeholder:
            self.filter_entry.delete(0, tk.END)
            self.filter_entry.config(foreground="black")

    def _restore_filter_placeholder(self, event=None):
        if not self.filter_entry.get().strip():
            self.filter_entry.insert(0, self.filter_placeholder)
            self.filter_entry.config(foreground="grey")

    def get_filter_search_text(self):
        return self.filter_entry.get().strip()
    
    # def apply_obligation_filter(self):
    #     if not self.selected_allotment_id:
    #         return

    #     search_text = self.filter_entry.get().strip()
    #     field = self.obligation_filter_field.get()
    #     if not field:
    #         return

    #     # --- Save current filter state for pagination ---
    #     self.current_filter_text = search_text
    #     self.current_filter_field = field
    #     self.obligation_view_current_page = 0  # reset to page 1

    #     # --- Load obligations with current filter ---
    #     self.load_obligations()
    
    def apply_obligation_filter(self):
        if not self.selected_allotment_id:
            return

        search_text = self.get_filter_search_text()

        self.current_filter_text = search_text
        self.obligation_view_current_page = 0

        self.load_obligations()

    
    #DRILLDOWN
    def _build_client_popup(self):
        popup = tk.Toplevel(self)
        popup.withdraw()
        popup.title("Obligations and Disbursements")
        popup.configure(bg=self.bg)
        popup.protocol("WM_DELETE_WINDOW", self._hide_client_popup)
        popup.bind("<Escape>", lambda e: self._hide_client_popup())
        popup.resizable(True, True)
        popup.minsize(900, 400)
        self.client_popup = popup

        footer = tk.Frame(popup, bg="#2E3B4E")
        footer.pack(side="bottom", fill="x")
        footer_center = tk.Frame(footer, bg="#2E3B4E")
        footer_center.pack(side="top", expand=True, pady=6)
        tk.Label(footer_center, textvariable=self.available_obligation_var, font=("Segoe UI", 15, "bold"), bg="#2E3B4E", fg="white").pack(side="left", padx=20)
        tk.Label(footer_center, text="|", font=("Segoe UI", 15, "bold"), bg="#2E3B4E", fg="white").pack(side="left")
        tk.Label(footer_center, textvariable=self.available_var, font=("Segoe UI", 15, "bold"), bg="#2E3B4E", fg="white").pack(side="left", padx=20)

        header = ctk.CTkFrame(popup, fg_color="#185FA5", corner_radius=0, height=80)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        self.client_popup_title = tk.StringVar(value="")
        self.client_popup_title_label = ctk.CTkLabel(header, textvariable=self.client_popup_title, font=ctk.CTkFont(size=18, weight="bold"), text_color="white", justify="left", anchor="w", wraplength=1000)
        self.client_popup_title_label.pack(side="left", fill="x", expand=True, padx=20)
        header.bind("<Configure>", lambda e: self.client_popup_title_label.configure(wraplength=max(300, e.width - 60)))

        body = ctk.CTkScrollableFrame(popup, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        self.create_obligations_section(body)
        self.create_disbursement_section(body)

        self.client_loading = tk.Frame(popup, bg="#FFFFFF")
        tk.Label(self.client_loading, text="⏳ Loading obligations and disbursements...", font=("Calibri", 18, "bold"), bg="#FFFFFF", fg="#185FA5").place(relx=0.5, rely=0.5, anchor="center")

    def _on_client_allotment_double(self, event):
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return
        self.tree.selection_set(row_id)
        self.tree.focus(row_id)
        self._show_client_choice_menu(event.x_root, event.y_root)

    def _show_client_choice_menu(self, x_root, y_root):
        menu = tk.Menu(self, tearoff=0, font=("Segoe UI", 11))
        menu.add_command(label="📂  View Obligations and Disbursements", command=self._open_client_popup)
        menu.add_separator()
        menu.add_command(label="👁  View Allotment Details", command=self._view_selected_allotment_details)
        try:
            menu.tk_popup(x_root, y_root)
        finally:
            menu.grab_release()

    def _view_selected_allotment_details(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Allotment Selected", "Please select an allotment first.")
            return
        allotment_id = selected[0]
        values = self.tree.item(allotment_id, "values")
        self.fetch_all_dropdown_values()
        self._open_allotment_form(allotment_id, values)
            
    def _attach_cell_tooltip(self, tree, tooltip_column_names):
        tree._tooltip_window = None
        tree._tooltip_last_key = None

        def hide_tooltip(event=None):
            if tree._tooltip_window is not None:
                tree._tooltip_window.destroy()
                tree._tooltip_window = None
            tree._tooltip_last_key = None

        def position_tooltip(win, mx, my):
            win.update_idletasks()
            w, h = win.winfo_reqwidth(), win.winfo_reqheight()
            sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
            gap = 15
            x, y = mx + gap, my + gap
            if x + w > sw:
                x = mx - w - gap
            if y + h > sh:
                y = my - h - gap
            win.geometry(f"+{max(x, 0)}+{max(y, 0)}")

        def show_tooltip(event):
            if tree.identify_region(event.x, event.y) != "cell":
                hide_tooltip()
                return

            row_id = tree.identify_row(event.y)
            column_id = tree.identify_column(event.x)
            if not row_id or not column_id:
                hide_tooltip()
                return

            col_index = int(column_id.replace("#", "")) - 1
            display_cols = tree["displaycolumns"]
            if display_cols and display_cols[0] != "#all":
                column_name = display_cols[col_index]
            else:
                column_name = tree["columns"][col_index]

            if column_name not in tooltip_column_names:
                hide_tooltip()
                return

            all_cols = list(tree["columns"])
            values = tree.item(row_id, "values")
            value_index = all_cols.index(column_name)
            if value_index >= len(values):
                hide_tooltip()
                return

            text = str(values[value_index]).strip()
            if not text:
                hide_tooltip()
                return

            key = (row_id, column_name)
            if tree._tooltip_last_key == key and tree._tooltip_window is not None:
                position_tooltip(tree._tooltip_window, event.x_root, event.y_root)
                return

            hide_tooltip()
            tree._tooltip_last_key = key

            win = tk.Toplevel(tree)
            win.wm_overrideredirect(True)
            win.attributes("-topmost", True)
            win.geometry(f"+{event.x_root + 15}+{event.y_root + 15}")
            tk.Label(
                win, text=text, justify="left", wraplength=450,
                background="#ffffe0", foreground="#000000",
                relief="solid", borderwidth=1,
                font=("Segoe UI", 10), padx=6, pady=4
            ).pack()
            tree._tooltip_window = win
            position_tooltip(win, event.x_root, event.y_root)

        tree._hide_tooltip = hide_tooltip 
        tree.bind("<Motion>", show_tooltip, add="+")
        tree.bind("<Leave>", hide_tooltip, add="+")
        tree.bind("<ButtonPress>", hide_tooltip, add="+")
        tree.bind("<MouseWheel>", hide_tooltip, add="+")        



    def _on_client_allotment_hover(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "cell":
            self.tree.configure(cursor="hand2")
        else:
            self.tree.configure(cursor="")

    def _on_client_allotment_leave(self, event):
        self.tree.configure(cursor="")

    def _open_client_popup(self):
        self._client_popup_job = None
        selected = self.tree.selection()
        if not selected:
            return

        values = self.tree.item(selected[0], "values")
        project_description = values[self.columns.index("Project Description")]
        uacs_code = values[self.columns.index("UACS Code")]
        self.client_popup_title.set(f"{project_description}   |   UACS {uacs_code}")

        popup = self.client_popup
        popup.deiconify()
        if popup.state() != "zoomed":
            popup.state("zoomed")
        popup.lift()
        popup.focus_force()

        # Show loading overlay immediately (non-blocking)
        self.client_loading.place(x=0, y=80, relwidth=1, relheight=1, height=-80)
        self.client_loading.lift()

        # Cancel any existing background load
        self._cancel_background_load()

        # Start background loading
        self._bg_load_cancelled = False
        self._bg_load_thread = threading.Thread(
            target=self._load_allotment_dependents_bg,
            args=(int(selected[0]),),
            daemon=True
        )
        self._bg_load_thread.start()

        # Schedule periodic check for completion
        self.after(50, self._check_bg_load_complete)

    def _hide_client_popup(self):
        self.client_popup.withdraw()
        self._cancel_background_load()

    def _end_loading_dependents(self):
        self._loading_dependents = False

    def _cancel_background_load(self):
        """Cancel any running background load operation."""
        self._bg_load_cancelled = True
        if self._bg_load_thread and self._bg_load_thread.is_alive():
            # Thread will check _bg_load_cancelled flag and exit gracefully
            pass
        self._bg_load_thread = None

    def _check_bg_load_complete(self):
        """Check if background load is complete and update UI."""
        if self._bg_load_thread and self._bg_load_thread.is_alive():
            # Still loading, check again shortly
            self.after(50, self._check_bg_load_complete)
        else:
            # Load complete (or cancelled)
            self.client_loading.after(50, self.client_loading.place_forget)
            self._loading_dependents = False

    def _load_allotment_dependents_bg(self, allotment_id):
        """
        Background thread version of _load_allotment_dependents.
        Runs all database queries on a separate thread, then schedules UI update on main thread.
        """
        if self._bg_load_cancelled:
            return

        # Create a new connection for this thread (pyodbc connections are not thread-safe)
        conn = get_connection()
        cursor = conn.cursor()

        try:
            # Reset state variables (these are just instance vars, safe to set from bg thread)
            self.selected_allotment_id = allotment_id
            self.selected_obligation_id = None
            self.selected_disbursement_id = None
            self.obligation_view_current_page = 0
            self.current_filter_text = ""

            if self._bg_load_cancelled:
                return

            # --- Fetch obligations data (same logic as load_obligations but using local conn) ---
            filter_text = getattr(self, "current_filter_text", "")
            SEARCH_COLUMNS = ["en_no", "ors_burs_no", "payee", "particulars", "remarks"]
            search_clause = "(" + " OR ".join(f"{col} LIKE ?" for col in SEARCH_COLUMNS) + ")"
            page_size = 8

            # COMBINED QUERY: Total amount + records + available allotment (reduces 3 queries to 1)
            if filter_text:
                like_val = f"%{filter_text}%"
                cursor.execute(f"""
                    SELECT
                        (SELECT SUM(amount) FROM obligations WHERE allotment_id = ? AND {search_clause}) as total_amount,
                        (SELECT COUNT(*) FROM obligations WHERE allotment_id = ? AND {search_clause}) as total_records,
                        a.allotment_amount
                    FROM allotments a WHERE a.id = ?
                """, (self.selected_allotment_id, *([like_val] * len(SEARCH_COLUMNS)), self.selected_allotment_id))
            else:
                cursor.execute("""
                    SELECT
                        (SELECT SUM(amount) FROM obligations WHERE allotment_id = ?) as total_amount,
                        (SELECT COUNT(*) FROM obligations WHERE allotment_id = ?) as total_records,
                        a.allotment_amount
                    FROM allotments a WHERE a.id = ?
                """, (self.selected_allotment_id, self.selected_allotment_id, self.selected_allotment_id))

            summary_row = cursor.fetchone()
            total_amount = Decimal(str(summary_row[0])) if summary_row and summary_row[0] is not None else Decimal('0')
            total_records = summary_row[1] if summary_row else 0
            allotment_amount = float(summary_row[2] or 0.0) if summary_row else 0.0

            if self._bg_load_cancelled:
                return

            total_pages = max(1, (total_records + page_size - 1) // page_size)

            if not hasattr(self, 'obligation_view_current_page'):
                self.obligation_view_current_page = 0
            if self.obligation_view_current_page >= total_pages:
                self.obligation_view_current_page = total_pages - 1
            if self.obligation_view_current_page < 0:
                self.obligation_view_current_page = 0

            offset = self.obligation_view_current_page * page_size

            if self._bg_load_cancelled:
                return

            # Fetch rows (unchanged)
            if filter_text:
                like_val = f"%{filter_text}%"
                cursor.execute(f"""
                    SELECT id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks
                    FROM obligations
                    WHERE allotment_id = ? AND {search_clause}
                    ORDER BY date_created
                    OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
                """, (self.selected_allotment_id, *([like_val] * len(SEARCH_COLUMNS)), offset, page_size))
            else:
                cursor.execute("""
                    SELECT id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks
                    FROM obligations
                    WHERE allotment_id = ?
                    ORDER BY id ASC
                    OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
                """, (self.selected_allotment_id, offset, page_size))

            obligation_rows = cursor.fetchall()

            if self._bg_load_cancelled:
                return

            # --- Fetch disbursements data (same logic as load_disbursements but using local conn) ---
            # We'll fetch this when an obligation is selected, not here
            disbursement_rows = []

            if self._bg_load_cancelled:
                return

            # Calculate available_allotment (same calculation, just using cached allotment_amount)
            total_obligations = float(total_amount)  # total_amount is already Decimal, convert to float
            available_allotment = allotment_amount - total_obligations

            # Unpaid Obligation (will be 0 initially since no obligation selected)
            unpaid_obligation = 0.0

            # Package all results for UI thread
            result = {
                'obligation_rows': obligation_rows,
                'total_amount': total_amount,
                'total_records': total_records,
                'total_pages': total_pages,
                'start_record': (self.obligation_view_current_page * page_size) + 1 if total_records > 0 else 0,
                'end_record': (self.obligation_view_current_page * page_size) + len(obligation_rows) if total_records > 0 else 0,
                'available_allotment': available_allotment,
                'unpaid_obligation': unpaid_obligation,
                'filter_text': filter_text,
            }

            if self._bg_load_cancelled:
                return

            # Schedule UI update on main thread
            self.after(0, lambda: self._apply_bg_load_results(result))

        except Exception as e:
            # Schedule error display on main thread
            self.after(0, lambda: messagebox.showerror("SQL Error", f"Query failed: {e}"))
        finally:
            cursor.close()
            conn.close()

    def _apply_bg_load_results(self, result):
        """
        Apply background load results to UI widgets.
        This runs on the main thread.
        """
        if self._bg_load_cancelled:
            return

        # Update filter entry (must be on main thread)
        self.filter_entry.delete(0, "end")

        # Clear and populate obligation tree
        self.obligation_tree.delete(*self.obligation_tree.get_children())
        for row in result['obligation_rows']:
            vals = [
                row[1],  # date_created
                row[2],  # en_no
                row[3],  # ors_burs_no
                row[4],  # payee
                row[5],  # particulars
                f"{Decimal(str(row[6])):,.2f}" if row[6] is not None else "0.00",
                row[7]   # remarks
            ]
            if self.obligation_tree.exists(row[0]):
                self.obligation_tree.delete(row[0])
            self.obligation_tree.insert('', 'end', iid=row[0], values=vals)

        # Update obligation total
        self.obligation_total_var.set(f"Total Obligations: ₱{result['total_amount']:,.2f}")

        # Update pagination info
        if hasattr(self, 'obligation_client_record'):
            self.obligation_client_record.set(f"Showing {result['start_record']}–{result['end_record']} of {result['total_records']}")
        if hasattr(self, 'obligation_page_info'):
            self.obligation_page_info.set(f"Page {self.obligation_view_current_page + 1} of {result['total_pages']}")

        # Clear disbursement tree
        self.disbursement_tree.delete(*self.disbursement_tree.get_children())
        self.disbursement_total_var.set("Total Disbursements: ₱0.00")

        # Update footer cache and display
        self._cached_available_allotment = result['available_allotment']
        self._cached_unpaid_obligation = result['unpaid_obligation']
        self._footer_cache_valid = True
        self.available_var.set(f"Available Allotment ₱{result['available_allotment']:,.2f}")
        self.available_obligation_var.set(f"Unpaid Obligation: ₱{result['unpaid_obligation']:,.2f}")

    def _load_allotment_dependents(self):
        """
        Legacy synchronous version - kept for compatibility with any direct calls.
        Now delegates to background version.
        """
        selected = self.tree.selection()
        if not selected:
            return
        self._load_allotment_dependents_bg(int(selected[0]))

    # ─── ALLOTMENT TABLE AUTO-FIT ───────────────────────────
    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)
        self._schedule_allotment_resize()

    def _schedule_allotment_resize(self):
        pending_resize_id = getattr(self, "_allotment_resize_after_id", None)
        if pending_resize_id:
            self.after_cancel(pending_resize_id)
        self._allotment_resize_after_id = self.after(200, self._apply_allotment_page_size)

    def _apply_allotment_page_size(self):
        self._allotment_resize_after_id = None
        if not hasattr(self, "tree") or not hasattr(self, "allotment_pagination_frame"):
            return

        popup = getattr(self, "client_popup", None)
        if popup is not None:
            if popup.winfo_viewable():
                return

        self.update_idletasks()

        allotment_row_height = 33
        bottom_padding = 25
        base_pagination_top_padding = 3

        canvas_height = self.canvas.winfo_height()
        if canvas_height <= 1:
            return

        pagination = self.allotment_pagination_frame
        extra_top_padding = getattr(self, "_allotment_extra_padding", 0)

        pagination_bottom = (
            self.allotment_frame.winfo_y()
            + pagination.winfo_y()
            + pagination.winfo_height()
            + bottom_padding
        )
        free_space = canvas_height - pagination_bottom + extra_top_padding

        current_rows = int(self.tree.cget("height"))
        rows_to_add = free_space // allotment_row_height
        new_page_size = current_rows + rows_to_add

        if new_page_size < 5:
            new_page_size = 5
        if new_page_size > 60:
            new_page_size = 60

        if new_page_size != current_rows or new_page_size != self.allotment_page_size:
            selected_before = self.tree.selection()

            self.allotment_page_size = new_page_size
            self.tree.configure(height=new_page_size)

            selected_funding = self.funding_var.get()
            if selected_funding == "All":
                selected_funding = None
            uacs_search = self.uacs_search_entry.get().strip()
            if uacs_search == "":
                uacs_search = None

            self.load_allotments(
                year=self.year_var.get(),
                division=self.division_var.get(),
                funding=selected_funding,
                uacs_search=uacs_search
            )

            if selected_before and self.tree.exists(selected_before[0]):
                self.tree.selection_set(selected_before[0])

            self._allotment_extra_padding = 0
            pagination.pack_configure(pady=(base_pagination_top_padding, 10))
            self._schedule_allotment_resize()
            return

        leftover = free_space - ((new_page_size - current_rows) * allotment_row_height)
        if leftover < 0:
            leftover = 0

        self._allotment_extra_padding = leftover
        pagination.pack_configure(pady=(base_pagination_top_padding + leftover, 10))
    #

    def center_window(self, window, width, height, top_offset=50):
        window.update_idletasks()
        x = (window.winfo_screenwidth() - width) // 2
        y = int(window.winfo_screenheight() * 0.15)
        window.geometry(f"{width}x{height}+{x}+{y}")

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
        self.allotment_frame = tk.LabelFrame(
            self.main_frame,
            text="Allotments",
            bg=self.bg,
            fg=self.fg,
            padx=5,
            pady=5,
            labelanchor="nw"
        )
        self.allotment_frame.pack(fill='x', padx=10, pady=5)
        
        #DRILLDOWN
        tk.Label(self.allotment_frame, text="💡 Double-click an allotment to choose: View Obligations and Disbursements or View Allotment Details", font=("Calibri", 13, "italic"), bg=self.bg, fg="#185FA5").pack(anchor="w")
        #DRILLDOWN

        # --- Table Frame ---
        table_frame = tk.Frame(self.allotment_frame, bg=self.bg)
        table_frame.pack(fill='x', padx=5, pady=2) 

        self.allotment_total_var = tk.StringVar(value="Total Allotments: ₱0.00")
        tk.Label(
            table_frame,
            textvariable=self.allotment_total_var,
            font=("Segoe UI ", 15, "bold"),
            bg=self.bg,
            fg="#198754"
        ).pack(side="right", padx=(8, 20))  # <– match style with obligations

        # --- Treeview ---
        tree_frame = tk.Frame(self.allotment_frame, bg=self.bg)
        tree_frame.pack(fill='x', padx=0, pady=0)

        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical")
        h_scroll = ttk.Scrollbar(tree_frame, orient="horizontal")
        
        
        #ALLOTMENT TABLE
        style = tk.ttk.Style()
        style.configure("allotment_table.Treeview",background="#f5f5f5",foreground="#000000",rowheight=33,font=("Calibri", 13),borderwidth=0,relief="flat",fieldbackground="#f5f5f5")
        style.configure("allotment_table.Treeview.Heading", background="#004A77",foreground="white",font=("Calibri", 15, "bold"),relief="flat",padding=(0,6))

        self.tree = ttk.Treeview(
            tree_frame,
            columns=self.columns,
            show='headings',
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set,
            height=ALLOTMENT_TABLE_HEIGHT,
            selectmode="extended",
            style="allotment_table.Treeview"
        )
        self.tree.grid(row=0, column=0, sticky='nsew')
        v_scroll.config(command=self.tree.yview)
        h_scroll.config(command=self.tree.xview)
        v_scroll.grid(row=0, column=1, sticky='ns')
        h_scroll.grid(row=1, column=0, sticky='ew')

        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        for col in self.columns:
            self.tree.heading(col, text=col, anchor="w")
            self.tree.column(col, width=120, anchor="w")

        # Event bindings
        self.tree.bind("<<TreeviewSelect>>", self.on_allotment_select)
        self.tree.bind("<Double-1>", self._on_client_allotment_double)
        self.tree.bind("<Motion>", self._on_client_allotment_hover, add="+")
        self.tree.bind("<Leave>", self._on_client_allotment_leave, add="+")
        self._attach_cell_tooltip(self.tree, ["Project Description", "Remarks"])
        
        
        allotment_pagination_frame = tk.Frame(self.allotment_frame, bg=self.bg)
        allotment_pagination_frame.pack(fill="x", padx=10, pady=(3,10))
        self.allotment_pagination_frame = allotment_pagination_frame
        
        allotment_pagination_frame.grid_columnconfigure(0, weight=1)
        
        self.allotment_client_record = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(allotment_pagination_frame, textvariable=self.allotment_client_record, font=("Segoe UI", 10, "bold"), bg=self.bg, fg="#000000").grid(row=0, column=0, sticky="w")
        
        right_frame = tk.Frame(allotment_pagination_frame, bg=self.bg)
        right_frame.grid(row=0, column=1, sticky="e")
        
        self.allotment_page_info = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.allotment_page_info, font=("Segoe UI", 10, "bold"), bg=self.bg,  fg="#000000").pack(side="left", padx=3)
        
        # self.allotment_client_prev_page = tk.Button(right_frame, text="◀ Previous", command=self.allotment_client_prev, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        # self.allotment_client_prev_page.pack(side="left", padx=3)
        # self.allotment_client_next_page = tk.Button(right_frame, text="Next ▶", command=self.allotment_client_next, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        # self.allotment_client_next_page.pack(side="left", padx=3)
        
    
        client_allotment_prev = ctk.CTkButton(
            right_frame,
            text = "◀ Previous",
            command=self.allotment_client_prev,
            font=("Segoe UI", 11, "bold"),
            width=90,
            height=30,
            corner_radius=8,
            fg_color="#005C99",
            hover_color="#04558B",
            text_color="white",
            anchor="center"
        )
        client_allotment_prev.pack(side="left", padx=5, pady=5)
        
        client_allotment_next = ctk.CTkButton(
            right_frame,
            text="Next ▶",
            command=self.allotment_client_next,
            font=("Segoe UI", 11, "bold"),
            width=90,
            height=30,
            corner_radius=8,
            fg_color="#005C99",
            hover_color="#04558B",
            text_color="white",
            anchor="center"
        )
        client_allotment_next.pack(side="left", padx=5, pady=5)
        
    
        
    #ORIG CODE   
    #def create_obligations_section(self):
    #ORIG CODE
    
    #DRILLDOWN
    def create_obligations_section(self, parent):
    #DRILLDOWN
        tree_columns = ["Date Created", "EN No", "ORS/BURS No", "Payee", "Particulars", "Amount", "Remarks"]
        self.obligation_frame = tk.LabelFrame(parent, text="Obligations", bg=self.bg, fg=self.fg)
        #self.obligation_frame = tk.LabelFrame(self.main_frame, text="Obligations", bg=self.bg, fg=self.fg)
        self.obligation_frame.pack(fill="x", padx=10, pady=3)

        #
        controls_frame = tk.Frame(self.obligation_frame, bg=self.bg)
        controls_frame.pack(fill='x', padx=5, pady=2)

        button_style = {
            "bg": "#3A7BD5",
            "fg": "white",
            "activebackground": "#005A9E",
            "activeforeground": "white",
            "relief": "flat"
        }

        # --- Filter Controls ---
        # filter_frame = tk.Frame(controls_frame, bg=self.bg)
        # filter_frame.pack(side="left", padx=5)

        # tk.Label(filter_frame, text="Filter by:", bg=self.bg, fg="#000000", font=self.FILTER_LABEL_FONT).pack(side="left", padx=(0,5))

        # # Dropdown for columns
        # self.obligation_filter_field = tk.StringVar()
        # filter_columns = ["EN No", "ORS/BURS No", "Payee", "Particulars", "Amount", "Remarks"]
        # self.filter_dropdown = ttk.Combobox(
        #     filter_frame,
        #     textvariable=self.obligation_filter_field,
        #     values=filter_columns,
        #     state="readonly",
        #     width=15,
        #     style="Filter.TCombobox"
        # )
        # self.filter_dropdown.pack(side="left")

        # # Default to "Payee"
        # self.filter_dropdown.set("Payee")

        # # Entry for search
        # self.filter_entry = ttk.Entry(filter_frame, width=40)
        # self.filter_entry.pack(side="left", padx=(5,0))

        # # Delay timer for filtering
        # self.filter_after_id = None
        # self.filter_entry.bind("<KeyRelease>", self.on_filter_keyrelease)
        # self.filter_dropdown.bind("<<ComboboxSelected>>", lambda e: self.apply_obligation_filter())
        
        # --- Filter no drodown
        filter_frame = ctk.CTkFrame(controls_frame, fg_color="transparent")
        filter_frame.pack(side="left", padx=5)

        ctk.CTkLabel(
            filter_frame, text="Search:", font=("Calibri", 15, "bold"),
            text_color="#000000"
        ).pack(side="left", padx=(0, 5))

        #
        self.filter_entry = ctk.CTkEntry(
            filter_frame,
            width=450,
            height=25,
            corner_radius=5,
            placeholder_text="🔍 Search by Payee, ORS/BURS No, Earmark No, Particulars, Remarks, Date, Amount...",
            font=("Calibri", 12, "bold"),
            placeholder_text_color="#555555",
            fg_color="white",           
            border_color="black",
            border_width=2,
            text_color="#1a1a1a"
        )
        self.filter_entry.pack(side="left", padx=(5, 0))

        self.filter_after_id = None
        self.filter_entry.bind("<KeyRelease>", self.on_filter_keyrelease)


        self.obligation_total_var = tk.StringVar(value="Total Obligations: ₱0.00")
        tk.Label(
            controls_frame,
            textvariable=self.obligation_total_var,
            font=("Segoe UI ", 15, "bold"),
            bg=self.bg,
            fg="#198754"
        ).pack(side="right", padx=(8, 20))

        # --- Table ---
        table_frame = tk.Frame(self.obligation_frame, bg=self.bg)
        table_frame.pack(fill='x', padx=0, pady=0)

        v_scroll = ttk.Scrollbar(table_frame, orient="vertical")
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal")
        
        style = tk.ttk.Style()
        style.configure("obligation_table.Treeview",background="#f5f5f5",foreground="#000000",rowheight=33,font=("Calibri", 13),borderwidth=0,relief="flat",fieldbackground="#f5f5f5")
        style.configure("obligation_table.Treeview.Heading", background="#004A77",foreground="white",font=("Calibri", 15, "bold"),relief="flat",padding=(0,6))

        self.obligation_tree = ttk.Treeview(
            table_frame,
            columns=tree_columns,
            show='headings',
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set,
            height=TABLE_HEIGHT,
            selectmode="extended",
            style="obligation_table.Treeview"
        )
        self.obligation_tree.grid(row=0, column=0, sticky='nsew')
        v_scroll.config(command=self.obligation_tree.yview)
        h_scroll.config(command=self.obligation_tree.xview)
        v_scroll.grid(row=0, column=1, sticky='ns')
        h_scroll.grid(row=1, column=0, sticky='ew')

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        for col in tree_columns:
            heading_text = col
            if col == "EN No":
                heading_text = "Earmark No"
            self.obligation_tree.heading(col, text=heading_text, anchor="center")
            self.obligation_tree.column(col, width=120, anchor="center")

        self.obligation_tree.bind("<Double-1>", self.on_obligation_double_click)
        self.obligation_tree.bind("<<TreeviewSelect>>", self.on_obligation_select)
        self._attach_cell_tooltip(self.obligation_tree, ["Payee", "Particulars", "Remarks"])
        
        
        obligation_pagination_frame = tk.Frame(self.obligation_frame, bg=self.bg)
        obligation_pagination_frame.pack(fill="x", padx=10, pady=(3,10))
        
        obligation_pagination_frame.grid_columnconfigure(0, weight=1)
        
        self.obligation_client_record = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(obligation_pagination_frame, textvariable=self.obligation_client_record, font=("Segoe UI", 10, "bold"), bg=self.bg, fg="#000000").grid(row=0, column=0, sticky="w")
        
        right_frame = tk.Frame(obligation_pagination_frame, bg=self.bg)
        right_frame.grid(row=0, column=1, sticky="e")
        
        self.obligation_page_info = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.obligation_page_info, font=("Segoe UI", 10, "bold"), bg=self.bg, fg="#000000").pack(side="left", padx=3)
        
        # self.obligation_client_prev_page = tk.Button(right_frame, text="◀ Previous", command=self.obligation_client_prev, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        # self.obligation_client_prev_page.pack(side="left", padx=3)
        # self.obligation_client_next_page = tk.Button(right_frame, text="Next ▶", command=self.obligation_client_next, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        # self.obligation_client_next_page.pack(side="left", padx=3)
        
        
        obligation_prev = ctk.CTkButton(
            right_frame,
            text = "◀ Previous",
            command=self.obligation_client_prev,
            font=("Segoe UI", 11, "bold"),
            width=90,
            height=30,
            corner_radius=8,
            fg_color="#005C99",
            hover_color="#04558B",
            text_color="white",
            anchor="center"
        )
        obligation_prev.pack(side="left", padx=5, pady=5)
        
        client_obligation_next = ctk.CTkButton(
            right_frame,
            text="Next ▶",
            command=self.obligation_client_next,
            font=("Segoe UI", 11, "bold"),
            width=90,
            height=30,
            corner_radius=8,
            fg_color="#005C99",
            hover_color="#04558B",
            text_color="white",
            anchor="center"
        )
        client_obligation_next.pack(side="left", padx=5, pady=5)


    #ORIG CODE
    # def create_disbursement_section(self):
    #ORIG CODE
    
    def create_disbursement_section(self, parent):
        columns = ["Date Created", "DV No", "Particulars", "Amount", "Remarks"]
        self.disbursement_frame = tk.LabelFrame(parent, text="Disbursements", bg=self.bg, fg=self.fg)
        #self.disbursement_frame = tk.LabelFrame(self.main_frame, text="Disbursements", bg=self.bg, fg=self.fg)
        self.disbursement_frame.pack(fill="x", padx=10, pady=3)

        # --- Table Frame & Total ---
        table_frame = tk.Frame(self.disbursement_frame, bg=self.bg)
        table_frame.pack(fill='x', padx=0, pady=0)

        self.disbursement_total_var = tk.StringVar(value="Total Disbursements: ₱0.00")
        tk.Label(table_frame, textvariable=self.disbursement_total_var, font=("Segoe UI ", 15, "bold"),
                 bg=self.bg, fg="#198754").grid(row=0, column=0, sticky="e", padx=10, pady=(0, 2), columnspan=2)

        # --- Table ---
        v_scroll = ttk.Scrollbar(table_frame, orient="vertical")
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal")
        
        style = tk.ttk.Style()
        style.configure("disbursement_table.Treeview",background="#f5f5f5",foreground="#000000",rowheight=33,font=("Calibri", 13),borderwidth=0,relief="flat",fieldbackground="#f5f5f5")
        style.configure("disbursement_table.Treeview.Heading", background="#004A77",foreground="white",font=("Calibri", 15, "bold"),relief="flat",padding=(0,6))

        self.disbursement_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show='headings',
            yscrollcommand=v_scroll.set,
            xscrollcommand=h_scroll.set,
            height=TABLE_HEIGHT,
            selectmode="extended",
            style="disbursement_table.Treeview"
        )
        self.disbursement_tree.grid(row=1, column=0, sticky='nsew')
        v_scroll.config(command=self.disbursement_tree.yview)
        h_scroll.config(command=self.disbursement_tree.xview)
        v_scroll.grid(row=1, column=1, sticky='ns')
        h_scroll.grid(row=2, column=0, sticky='ew')

        table_frame.grid_rowconfigure(1, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        disbursement_column_widths = {
            "Date Created": 110,
            "DV No": 200,
            "Particulars": 350,
            "Amount": 130,
            "Remarks": 300,
        }

        for col in columns:
            heading_text = col
            if col == "DV No":
                heading_text = "Disbursement Voucher No"
            self.disbursement_tree.heading(col, text=heading_text, anchor="center")
            column_width = disbursement_column_widths.get(col, 120)
            self.disbursement_tree.column(col, width=column_width, anchor="center")

        self.disbursement_tree.bind("<Double-1>", self.on_disbursement_double_click)
        self.disbursement_tree.bind("<<TreeviewSelect>>", self.on_disbursement_select)
        self._attach_cell_tooltip(self.disbursement_tree, ["Particulars", "Remarks"])


    # ---- Allotment Functions ----
    # def load_allotments(self, year=None, division=None, funding=None, uacs_code=None, uacs_description=None):
    #     self.tree.delete(*self.tree.get_children())
    #     cursor = self.conn.cursor()

    #     query = "SELECT * FROM allotments WHERE 1=1"
    #     params = []

    #     if year:
    #         query += " AND YEAR(CONVERT(date, date_created, 120)) = ?"
    #         params.append(year)

    #     if division:
    #         query += " AND division_office = ?"
    #         params.append(division)

    #     if funding:
    #         query += " AND funding_source = ?"
    #         params.append(funding)

    #     if uacs_code:
    #         query += " AND uacs_code = ?"
    #         params.append(uacs_code)

    #     if uacs_description:
    #         query += " AND uacs_description = ?"
    #         params.append(uacs_description)

    #     try:
    #         cursor.execute(query, params)
    #         rows = cursor.fetchall()
    #     except Exception as e:
    #         messagebox.showerror("SQL Error", f"Query failed: {e}")
    #         return

    #     total_amt = 0
    #     for row in rows:
    #         id_, date, div, fs, proj, code, desc, amt, rem = row
    #         date_str = date.strftime('%Y-%m-%d') if hasattr(date, "strftime") else str(date or "")

    #         self.tree.insert('', 'end', iid=str(id_), values=[
    #             date_str, div, fs, proj, code, desc, f"{amt:,.2f}" if amt else "0.00", rem or ""
    #         ])

    #         if amt is not None:
    #             try:
    #                 total_amt += float(amt)
    #             except:
    #                 pass

    #     cursor.close()
    #     self.allotment_total_var.set(f"Total: ₱{total_amt:,.2f}")

    # def allotment_client_prev(self):
    #     print("Hello")
        
    # def allotment_client_next(self):
    #     print("Next")
    
    
    #amount in sql query
    def load_allotments(self, year=None, division=None, funding=None, uacs_search=None):
        self.tree.delete(*self.tree.get_children())
        cursor = self.conn.cursor()

        year_param = year
        division_param = division
        funding_param = funding
        # uacs_code_param = uacs_code
        # uacs_desc_param = uacs_description

        try:
            # --- Compute total records and total amount in SQL ---
            # total_query = """
            # SELECT COUNT(*) AS total_records, ISNULL(SUM(allotment_amount), 0) AS total_amount
            # FROM allotments
            # WHERE (? IS NULL OR YEAR(CONVERT(date, date_created, 120)) = ?)
            # AND (? IS NULL OR division_office = ?)
            # AND (? IS NULL OR funding_source = ?)
            # AND (? IS NULL OR uacs_code = ?)
            # AND (? IS NULL OR uacs_description = ?)
            # """
            # total_params = [
            #     year_param, year_param,
            #     division_param, division_param,
            #     funding_param, funding_param,
            #     uacs_code_param, uacs_code_param,
            #     uacs_desc_param, uacs_desc_param
            # ]
            
            uacs_like = f"%{uacs_search}%" if uacs_search else None

            total_query = """
            SELECT COUNT(*) AS total_records, ISNULL(SUM(allotment_amount), 0) AS total_amount
            FROM allotments
            WHERE (? IS NULL OR YEAR(CONVERT(date, date_created, 120)) = ?)
            AND (? IS NULL OR division_office = ?)
            AND (? IS NULL OR funding_source = ?)
            AND (? IS NULL OR (uacs_code LIKE ? OR uacs_description LIKE ?))
            """
            total_params = [
                year_param, year_param,
                division_param, division_param,
                funding_param, funding_param,
                uacs_search, uacs_like, uacs_like
            ]

            cursor.execute(total_query, total_params)
            total_row = cursor.fetchone()
            total_records = total_row[0]
            total_amount = float(total_row[1])

            # --- Calculate pagination ---
            page_size = self.allotment_page_size
            total_pages = max(1, (total_records + page_size - 1) // page_size)

            if self.allotment_view_current_page >= total_pages:
                self.allotment_view_current_page = total_pages - 1
            if self.allotment_view_current_page < 0:
                self.allotment_view_current_page = 0

            offset = self.allotment_view_current_page * page_size

            # --- Fetch only rows for current page ---
            # query_page = """
            # SELECT id, date_created, division_office, funding_source, project_description,
            #     uacs_code, uacs_description, allotment_amount, remarks
            # FROM allotments
            # WHERE (? IS NULL OR YEAR(CONVERT(date, date_created, 120)) = ?)
            # AND (? IS NULL OR division_office = ?)
            # AND (? IS NULL OR funding_source = ?)
            # AND (? IS NULL OR uacs_code = ?)
            # AND (? IS NULL OR uacs_description = ?)
            # ORDER BY id ASC
            # OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            # """
            
            query_page = """
            SELECT id, date_created, division_office, funding_source, project_description,
                uacs_code, uacs_description, allotment_amount, remarks
            FROM allotments
            WHERE (? IS NULL OR YEAR(CONVERT(date, date_created, 120)) = ?)
            AND (? IS NULL OR division_office = ?)
            AND (? IS NULL OR funding_source = ?)
            AND (? IS NULL OR (uacs_code LIKE ? OR uacs_description LIKE ?))
            ORDER BY id ASC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """
            page_params = total_params + [offset, page_size]
            cursor.execute(query_page, page_params)
            rows = cursor.fetchall()

        except Exception as e:
            messagebox.showerror("SQL Error", f"Query failed: {e}")
            return

        # --- Insert rows into Treeview ---
        for row in rows:
            id_, date, div, fs, proj_desc, code, desc, amt, rem = row

            if hasattr(date, "strftime"):
                date_str = date.strftime('%Y-%m-%d')
            else:
                date_str = str(date) if date else ""

            amt_str = f"{amt:,.2f}" if amt else "0.00"
            rem_str = rem if rem else ""

            self.tree.insert('', 'end', iid=str(id_), values=[
                date_str, div, fs, proj_desc, code, desc,
                amt_str,
                rem_str
            ])

        cursor.close()

        # --- Update UI with totals and pagination info ---
        self.allotment_total_var.set(f"Total Allotments: ₱{total_amount:,.2f}")

        start_record = (self.allotment_view_current_page * page_size) + 1
        end_record = start_record + len(rows) - 1
        if total_records == 0:
            start_record = 0
            end_record = 0

        self.allotment_client_record.set(f"Showing {start_record}–{end_record} of {total_records}")
        self.allotment_page_info.set(f"Page {self.allotment_view_current_page + 1} of {total_pages}")

        print("TOTAL RECORDS:", total_records)
        print("TOTAL PAGES:", total_pages)
        print("OFFSET:", offset)
        
    def allotment_client_next(self):
        self.allotment_view_current_page += 1
        uacs_search = self.uacs_search_entry.get().strip()
        self.load_allotments(
            year=self.year_var.get(),
            division=self.division_var.get(),
            funding=self.funding_var.get() if self.funding_var.get() != "All" else None,
            uacs_search=uacs_search if uacs_search else None
        )


    def allotment_client_prev(self):
        if self.allotment_view_current_page > 0:
            self.allotment_view_current_page -= 1

        uacs_search = self.uacs_search_entry.get().strip()
        self.load_allotments(
            year=self.year_var.get(),
            division=self.division_var.get(),
            funding=self.funding_var.get() if self.funding_var.get() != "All" else None,
            uacs_search=uacs_search if uacs_search else None
        )


    def edit_allotment(self, event):
        item = self.tree.selection()
        if not item:
            return
        id_ = self.tree.focus()
        values = self.tree.item(id_, "values")
        self.fetch_all_dropdown_values()
        self._open_allotment_form(id_, values)

    # ---- Allotment Form with Multiline Remarks ----
    # def _open_allotment_form(self, id_=None, values=None):
    #     window = tk.Toplevel(self)
    #     window.title("Edit Allotment" if id_ else "Add Allotment")
    #     self.center_window(window, 400, 400)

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
    #         ttk.Label(window, text=field).grid(row=i, column=0, sticky="w", padx=10, pady=5)

    #         if field == "Remarks":
    #             entry = tk.Text(window, width=30, height=4)
    #             if values:
    #                 value = values[field_to_col[field]] or ""
    #                 entry.insert("1.0", value)
    #             entry.grid(row=i, column=1, padx=10, pady=5)
    #         elif field == "Project Description":
    #             # Show as read-only Text
    #             entry = tk.Text(window, width=30, height=3, state="disabled")
    #             if values:
    #                 value = values[field_to_col[field]] or ""
    #                 entry.config(state="normal")
    #                 entry.insert("1.0", value)
    #                 entry.config(state="disabled")
    #             entry.grid(row=i, column=1, padx=10, pady=5)
    #         else:
    #             entry = ttk.Entry(window, width=38, state="readonly")
    #             entry.grid(row=i, column=1, padx=10, pady=5)
    #             if values:
    #                 entry.config(state="normal")
    #                 entry.insert(0, values[field_to_col[field]])
    #                 entry.config(state="readonly")

    #         entries[field] = entry

    #     def get_field_value(field):
    #         if field == "Remarks":
    #             return entries[field].get("1.0", tk.END).strip()
    #         elif field == "Project Description":
    #             return ""  # Disabled, so ignore
    #         else:
    #             return entries[field].get().strip()

    #     def save():
    #         try:
    #             cursor = self.conn.cursor()
    #             cursor.execute("""
    #                 UPDATE allotments SET remarks=? WHERE id=?
    #             """, (
    #                 get_field_value("Remarks"),
    #                 id_
    #             ))
    #             self.conn.commit()
    #             messagebox.showinfo("Success", "✅ Remarks updated successfully!")
    #             window.destroy()
    #             self.load_allotments()
    #             self.apply_filters() 
    #         except Exception as e:
    #             messagebox.showerror("Error", f"Failed to save: {e}")

#        ttk.Button(window, text="Save", command=save).grid(row=len(fields), column=0, columnspan=2, pady=10)
    def _popup_parent(self):
        client_popup = getattr(self, "client_popup", None)
        if client_popup is not None and client_popup.winfo_viewable():
            return client_popup
        return self.winfo_toplevel()

    def _build_popup_shell(self, popup, title, subtitle, card_title, badge_text=None):
        popup.withdraw()
        popup.resizable(False, False)
        popup.transient(self._popup_parent())

        header = ctk.CTkFrame(popup, fg_color=POPUP_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(title_box, text=title, font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
                     text_color="white", anchor="w").pack(fill="x")
        ctk.CTkLabel(title_box, text=subtitle, font=ctk.CTkFont(family="Segoe UI", size=12),
                     text_color="#D6E6F5", anchor="w").pack(fill="x")

        if badge_text:
            ctk.CTkLabel(
                header, text=f"  {badge_text}  ",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color=POPUP_PRIMARY, fg_color="white", corner_radius=12, height=26,
            ).pack(side="right", padx=24)

        footer = ctk.CTkFrame(popup, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=POPUP_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        content_frame = ctk.CTkScrollableFrame(popup, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(14, 0))

        details_card = ctk.CTkFrame(content_frame, fg_color=POPUP_CARD, corner_radius=10,
                                    border_width=1, border_color=POPUP_CARD_BORDER)
        details_card.pack(fill="x", padx=8)
        ctk.CTkLabel(details_card, text=card_title, font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
                     text_color=POPUP_TEXT, anchor="w").pack(fill="x", padx=18, pady=(16, 4))
        ctk.CTkFrame(details_card, height=2, width=36, fg_color=POPUP_PRIMARY, corner_radius=1).pack(
            anchor="w", padx=18, pady=(0, 6))

        form_frame = ctk.CTkFrame(details_card, fg_color="transparent")
        form_frame.pack(fill="x", padx=10, pady=(0, 12))
        form_frame.grid_columnconfigure(0, weight=1, uniform="form")
        form_frame.grid_columnconfigure(1, weight=1, uniform="form")

        return form_frame, button_frame

    def _fill_popup_form(self, form_frame, field_specs):
        # field_specs: list of (key, label_text, value, is_long, is_editable)
        entries = {}
        row = 0
        col = 0
        for key, label_text, value, is_long, is_editable in field_specs:
            if value is None:
                value = ""
            value = str(value)

            if is_long and col == 1:
                row += 1
                col = 0

            wrapper = ctk.CTkFrame(form_frame, fg_color="transparent")
            if is_long:
                column_span = 2
            else:
                column_span = 1
            wrapper.grid(row=row, column=col, columnspan=column_span, sticky="nsew", padx=8, pady=6)
            ctk.CTkLabel(wrapper, text=label_text,
                         font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                         text_color=POPUP_MUTED, anchor="w").pack(fill="x", pady=(0, 4))

            if is_long:
                widget = tk.Text(
                    wrapper, font=("Segoe UI", 10), height=3, wrap="word",
                    relief="solid", borderwidth=1, padx=6, pady=5,
                    highlightthickness=1, highlightbackground="#C9D1DB", highlightcolor=POPUP_PRIMARY,
                )
                widget.insert("1.0", value)
                if not is_editable:
                    widget.configure(state="disabled", bg="#EEF1F5")
                widget.pack(fill="x")
            else:
                widget = ttk.Entry(wrapper, font=("Segoe UI", 10))
                widget.insert(0, value)
                if not is_editable:
                    widget.configure(state="readonly")
                widget.pack(fill="x", ipady=3)

            entries[key] = widget

            if is_long:
                row += 1
                col = 0
            else:
                col += 1
                if col > 1:
                    col = 0
                    row += 1
        return entries

    def _show_popup_centered(self, popup, popup_width, popup_height):
        popup.update_idletasks()
        main_window = self._popup_parent().winfo_toplevel()
        main_window.update_idletasks()
        x = main_window.winfo_rootx() + (main_window.winfo_width() - popup_width) // 2
        y = main_window.winfo_rooty() + (main_window.winfo_height() - popup_height) // 2
        x = max(0, min(x, popup.winfo_screenwidth() - popup_width))
        y = max(0, min(y, popup.winfo_screenheight() - popup_height))
        popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        popup.deiconify()
        popup.after(50, popup.grab_set)

    def _open_allotment_form(self, id_=None, values=None):
        window = ctk.CTkToplevel(self)
        window.title("Edit Allotment" if id_ else "Add Allotment")

        fields = [
            "Date Created", "Division", "Funding Source", "Project Description",
            "UACS Code", "UACS Description", "Amount", "Remarks"
        ]
        field_to_col = {
            "Date Created": 0,
            "Division": 1,
            "Funding Source": 2,
            "Project Description": 3,
            "UACS Code": 4,
            "UACS Description": 5,
            "Amount": 6,
            "Remarks": 7,
        }

        form_frame, button_frame = self._build_popup_shell(
            window,
            "Edit Allotment" if id_ else "Add Allotment",
            "Review the allotment details below",
            "Allotment Details",
            "Limited access: remarks only"
        )

        field_specs = []
        for field in fields:
            field_value = ""
            if values:
                field_value = values[field_to_col[field]] or ""
            is_long = field in ("Project Description", "Remarks") or len(str(field_value)) > 40
            field_specs.append((field, field, field_value, is_long, field == "Remarks"))
        entries = self._fill_popup_form(form_frame, field_specs)
        def get_field_value(field):
            if field == "Remarks":
                return entries[field].get("1.0", "end").strip()
            elif field == "Project Description":
                return ""  # Disabled, so ignore
            else:
                return entries[field].get().strip()

        def save():
            try:
                cursor = self.conn.cursor()
                cursor.execute("""
                    UPDATE allotments SET remarks=? WHERE id=?
                """, (
                    get_field_value("Remarks"),
                    id_
                ))
                self.conn.commit()
                messagebox.showinfo("Success", "✅ Remarks updated successfully!", parent=window)
                window.destroy()
                self.load_allotments()
                self.apply_filters()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}", parent=window)

        # Buttons
        ctk.CTkButton(
            button_frame, text="Cancel", fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            command=window.destroy,
        ).pack(side="right", padx=(10, 0))

        # ctk.CTkButton(button_frame, text="Save", fg_color="#1D9E75", hover_color="#17805e",
        #     width=110, height=36, corner_radius=8,
        #     font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        #     command=save).pack(side="right")

        self._show_popup_centered(window, 760, 660)

        #ctk.CTkButton(btn_frame, text="💾 Save", height=38, corner_radius=8, command=save).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def on_allotment_select(self, event):
        if getattr(self, "_loading_obligations", False):
            return
        self._loading_obligations = True

        try:
            selected = self.tree.selection()
            if not selected:
                self.selected_allotment_id = None
                self.obligation_tree.delete(*self.obligation_tree.get_children())
                self.selected_obligation_id = None
                self.disbursement_tree.delete(*self.disbursement_tree.get_children())
                self.update_footer()
                return

        #ORIG CODE
        #     self.selected_allotment_id = int(selected[0])
        #     self.load_obligations()
        #     self.selected_obligation_id = None
        #     self.disbursement_tree.delete(*self.disbursement_tree.get_children())
        #     self.update_footer()
        # finally:
        #ORIG CODE
        
        #DRILLDOWN
            self.selected_allotment_id = int(selected[0])
            self.selected_obligation_id = None
            self.selected_disbursement_id = None
            # Load obligations in background to keep UI responsive
            self._load_allotment_dependents_bg(int(selected[0]))
        finally:
        #DRILLDOWN

            self._loading_obligations = False

    # ---- Obligation Functions ----
    # def load_obligations(self):
    #     # Clear existing rows first
    #     self.obligation_tree.delete(*self.obligation_tree.get_children())

    #     # Exit early if no allotment is selected
    #     if not self.selected_allotment_id:
    #         self.obligation_total_var.set("Total: ₱0.00")
    #         return

    #     cursor = self.conn.cursor()
    #     cursor.execute("SELECT * FROM obligations WHERE allotment_id = ?", (self.selected_allotment_id,))
    #     total = Decimal('0')
    #     obligation_ids = []

    #     for row in cursor.fetchall():
    #         vals = [
    #             row[2], row[3], row[4], row[5], row[6],
    #             f"{float(row[7]):,.2f}" if row[7] is not None else "0.00",
    #             row[8]
    #         ]

    #         # ✅ Prevent duplicate TclError if same iid exists
    #         if self.obligation_tree.exists(row[0]):
    #             self.obligation_tree.delete(row[0])

    #         self.obligation_tree.insert('', 'end', iid=row[0], values=vals)

    #         # Safely add to totals
    #         try:
    #             if row[7] is not None:
    #                 total += Decimal(str(row[7]))
    #                 obligation_ids.append(row[0])
    #         except Exception:
    #             pass

    #     # Update total obligation display
    #     self.obligation_total_var.set(f"Total: ₱{total:,.2f}")

    #     # --- Available Allotment computation ---
    #     cursor.execute("SELECT allotment_amount FROM allotments WHERE id = ?", (self.selected_allotment_id,))
    #     allotment_row = cursor.fetchone()
    #     allotment_amount = Decimal(str(allotment_row[0])) if allotment_row else Decimal('0')
    #     remaining = allotment_amount - total

    #     # --- Available obligation computation ---
    #     available_obligation = Decimal('0')
    #     for oid in obligation_ids:
    #         cursor.execute("SELECT amount FROM obligations WHERE id = ?", (oid,))
    #         ob_row = cursor.fetchone()
    #         obligation_amount = Decimal(str(ob_row[0])) if ob_row and ob_row[0] is not None else Decimal('0')
    #         cursor.execute("SELECT SUM(amount) FROM disbursements WHERE obligation_id = ?", (oid,))
    #         disb_row = cursor.fetchone()
    #         disbursed = Decimal(str(disb_row[0])) if disb_row and disb_row[0] is not None else Decimal('0')
    #         available_obligation += obligation_amount - disbursed

    #     cursor.close()
        
    def load_obligations(self):
        self.obligation_tree.delete(*self.obligation_tree.get_children())

        if not self.selected_allotment_id:
            self.obligation_total_var.set("Total: ₱0.00")
            if hasattr(self, 'obligation_client_record'):
                self.obligation_client_record.set("Showing 0–0 of 0")
            if hasattr(self, 'obligation_page_info'):
                self.obligation_page_info.set("Page 0 of 0")
            return

        cursor = self.conn.cursor()
        page_size = 8

        # --- Determine if filter is applied ---
        # filter_text = getattr(self, "current_filter_text", "")
        # filter_field = getattr(self, "current_filter_field", "")
        # field_to_db_col = {
        #     "EN No": "en_no",
        #     "ORS/BURS No": "ors_burs_no",
        #     "Payee": "payee",
        #     "Particulars": "particulars",
        #     "Amount": "amount",
        #     "Remarks": "remarks"
        # }
        # db_col = field_to_db_col.get(filter_field) if filter_field else None

        # try:
        #     # --- Total amount ---
        #     if filter_text and db_col:
        #         cursor.execute(f"""
        #             SELECT SUM(amount) FROM obligations
        #             WHERE allotment_id = ? AND {db_col} LIKE ?
        #         """, (self.selected_allotment_id, f"%{filter_text}%"))
        #     else:
        #         cursor.execute("SELECT SUM(amount) FROM obligations WHERE allotment_id = ?", (self.selected_allotment_id,))
        #     total_row = cursor.fetchone()
        #     total_amount = Decimal(str(total_row[0])) if total_row and total_row[0] is not None else Decimal('0')

        #     # --- Total records ---
        #     if filter_text and db_col:
        #         cursor.execute(f"""
        #             SELECT COUNT(*) FROM obligations
        #             WHERE allotment_id = ? AND {db_col} LIKE ?
        #         """, (self.selected_allotment_id, f"%{filter_text}%"))
        #     else:
        #         cursor.execute("SELECT COUNT(*) FROM obligations WHERE allotment_id = ?", (self.selected_allotment_id,))
        #     total_records = cursor.fetchone()[0]

        #
        filter_text = getattr(self, "current_filter_text", "")
        SEARCH_COLUMNS = ["en_no", "ors_burs_no", "payee", "particulars", "remarks"]
        search_clause = "(" + " OR ".join(f"{col} LIKE ?" for col in SEARCH_COLUMNS) + ")"

        try:
            # COMBINED QUERY: Total amount + records (reduces 2 queries to 1)
            if filter_text:
                like_val = f"%{filter_text}%"
                cursor.execute(f"""
                    SELECT
                        (SELECT SUM(amount) FROM obligations WHERE allotment_id = ? AND {search_clause}) as total_amount,
                        (SELECT COUNT(*) FROM obligations WHERE allotment_id = ? AND {search_clause}) as total_records
                """, (self.selected_allotment_id, *([like_val] * len(SEARCH_COLUMNS)), self.selected_allotment_id, *([like_val] * len(SEARCH_COLUMNS))))
            else:
                cursor.execute("""
                    SELECT
                        (SELECT SUM(amount) FROM obligations WHERE allotment_id = ?) as total_amount,
                        (SELECT COUNT(*) FROM obligations WHERE allotment_id = ?) as total_records
                """, (self.selected_allotment_id, self.selected_allotment_id))

            summary_row = cursor.fetchone()
            total_amount = Decimal(str(summary_row[0])) if summary_row and summary_row[0] is not None else Decimal('0')
            total_records = summary_row[1] if summary_row else 0

            total_pages = max(1, (total_records + page_size - 1) // page_size)

            if not hasattr(self, 'obligation_view_current_page'):
                self.obligation_view_current_page = 0
            if self.obligation_view_current_page >= total_pages:
                self.obligation_view_current_page = total_pages - 1
            if self.obligation_view_current_page < 0:
                self.obligation_view_current_page = 0

            offset = self.obligation_view_current_page * page_size

            # --- Fetch rows ---
            # if filter_text and db_col:
            #     cursor.execute(f"""
            #         SELECT id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks
            #         FROM obligations
            #         WHERE allotment_id = ? AND {db_col} LIKE ?
            #         ORDER BY date_created
            #         OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            #     """, (self.selected_allotment_id, f"%{filter_text}%", offset, page_size))
            # else:
            
            # --- Fetch rows ---
            if filter_text:
                like_val = f"%{filter_text}%"
                cursor.execute(f"""
                    SELECT id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks
                    FROM obligations
                    WHERE allotment_id = ? AND {search_clause}
                    ORDER BY date_created
                    OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
                """, (self.selected_allotment_id, *([like_val] * len(SEARCH_COLUMNS)), offset, page_size))
            else:
                cursor.execute("""
                    SELECT id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks
                    FROM obligations
                    WHERE allotment_id = ?
                    ORDER BY id ASC
                    OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
                """, (self.selected_allotment_id, offset, page_size))

            rows = cursor.fetchall()

        except Exception as e:
            messagebox.showerror("SQL Error", f"Query failed: {e}")
            return

        # --- Populate Treeview ---
        self.obligation_tree.delete(*self.obligation_tree.get_children())
        for row in rows:
            vals = [
                row[1],  # date_created
                row[2],  # en_no
                row[3],  # ors_burs_no
                row[4],  # payee
                row[5],  # particulars
                f"{Decimal(str(row[6])):,.2f}" if row[6] is not None else "0.00",
                row[7]   # remarks
            ]
            if self.obligation_tree.exists(row[0]):
                self.obligation_tree.delete(row[0])
            self.obligation_tree.insert('', 'end', iid=row[0], values=vals)

        self.obligation_total_var.set(f"Total Obligations: ₱{total_amount:,.2f}")

        # --- Page info ---
        start_record = (self.obligation_view_current_page * page_size) + 1
        end_record = start_record + len(rows) - 1
        if total_records == 0:
            start_record = 0
            end_record = 0

        if hasattr(self, 'obligation_client_record'):
            self.obligation_client_record.set(f"Showing {start_record}–{end_record} of {total_records}")
        if hasattr(self, 'obligation_page_info'):
            self.obligation_page_info.set(f"Page {self.obligation_view_current_page + 1} of {total_pages}")

        cursor.close()
        
    def obligation_client_next(self):
        self.obligation_view_current_page += 1
        self.load_obligations()

    def obligation_client_prev(self):
        if self.obligation_view_current_page > 0:
            self.obligation_view_current_page -= 1
        self.load_obligations()

        
    def on_obligation_double_click(self, event):
        item = self.obligation_tree.selection()
        if not item:
            return
        oid = int(item[0])
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM obligations WHERE id = ?", (oid,))
        row = cursor.fetchone()
        cursor.close()
        def save_edits(window, entries):
            try:
                cursor = self.conn.cursor()
                cursor.execute("""
                    UPDATE obligations SET date_created=?, en_no=?, ors_burs_no=?, payee=?, particulars=?, amount=?, remarks=?
                    WHERE id=?""",
                    (entries["Date Created"].get_date(),
                     entries["EN No"].get(),
                     entries["ORS/BURS No"].get(),
                     entries["Payee"].get(),
                     entries["Particulars"].get("1.0", tk.END).strip(),
                     float(entries["Amount"].get().replace(",", "")),
                     entries["Remarks"].get("1.0", tk.END).strip()),
                     oid)
                self.conn.commit()
                window.destroy()
                self.load_obligations()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update: {e}")
        self.open_obligation_form("Edit Obligation", save_edits, row)

    def on_obligation_select(self, event):
        if self._loading_dependents:
            return

        selected = self.obligation_tree.selection()
        if not selected:
            self.selected_obligation_id = None
            self.disbursement_tree.delete(*self.disbursement_tree.get_children())
            # Use cached footer values
            self._update_footer_from_cache()
            return

        self.selected_obligation_id = int(selected[0])
        self._load_disbursements_bg()


    #EDIT OBLIGATION FORM

    def open_obligation_form(self, title, save_func, row=None):
        window = ctk.CTkToplevel(self)
        window.title(title)

        fields = ["Date Created", "EN No", "ORS/BURS No", "Payee", "Particulars", "Amount", "Remarks"]
        field_to_col = {
            "Date Created": 2,
            "EN No": 3,
            "ORS/BURS No": 4,
            "Payee": 5,
            "Particulars": 6,
            "Amount": 7,
            "Remarks": 8,
        }

        form_frame, button_frame = self._build_popup_shell(
            window, title, "Review the obligation details below",
            "Obligation Details", "Limited access: remarks only"
        )

        field_specs = []
        for field in fields:
            field_value = ""
            if row:
                field_value = row[field_to_col[field]]

            if field == "Amount":
                try:
                    field_value = f"{float(field_value):,.2f}"
                except Exception:
                    field_value = "0.00"
            elif field_value is None:
                field_value = ""
            elif field == "Date Created" and hasattr(field_value, "strftime"):
                field_value = field_value.strftime("%Y-%m-%d")

            is_long = field in ("Particulars", "Remarks", "Payee") and (field != "Payee" or len(str(field_value)) > 40)
            field_specs.append((field, field, field_value, is_long, field == "Remarks"))
        entries = self._fill_popup_form(form_frame, field_specs)

        def get_field_value(field):
            if field == "Remarks":
                return entries[field].get("1.0", tk.END).strip()
            return ""


        #for remarks only
        def on_save():
            try:
                cursor = self.conn.cursor()
                if row:
                    cursor.execute("""
                        UPDATE obligations
                        SET remarks = ?
                        WHERE id = ?
                    """, (
                        get_field_value("Remarks"),
                        row[0]
                    ))
                    success_message = "✅ Remarks updated successfully!"
                else:
                    messagebox.showerror("Error", "You cannot add new obligation here. Only remarks can be edited.")
                    return

                self.conn.commit()
                window.destroy()
                self.load_obligations()
                self.update_footer()
                messagebox.showinfo("Success", success_message)

            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}")
                
        ctk.CTkButton(
            button_frame, text="Cancel", fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            command=window.destroy,
        ).pack(side="right", padx=(10, 0))

        # ctk.CTkButton(button_frame, text="Save", fg_color="#1D9E75", hover_color="#17805e",
        #     width=110, height=36, corner_radius=8,
        #     font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        #     command=on_save).pack(side="right")

        self._show_popup_centered(window, 700, 600)

##        ttk.Button(window, text="Save", command=on_save).grid(row=len(fields), column=0, columnspan=2, pady=10)
    
    # ---- Disbursement Functions ----
    def load_disbursements(self):
        """
        Legacy synchronous version - kept for compatibility.
        Now delegates to background version.
        """
        self._load_disbursements_bg()

    def _load_disbursements_bg(self):
        """Load disbursements in background thread."""
        if not self.selected_obligation_id:
            self.disbursement_tree.delete(*self.disbursement_tree.get_children())
            self.disbursement_total_var.set("Total Disbursements: ₱0.00")
            self._update_footer_from_cache()
            return

        # Cancel any existing background load
        self._cancel_background_load()

        self._bg_load_cancelled = False
        self._bg_load_thread = threading.Thread(
            target=self._fetch_disbursements_data,
            daemon=True
        )
        self._bg_load_thread.start()

        # Check for completion
        self.after(50, self._check_disbursement_load_complete)

    def _check_disbursement_load_complete(self):
        """Check if disbursement background load is complete."""
        if self._bg_load_thread and self._bg_load_thread.is_alive():
            self.after(50, self._check_disbursement_load_complete)

    def _fetch_disbursements_data(self):
        """Background thread: fetch disbursements data and footer values."""
        if self._bg_load_cancelled:
            return

        conn = get_connection()
        cursor = conn.cursor()

        try:
            # Fetch disbursements
            cursor.execute("SELECT * FROM disbursements WHERE obligation_id = ?", (self.selected_obligation_id,))
            disbursement_rows = cursor.fetchall()

            if self._bg_load_cancelled:
                return

            # Calculate total disbursements
            total = 0
            formatted_rows = []
            for row in disbursement_rows:
                amount_str = row[5]
                try:
                    amount_val = float(amount_str)
                    formatted_amount = f"{amount_val:,.2f}"
                except (TypeError, ValueError):
                    amount_val = 0.0
                    formatted_amount = "0.00"
                total += amount_val
                formatted_rows.append((row[0], row[2], row[3], row[4], formatted_amount, row[6]))

            if self._bg_load_cancelled:
                return

            # COMBINED QUERY: Obligation amount + total disbursements (reduces 2 queries to 1)
            cursor.execute("""
                SELECT
                    (SELECT amount FROM obligations WHERE id = ?) as obligation_amount,
                    (SELECT SUM(amount) FROM disbursements WHERE obligation_id = ?) as disbursed
            """, (self.selected_obligation_id, self.selected_obligation_id))
            footer_row = cursor.fetchone()
            obligation_amount = float(footer_row[0]) if (footer_row and footer_row[0] is not None) else 0
            disbursed = float(footer_row[1]) if (footer_row and footer_row[1] is not None) else 0
            unpaid_obligation = obligation_amount - disbursed

            # Package results
            result = {
                'disbursement_rows': formatted_rows,
                'total_disbursements': total,
                'unpaid_obligation': unpaid_obligation,
            }

            if self._bg_load_cancelled:
                return

            # Schedule UI update on main thread
            self.after(0, lambda: self._apply_disbursement_results(result))

        except Exception as e:
            self.after(0, lambda: messagebox.showerror("SQL Error", f"Query failed: {e}"))
        finally:
            cursor.close()
            conn.close()

    def _apply_disbursement_results(self, result):
        """Apply disbursement results to UI (main thread)."""
        if self._bg_load_cancelled:
            return

        self.disbursement_tree.delete(*self.disbursement_tree.get_children())
        for row_id, date_created, dv_no, particulars, formatted_amount, remarks in result['disbursement_rows']:
            vals = [date_created, dv_no, particulars, formatted_amount, remarks]
            if self.disbursement_tree.exists(row_id):
                self.disbursement_tree.delete(row_id)
            self.disbursement_tree.insert('', 'end', iid=row_id, values=vals)

        self.disbursement_total_var.set(f"Total Disbursements: ₱{result['total_disbursements']:,.2f}")

        # Update footer cache
        self._cached_unpaid_obligation = result['unpaid_obligation']
        self._footer_cache_valid = True
        self.available_obligation_var.set(f"Unpaid Obligation: ₱{result['unpaid_obligation']:,.2f}")

    def _update_footer_from_cache(self):
        """Update footer display using cached values (no DB query)."""
        if self._footer_cache_valid:
            self.available_var.set(f"Available Allotment ₱{self._cached_available_allotment:,.2f}")
            self.available_obligation_var.set(f"Unpaid Obligation: ₱{self._cached_unpaid_obligation:,.2f}")
        else:
            # Fallback to synchronous query if cache invalid
            self.update_footer()

    def save_new_disbursement(self, window, entries):
        try:
            cursor = self.conn.cursor()
            # Validation: disbursement total must not exceed obligation amount
            # COMBINED QUERY: current_total + obligation_amount (reduces 2 queries to 1)
            cursor.execute("""
                SELECT
                    (SELECT SUM(amount) FROM disbursements WHERE obligation_id=?) as current_total,
                    (SELECT amount FROM obligations WHERE id=?) as obligation_amount
            """, (self.selected_obligation_id, self.selected_obligation_id))
            footer_row = cursor.fetchone()
            current_total = float(footer_row[0] or 0.0) if footer_row else 0.0
            new_amount = float(entries["Amount"].get().replace(",", ""))
            total_after = current_total + new_amount
            obligation_amount = float(footer_row[1] or 0.0) if footer_row else 0.0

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


    def on_disbursement_select(self, event):
        if self._loading_dependents:
            return

        selected = self.disbursement_tree.selection()
        if not selected:
            self.selected_disbursement_id = None
            self.update_footer()
            return

        self.selected_disbursement_id = int(selected[0])
        self.update_footer()

        
    def on_disbursement_double_click(self, event):
        item = self.disbursement_tree.selection()
        if not item:
            return
        did = int(item[0])

        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM disbursements WHERE id = ?", (did,))
        row = cursor.fetchone()
        cursor.close()

        # Open the form with only remarks editable
        self.open_disbursement_form("Disbursement", row=row, remarks_only=True)

    def open_disbursement_form(self, title, save_func=None, row=None, remarks_only=False):
        window = ctk.CTkToplevel(self)
        window.title(title)

        fields = ["Date Created", "DV No", "Particulars", "Amount", "Remarks"]
        field_to_col = {
            "Date Created": 2,
            "DV No": 3,
            "Particulars": 4,
            "Amount": 5,
            "Remarks": 6,
        }

        if remarks_only:
            badge_text = "Limited access: remarks only"
        else:
            badge_text = None

        form_frame, button_frame = self._build_popup_shell(
            window, title, "Review the disbursement details below",
            "Disbursement Details", badge_text
        )

        field_specs = []
        for field in fields:
            field_value = ""
            if row:
                field_value = row[field_to_col[field]]

            if field == "Amount":
                try:
                    field_value = f"{float(field_value):,.2f}"
                except Exception:
                    field_value = "0.00"
            elif field_value is None:
                field_value = ""
            elif field == "Date Created" and hasattr(field_value, "strftime"):
                field_value = field_value.strftime("%Y-%m-%d")

            if remarks_only:
                is_editable = (field == "Remarks")
            else:
                is_editable = True
            is_long = field in ("Particulars", "Remarks")
            field_specs.append((field, field, field_value, is_long, is_editable))
        entries = self._fill_popup_form(form_frame, field_specs)
        
        def get_field_value(field):
            if field in ["Particulars", "Remarks"]:
                return entries[field].get("1.0", tk.END).strip()
            else:
                return entries[field].get().strip()


        def on_save():
            try:
                cursor = self.conn.cursor()
                is_edit = row is not None

                if remarks_only:
                    # Only update remarks
                    cursor.execute("UPDATE disbursements SET remarks = ? WHERE id = ?", (
                        get_field_value("Remarks"),
                        row[0]
                    ))
                else:
                    # Full save logic
                    new_amount = float(get_field_value("Amount").replace(",", ""))

                    # Validate total disbursement
                    # COMBINED QUERY: current_total + obligation_amount (reduces 2 queries to 1)
                    if is_edit:
                        cursor.execute("""
                            SELECT
                                (SELECT SUM(amount) FROM disbursements WHERE obligation_id=? AND id<>?) as current_total,
                                (SELECT amount FROM obligations WHERE id=?) as obligation_amount
                        """, (self.selected_obligation_id, row[0], self.selected_obligation_id))
                    else:
                        cursor.execute("""
                            SELECT
                                (SELECT SUM(amount) FROM disbursements WHERE obligation_id=?) as current_total,
                                (SELECT amount FROM obligations WHERE id=?) as obligation_amount
                        """, (self.selected_obligation_id, self.selected_obligation_id))
                    footer_row = cursor.fetchone()
                    current_total = float(footer_row[0] or 0.0) if footer_row else 0.0
                    total_after = current_total + new_amount
                    obligation_amount = float(footer_row[1] or 0.0) if footer_row else 0.0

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
                    else:
                        cursor.execute("""
                            INSERT INTO disbursements (obligation_id, date_created, dv_no, particulars, amount, remarks)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            self.selected_obligation_id,
                            get_field_value("Date Created"),
                            get_field_value("DV No"),
                            get_field_value("Particulars"),
                            new_amount,
                            get_field_value("Remarks")
                        ))

                self.conn.commit()
                window.destroy()
                self.load_disbursements()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}")

        ctk.CTkButton(
            button_frame, text="Close", fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            command=window.destroy,
        ).pack(side="right", padx=(10, 0))

        # ctk.CTkButton(button_frame, text="Save", fg_color="#1D9E75", hover_color="#17805e",
        #     width=110, height=36, corner_radius=8,
        #     font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        #     command=on_save).pack(side="right")

        self._show_popup_centered(window, 700, 560)

##        ttk.Button(window, text="Save", command=on_save).grid(row=len(fields), column=0, columnspan=2, pady=10)

    def populate_form_from_row(self, row, prefix):
        col_names = [desc[0] for desc in row.cursor_description]

        for col_name, value in zip(col_names, row):
            widget_name = f"{prefix}_{col_name}_entry"
            widget = getattr(self, widget_name, None)
            if widget:
                widget.delete(0, tk.END)
                if isinstance(value, datetime.date):
                    widget.insert(0, value.strftime("%Y-%m-%d"))
                elif value is not None:
                    widget.insert(0, str(value))

    def select_allotment(self, record_id):
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM Allotments WHERE allotment_id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"Allotment {record_id} not found.")
                return

            self.populate_form_from_row(row, "allotment")

            if self.tree.exists(record_id):
                self.tree.selection_set(record_id)
                self.tree.focus(record_id)
                self.tree.see(record_id)

        finally:
            cursor.close()

    def select_obligation(self, record_id, load_parents=False):
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM Obligations WHERE obligation_id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"Obligation {record_id} not found.")
                return

            self.populate_form_from_row(row, "obligation")

            if self.obligation_tree.exists(record_id):
                self.obligation_tree.selection_set(record_id)
                self.obligation_tree.focus(record_id)
                self.obligation_tree.see(record_id)

            if load_parents:
                self.select_allotment(row.allotment_id)

        finally:
            cursor.close()

    def select_disbursement(self, record_id, load_parents=False):
        cursor = self.conn.cursor()
        try:
            cursor.execute("SELECT * FROM Disbursements WHERE disbursement_id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"Disbursement {record_id} not found.")
                return

            self.populate_form_from_row(row, "disbursement")

            if self.disbursement_tree.exists(record_id):
                self.disbursement_tree.selection_set(record_id)
                self.disbursement_tree.focus(record_id)
                self.disbursement_tree.see(record_id)

            if load_parents:
                self.select_obligation(row.obligation_id, load_parents=True)

        finally:
            cursor.close()

    def get_selected_record_data(self):
        selected_table = None
        record_id = None
        row = None

        cursor = self.conn.cursor()
        try:
            if getattr(self, "selected_disbursement_id", None):
                selected_table = "disbursements"
                record_id = self.selected_disbursement_id
                cursor.execute("SELECT * FROM Disbursements WHERE id = ?", (record_id,))
            elif getattr(self, "selected_obligation_id", None):
                selected_table = "obligations"
                record_id = self.selected_obligation_id
                cursor.execute("SELECT * FROM Obligations WHERE id = ?", (record_id,))
            elif getattr(self, "selected_allotment_id", None):
                selected_table = "allotments"
                record_id = self.selected_allotment_id
                cursor.execute("SELECT * FROM Allotments WHERE id = ?", (record_id,))
            else:
                CTkMessagebox(
                    title="No Selection",
                    message="Please select a record properly.",
                    icon="warning",
                    option_1="OK"
                )
                return None, None, None

            row = cursor.fetchone()
            return selected_table, record_id, row
        finally:
            cursor.close()


    def tag_message(self):
        table, record_id, row = self.get_selected_record_data()
        if not row:
            return

        popup = ctk.CTkToplevel(self)
        popup.title("📝 Tag User & Message")
        popup.geometry("1200x500")
        popup.configure(fg_color="#eef1f5")   
        popup.resizable(False, False)
        
        # --- Center the popup on screen ---
        popup_width, popup_height = 1200, 500
        screen_width = popup.winfo_screenwidth()
        screen_height = popup.winfo_screenheight()

        x = (screen_width // 2) - (popup_width // 2)
        y = (screen_height // 2) - (popup_height // 2)

        popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")

        tag_message_header = ctk.CTkFrame(popup, fg_color="#1f2a44", corner_radius=0, height=48)
        tag_message_header.pack(fill="x", side="top")
        tag_message_header.pack_propagate(False)
        ctk.CTkLabel(tag_message_header, text="📝  Concern Inquiries", font=("Calibri", 16, "bold"), text_color="#ffffff", anchor="w").pack(fill="both", expand=True, padx=20)
                
        message_body = ctk.CTkFrame(popup, fg_color="transparent")
        message_body.pack(fill="both", expand=True, padx=24, pady=(20, 20))
        
        left_col = ctk.CTkScrollableFrame(message_body, fg_color="#ffffff", corner_radius=10,
                                        border_width=1, border_color="#d7dbe0", width=380)
        left_col.pack(side="left", fill="y", anchor="n", padx=(0, 16), ipadx=8, ipady=8)

        right_col = ctk.CTkScrollableFrame(message_body, fg_color="#ffffff", corner_radius=10,
                                            border_width=1, border_color="#d7dbe0")
        right_col.pack(side="left", fill="both", expand=True, ipadx=8, ipady=8)
        
        
        # # --- Scrollable frame ---
        # canvas = tk.Canvas(popup, bg="#f0f2f5")
        # scrollbar = tk.Scrollbar(popup, orient="vertical", command=canvas.yview)
        # scrollable_frame = tk.Frame(canvas, bg="#f0f2f5")
        
        # scrollable_frame.bind(
        #     "<Configure>",
        #     lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        # )

        # canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        # canvas.configure(yscrollcommand=scrollbar.set)

        # canvas.pack(side="left", fill="both", expand=True)
        # scrollbar.pack(side="right", fill="y")

        # --- Label + Text function ---
        def add_field(parent, field_name, value):
            
            hide_label = {"id", "allotment_id", "obligation_id"}
            
            if field_name.lower() in hide_label:
                return            
            
            message_label = {"en_no": "Earmark No",}
            
            display_label = message_label.get(
                field_name.lower(),
                field_name.replace("_", " ").title()
            )
                
            frame = ctk.CTkFrame(parent, fg_color="transparent")
            frame.pack(fill="x", padx=12, pady=4)
            label = ctk.CTkLabel(frame, text=display_label, width=140, anchor="w", text_color="#4b5563", font=("Inter", 11, "bold"))
            label.pack(side="left")

            text_value = value.strftime("%Y-%m-%d") if isinstance(value, (datetime, date)) else str(value)
            if len(text_value) > 40:
                chunks = [text_value[i:i+40] for i in range(0, min(len(text_value), 120), 40)]
                text_value = "\n".join(chunks)

            entry = ctk.CTkTextbox(frame, height=22 * max(1, text_value.count("\n")+1), wrap="word", width=280, corner_radius=6, border_width=1, border_color="#d7dbe0",fg_color="#fafbfc", font=("Inter", 11))
            entry.insert("1.0", text_value)
            entry.configure(state="disabled")
            entry.pack(side="left", fill="x", expand=True)

        parent_data = {}
        cursor = self.conn.cursor()
        try:
            if table.lower() == "disbursements":
                parent_obli_id = getattr(row, "obligation_id", None)
                if parent_obli_id:
                    cursor.execute("SELECT * FROM Obligations WHERE id = ?", (parent_obli_id,))
                    parent_obli = cursor.fetchone()
                    if parent_obli:
                        parent_data["obligation"] = parent_obli
                        parent_allot_id = getattr(parent_obli, "allotment_id", None)
                        if parent_allot_id:
                            cursor.execute("SELECT * FROM Allotments WHERE id = ?", (parent_allot_id,))
                            parent_allot = cursor.fetchone()
                            if parent_allot:
                                parent_data["allotment"] = parent_allot
            elif table.lower() == "obligations":
                parent_allot_id = getattr(row, "allotment_id", None)
                if parent_allot_id:
                    cursor.execute("SELECT * FROM Allotments WHERE id = ?", (parent_allot_id,))
                    parent_allot = cursor.fetchone()
                    if parent_allot:
                        parent_data["allotment"] = parent_allot
        finally:
            cursor.close()

        # --- Display parent records ---
        if "allotment" in parent_data:
            ctk.CTkLabel(left_col, text="📁 Allotment", fg_color="#3b82f6", text_color="#ffffff", corner_radius=6, height=30, font=("Inter", 14, "bold"), anchor="w").pack(fill="x", pady=(12, 6), padx=12)
            allot = parent_data["allotment"]
            for col_name in allot.cursor_description:
                add_field(left_col, col_name[0], getattr(allot, col_name[0], ""))

        if "obligation" in parent_data:
            ctk.CTkLabel(left_col, text="📂 Obligation", fg_color="#f59e0b", text_color="#ffffff",corner_radius=6, height=30, font=("Inter", 14, "bold"), anchor="w").pack(fill="x", pady=(12, 6), padx=12)
            obli = parent_data["obligation"]
            for col_name in obli.cursor_description:
                add_field(left_col, col_name[0], getattr(obli, col_name[0], ""))

        # --- Display selected record ---
        ctk.CTkLabel(right_col, text=f"✅ Selected {table.capitalize()}", fg_color="#22c55e", text_color="#ffffff", corner_radius=6, height=30, font=("Inter", 11, "bold"), anchor="w").pack(fill="x", pady=(12, 6), padx=12)
        for col_name in row.cursor_description:
            add_field(right_col, col_name[0], getattr(row, col_name[0], ""))

        recipient_frame = ctk.CTkFrame(right_col, fg_color="transparent")
        recipient_frame.pack(fill="x", padx=12, pady=(16, 6))

        ctk.CTkLabel(recipient_frame, text="Recipient", width=140, anchor="w", text_color="#4b5563", font=("Inter", 11, "bold")).pack(side="left")

        user_map = {}
        cursor = self.conn.cursor()
        cursor.execute("SELECT user_id, name FROM dbo.Users ORDER BY name")
        for user_id, name in cursor.fetchall():
            user_map[name] = user_id
        cursor.close()

        recipient_var = tk.StringVar()
        recipient_combo = ttk.Combobox(
            recipient_frame,
            textvariable=recipient_var,
            values=list(user_map.keys()),
            state="readonly",
            height=8,   # max 8 rows lang lalabas bago mag-scroll
            font=("Inter", 11)
        )
        if user_map:
            recipient_combo.current(0)
        recipient_combo.pack(side="left", fill="x", expand=True)
        
        recipient_combo.bind("<MouseWheel>", lambda e: "break")  
        recipient_combo.bind("<Button-4>", lambda e: "break")     
        recipient_combo.bind("<Button-5>", lambda e: "break")   

        # --- Message Text ---
        ctk.CTkLabel(right_col, text="Message", text_color="#4b5563",font=("Inter", 11, "bold"), anchor="w").pack(pady=(16, 6), padx=12, anchor="w")
        message_text = ctk.CTkTextbox(right_col, width=400, height=110, corner_radius=6, border_width=1, border_color="#d7dbe0", fg_color="#fafbfc", font=("Inter", 11), wrap="word")
        message_text.pack(pady=(0, 6), padx=12, fill="x")

        # --- Send button ---
        ctk.CTkButton(right_col, text="📤  Send Message", fg_color="#22c55e", hover_color="#16a34a", text_color="#ffffff", font=("Inter", 12, "bold"), corner_radius=8, height=38, width=160, command=lambda:save_message()).pack(pady=(10, 16), padx=12, anchor="e")

        def save_message():
            recipient_name = recipient_combo.get().strip()
            recipient_id = user_map.get(recipient_name)
            message = message_text.get("1.0", "end").strip()

            if not recipient_id or not message:
                messagebox.showwarning("Incomplete", "Recipient and message are required.")
                return

            sender = session.current_user.get("user_id") if isinstance(session.current_user, dict) else session.current_user
            if not sender:
                messagebox.showerror("Error", "No sender is logged in.")
                return

            try:
                cursor = self.conn.cursor()
                cursor.execute(
                    "INSERT INTO Messages (table_name, record_id, sender, recipient, message, status) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (table, record_id, sender, recipient_id, message, "Pending")
                )
                self.conn.commit()
                
                def close_popup():
                    popup.destroy()
                    if hasattr(self, "load_messages"):
                        self.load_messages()
                CTkMessagebox(title="Success", message=f"Message sent to {recipient_name}.", icon="check", command=close_popup)
                popup.destroy() 
                if hasattr(self, "load_messages"):
                    self.load_messages()
            finally:
                cursor.close()

    def get_comparison_link(self):
        year = self.year_var.get()
        division = self.division_var.get()
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT Links FROM dbo.comparison WHERE Year=? AND DivisionOffice=?",
            (year, division)
        )
        row = cursor.fetchone()
        return row[0] if row else None

    def open_selected_sheet(self):

        link = self.get_comparison_link()
        if not link:
            messagebox.showwarning("No Link", "No Google Sheet link found for the selected Year and Division.")
            return
        try:
            webbrowser.open(link)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open the Google Sheet:\n{e}")

    def update_footer(self):
        try:
            cursor = self.conn.cursor()


            # --- Available Allotment ---
            if self.selected_allotment_id:
                # COMBINED QUERY: allotment_amount + total_obligations (reduces 2 queries to 1)
                cursor.execute("""
                    SELECT
                        a.allotment_amount,
                        (SELECT SUM(amount) FROM obligations WHERE allotment_id = ?) as total_obligations
                    FROM allotments a WHERE a.id = ?
                """, (self.selected_allotment_id, self.selected_allotment_id))
                footer_row = cursor.fetchone()
                allotment_amount = float(footer_row[0] or 0.0) if footer_row else 0.0
                total_obligations = float(footer_row[1] or 0.0) if footer_row else 0.0

                available_allotment = allotment_amount - total_obligations
            else:
                available_allotment = 0.0

            self.available_var.set(f"Available Allotment ₱{available_allotment:,.2f}")

            # --- Unpaid Obligation ---
            if self.selected_obligation_id:
                # COMBINED QUERY: obligation_amount + total_disbursements (reduces 2 queries to 1)
                cursor.execute("""
                    SELECT
                        (SELECT amount FROM obligations WHERE id = ?) as obligation_amount,
                        (SELECT SUM(amount) FROM disbursements WHERE obligation_id = ?) as total_disbursements
                """, (self.selected_obligation_id, self.selected_obligation_id))
                footer_row = cursor.fetchone()
                obligation_amount = float(footer_row[0] or 0.0) if footer_row else 0.0
                total_disbursements = float(footer_row[1] or 0.0) if footer_row else 0.0

                unpaid_obligation = obligation_amount - total_disbursements
            else:
                unpaid_obligation = 0.0

            self.available_obligation_var.set(f"Unpaid Obligation: ₱{unpaid_obligation:,.2f}")

            cursor.close()

        except Exception as e:
            print(f"Failed to update footer: {e}")

    
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Budget Section Interface")
    root.state('zoomed')  # or use: root.geometry("1200x700")
    root.resizable(False, False)

    main_frame = Client_User(root)
    main_frame.pack(fill='both', expand=True)

    root.mainloop()
