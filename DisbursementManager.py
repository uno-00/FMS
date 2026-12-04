import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry
import pyodbc
import configparser
import datetime
import csv
import locale
import os
import socket
import time
import session
import math
from decimal import Decimal
from audit_log import log_audit_event


locale.setlocale(locale.LC_ALL, '')
import customtkinter as ctk 

from reportlab.lib.pagesizes import legal, landscape
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from docx import Document
from xml.sax.saxutils import escape
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn

import re
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

#DISBURSEMENTS TABLE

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
        # f"SERVER={server};DATABASE={database};Trusted_Connection=yes;"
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
#         "Encrypt=no;"
#         "Connection Timeout=5;"
#     )

#     return pyodbc.connect(conn_str)


#new
def _register_pdf_fonts():
    """Try to register Arial (same convention as other export forms); fall back to Helvetica."""
    try:
        pdfmetrics.registerFont(TTFont('Arial', 'C:/Windows/Fonts/arial.ttf'))
        pdfmetrics.registerFont(TTFont('Arial-Bold', 'C:/Windows/Fonts/arialbd.ttf'))
        return 'Arial', 'Arial-Bold'
    except Exception:
        return 'Helvetica', 'Helvetica-Bold'


class NumberedCanvas(pdfcanvas.Canvas):
    """Adds 'Page X of Y' footer to every page."""
    def __init__(self, *args, **kwargs):
        pdfcanvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_page_number(num_pages)
            pdfcanvas.Canvas.showPage(self)
        pdfcanvas.Canvas.save(self)

    def _draw_page_number(self, page_count):
        self.setFont("Helvetica", 8)
        self.drawRightString(
            self._pagesize[0] - 0.4 * inch, 0.3 * inch,
            f"Page {self._pageNumber} of {page_count}"
        )


def set_docx_font(run, font_name="Arial", size=10, bold=False):
    """Sets font at the XML (w:rFonts) level — same technique already used elsewhere in the project."""
    run.font.name = font_name
    run.font.size = Pt(size)
    run.font.bold = bold
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = rPr.makeelement(qn('w:rFonts'), {})
        rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), font_name)
    rFonts.set(qn('w:ascii'), font_name)
    rFonts.set(qn('w:hAnsi'), font_name)


OBLIGATION_ROW_KEYS = [
    'id', 'date_created', 'division_office', 'funding_source', 'mfo_pap',
    'uacs_code', 'uacs_description', 'en_no', 'ors_burs_no', 'payee',
    'particulars', 'amount', 'remarks'
]
OBLIGATION_REPORT_HEADERS = ["ORS/BURS No.", "UACS Code", "Date", "Payee", "Office", "Funding Source", "Amount"]
DISBURSEMENT_REPORT_HEADERS = ["Date", "DV No.", "Particulars", "Amount", "Remarks"]

OBLIGATION_COLUMN_COUNT = len(OBLIGATION_REPORT_HEADERS)
DISBURSEMENT_COLUMN_COUNT = len(DISBURSEMENT_REPORT_HEADERS)
TOTAL_REPORT_COLUMNS = OBLIGATION_COLUMN_COUNT + DISBURSEMENT_COLUMN_COUNT

LAST_OBLIGATION_COLUMN = OBLIGATION_COLUMN_COUNT - 1
FIRST_DISBURSEMENT_COLUMN = OBLIGATION_COLUMN_COUNT
LAST_REPORT_COLUMN = TOTAL_REPORT_COLUMNS - 1


def _format_report_date(value):
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.strftime("%Y-%m-%d")
    return str(value or "")


def _format_report_peso(value):
    try:
        return f"₱{float(value or 0.0):,.2f}"
    except (TypeError, ValueError):
        return "₱0.00"


class ReportProgress:
    def __init__(self, parent, title="Generating Report"):
        top = parent.winfo_toplevel()
        self.win = tk.Toplevel(top)
        self.win.title(title)
        self.win.resizable(False, False)
        self.win.transient(top)
        self.win.configure(bg="#ffffff")
        self.win.protocol("WM_DELETE_WINDOW", lambda: None)

        w, h = 440, 190
        top.update_idletasks()
        x = top.winfo_rootx() + (top.winfo_width() - w) // 2
        y = top.winfo_rooty() + (top.winfo_height() - h) // 2
        self.win.geometry(f"{w}x{h}+{max(x, 0)}+{max(y, 0)}")

        tk.Label(self.win, text="⏳ " + title, font=("Segoe UI", 13, "bold"),
                 bg="#ffffff", fg="#185FA5").pack(pady=(18, 4))

        self.status_var = tk.StringVar(value="Preparing...")
        tk.Label(self.win, textvariable=self.status_var, font=("Segoe UI", 10),
                 bg="#ffffff", fg="#333333", wraplength=400).pack(pady=(0, 6))

        self.bar = ttk.Progressbar(self.win, orient="horizontal", length=380, mode="determinate")
        self.bar.pack(pady=(4, 2))

        self.percent_var = tk.StringVar(value="0%")
        tk.Label(self.win, textvariable=self.percent_var, font=("Segoe UI", 9, "bold"),
                 bg="#ffffff", fg="#666666").pack()

        tk.Label(self.win, text="Please don't close the app until this finishes.",
                 font=("Segoe UI", 8, "italic"), bg="#ffffff", fg="#888888").pack(pady=(6, 0))

        self.win.update()
        try:
            self.win.grab_set()
        except tk.TclError:
            pass
        self.win.config(cursor="watch")

    def message(self, text, percent=None):
        if not self.win.winfo_exists():
            return
        self.status_var.set(text)
        if percent is not None:
            self.bar["value"] = percent
            self.percent_var.set(f"{int(percent)}%")
        self.win.update()

    def step(self, current, total, text=""):
        if not self.win.winfo_exists():
            return
        total = max(total, 1)
        percent = (current / total) * 100
        self.bar["value"] = percent
        self.percent_var.set(f"{int(percent)}%")
        if text:
            self.status_var.set(f"{text}\n({min(current + 1, total)} of {total})")
        else:
            self.status_var.set(f"{current} of {total}")
        self.win.update()

    def close(self):
        try:
            if self.win.winfo_exists():
                self.win.grab_release()
                self.win.destroy()
        except tk.TclError:
            pass


class DisbursementManager(tk.Frame):
    def __init__(self, parent, conn=None, dark_mode=False):
        bg_color = "#2c3e50" if dark_mode else "#f0f0f0"
        super().__init__(parent, bg=bg_color)

        if conn is None:
            self.conn = get_connection() 
        else:
            self.conn = conn

        self.bg = bg_color
        self.fg = "#ecf0f1" if dark_mode else "#2c3e50"
        self.entry_bg = "#34495e" if dark_mode else "white"
        self.entry_fg = "#ecf0f1" if dark_mode else "black"
        self.tree_bg = "#2c3e50" if dark_mode else "white"
        self.tree_fg = "#ecf0f1" if dark_mode else "black"
        self.sel_bg = "#9370DB"
        self.sel_fg = "#ffffff"
        self.dark_mode = dark_mode

        style = ttk.Style()
        self.treeview_style = "Dark.Treeview" if self.dark_mode else "Light.Treeview"
        style.configure(self.treeview_style,
                        background=self.tree_bg,
                        # foreground=self.tree_fg,
                        fieldbackground=self.tree_bg,
                        rowheight=34,
                        font=("Calibri", 11),
                        foreground="#000000"
                        )
        style.map(self.treeview_style, background=[('selected', self.sel_bg)], foreground=[('selected', self.sel_fg)])
        style.configure(self.treeview_style + ".Heading",
                        # background=self.bg,
                        # foreground=self.fg,
                        font=("Segoe UI", 13, "bold"),
                        # padding=(2,2),
                        background="#000066",
                        foreground="white"
                        )

        self.visible_columns = [
            'date_created', 'division_office', 'funding_source', 'mfo_pap', 'uacs_code',
            'uacs_description', 'en_no', 'ors_burs_no', 'payee',
            'particulars', 'amount', 'remarks'
        ]
        self.all_columns = ['id'] + self.visible_columns

        self.emoji_headers = {
            'date_created': "\U0001F4C5 Date Created",
            'en_no': "\U0001F4DF EN No.",
            'ors_burs_no': "\U0001F4DF ORS/BURS No.",
            'payee': "\U0001F464 Payee",
            'particulars': "\U0001F4CB Particulars",
            'amount': "\U0001F4B5 Amount",
            'remarks': "\U0001F4DD Remarks",
            'division_office': "\U0001F3E2 Office",
            'funding_source': "\U0001F4B0 Funding Source",
            'mfo_pap': "📝 MFO/PAP",
            'uacs_code': "\U0001F4D8 UACS Code/Desc",
            'uacs_description': "\U0001F4C4 UACS Description"
        }

        self.disbursement_headers = {
            'date_created': "📅 Date",
            'dv_no': "📄 DV No.",
            'particulars': "📋 Particulars",
            'amount': "💵 Amount",
            'remarks': "📝 Remarks",
            'audit_trail': "🕘 Audit Trail"
        }


        self.all_data = []
        self.filter_widgets = {}
        self.selected_obligation_id = None
        self.current_filtered = []
        
        #cache ram
        self.obligation_page_cache = {}          
        self.last_cached_filter_snapshot = None 
        
        
        self.table_heights = {
            'obligation': 11,
            'disbursement': 10
        }

        self.allotment_class_map = {
            "501 - Personnel Services": "501",
            "502 - Maintenance and Operating Expenses": "502",
            "506 - Capital Outlay": "506",
        }

        self.funding_source_options = [
            "All",
            "General Fund (01) 101101",
            "General Fund (01) 102101",
            "General Fund (01) 101406",
            "General Fund (01) 101407",
            "General Fund (01) 104102",
        ]

        self.mfo_pap_options = [
            "All",
            "100010000",
            "200010000",
            "301010000",
            "302010000",
            "200027000 Exhibitions",
            "200030000 NMP Complex Phase VI",
            "200031000 NMP Baler",
            "200034000 Restoration Heritage Assests Visayas",
            "200035000 USAF",
            "200036000 Caysasay Church",
            "200037000 Kabayan Phase II",
            "200038000 NM Complex Completion",
            "100001000",
            "200033000 Rocha House",
            "200039000 Continuation General Aniceto Lacson",
        ]
        # --- 1. Header (Filters and Buttons) ---
        header_frame = tk.Frame(self, bg=self.bg)
        header_frame.pack(fill=tk.X, side=tk.TOP)

        top_right_frame = tk.Frame(header_frame, bg=self.bg)
        top_right_frame.pack(fill=tk.X, padx=3, pady=(2, 0))

        # refresh_btn = tk.Button(
        #     top_right_frame,
        #     text="\U0001F504 Refresh",
        #     command=self.refresh_data,
        #     bg="#2196F3",
        #     fg="white",
        #     activebackground="#1565C0",
        #     width=10
        # )
        # refresh_btn.pack(side="right")
        
    
        FONT = "Segeo UI", 10, "bold"
        
        all_controls_frame = tk.Frame(top_right_frame, bg=self.bg)
        all_controls_frame.pack(side="left", fill=tk.X, padx=10, pady=5, anchor="w")
        
        button_frame = tk.Frame(all_controls_frame, bg=self.bg)
        button_frame.grid(row=2, column=0, columnspan=100, sticky="e", pady=(5, 0))
       

        current_grid_column = 0

        

        # Date Filter — row 0
        tk.Label(all_controls_frame, text="\U0001F4C5 Date From–To:", bg=self.bg, fg=self.fg, font=FONT).grid(row=0, column=current_grid_column, padx=(5, 2), sticky="w")
        date_frame = tk.Frame(all_controls_frame, bg=self.bg)
        date_frame.grid(row=0, column=current_grid_column + 1, padx=(0, 6), sticky="w")

        year_start = datetime.date.today().replace(month=1, day=1)
        today = datetime.date.today()

        from_entry = DateEntry(date_frame, width=10, date_pattern="yyyy-mm-dd",
                            background=self.entry_bg, foreground=self.entry_fg, bordercolor=self.bg, state="readonly")
        from_entry.set_date(year_start)
        from_entry.pack(side="left")
        from_entry.bind("<<DateEntrySelected>>", lambda e: self.filter_data())
        from_entry.bind("<<KeyRelease>>", lambda e: self.filter_data())

        to_entry = DateEntry(date_frame, width=10, date_pattern="yyyy-mm-dd",
                            background=self.entry_bg, foreground=self.entry_fg, bordercolor=self.bg, state="readonly")
        to_entry.set_date(today)
        to_entry.pack(side="left", padx=2)
        to_entry.bind("<<DateEntrySelected>>", lambda e: self.filter_data())
        to_entry.bind("<<KeyRelease>>", lambda e: self.filter_data())

        self.filter_widgets["date_from"] = from_entry
        self.filter_widgets["date_to"] = to_entry

        current_grid_column += 2

        filtered_cols = [c for c in self.visible_columns if c not in ("date_created", "en_no", "amount")]

        
        for col in filtered_cols[:4]:
            tk.Label(all_controls_frame, text=self.emoji_headers.get(col, col) + ":",
                    bg=self.bg, fg=self.fg, font=FONT).grid(row=0, column=current_grid_column, padx=(1, 1), sticky="w")
            entry = tk.Entry(all_controls_frame, width=20,
                    bg=self.entry_bg, fg=self.entry_fg,
                    highlightthickness=1,
                    highlightbackground="#000000",
                    highlightcolor="#039B4A",
                    relief="flat",
                    )
            entry.grid(row=0, column=current_grid_column + 1, padx=(0, 2), sticky="w")
            #entry.grid(row=0, column=current_grid_column + 1, padx=(0, 4), sticky="w")
            entry.bind("<KeyRelease>", lambda e: self.filter_data())
            self.filter_widgets[col] = entry
            current_grid_column += 2

    
        # current_grid_column = 0
        # for col in filtered_cols[4:]:
        #     tk.Label(all_controls_frame, text=self.emoji_headers.get(col, col) + ":",
        #             bg=self.bg, fg=self.fg, font=FONT).grid(row=1, column=current_grid_column, padx=(6, 2), sticky="w")
        #     entry = tk.Entry(all_controls_frame, width=15,
        #                     bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg,
        #                     highlightthickness=1,
        #                     highlightbackground="#000000",
        #                     highlightcolor="#039B4A",
        #                     relief="flat"
        #                     )
        #     entry.grid(row=1, column=current_grid_column + 1, padx=(0, 4), sticky="w")
        #     entry.bind("<KeyRelease>", lambda e: self.filter_data())
        #     self.filter_widgets[col] = entry
        #     current_grid_column += 2

        # all_controls_frame.grid_columnconfigure(current_grid_column, weight=1)
        
        search_row_frame = tk.Frame(all_controls_frame, bg=self.bg)
        search_row_frame.grid(row=1, column=0, columnspan=12, padx=0, pady=(6,2), sticky="w")

        self.flex_search_cols = filtered_cols[4:]

        tk.Label(search_row_frame, text="\U0001F50D Search:",
                bg=self.bg, fg=self.fg, font=FONT).pack(side="left", padx=(6, 2))
        self.flex_search_entry = ctk.CTkEntry(
            search_row_frame,
            width=420,
            height=28,
            corner_radius=6,
            placeholder_text="Search UACS Description, ORS/BURS No., Payee, Particulars, Remarks",
            placeholder_text_color="#8a8a8a",
            font=("Segoe UI", 11),
            fg_color=self.entry_bg,
            text_color=self.entry_fg,
            border_color="#000000",
            border_width=1
        )
        self.flex_search_entry.pack(side="left", padx=(0, 10))
        self.flex_search_entry.bind("<KeyRelease>", lambda e: self.filter_data())

        button_frame = tk.Frame(search_row_frame, bg=self.bg)
        button_frame.pack(side="left", padx=(10, 5))

        export_btn = ctk.CTkButton(
            button_frame,
            text="💾 Export",
            command=self.export_obligations,
            width=100,
            height=28,
            corner_radius=8,
            font=("Segoe UI", 12, "bold"),
            fg_color="#16A34A",
            hover_color="#15803D",
            text_color="white",
            border_width=1,
            border_color="#166534",
            cursor="hand2"
        )
        export_btn.pack(side="left", padx=(0, 6))

        refresh_btn = ctk.CTkButton(
            button_frame,
            text="↻ Refresh",
            command=self.refresh_data,
            width=100,
            height=28,
            corner_radius=8,
            font=("Segoe UI", 12, "bold"),
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="white",
            border_width=1,
            border_color="#1E40AF",
            cursor="hand2"
        )
        refresh_btn.pack(side="left")

        generate_btn = ctk.CTkButton(
            button_frame,
            text="↻ Generate Report",
            command=self.generation_report,
            width=100,
            height=28,
            corner_radius=8,
            font=("Segoe UI", 12, "bold"),
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="white",
            border_width=1,
            border_color="#1E40AF",
            cursor="hand2"
        )
        generate_btn.pack(side="left", padx=5)

        current_grid_column = 6

        all_controls_frame.grid_columnconfigure(current_grid_column, weight=1)


        #size na due to pagination
        # tk.Label(all_controls_frame, text="Table Height:", bg=self.bg, fg=self.fg).grid(
        #     row=1, column=current_grid_column + 1, padx=(15, 5), sticky="e"
        # )
        # self.obl_height_entry = tk.Entry(all_controls_frame, width=4, bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg)
        # self.obl_height_entry.insert(0, str(self.table_heights['obligation']))
        # self.obl_height_entry.grid(row=1, column=current_grid_column + 2, padx=(0, 8), sticky="w")
        # tk.Button(all_controls_frame, text="Apply", command=self.apply_obl_height, bg="#4CAF50", fg="white", activebackground="#388E3C", width=6).grid(
        #     row=1, column=current_grid_column + 3, padx=(0, 27), sticky="w"
        # )
        
        #ORIG
        # export_btn = tk.Button(
        #     top_right_frame,
        #     text="💾 Export",
        #     command=self.export_obligations,
        #     bg="#4CAF50",
        #     fg="white",
        #     activebackground="#388E3C",
        #     width=10
        # )
        # export_btn.pack(side="right", padx=(0, 5))
        
    


        # --- 2. Scrollable Table Layout ---
        container = tk.Frame(self, bg=self.bg)
        container.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(container, bg=self.bg, highlightthickness=0)
        self.vscrollbar = tk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.hscrollbar = tk.Scrollbar(container, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.vscrollbar.set, xscrollcommand=self.hscrollbar.set)

        self.vscrollbar.pack(side="right", fill="y")
        self.hscrollbar.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scrollable_frame = tk.Frame(self.canvas, bg=self.bg)
        self.scrollable_frame_id = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")

        def _on_frame_configure(event=None):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.scrollable_frame.bind("<Configure>", _on_frame_configure)

        def _on_canvas_configure(event):
            canvas_width = event.width
            self.canvas.itemconfig(self.scrollable_frame_id, width=canvas_width)
        self.canvas.bind("<Configure>", _on_canvas_configure)

        # --- 3. Footer for Totals ---
        self.footer_frame = tk.Frame(self, bg=self.bg)
        self.footer_frame.pack(side="bottom", fill="x", padx=0, pady=0, anchor="e")

        font_style = ("Segoe UI", 12, "bold")
        label_kwargs = {"font": font_style, "bg": self.bg, "fg": self.fg, "anchor": "e"}

        self.unpaid_obligation_label = tk.Label(self.footer_frame, text="❗ Unpaid Obligation: ₱0.00", **label_kwargs)
        self.unpaid_obligation_label.pack(side="right", padx=(10, 0))
        self.total_disbursement_label = tk.Label(self.footer_frame, text="💸 Total Disbursement: ₱0.00", **label_kwargs)
        self.total_disbursement_label.pack(side="right", padx=(10, 0))
        self.total_obligation_label = tk.Label(self.footer_frame, text="🧾 Total Obligations: ₱0.00", **label_kwargs)
        self.total_obligation_label.pack(side="right", padx=(10, 0))
        
        self.disbursement_current_page = 0

        # --- Create Widgets in Scrollable Frame ---
        self.create_widgets()
        self.load_data()
        #new
        self._last_known_obligation_signature = None
        self.auto_refresh()
        
        
    def _get_conn(self):
        """Return a reusable connection.

        Reuses the single self.conn created at startup instead of opening a
        fresh ODBC connection on every operation. Only reconnects when the
        connection has been idle long enough to have gone stale, so the
        common fast path (clicks, filters, refreshes) pays no connect cost.
        """
        conn = getattr(self, "conn", None)
        now = time.time()
        last_used = getattr(self, "_conn_last_used", 0.0)
        self._conn_last_used = now

        if conn is not None and (now - last_used) <= 30:
            try:
                conn.cursor().execute("SELECT 1")
                return conn
            except Exception:
                try:
                    conn.close()
                except Exception:
                    pass
                self.conn = None
                conn = None

        if conn is None:
            try:
                self.conn = get_connection()
            except Exception:
                raise
            return self.conn

        return conn

    def _build_current_filter_query(self):
        conditions = []
        params = []

        from_date = self.filter_widgets["date_from"].get_date()
        to_date = self.filter_widgets["date_to"].get_date()
        conditions.append("CAST(o.date_created AS DATE) BETWEEN ? AND ?")
        params.extend([from_date, to_date])

        col_map = {
            "division_office": "a.division_office",
            "funding_source": "a.funding_source",
            "mfo_pap": "m.mfo_pap",
            "uacs_code": "a.uacs_code",
        }

        for col in self.visible_columns:
            if col in ("date_created", "en_no", "amount") or col not in self.filter_widgets:
                continue
            val = self.filter_widgets[col].get().strip()
            if not val:
                continue
            like_val = f"%{val.lower()}%"
            
            if col == "uacs_code":
                conditions.append("(LOWER(a.uacs_code) LIKE ? OR LOWER(a.uacs_description) LIKE ?)")
                params.extend([like_val, like_val])
            elif col in col_map:
                conditions.append(f"LOWER({col_map[col]}) LIKE ?")
                params.append(like_val)
            # if val and col in col_map:
            #     conditions.append(f"LOWER({col_map[col]}) LIKE ?")
            #     params.append(f"%{val.lower()}%")

        flex_search_val = self.flex_search_entry.get().strip()
        if flex_search_val:
            flex_like = f"%{flex_search_val.lower()}%"
            flex_cols = ["a.uacs_description", "o.ors_burs_no", "o.payee", "o.particulars", "o.remarks"]
            conditions.append("(" + " OR ".join(f"LOWER({c}) LIKE ?" for c in flex_cols) + ")")
            params.extend([flex_like] * len(flex_cols))

        where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        base_query = f"""
            FROM obligations o  
            LEFT JOIN allotments a ON o.allotment_id = a.id
            LEFT JOIN obligation_mfo m ON o.id = m.obligation_id
            {where_clause}
        """
        return base_query, params
#new
    def _build_report_dataset(self, class_prefix=None, funding_source_override=None, uacs_code_override=None, mfo_pap_override=None, progress=None):
        base_query, params = self._build_current_filter_query()

        conn = self._get_conn()
        cursor = conn.cursor()

        try:
            cursor.execute(f"""
                SELECT
                    o.id,
                    o.date_created,
                    a.division_office,
                    a.funding_source,
                    m.mfo_pap,
                    a.uacs_code,
                    a.uacs_description,
                    o.en_no,
                    o.ors_burs_no,
                    o.payee,
                    o.particulars,
                    o.amount,
                    o.remarks
                {base_query}
                ORDER BY o.id ASC
            """, params)

            raw_rows = cursor.fetchall()

            if class_prefix:
                raw_rows = [r for r in raw_rows if str(r[5] or "").startswith(class_prefix)]

            if funding_source_override:
                raw_rows = [r for r in raw_rows if str(r[3] or "") == funding_source_override]

            if uacs_code_override:
                raw_rows = [r for r in raw_rows if str(r[5] or "") == uacs_code_override]

            if mfo_pap_override:
                raw_rows = [r for r in raw_rows if str(r[4] or "") == mfo_pap_override]

            if not raw_rows:
                return None
            from_date = self.filter_widgets["date_from"].get_date()
            to_date = self.filter_widgets["date_to"].get_date()

            to_date_exclusive = to_date + datetime.timedelta(days=1)
            report_year = str(from_date.year)

            merged = {}
            order = []

            for row in raw_rows:
                oid = row[0]

                if oid not in merged:
                    merged[oid] = list(row)

                    # Store MFO/PAP values
                    merged[oid][4] = [row[4]] if row[4] else []

                    order.append(oid)

                else:
                    if row[4] and row[4] not in merged[oid][4]:
                        merged[oid][4].append(row[4])

            dataset = []
            total_obligations_to_process = len(order)

            for obligation_position, oid in enumerate(order):

                if progress is not None:
                    progress.step(obligation_position, total_obligations_to_process, "Collecting obligations and disbursements...")

                r = merged[oid]

                r[4] = ", ".join(r[4]) if r[4] else ""

                row = tuple(r)
                ors_no = str(row[8] or "").strip()

                ors_year_match = re.search(r"-(\d{4})-", ors_no)

                if ors_year_match:
                    ors_year = ors_year_match.group(1)
                else:
                    ors_year = None

                cursor.execute("""
                    SELECT
                        date_created,
                        dv_no,
                        particulars,
                        amount,
                        remarks
                    FROM disbursements
                    WHERE obligation_id = ?
                    AND date_created >= ?
                    AND date_created < ?
                    ORDER BY date_created ASC
                """, (
                    oid,
                    from_date,
                    to_date_exclusive
                ))

                all_disb_rows = cursor.fetchall()

                if ors_year == report_year:
                    disb_rows = all_disb_rows
                else:
                    disb_rows = []

                total_disbursed = 0.0

                for d in disb_rows:
                    try:
                        total_disbursed += float(d[3] or 0.0)
                    except (TypeError, ValueError):
                        pass
                try:
                    obligation_amount = float(row[11] or 0.0)
                except (TypeError, ValueError):
                    obligation_amount = 0.0

                unpaid = obligation_amount - total_disbursed

                dataset.append({
                    "obligation": row,
                    "obligation_amount": obligation_amount,
                    "disbursements": disb_rows,
                    "total_disbursed": total_disbursed,
                    "unpaid": unpaid,
                })

            return dataset

        finally:
            cursor.close()
            conn.close()

    def _get_uacs_code_options(self):
        options = ["All"]
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT uacs_code, uacs_description FROM allotments WHERE uacs_code IS NOT NULL ORDER BY uacs_code ASC")
            rows = cursor.fetchall()
            cursor.close()
            conn.close()
            for uacs_row in rows:
                if not uacs_row[0]:
                    continue
                uacs_code_text = str(uacs_row[0])
                uacs_description_text = str(uacs_row[1] or "").strip()
                if uacs_description_text:
                    options.append(f"{uacs_code_text} - {uacs_description_text}")
                else:
                    options.append(uacs_code_text)
        except Exception as e:
            print(f"Failed to load UACS code options: {e}")
        return options


    def generation_report(self):
        popup = tk.Toplevel(self, bg=self.bg)
        popup.title("Generate Report")
        popup.resizable(False, False)
        popup.transient(self)
        popup.grab_set()
        popup.focus_set()

        header_bar = tk.Frame(popup, bg="#000066")
        header_bar.pack(fill="x", side="top")
        tk.Label(
            header_bar, text="Generate Report", bg="#000066", fg="white",
            font=("Segoe UI", 13, "bold")
        ).pack(side="left", padx=16, pady=10)

        if self.dark_mode:
            footer_bar_color = "#1f2d3a"
        else:
            footer_bar_color = "#dfe3e8"
        footer_bar = tk.Frame(popup, bg=footer_bar_color)
        footer_bar.pack(fill="x", side="bottom")

        body_frame = tk.Frame(popup, bg=self.bg)
        body_frame.pack(fill="both", expand=True, padx=16, pady=(12, 12))
        body_frame.grid_columnconfigure(0, weight=1, uniform="field_columns")
        body_frame.grid_columnconfigure(1, weight=1, uniform="field_columns")

        field_label_font = ("Segoe UI", 9, "bold")

        tk.Label(body_frame, text="Allotment Class", font=field_label_font, bg=self.bg, fg=self.fg, anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 6))
        report_class_combo = ttk.Combobox(body_frame, values=["All"] + list(self.allotment_class_map.keys()), state="readonly")
        report_class_combo.set("All")
        report_class_combo.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(2, 12))

        tk.Label(body_frame, text="Funding Source", font=field_label_font, bg=self.bg, fg=self.fg, anchor="w").grid(row=0, column=1, sticky="w", padx=(6, 0))
        report_funding_combo = ttk.Combobox(body_frame, values=self.funding_source_options, state="readonly")
        report_funding_combo.set("All")
        report_funding_combo.grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(2, 12))

        tk.Label(body_frame, text="UACS Code", font=field_label_font, bg=self.bg, fg=self.fg, anchor="w").grid(row=2, column=0, columnspan=2, sticky="w")
        report_uacs_combo = ttk.Combobox(body_frame, values=self._get_uacs_code_options(), state="readonly")
        report_uacs_combo.set("All")
        report_uacs_combo.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 12))

        tk.Label(body_frame, text="MFO/PAP", font=field_label_font, bg=self.bg, fg=self.fg, anchor="w").grid(row=4, column=0, columnspan=2, sticky="w")
        report_mfo_combo = ttk.Combobox(body_frame, values=self.mfo_pap_options, state="readonly")
        report_mfo_combo.set("All")
        report_mfo_combo.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(2, 0))

        def get_selected_prefix():
            selected_class = report_class_combo.get()
            if selected_class and selected_class != "All":
                return self.allotment_class_map.get(selected_class)
            return None

        def get_selected_funding_source():
            selected_funding = report_funding_combo.get()
            if selected_funding and selected_funding != "All":
                return selected_funding
            return None

        def get_uacs_code_filter():
            selected_uacs = report_uacs_combo.get()
            if selected_uacs and selected_uacs != "All":
                return selected_uacs.split(" - ", 1)[0].strip()
            return None

        def get_selected_mfo_pap():
            selected_mfo = report_mfo_combo.get()
            if selected_mfo and selected_mfo != "All":
                return selected_mfo
            return None
        
        def do_excel():
            progress = ReportProgress(self, "Generating Excel Report")
            progress.message("Fetching obligations...", 0)
            try:
                dataset = self._build_report_dataset(
                    class_prefix=get_selected_prefix(),
                    funding_source_override=get_selected_funding_source(),
                    uacs_code_override=get_uacs_code_filter(),
                    mfo_pap_override=get_selected_mfo_pap(),
                    progress=progress
                )
            finally:
                progress.close()
            if not dataset:
                messagebox.showwarning("No Data", "No filtered obligations to report on.")
                return
            popup.destroy()
            self.save_excel_report(dataset)

        footer_button_font = ("Segoe UI", 10, "bold")
        footer_button_row = tk.Frame(footer_bar, bg=footer_bar_color)
        footer_button_row.pack(side="right", padx=16, pady=12)
        tk.Button(footer_button_row, text="📊 Generate Excel", command=do_excel, width=16, bg="#16A34A", fg="white", activebackground="#15803D", activeforeground="white", relief="flat", font=footer_button_font, pady=2, cursor="hand2").pack(side="right", padx=(10, 0))
        tk.Button(footer_button_row, text="Cancel", command=popup.destroy, width=11, bg="#e5e7eb", fg="#111827", activebackground="#d1d5db", relief="flat", font=footer_button_font, pady=2, cursor="hand2").pack(side="right")
        popup.update_idletasks()
        w, h = 600, popup.winfo_reqheight()
        ws, hs = popup.winfo_screenwidth(), popup.winfo_screenheight()
        popup.geometry(f"{w}x{h}+{(ws // 2) - (w // 2)}+{(hs // 2) - (h // 2)}")

    def save_pdf_report(self, dataset):
        selected_as_of_date = self.filter_widgets["date_to"].get_date()
        as_of_text = f"{selected_as_of_date:%B} {selected_as_of_date.day}, {selected_as_of_date.year}"
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialfile=f"Obligations and Disbursement Report as of {as_of_text}.pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )
        if not file_path:
            return
        progress = ReportProgress(self, "Generating PDF Report")
        progress.message("Writing PDF file...", 90)
        try:
            self.generate_pdf_report(dataset, file_path)
            progress.message("Done", 100)
            progress.close()
            messagebox.showinfo("Export Successful", "📤 Report generated successfully!")
        except Exception as e:
            progress.close()
            messagebox.showerror("Export Error", str(e))

    def generate_pdf_report(self, dataset, file_path):
        regular_font, bold_font = _register_pdf_fonts()

        page_size = landscape(legal)
        document = SimpleDocTemplate(
            file_path, pagesize=page_size,
            leftMargin=0.4 * inch, rightMargin=0.4 * inch,
            topMargin=0.5 * inch, bottomMargin=0.5 * inch
        )

        sample_styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "TitleStyle", parent=sample_styles["Title"], fontName=bold_font, fontSize=14
        )
        generated_on_style = ParagraphStyle(
            "GeneratedOnStyle", parent=sample_styles["Normal"], fontName=regular_font, fontSize=8
        )
        group_header_style = ParagraphStyle(
            "GroupHeaderStyle", parent=sample_styles["Normal"], fontName=bold_font,
            fontSize=9, leading=11, textColor=colors.white, alignment=1
        )
        column_header_style = ParagraphStyle(
            "ColumnHeaderStyle", parent=sample_styles["Normal"], fontName=bold_font,
            fontSize=8, leading=10, textColor=colors.white
        )
        cell_text_style = ParagraphStyle(
            "CellTextStyle", parent=sample_styles["Normal"], fontName=regular_font,
            fontSize=8, leading=10
        )
        cell_amount_style = ParagraphStyle(
            "CellAmountStyle", parent=cell_text_style, alignment=2  # right align
        )
        subtotal_style = ParagraphStyle(
            "SubtotalStyle", parent=sample_styles["Normal"], fontName=bold_font,
            fontSize=8.5, leading=11, alignment=2
        )
        grand_total_style = ParagraphStyle(
            "GrandTotalStyle", parent=sample_styles["Normal"], fontName=bold_font, fontSize=10
        )

        def build_cell(text, style=cell_text_style):
            # escape() keeps '&', '<', '>' in payee/particulars from breaking the Paragraph
            return Paragraph(escape(str(text if text is not None else "")), style)

        navy_color = colors.HexColor("#000066")
        blue_color = colors.HexColor("#000066")
        obligation_fill_color = colors.HexColor("#EEF2FF")
        subtotal_fill_color = colors.HexColor("#F3F4F6")

        report_elements = []
        report_elements.append(Paragraph("National Museum of the Philippines", title_style))
        report_elements.append(Paragraph("Obligation and Disbursement Summary Report", title_style))
        selected_as_of_date = self.filter_widgets["date_to"].get_date()
        selected_as_of_date = self.filter_widgets["date_to"].get_date()
        selected_from_date = self.filter_widgets["date_from"].get_date()
        selected_to_date = self.filter_widgets["date_to"].get_date()
        report_elements.append(Paragraph(
            f"As of {selected_from_date:%B} {selected_from_date.day}, {selected_from_date.year}"
            f" to {selected_to_date:%B} {selected_to_date.day}, {selected_to_date.year}",
            generated_on_style
        ))
        report_elements.append(Spacer(1, 12))
        column_widths = [
            1.2 * inch, 0.9 * inch, 0.75 * inch, 1.2 * inch, 0.95 * inch, 1.15 * inch, 0.95 * inch, 
            0.75 * inch, 1.1 * inch, 2.1 * inch, 0.95 * inch, 1.2 * inch                             
        ]

        table_rows = [
            [build_cell("OBLIGATION", group_header_style)] + [""] * LAST_OBLIGATION_COLUMN
            + [build_cell("DISBURSEMENTS", group_header_style)] + [""] * (DISBURSEMENT_COLUMN_COUNT - 1),
            [build_cell(header, column_header_style)
             for header in OBLIGATION_REPORT_HEADERS + DISBURSEMENT_REPORT_HEADERS],
        ]

        table_style_commands = [
            ('SPAN', (0, 0), (LAST_OBLIGATION_COLUMN, 0)),
            ('SPAN', (FIRST_DISBURSEMENT_COLUMN, 0), (LAST_REPORT_COLUMN, 0)),
            ('BACKGROUND', (0, 0), (LAST_OBLIGATION_COLUMN, 1), navy_color),
            ('BACKGROUND', (FIRST_DISBURSEMENT_COLUMN, 0), (LAST_REPORT_COLUMN, 1), blue_color),
            ('LINEAFTER', (LAST_OBLIGATION_COLUMN, 0), (LAST_OBLIGATION_COLUMN, -1), 1.5, navy_color),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (LAST_REPORT_COLUMN, 1), 0.5, colors.grey),                           
            ('GRID', (FIRST_DISBURSEMENT_COLUMN, 0), (LAST_REPORT_COLUMN, -1), 0.5, colors.grey),  
            ('LEFTPADDING', (0, 0), (-1, -1), 3),
            ('RIGHTPADDING', (0, 0), (-1, -1), 3),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]

        grand_total_obligation = 0.0
        grand_total_disbursed = 0.0

        for entry in dataset:
            obligation_values = dict(zip(OBLIGATION_ROW_KEYS, entry["obligation"]))
            obligation_date_text = _format_report_date(obligation_values['date_created'])

            obligation_amount = entry["obligation_amount"]
            grand_total_obligation += obligation_amount
            grand_total_disbursed += entry["total_disbursed"]

            obligation_cells = [
                build_cell(obligation_values['ors_burs_no']),
                build_cell(obligation_values['uacs_code']),
                build_cell(obligation_date_text),
                build_cell(obligation_values['payee']),
                build_cell(obligation_values['division_office']),
                build_cell(obligation_values['funding_source']),
                build_cell(f"₱{obligation_amount:,.2f}", cell_amount_style),
            ]

            disbursement_rows = entry["disbursements"]
            first_row_index = len(table_rows)

            if disbursement_rows:
                for row_number, disbursement in enumerate(disbursement_rows):
                    disbursement_cells = [
                        build_cell(_format_report_date(disbursement[0])),
                        build_cell(disbursement[1] or ""),
                        build_cell(disbursement[2] or ""),
                        build_cell(_format_report_peso(disbursement[3]), cell_amount_style),
                        build_cell(disbursement[4] or ""),
                    ]
                    # obligation cells only go in the first row; the rows below stay empty
                    left_side_cells = obligation_cells if row_number == 0 else [""] * OBLIGATION_COLUMN_COUNT
                    table_rows.append(left_side_cells + disbursement_cells)
            else:
                table_rows.append(
                    obligation_cells
                    + [build_cell("No disbursements recorded for this obligation.")]
                    + [""] * (DISBURSEMENT_COLUMN_COUNT - 1)
                )
                table_style_commands.append(
                    ('SPAN', (FIRST_DISBURSEMENT_COLUMN, first_row_index), (LAST_REPORT_COLUMN, first_row_index))
                )

            last_row_index = len(table_rows) - 1

            for column_index in range(OBLIGATION_COLUMN_COUNT):
                table_style_commands.append(
                    ('BOX', (column_index, first_row_index), (column_index, last_row_index), 0.5, colors.grey)
                )
            table_style_commands.append(
                ('BACKGROUND', (0, first_row_index), (LAST_OBLIGATION_COLUMN, last_row_index), obligation_fill_color)
            )

            subtotal_row_index = len(table_rows)
            table_rows.append(
                [build_cell(
                    f"Total Disbursed: ₱{entry['total_disbursed']:,.2f}   |   "
                    f"Unpaid Balance: ₱{entry['unpaid']:,.2f}",
                    subtotal_style
                )] + [""] * LAST_REPORT_COLUMN
            )
            table_style_commands.append(('SPAN', (0, subtotal_row_index), (LAST_REPORT_COLUMN, subtotal_row_index)))
            table_style_commands.append(('BACKGROUND', (0, subtotal_row_index), (LAST_REPORT_COLUMN, subtotal_row_index), subtotal_fill_color))
            table_style_commands.append(('BOX', (0, subtotal_row_index), (LAST_REPORT_COLUMN, subtotal_row_index), 0.5, colors.grey))
            table_style_commands.append(('LINEBELOW', (0, subtotal_row_index), (-1, subtotal_row_index), 1.2, navy_color))

        report_table = Table(table_rows, colWidths=column_widths, repeatRows=2)
        report_table.setStyle(TableStyle(table_style_commands))
        report_elements.append(report_table)

        report_elements.append(Spacer(1, 10))
        grand_total_text = (
            f"GRAND TOTAL — Obligations: ₱{grand_total_obligation:,.2f}   |   "
            f"Total Disbursed: ₱{grand_total_disbursed:,.2f}   |   "
            f"Unpaid Disbursed: ₱{(grand_total_obligation - grand_total_disbursed):,.2f}"
        )
        report_elements.append(Paragraph(grand_total_text, grand_total_style))

        document.build(report_elements, canvasmaker=NumberedCanvas)

    def generate_excel_report(self, dataset, file_path):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Obligation and Disbursement"

        navy_fill = PatternFill("solid", fgColor="000066")
        obligation_fill = PatternFill("solid", fgColor="EEF2FF")
        subtotal_fill = PatternFill("solid", fgColor="F3F4F6")
        thin_side = Side(style="thin", color="808080")
        thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        white_bold_font = Font(name="Arial", size=9, bold=True, color="FFFFFF")
        regular_font = Font(name="Arial", size=9)
        bold_font = Font(name="Arial", size=9, bold=True)
        peso_number_format = '"₱"#,##0.00'

        wrap_top_alignment = Alignment(wrap_text=True, vertical="top")
        right_top_alignment = Alignment(horizontal="right", vertical="top", wrap_text=True)
        center_alignment = Alignment(horizontal="center", vertical="center")

        first_column_number = 1
        last_obligation_column_number = OBLIGATION_COLUMN_COUNT
        first_disbursement_column_number = FIRST_DISBURSEMENT_COLUMN + 1
        last_column_number = TOTAL_REPORT_COLUMNS

        column_widths = [18, 14, 12, 22, 16, 24, 16,
                         12, 16, 34, 16, 22]
        for column_index, column_width in enumerate(column_widths, start=1):
            sheet.column_dimensions[get_column_letter(column_index)].width = column_width

        current_row = 1
        sheet.merge_cells(start_row=current_row, start_column=first_column_number,
                          end_row=current_row, end_column=last_column_number)
        sheet.cell(row=current_row, column=1, value="National Museum of the Philippines").font = Font(name="Arial", size=14, bold=True)
        sheet.cell(row=current_row, column=1).alignment = center_alignment

        current_row = 2
        sheet.merge_cells(start_row=current_row, start_column=first_column_number,
                          end_row=current_row, end_column=last_column_number)
        sheet.cell(row=current_row, column=1, value="Obligation and Disbursement Summary Report").font = Font(name="Arial", size=14, bold=True)
        sheet.cell(row=current_row, column=1).alignment = center_alignment

        current_row = 3
        selected_from_date = self.filter_widgets["date_from"].get_date()
        selected_to_date = self.filter_widgets["date_to"].get_date()
        range_text = (
            f"As of {selected_from_date:%B} {selected_from_date.day}, {selected_from_date.year}"
            f" to {selected_to_date:%B} {selected_to_date.day}, {selected_to_date.year}"
        )
        sheet.cell(row=current_row, column=1, value=range_text).font = Font(name="Arial", size=8)

        group_header_row = 5
        sheet.merge_cells(start_row=group_header_row, start_column=first_column_number,
                          end_row=group_header_row, end_column=last_obligation_column_number)
        sheet.merge_cells(start_row=group_header_row, start_column=first_disbursement_column_number,
                          end_row=group_header_row, end_column=last_column_number)
        sheet.cell(row=group_header_row, column=first_column_number, value="OBLIGATION")
        sheet.cell(row=group_header_row, column=first_disbursement_column_number, value="DISBURSEMENTS")
        for column_number in range(first_column_number, last_column_number + 1):
            group_cell = sheet.cell(row=group_header_row, column=column_number)
            group_cell.fill = navy_fill
            group_cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
            group_cell.alignment = center_alignment
            group_cell.border = thin_border

        # Header row 2: column names
        column_header_row = 6
        all_report_headers = OBLIGATION_REPORT_HEADERS + DISBURSEMENT_REPORT_HEADERS
        for column_index, header_text in enumerate(all_report_headers, start=1):
            header_cell = sheet.cell(row=column_header_row, column=column_index, value=header_text)
            header_cell.fill = navy_fill
            header_cell.font = white_bold_font
            header_cell.alignment = Alignment(vertical="center", wrap_text=True)
            header_cell.border = thin_border

        sheet.freeze_panes = sheet.cell(row=column_header_row + 1, column=1)
        sheet.print_title_rows = f"{group_header_row}:{column_header_row}"

        grand_total_obligation = 0.0
        grand_total_disbursed = 0.0
        current_row = column_header_row + 1

        for entry in dataset:
            obligation_values = dict(zip(OBLIGATION_ROW_KEYS, entry["obligation"]))
            obligation_date_text = _format_report_date(obligation_values['date_created'])

            obligation_amount = entry["obligation_amount"]
            grand_total_obligation += obligation_amount
            grand_total_disbursed += entry["total_disbursed"]

            obligation_cell_values = [
                obligation_values['ors_burs_no'],
                obligation_values['uacs_code'],
                obligation_date_text,
                obligation_values['payee'],
                obligation_values['division_office'],
                obligation_values['funding_source'],
                obligation_amount,
            ]

            disbursement_rows = entry["disbursements"]
            block_row_count = max(1, len(disbursement_rows))
            first_row_index = current_row
            last_row_index = current_row + block_row_count - 1
            
            for column_index, cell_value in enumerate(obligation_cell_values, start=1):
                if block_row_count > 1:
                    sheet.merge_cells(start_row=first_row_index, start_column=column_index,
                                      end_row=last_row_index, end_column=column_index)
                is_amount_column = column_index == last_obligation_column_number
                for row_index in range(first_row_index, last_row_index + 1):
                    block_cell = sheet.cell(row=row_index, column=column_index)
                    block_cell.fill = obligation_fill
                    block_cell.border = thin_border
                top_cell = sheet.cell(row=first_row_index, column=column_index, value=cell_value)
                top_cell.font = regular_font
                if is_amount_column:
                    top_cell.number_format = peso_number_format
                    top_cell.alignment = right_top_alignment
                else:
                    top_cell.alignment = wrap_top_alignment

            # RIGHT SIDE: disbursement cells
            if disbursement_rows:
                for row_number, disbursement in enumerate(disbursement_rows):
                    disbursement_cell_values = [
                        _format_report_date(disbursement[0]),
                        disbursement[1] or "",
                        disbursement[2] or "",
                        disbursement[3],
                        disbursement[4] or "",
                    ]
                    for offset, cell_value in enumerate(disbursement_cell_values):
                        disbursement_cell = sheet.cell(
                            row=first_row_index + row_number,
                            column=first_disbursement_column_number + offset
                        )
                        is_amount_column = offset == 3
                        if is_amount_column:
                            try:
                                disbursement_cell.value = float(cell_value or 0.0)
                            except (TypeError, ValueError):
                                disbursement_cell.value = 0.0
                            disbursement_cell.number_format = peso_number_format
                            disbursement_cell.alignment = right_top_alignment
                        else:
                            disbursement_cell.value = cell_value
                            disbursement_cell.alignment = wrap_top_alignment
                        disbursement_cell.font = regular_font
                        disbursement_cell.border = thin_border
            else:
                sheet.merge_cells(start_row=first_row_index, start_column=first_disbursement_column_number,
                                  end_row=first_row_index, end_column=last_column_number)
                no_disbursement_cell = sheet.cell(row=first_row_index, column=first_disbursement_column_number,
                                                  value="No disbursements recorded for this obligation.")
                no_disbursement_cell.font = regular_font
                no_disbursement_cell.alignment = wrap_top_alignment
                for column_number in range(first_disbursement_column_number, last_column_number + 1):
                    sheet.cell(row=first_row_index, column=column_number).border = thin_border
                    
            subtotal_row_index = last_row_index + 1
            sheet.merge_cells(start_row=subtotal_row_index, start_column=first_column_number,
                              end_row=subtotal_row_index, end_column=last_column_number)
            subtotal_cell = sheet.cell(
                row=subtotal_row_index, column=first_column_number,
                value=(f"Total Disbursed: ₱{entry['total_disbursed']:,.2f}   |   "
                       f"Unpaid Balance: ₱{entry['unpaid']:,.2f}")
            )
            subtotal_cell.font = bold_font
            subtotal_cell.alignment = Alignment(horizontal="right", vertical="center")
            for column_number in range(first_column_number, last_column_number + 1):
                sheet.cell(row=subtotal_row_index, column=column_number).fill = subtotal_fill
                sheet.cell(row=subtotal_row_index, column=column_number).border = thin_border

            current_row = subtotal_row_index + 1

        # GRAND TOTAL
        current_row += 1
        sheet.merge_cells(start_row=current_row, start_column=first_column_number,
                          end_row=current_row, end_column=last_column_number)
        grand_total_cell = sheet.cell(
            row=current_row, column=first_column_number,
            value=(f"GRAND TOTAL — Obligations: ₱{grand_total_obligation:,.2f}   |   "
                   f"Total Disbursed: ₱{grand_total_disbursed:,.2f}   |   "
                   f"Unpaid Disbursed: ₱{(grand_total_obligation - grand_total_disbursed):,.2f}")
        )
        grand_total_cell.font = Font(name="Arial", size=10, bold=True)

        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.paperSize = sheet.PAPERSIZE_LEGAL
        sheet.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0

        workbook.save(file_path)

    def save_excel_report(self, dataset):
        selected_as_of_date = self.filter_widgets["date_to"].get_date()
        as_of_text = f"{selected_as_of_date:%B} {selected_as_of_date.day}, {selected_as_of_date.year}"
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            initialfile=f"Obligations and Disbursement Report as of {as_of_text}.xlsx",
            filetypes=[("Excel Files", "*.xlsx")]
        )
        if not file_path:
            return
        progress = ReportProgress(self, "Generating Excel Report")
        progress.message("Writing Excel file...", 90)
        try:
            self.generate_excel_report(dataset, file_path)
            progress.message("Done", 100)
            progress.close()
            messagebox.showinfo("Export Successful", "📤 Report generated successfully!")
        except Exception as e:
            progress.close()
            messagebox.showerror("Export Error", str(e))

    def refresh_data(self):
        print("refresh button trigger")
        self.obligation_page_cache.clear()
        self.load_data()
    
    def auto_refresh(self):
        print(f"\n=== Auto Refresh [{datetime.datetime.now():%H:%M:%S}] ===")

        user_is_typing = getattr(self, "_filter_after_id", None) is not None
        print(f"User typing: {user_is_typing}")


        if not user_is_typing:
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*), MAX(id) FROM obligations")
                current_signature = cursor.fetchone()

                has_new_data = (
                    getattr(self, "_last_known_obligation_signature", None) is not None
                    and current_signature != self._last_known_obligation_signature
                )
                print(f"Has new data: {has_new_data}")
                self._last_known_obligation_signature = current_signature

                if has_new_data:
                    print(f"New obligation detected, refreshing: {datetime.datetime.now():%H:%M:%S}")
                    previously_selected_obligation_id = self.selected_obligation_id

                    self.refresh_data()

                    if previously_selected_obligation_id is not None:
                        self.selected_obligation_id = previously_selected_obligation_id
                        self.load_disbursements(previously_selected_obligation_id)

                        for item_id in self.tree.get_children():
                            item_tags = self.tree.item(item_id, "tags")
                            if item_tags and str(item_tags[0]) == str(previously_selected_obligation_id):
                                self.tree.selection_set(item_id)
                                self.tree.see(item_id)
                                break
            except Exception as e:
                print(f"Auto-refresh check failed: {e}")
            
            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()

        self.after(300000, self.auto_refresh)
        

    def _attach_cell_tooltip(self, tree, tooltip_column_names):
        tree._tooltip_window = None
        tree._tooltip_last_key = None

        def hide_tooltip(event=None):
            if tree._tooltip_window is not None:
                tree._tooltip_window.destroy()
                tree._tooltip_window = None
            tree._tooltip_last_key = None

        def position_tooltip(tooltip_window, mouse_x_root, mouse_y_root):
            tooltip_window.update_idletasks()
            tooltip_width = tooltip_window.winfo_reqwidth()
            tooltip_height = tooltip_window.winfo_reqheight()
            screen_width = tooltip_window.winfo_screenwidth()
            screen_height = tooltip_window.winfo_screenheight()
            cursor_gap = 15

            tooltip_x = mouse_x_root + cursor_gap
            tooltip_y = mouse_y_root + cursor_gap

            if tooltip_x + tooltip_width > screen_width:
                tooltip_x = mouse_x_root - tooltip_width - cursor_gap
            if tooltip_y + tooltip_height > screen_height:
                tooltip_y = mouse_y_root - tooltip_height - cursor_gap
            if tooltip_x < 0:
                tooltip_x = 0
            if tooltip_y < 0:
                tooltip_y = 0

            tooltip_window.geometry(f"+{tooltip_x}+{tooltip_y}")

        def show_tooltip(event):
            if tree.identify_region(event.x, event.y) != "cell":
                hide_tooltip()
                return

            row_id = tree.identify_row(event.y)
            column_id = tree.identify_column(event.x)
            if not row_id or not column_id:
                hide_tooltip()
                return

            column_index = int(column_id.replace("#", "")) - 1
            display_columns = tree["displaycolumns"]
            if display_columns and display_columns[0] != "#all":
                column_name = display_columns[column_index]
            else:
                column_name = tree["columns"][column_index]

            if column_name not in tooltip_column_names:
                hide_tooltip()
                return

            all_columns = list(tree["columns"])
            value_index = all_columns.index(column_name)
            cell_values = tree.item(row_id, "values")
            if value_index >= len(cell_values):
                hide_tooltip()
                return

            cell_text = str(cell_values[value_index]).strip()
            if cell_text == "":
                hide_tooltip()
                return

            tooltip_key = (row_id, column_name)
            if tree._tooltip_last_key == tooltip_key and tree._tooltip_window is not None:
                position_tooltip(tree._tooltip_window, event.x_root, event.y_root)
                return

            hide_tooltip()
            tree._tooltip_last_key = tooltip_key

            tooltip_window = tk.Toplevel(tree)
            tooltip_window.wm_overrideredirect(True)
            tooltip_window.attributes("-topmost", True)
            tooltip_window.geometry(f"+{event.x_root + 15}+{event.y_root + 15}")
            tk.Label(
                tooltip_window,
                text=cell_text,
                justify="left",
                wraplength=450,
                background="#ffffe0",
                foreground="#000000",
                relief="solid",
                borderwidth=1,
                font=("Segoe UI", 10),
                padx=6,
                pady=4
            ).pack()
            tree._tooltip_window = tooltip_window
            position_tooltip(tooltip_window, event.x_root, event.y_root)

        tree.bind("<Motion>", show_tooltip, add="+")
        tree.bind("<Leave>", hide_tooltip, add="+")
        tree.bind("<ButtonPress>", hide_tooltip, add="+")
        tree.bind("<MouseWheel>", hide_tooltip, add="+")

    def create_widgets(self):
        obligation_frame = tk.LabelFrame(self.scrollable_frame, text="\U0001F4CB Obligations", bg=self.bg, fg=self.fg, font=("Verdana", 12, "bold"), labelanchor="n")
        obligation_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(1, 0))

        tree_container = tk.Frame(obligation_frame, bg=self.bg)
        tree_container.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(tree_container, show="headings",
                                 columns=self.visible_columns,
                                 style=self.treeview_style,
                                 height=self.table_heights['obligation'])
        self.tree.pack(side="left", fill=tk.BOTH, expand=True)
        
        #obligation table pagination
        obligation_pagination_frame = tk.Frame(obligation_frame, bg=self.bg)
        obligation_pagination_frame.pack(fill="x", padx=10, pady=(5, 0))

        obligation_pagination_frame.grid_columnconfigure(0, weight=1)

        self.obligation_record_info = tk.StringVar(value="Showing 0-0 of 0")

        tk.Label(obligation_pagination_frame, textvariable=self.obligation_record_info, font=("Segoe UI", 10, "bold"), bg=self.bg, fg=self.fg).grid(row=0, column=0, sticky="w")

        right_frame = tk.Frame(obligation_pagination_frame, bg=self.bg)
        right_frame.grid(row=0, column=1, sticky="e")

        self.obligation_page_info = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.obligation_page_info, font=("Segoe UI", 10, "bold"), bg=self.bg, fg=self.fg).pack(side="left", padx=3)
        tk.Button(right_frame, text="◀ Previous", command=self.obligation_prev_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(right_frame, text="Next ▶", command=self.obligation_next_page, bg="#4A90E2", fg="white", activebackground="#357ABD",font=("Segoe UI", 8, "bold"), padx=10, pady=3).pack(side="left", padx=3)
        
        self.tree.bind("<Double-1>", self.open_obligation_remarks_popup)
        self.tree.bind("<<TreeviewSelect>>", self.on_obligation_select)
        self._attach_cell_tooltip(self.tree, ["particulars", "payee", "ors_burs_no"])
        
        scroll_y = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        scroll_y.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scroll_y.set)

        scroll_x = ttk.Scrollbar(obligation_frame, orient="horizontal", command=self.tree.xview)
        scroll_x.pack(fill="x")
        self.tree.configure(xscrollcommand=scroll_x.set)

        for col in self.visible_columns:
            self.tree.heading(col, text=self.emoji_headers.get(col, col))
            self.tree.column(col, width=160, anchor="w")
            
        # DISBURSEMENT TABLE CONTROLS
        dis_toolbar = tk.Frame(self.scrollable_frame, bg=self.bg)
        dis_toolbar.pack(fill=tk.X, padx=10, pady=(8, 0))
        tk.Button(dis_toolbar, text="➕ Add Entry", command=self.add_disbursement, bg=self.bg, fg=self.fg, activebackground=self.sel_bg, activeforeground=self.sel_fg).pack(side="left", padx=5)
        tk.Button(dis_toolbar, text="🗑 Delete Selected", command=self.delete_selected_disbursement, bg=self.bg, fg=self.fg, activebackground=self.sel_bg, activeforeground=self.sel_fg).pack(side="left", padx=5)
        tk.Button(dis_toolbar, text="📂 Import", command=self.import_disbursements, bg=self.bg, fg=self.fg, activebackground=self.sel_bg, activeforeground=self.sel_fg).pack(side="left", padx=5)
        tk.Button(dis_toolbar, text="💾 Export", command=self.export_disbursements, bg=self.bg, fg=self.fg, activebackground=self.sel_bg, activeforeground=self.sel_fg).pack(side="left", padx=5)

        # Disbursement Date Created filter (From-To), off by default
        tk.Label(dis_toolbar, text="📅 Date Created:", bg=self.bg, fg=self.fg).pack(side="left", padx=(15, 2))

        self.disbursement_date_from_entry = DateEntry(
            dis_toolbar, width=10, date_pattern="yyyy-mm-dd",
            background=self.entry_bg, foreground=self.entry_fg, bordercolor=self.bg, state="readonly"
        )
        self.disbursement_date_from_entry.set_date(datetime.date.today().replace(month=1, day=1))
        self.disbursement_date_from_entry.pack(side="left")

        tk.Label(dis_toolbar, text="to", bg=self.bg, fg=self.fg).pack(side="left", padx=4)

        self.disbursement_date_to_entry = DateEntry(
            dis_toolbar, width=10, date_pattern="yyyy-mm-dd",
            background=self.entry_bg, foreground=self.entry_fg, bordercolor=self.bg, state="readonly"
        )
        self.disbursement_date_to_entry.set_date(datetime.date.today())
        self.disbursement_date_to_entry.pack(side="left")

        def on_disbursement_date_selected(event=None):
            self.filter_disbursements()

        self.disbursement_date_from_entry.bind("<<DateEntrySelected>>", on_disbursement_date_selected)
        self.disbursement_date_to_entry.bind("<<DateEntrySelected>>", on_disbursement_date_selected)

        # Disbursement search bar (dynamic)
        tk.Label(dis_toolbar, text="🔍 Search:", bg=self.bg, fg=self.fg).pack(side="left", padx=(15, 2))
        self.disbursement_search_entry = ctk.CTkEntry(
            dis_toolbar,
            width=320,
            height=28,
            corner_radius=6,
            placeholder_text="Search.... DV No., Particulars, Amount, Remarks",
            placeholder_text_color="#8a8a8a",
            font=("Segoe UI", 11),
            fg_color=self.entry_bg,
            text_color=self.entry_fg,
            border_color="#000000",
            border_width=1
        )
        self.disbursement_search_entry.pack(side="left", padx=(0, 5))
        self.disbursement_search_entry.bind("<KeyRelease>", lambda e: self.filter_disbursements())

        # Table height for disbursement
        tk.Button(dis_toolbar, text="Apply", command=self.apply_disb_height, bg="#4CAF50", fg="white", activebackground="#388E3C", width=6).pack(side="right", padx=(0, 10))
        self.disb_height_entry = tk.Entry(dis_toolbar, width=4, bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg)
        self.disb_height_entry.insert(0, str(self.table_heights['disbursement']))
        self.disb_height_entry.pack(side="right", padx=(0, 8))
        tk.Label(dis_toolbar, text="Table Height:", bg=self.bg, fg=self.fg).pack(side="right")

        # DISBURSEMENT TABLE
        dis_frame = tk.LabelFrame(self.scrollable_frame, text="📄 Disbursements", font=("Arial", 12, "bold"), bg=self.bg, fg=self.fg)
        dis_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        dis_container = tk.Frame(dis_frame, bg=self.bg)
        dis_container.pack(fill=tk.BOTH, expand=True)

        self.disbursement_tree = ttk.Treeview(
            dis_container, show="headings", columns=list(self.disbursement_headers),
            style=self.treeview_style, height=self.table_heights['disbursement']
        )
        self.disbursement_tree.pack(side="left", fill=tk.BOTH, expand=True)
        self.disbursement_tree.bind("<Double-1>", self.edit_selected_disbursement)
        self.disbursement_tree.bind("<ButtonRelease-1>", self.on_disbursement_tree_click)
        self._attach_cell_tooltip(self.disbursement_tree, ["particulars"])

        dis_scroll_y = ttk.Scrollbar(dis_container, orient="vertical", command=self.disbursement_tree.yview)
        dis_scroll_y.pack(side="right", fill="y")
        self.disbursement_tree.configure(yscrollcommand=dis_scroll_y.set)

        dis_scroll_x = ttk.Scrollbar(dis_frame, orient="horizontal", command=self.disbursement_tree.xview)
        dis_scroll_x.pack(fill="x")
        self.disbursement_tree.configure(xscrollcommand=dis_scroll_x.set)

        for col in self.disbursement_headers:
            self.disbursement_tree.heading(col, text=self.disbursement_headers[col])
            self.disbursement_tree.column(col, width=200, anchor="w")
        self.disbursement_tree.column("audit_trail", width=120, anchor="center", stretch=False)


    def apply_obl_height(self):
        try:
            h = int(self.obl_height_entry.get())
            if h < 1:
                raise ValueError("Height must be at least 1.")
            self.table_heights['obligation'] = h
            self.tree.config(height=h)
        except Exception as e:
            messagebox.showerror("Invalid Height", f"Error: {e}")

    def apply_disb_height(self):
        try:
            h = int(self.disb_height_entry.get())
            if h < 1:
                raise ValueError("Height must be at least 1.")
            self.table_heights['disbursement'] = h
            self.disbursement_tree.config(height=h)
        except Exception as e:
            messagebox.showerror("Invalid Height", f"Error: {e}")

    #Obligations Table Disbursement Page  #ORIG
    # def load_data(self):
    #     try:
    #         conn = get_connection()
    #         cursor = conn.cursor()
    #         cursor.execute("""
    #             SELECT 
    #                 o.id,
    #                 o.date_created,
    #                 a.division_office,
    #                 a.funding_source,
    #                 m.mfo_pap,             -- <-- new field
    #                 a.uacs_code,
    #                 a.uacs_description,
    #                 o.en_no,
    #                 o.ors_burs_no,
    #                 o.payee,
    #                 o.particulars,
    #                 o.amount,
    #                 o.remarks
    #             FROM obligations o
    #             LEFT JOIN allotments a ON o.allotment_id = a.id
    #             LEFT JOIN obligation_mfo m ON o.id = m.obligation_id
    #         """)
    #         self.all_data = cursor.fetchall()
    #         conn.close()
    #         self.filter_data()d
    #     except Exception as e:
    #         messagebox.showerror("Database Error", str(e))

    # def get_current_filter_snapshot(self):
    #     selected_date_from = self.filter_widgets["date_from"].get_date()
    #     selected_date_to = self.filter_widgets["date_to"].get_date()
    #     text_filter_values = tuple(
    #         self.filter_widgets[column_name].get().strip().lower()
    #         for column_name in self.visible_columns
    #         if column_name not in ("date_created", "en_no", "amount")
    #     )
    #     return (selected_date_from, selected_date_to) + text_filter_values
    
    
    def get_current_filter_snapshot(self):
        selected_date_from = self.filter_widgets["date_from"].get_date()
        selected_date_to = self.filter_widgets["date_to"].get_date()
        text_filter_values = tuple(
            self.filter_widgets[column_name].get().strip().lower()
            for column_name in self.visible_columns
            if column_name not in ("date_created", "en_no", "amount") and column_name in self.filter_widgets
        )
        flex_search_value = self.flex_search_entry.get().strip().lower()
        return (selected_date_from, selected_date_to) + text_filter_values + (flex_search_value,)

    def load_data(self, nav_only=False):
        try:
        
            # conn = self.conn
            # cursor = conn.cursor()
            
            conn = get_connection()
            cursor = conn.cursor()

            page_size = 11
            record_offset = self.disbursement_current_page * page_size
            
            #ram cache
            current_filter_snapshot = self.get_current_filter_snapshot()

            if current_filter_snapshot != self.last_cached_filter_snapshot:
                self.obligation_page_cache.clear()
                self.last_cached_filter_snapshot = current_filter_snapshot

            current_page_cache_key = (current_filter_snapshot, self.disbursement_current_page)

            if current_page_cache_key in self.obligation_page_cache:
                cached_rows, cached_total_records, cached_total_amount = self.obligation_page_cache[current_page_cache_key]

                self.total_filtered_count = cached_total_records
                self._cached_total_amount = cached_total_amount
                self.current_filtered = cached_rows
            #ram cache end        
            

                total_pages = max(1, math.ceil(cached_total_records / page_size))
                first_record_number = record_offset + 1 if cached_total_records > 0 else 0
                last_record_number = min(record_offset + page_size, cached_total_records)
                self.obligation_record_info.set(f"Showing {first_record_number}-{last_record_number} of {cached_total_records}")
                self.obligation_page_info.set(f"Page {self.disbursement_current_page + 1} of {total_pages}")

                self.tree.delete(*self.tree.get_children())
                for row in cached_rows:
                    display_row = self.format_row(row)
                    self.tree.insert("", "end", values=display_row, tags=(str(row[0]),))

                self.update_footer_totals()
                self.selected_obligation_id = None
                self.tree.selection_remove(self.tree.selection())
                self.disbursement_tree.delete(*self.disbursement_tree.get_children())
                return
            
            base_query, params = self._build_current_filter_query()

            # for comment
            # cursor.execute(f"SELECT COUNT(*) {base_query}", params)
            # total_records = cursor.fetchone()[0]
            
            if not nav_only:
                cursor.execute(f"SELECT COUNT(*), SUM(o.amount) {base_query}", params)
                total_records, total_amount = cursor.fetchone()

                total_records = total_records or 0
                self._cached_total_amount = float(total_amount or 0.0)

                self.total_filtered_count = total_records
            else:
                total_records = self.total_filtered_count

            total_pages = max(1, math.ceil(total_records / page_size))
            
            #cache ram
            if self.disbursement_current_page >= total_pages:
                self.disbursement_current_page = 0
                record_offset = 0
                current_page_cache_key = (current_filter_snapshot, 0)

            # Paginated rows for treeview
            cursor.execute(f"""
                SELECT 
                    o.id, o.date_created, a.division_office, a.funding_source,
                    m.mfo_pap, a.uacs_code, a.uacs_description, o.en_no,
                    o.ors_burs_no, o.payee, o.particulars, o.amount, o.remarks
                {base_query}
                ORDER BY o.id ASC
                OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """, params + [record_offset, page_size])
            paginated = cursor.fetchall()
                
            #new
            self.current_filtered = paginated
            self.total_filtered_count = total_records
            self._last_query = (base_query, list(params))

            #ram cache
            self.obligation_page_cache[current_page_cache_key] = (paginated, total_records, self._cached_total_amount)

            start_record = record_offset + 1 if total_records > 0 else 0
            end_record = min(record_offset + page_size, total_records)
            self.obligation_record_info.set(f"Showing {start_record}-{end_record} of {total_records}")
            self.obligation_page_info.set(f"Page {self.disbursement_current_page + 1} of {total_pages}")

            self.tree.delete(*self.tree.get_children())
            for row in paginated:
                display_row = self.format_row(row)
                self.tree.insert("", "end", values=display_row, tags=(str(row[0]),))

            self.update_footer_totals()
            self.selected_obligation_id = None
            self.tree.selection_remove(self.tree.selection())
            self.disbursement_tree.delete(*self.disbursement_tree.get_children())

        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        
        finally:
            if cursor:
                cursor.close()
            if conn: 
                conn.close()
            
            print(f"SQL SUM: {self._cached_total_amount}")
                
    def obligation_prev_page(self):
        if self.disbursement_current_page > 0:
            self.disbursement_current_page -= 1
            self.load_data(nav_only=True)
        
    def obligation_next_page(self):
        page_size = 11
        total_pages = max(1, math.ceil(self.total_filtered_count / page_size))

        if self.disbursement_current_page < total_pages - 1:
            self.disbursement_current_page += 1
            self.load_data(nav_only=True)
            
    def export_obligations(self):
        if not getattr(self, "_last_query", None):
            messagebox.showwarning("No Data", "No data to export.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile="Obligations Report.csv",
            filetypes=[("CSV Files", "*.csv")]
        )
        if not file_path:
            return

        try:
            base_query, params = self._last_query
            cursor = self.conn.cursor()
            cursor.execute(f"""
                SELECT 
                    o.id, o.date_created, a.division_office, a.funding_source,
                    m.mfo_pap, a.uacs_code, a.uacs_description, o.en_no,
                    o.ors_burs_no, o.payee, o.particulars, o.amount, o.remarks
                {base_query}
                ORDER BY o.id ASC
            """, params)
            full_filtered = cursor.fetchall()

            if not full_filtered:
                messagebox.showwarning("No Data", "No data to export.")
                return

            with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                headers = [self.emoji_headers.get(col, col) for col in self.visible_columns]
                writer.writerow(headers)
                for row in full_filtered:
                    writer.writerow(self.format_row(row))

            messagebox.showinfo("Export Successful", "📤 Obligations exported successfully!")

        except Exception as e:
            messagebox.showerror("Export Error", str(e))



    def format_row(self, row):
        row_dict = dict(zip(self.all_columns, row))

        if isinstance(row_dict['date_created'], (datetime.date, datetime.datetime)):
            row_dict['date_created'] = row_dict['date_created'].strftime("%Y-%m-%d")
        elif row_dict['date_created'] is None:
            row_dict['date_created'] = ""

        try:
            row_dict['amount'] = f"₱{float(row_dict['amount']):,.2f}"
        except (ValueError, TypeError):
            row_dict['amount'] = "₱0.00"

        return [row_dict[col] for col in self.visible_columns]
    
     #ORIG

    # def filter_data(self):
    #     filtered = []
    #     for row in self.all_data:
    #         row_dict = dict(zip(self.all_columns, row))
    #         match = True

    #         # --- Date Filter ---
    #         from_date = self.filter_widgets["date_from"].get_date()
    #         to_date = self.filter_widgets["date_to"].get_date()
    #         record_date = row_dict["date_created"]
    #         if isinstance(record_date, str):
    #             try:
    #                 record_date = datetime.datetime.strptime(record_date, "%Y-%m-%d").date()
    #             except Exception:
    #                 match = False
    #         if not (from_date <= record_date <= to_date):
    #             match = False

    #         # --- Text Filters ---
    #         for col in self.visible_columns:
    #             if col in ("date_created", "en_no", "amount"):  # Skip these filters
    #                 continue
    #             val = self.filter_widgets[col].get().strip().lower()
    #             if val and val not in str(row_dict[col] or "").lower():
    #                 match = False
    #                 break

    #         if match:
    #             filtered.append(row)

    #     # Update the table
    #     self.current_filtered = filtered
    #     self.tree.delete(*self.tree.get_children())
    #     for row in filtered:
    #         display_row = self.format_row(row)
    #         self.tree.insert("", "end", values=display_row, tags=(str(row[0]),))


    #     self.update_footer_totals()
    #     self.selected_obligation_id = None
    #     self.tree.selection_remove(self.tree.selection())
    #     self.disbursement_tree.delete(*self.disbursement_tree.get_children())
    
    # def filter_data(self):
    #     filtered = []
    #     for row in self.all_data: 
    #         row_dict = dict(zip(self.all_columns, row))
    #         match = True

    #         from_date = self.filter_widgets["date_from"].get_date()
    #         to_date = self.filter_widgets["date_to"].get_date()
    #         record_date = row_dict["date_created"]
    #         if isinstance(record_date, str):
    #             try:
    #                 record_date = datetime.datetime.strptime(record_date, "%Y-%m-%d").date()
    #             except Exception:
    #                 match = False
    #         if not (from_date <= record_date <= to_date):
    #             match = False

    #         for col in self.visible_columns:
    #             if col in ("date_created", "en_no", "amount"):
    #                 continue
    #             val = self.filter_widgets[col].get().strip().lower()
    #             if val and val not in str(row_dict[col] or "").lower():
    #                 match = False
    #                 break

    #         if match:
    #             filtered.append(row)

    #     self.current_filtered = filtered
    #     self.tree.delete(*self.tree.get_children())
            
    #     page_size = 11
    #     total_records = len(filtered)
    #     total_pages = max(1, math.ceil(total_records / page_size))

    #     if self.disbursement_current_page >= total_pages:
    #         self.disbursement_current_page = 0

    #     offset = self.disbursement_current_page * page_size
    #     paginated = filtered[offset:offset + page_size]

    #     start_record = offset + 1 if total_records > 0 else 0
    #     end_record = min(offset + page_size, total_records)

    #     self.obligation_record_info.set(f"Showing {start_record}-{end_record} of {total_records}")
    #     self.obligation_page_info.set(f"Page {self.disbursement_current_page + 1} of {total_pages}")   
        
    #     for row in paginated:
    #         display_row = self.format_row(row)
    #         self.tree.insert("", "end", values=display_row, tags=(str(row[0]),))

    #     self.update_footer_totals()
    #     self.selected_obligation_id = None
    #     self.tree.selection_remove(self.tree.selection())
    #     self.disbursement_tree.delete(*self.disbursement_tree.get_children())
    
    # def filter_data(self):
    #     self.disbursement_current_page = 0
    #     self.load_data()
    
        
    def filter_data(self):
        if getattr(self, '_filter_after_id', None):
            self.after_cancel(self._filter_after_id)
        def _run():
            self._filter_after_id = None
            self.disbursement_current_page = 0
            self.load_data()
        self._filter_after_id = self.after(300, _run)
        
        
        
        
    
    def on_obligation_select(self, event):
        selected = self.tree.selection()
        if selected:
            item = self.tree.item(selected[0])
            obligation_id = None
            for tag in item.get("tags", []):
                if str(tag).isdigit():
                    obligation_id = int(tag)
                    break
            if obligation_id:
                self.selected_obligation_id = obligation_id
                self.after(10, lambda: self.load_disbursements(obligation_id))

    def open_obligation_remarks_popup(self, event):
        selected = self.tree.selection()
        if not selected:
            return

        item_id = selected[0]
        item = self.tree.item(item_id)
        tags = item.get("tags", [])
        obligation_id = None
        for tag in tags:
            if str(tag).isdigit():
                obligation_id = int(tag)
                break
        if not obligation_id:
            return

        values = item.get("values", [])
        col_val = dict(zip(self.visible_columns, values))

        popup = tk.Toplevel(self, bg=self.bg)
        popup.withdraw()
        popup.title("Edit Obligation Remarks")
        # popup.geometry("640x680")
        popup.resizable(False, False)
        popup.transient(self)
        popup.grab_set()
        popup.focus_set()

        popup.grid_columnconfigure(0, weight=1, minsize=640)

        header_bar = tk.Frame(popup, bg="#000066")
        header_bar.grid(row=0, column=0, sticky="ew")
        tk.Label(
            header_bar, text="✏️ Edit Obligation Remarks", bg="#000066", fg="white",
            font=("Segoe UI", 13, "bold")
        ).pack(side="left", padx=16, pady=10)

        popup.grid_rowconfigure(1, weight=1)

        body_container = tk.Frame(popup, bg=self.bg)
        body_container.grid(row=1, column=0, sticky="nsew", padx=(16, 4), pady=(12, 0))
        body_container.grid_rowconfigure(0, weight=1)
        body_container.grid_columnconfigure(0, weight=1)

        body_canvas = tk.Canvas(body_container, bg=self.bg, highlightthickness=0)
        body_scrollbar = ttk.Scrollbar(body_container, orient="vertical", command=body_canvas.yview)
        body_canvas.configure(yscrollcommand=body_scrollbar.set)
        body_canvas.grid(row=0, column=0, sticky="nsew")

        body_frame = tk.Frame(body_canvas, bg=self.bg)
        body_frame_window = body_canvas.create_window((0, 0), window=body_frame, anchor="nw")
        body_frame.grid_columnconfigure(0, weight=1, uniform="field_columns")
        body_frame.grid_columnconfigure(1, weight=1, uniform="field_columns")

        body_frame.bind("<Configure>", lambda event: body_canvas.configure(scrollregion=body_canvas.bbox("all")))
        body_canvas.bind("<Configure>", lambda event: body_canvas.itemconfig(body_frame_window, width=event.width))

        def scroll_body_with_mousewheel(event):
            if body_scrollbar.winfo_ismapped():
                body_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        popup.bind("<MouseWheel>", scroll_body_with_mousewheel)

        field_border_color = "#bbbbbb"
        if self.dark_mode:
            details_card_color = "#34495e"
        else:
            details_card_color = "#eef1f5"

        details_card = tk.Frame(body_frame, bg=details_card_color, highlightthickness=1, highlightbackground=field_border_color)
        details_card.grid(row=0, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        details_card.grid_columnconfigure(1, weight=1)

        tk.Label(
            details_card, text="Obligation details (read only)", bg=details_card_color, fg=self.fg,
            font=("Segoe UI", 9, "bold"), anchor="w"
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 4))

        detail_field_layout = [
            ("date_created", "Date Created"),
            ("ors_burs_no", "ORS/BURS No."),
            ("en_no", "EN No."),
            ("division_office", "Office"),
            ("funding_source", "Funding Source"),
            ("mfo_pap", "MFO/PAP"),
            ("uacs_code", "UACS Code"),
            ("uacs_description", "UACS Description"),
            ("payee", "Payee"),
            ("particulars", "Particulars"),
            ("amount", "Amount"),
        ]

        detail_row_number = 1
        for detail_field, detail_label in detail_field_layout:
            tk.Label(
                details_card, text=detail_label, bg=details_card_color, fg="gray",
                font=("Segoe UI", 9), anchor="nw", justify="left", width=16
            ).grid(row=detail_row_number, column=0, sticky="nw", padx=(10, 6), pady=2)

            if detail_field == "amount":
                detail_font = ("Segoe UI", 11, "bold")
            else:
                detail_font = ("Segoe UI", 10)

            tk.Label(
                details_card, text=str(col_val.get(detail_field, "")), bg=details_card_color, fg=self.fg,
                font=detail_font, anchor="nw", justify="left", wraplength=420
            ).grid(row=detail_row_number, column=1, sticky="nw", padx=(0, 10), pady=2)
            detail_row_number += 1

        tk.Frame(details_card, height=6, bg=details_card_color).grid(row=detail_row_number, column=0, columnspan=2)

        field_grid_row = 1
        remarks_card = tk.Frame(body_frame, bg=self.bg)
        remarks_card.grid(row=field_grid_row, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        tk.Label(remarks_card, text="📝 Remarks", bg=self.bg, fg=self.fg, font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
        remarks_text = tk.Text(
            remarks_card, width=1, height=3, wrap="word",
            bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg,
            relief="flat", highlightthickness=1, highlightbackground=field_border_color,
            highlightcolor="#039B4A", font=("Segoe UI", 10)
        )
        remarks_text.pack(fill="x")
        remarks_text.insert("1.0", col_val.get("remarks", ""))

        user_is_disbursement_staff = (session.user_role == "Disbursement Staff")
        if user_is_disbursement_staff:
            remarks_text.config(state="disabled")

        # display-only counter, the 200-character check stays inside save_remarks
        remarks_counter = tk.Label(remarks_card, text="0/200", bg=self.bg, fg="gray", font=("Segoe UI", 9), anchor="e")
        remarks_counter.pack(fill="x")

        def update_remarks_counter(event=None):
            character_count = len(remarks_text.get("1.0", "end-1c"))
            remarks_counter.config(text=f"{character_count}/200")
            if character_count > 200:
                remarks_counter.config(fg="red")
            else:
                remarks_counter.config(fg="gray")

        remarks_text.bind("<KeyRelease>", update_remarks_counter)
        update_remarks_counter()

        error_label = tk.Label(body_frame, text="", fg="red", bg=self.bg)
        error_label.grid(row=field_grid_row + 1, column=0, columnspan=2, pady=3)
        row = 2
        
        def save_remarks():
            if user_is_disbursement_staff:
                return
            new_remarks = remarks_text.get("1.0", "end-1c").strip()
            if len(new_remarks) > 200:
                error_label.config(text="Remarks must be at most 200 characters.")
                return
            try:
                conn = get_connection()
                cursor = conn.cursor()

                # audit: get the old remarks and the ORS number before updating
                old_remarks_text = ""
                linked_ors_number = ""
                try:
                    cursor.execute("SELECT remarks, ors_burs_no FROM obligations WHERE id = ?", (obligation_id,))
                    old_obligation_row = cursor.fetchone()
                    if old_obligation_row is not None:
                        old_remarks_text = str(old_obligation_row[0] or "").strip()
                        linked_ors_number = str(old_obligation_row[1] or "").strip()
                except Exception as old_values_error:
                    print("AUDIT OLD VALUES ERROR:", old_values_error)

                cursor.execute("UPDATE obligations SET remarks=? WHERE id=?", (new_remarks, obligation_id))
                conn.commit()

                # audit: only log if the remarks really changed
                if old_remarks_text != new_remarks:
                    audit_details = (
                        f"Reference ORS Number: '{linked_ors_number}'; "
                        f"Obligation Remarks: '{old_remarks_text}' -> '{new_remarks}'"
                    )
                    try:
                        log_audit_event(
                            conn,
                            session.user_data["id"],
                            session.user_data["name"],
                            "UPDATE",
                            "Cashier and Accounting - Obligation Table",
                            record_id=str(obligation_id),
                            details=audit_details
                        )
                    except Exception as audit_error:
                        print("AUDIT LOG ERROR:", audit_error)

                conn.close()
                self.obligation_page_cache.clear()
                self.load_data()
                popup.destroy()
                messagebox.showinfo("Success", "✅ Obligation remarks updated successfully!")
            except Exception as e:
                error_label.config(text=str(e))

        if self.dark_mode:
            footer_bar_color = "#1f2d3a"
        else:
            footer_bar_color = "#dfe3e8"

        footer_bar = tk.Frame(popup, bg=footer_bar_color)
        footer_bar.grid(row=row, column=0, sticky="ew", pady=(10, 0))

        btn_frame = tk.Frame(footer_bar, bg=footer_bar_color)
        btn_frame.pack(side="right", padx=16, pady=12)
        footer_button_width = 11
        footer_button_font = ("Segoe UI", 10, "bold")
        footer_button_vertical_padding = 2
        if not user_is_disbursement_staff:
            tk.Button(btn_frame, text="Save", command=save_remarks, width=footer_button_width, bg="#16A34A", fg="white", activebackground="#15803D", activeforeground="white", relief="flat", font=footer_button_font, pady=footer_button_vertical_padding, cursor="hand2").pack(side="right", padx=(10, 0))

        if user_is_disbursement_staff:
            cancel_button_text = "Close"
        else:
            cancel_button_text = "Cancel"
        tk.Button(btn_frame, text=cancel_button_text, command=popup.destroy, width=footer_button_width, bg="#e5e7eb", fg="#111827", activebackground="#d1d5db", relief="flat", font=footer_button_font, pady=footer_button_vertical_padding, cursor="hand2").pack(side="right")
        
        popup.update_idletasks()
        ws = popup.winfo_screenwidth()
        hs = popup.winfo_screenheight()

        body_needed_width = body_frame.winfo_reqwidth()
        body_needed_height = body_frame.winfo_reqheight()
        fixed_height = header_bar.winfo_reqheight() + footer_bar.winfo_reqheight() + 10 + 12
        max_body_height = int(hs * 0.85) - fixed_height

        if body_needed_height > max_body_height:
            body_canvas.configure(width=body_needed_width, height=max_body_height)
            body_scrollbar.grid(row=0, column=1, sticky="ns")
        else:
            body_canvas.configure(width=body_needed_width, height=body_needed_height)
        popup.update_idletasks()

        w = popup.winfo_reqwidth()
        h = popup.winfo_reqheight()
        parent_window = self.winfo_toplevel()
        parent_window.update_idletasks()
        x = parent_window.winfo_rootx() + (parent_window.winfo_width() - w) // 2
        y = parent_window.winfo_rooty() + (parent_window.winfo_height() - h) // 2
        x = max(0, min(x, ws - w))
        y = max(0, min(y, hs - h))
        popup.geometry(f"{w}x{h}+{x}+{y}")

        popup.deiconify()
        remarks_text.focus_set()

    def filter_disbursements(self):
        if getattr(self, '_disbursement_filter_after_id', None):
            self.after_cancel(self._disbursement_filter_after_id)

        def _run():
            self._disbursement_filter_after_id = None
            if self.selected_obligation_id:
                self.load_disbursements(self.selected_obligation_id)

        self._disbursement_filter_after_id = self.after(250, _run)

    def load_disbursements(self, obligation_id):
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, date_created, dv_no, particulars, amount, remarks
                FROM disbursements WHERE obligation_id = ?
            """, (obligation_id,))
            rows = cursor.fetchall()
            conn.close()

            # Dynamic search: DV No., Particulars, Amount, Remarks
            search_text = self.disbursement_search_entry.get().strip().lower()
            if search_text:
                search_amount_text = search_text.replace("₱", "").replace(",", "")
                filtered_disbursement_rows = []
                for disbursement_row in rows:
                    dv_no_text = str(disbursement_row[2] or "").lower()
                    particulars_text = str(disbursement_row[3] or "").lower()
                    remarks_text = str(disbursement_row[5] or "").lower()
                    try:
                        amount_value = float(disbursement_row[4] or 0)
                    except (TypeError, ValueError):
                        amount_value = 0.0
                    amount_plain_text = f"{amount_value:.2f}"
                    amount_formatted_text = f"{amount_value:,.2f}"

                    is_match = False
                    if search_text in dv_no_text:
                        is_match = True
                    elif search_text in particulars_text:
                        is_match = True
                    elif search_text in remarks_text:
                        is_match = True
                    elif search_text in amount_formatted_text:
                        is_match = True
                    elif search_amount_text and search_amount_text in amount_plain_text:
                        is_match = True

                    if is_match:
                        filtered_disbursement_rows.append(disbursement_row)
                rows = filtered_disbursement_rows
                
            # Date Created filter (From-To), always applied
            filter_date_from = self.disbursement_date_from_entry.get_date()
            filter_date_to = self.disbursement_date_to_entry.get_date()
            date_filtered_rows = []
            for disbursement_row in rows:
                created_value = disbursement_row[1]
                if isinstance(created_value, datetime.datetime):
                    created_date = created_value.date()
                elif isinstance(created_value, datetime.date):
                    created_date = created_value
                else:
                    try:
                        created_date = datetime.datetime.strptime(str(created_value)[:10], "%Y-%m-%d").date()
                    except ValueError:
                        continue
                if filter_date_from <= created_date <= filter_date_to:
                    date_filtered_rows.append(disbursement_row)
            rows = date_filtered_rows
            # Clear old data
            self.disbursement_tree.delete(*self.disbursement_tree.get_children())

            for row in rows:
                disb_id, date_created, dv_no, particulars, amount, remarks = row

                # Format date
                date_str = (
                    date_created.strftime("%Y-%m-%d")
                    if isinstance(date_created, (datetime.date, datetime.datetime))
                    else date_created
                )

                # Format amount with Peso sign
                try:
                    amt_str = f"₱{float(amount):,.2f}"
                except (TypeError, ValueError):
                    amt_str = "₱0.00"

                # Insert into Treeview
                self.disbursement_tree.insert(
                    "", "end",
                    values=(date_str, dv_no, particulars, amt_str, remarks, "🕘 View"),
                    tags=(str(disb_id),)
                )

            # Update footer totals
            self.update_footer_totals()

        except Exception as e:
            messagebox.showerror("Disbursement Load Error", str(e))


         #ORIG
    # def update_footer_totals(self):
    #     # --- Total Obligations (unchanged) ---
    #     total_obligation = 0.0
    #     amount_idx = self.all_columns.index('amount')
    #     for row in getattr(self, 'current_filtered', self.all_data):
    #         amount = row[amount_idx]
    #         try:
    #             total_obligation += float(amount)
    #         except Exception:
    #             pass
        
    #     # total_obligation = getattr(self, 'total_obligation_all', 0.0)

    #     # --- Total Disbursements (unchanged) ---
    #     total_disbursement = 0.0
    #     disb_amount_idx = list(self.disbursement_headers).index('amount')
    #     for item in self.disbursement_tree.get_children():
    #         val = self.disbursement_tree.item(item)['values']
    #         if val:
    #             amt_str = val[disb_amount_idx]
    #             try:
    #                 amt = float(str(amt_str).replace("₱", "").replace(",", ""))
    #                 total_disbursement += amt
    #             except Exception:
    #                 pass

    #     # --- Unpaid Obligation: Only for selected ORS ---
    #     unpaid = 0.0
    #     if self.selected_obligation_id:
    #         try:
    #             cursor = self.conn.cursor()
    #             cursor.execute("SELECT amount FROM obligations WHERE id = ?", (self.selected_obligation_id,))
    #             obligation_amount = float(cursor.fetchone()[0] or 0.0)

    #             cursor.execute("SELECT SUM(amount) FROM disbursements WHERE obligation_id = ?", (self.selected_obligation_id,))
    #             total_disb = float(cursor.fetchone()[0] or 0.0)

    #             unpaid = obligation_amount - total_disb
    #             cursor.close()
    #         except Exception as e:
    #             print(f"Failed to compute unpaid obligation: {e}")

    #     # --- Update Labels ---
    #     self.total_obligation_label.config(text=f"🧾 Total Obligation: ₱{total_obligation:,.2f}")
    #     self.total_disbursement_label.config(text=f"💸 Total Disbursement per ORS: ₱{total_disbursement:,.2f}")
    #     self.unpaid_obligation_label.config(text=f"❗ Unpaid Obligation: ₱{unpaid:,.2f}")
    
    def update_footer_totals(self):
        total_obligation = getattr(self, '_cached_total_amount', 0.0)
        total_disbursement = 0.0
        unpaid = 0.0

        if self.selected_obligation_id:
            try:
                cursor = self._get_conn().cursor()
                cursor.execute(
                    "SELECT o.amount, "
                    "(SELECT SUM(d.amount) FROM disbursements d WHERE d.obligation_id = o.id) "
                    "FROM obligations o WHERE o.id = ?",
                    (self.selected_obligation_id,)
                )
                row = cursor.fetchone()
                if row is not None:
                    obligation_amount = float(row[0] or 0.0)
                    total_disb = float(row[1] or 0.0)
                    total_disbursement = total_disb
                    unpaid = obligation_amount - total_disb
            except Exception as e:
                print(f"Failed to compute footer totals: {e}")

        #update labels
        self.total_obligation_label.config(text=f"🧾 Total Obligation: ₱{total_obligation:,.2f}")
        self.total_disbursement_label.config(text=f"💸 Total Disbursement per ORS: ₱{total_disbursement:,.2f}")
        self.unpaid_obligation_label.config(text=f"❗ Unpaid Obligation: ₱{unpaid:,.2f}")

    def add_disbursement(self):
        if self.selected_obligation_id is None:
            messagebox.showerror("No Obligation Selected", "Please select an obligation before adding a disbursement.")
            return
        self.open_disbursement_popup("add")
        
    def edit_selected_disbursement(self, event=None):
        if event is not None and self.is_disbursement_audit_column_clicked(event):
            return
        selected = self.disbursement_tree.selection()
        if selected:
            item = self.disbursement_tree.item(selected[0])
            disbursement_id = item.get("tags", [None])[0]
            if disbursement_id:
                try:
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute(
                        "SELECT id, obligation_id, date_created, dv_no, particulars, amount, remarks FROM disbursements WHERE id = ?",
                        disbursement_id
                    )
                    row = cursor.fetchone()
                    conn.close()
                    if row:
                        self.open_disbursement_popup("edit", data=row)
                except Exception as e:
                    messagebox.showerror("Error", str(e))

    def center_window(self, window, width, height, top_offset=50):
        window.update_idletasks()
        x = (window.winfo_screenwidth() - width) // 2
        y = int(window.winfo_screenheight() * 0.15)
        window.geometry(f"{width}x{height}+{x}+{y}")

    def is_disbursement_audit_column_clicked(self, event):
        clicked_column_id = self.disbursement_tree.identify_column(event.x)
        audit_trail_column_id = f"#{len(self.disbursement_headers)}"
        return clicked_column_id == audit_trail_column_id

    def on_disbursement_tree_click(self, event):
        clicked_region = self.disbursement_tree.identify_region(event.x, event.y)
        if clicked_region != "cell":
            return
        if not self.is_disbursement_audit_column_clicked(event):
            return

        clicked_row_id = self.disbursement_tree.identify_row(event.y)
        if not clicked_row_id:
            return

        clicked_item_tags = self.disbursement_tree.item(clicked_row_id, "tags")
        if not clicked_item_tags:
            return
        clicked_disbursement_id = str(clicked_item_tags[0])

        disbursement_field_names = [
            "Obligation ID", "Date", "DV No", "Particulars", "Amount", "Remarks"
        ]
        self.open_audit_trail(
            "Cashier and Accounting - Disbursement Table",
            clicked_disbursement_id,
            record_label="Disbursement",
            audit_field_names=disbursement_field_names
        )

    def open_audit_trail(self, table_name, record_id, record_label="Disbursement", audit_field_names=None):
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
             if column_type in (datetime.datetime, datetime.date)),
            None
        )
        column_index_by_name = {name: position for position, name in enumerate(audit_column_names)}

        if timestamp_column_index is not None:
            audit_rows.sort(
                key=lambda audit_row: audit_row[timestamp_column_index] or datetime.datetime.min,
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
                "Obligation ID", "Date", "DV No", "Particulars", "Amount", "Remarks"
            ]
        field_names_pattern = "|".join(re.escape(field_name) for field_name in audit_field_names)
        next_field_lookahead = rf"(?=; (?:{field_names_pattern}): '|$)"

        def parse_audit_details(details_text):
            details_text = details_text or ""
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
        for row_number, audit_row in enumerate(audit_rows):
            row_iid = str(row_number)
            timestamp_text = audit_row[timestamp_column_index] if timestamp_column_index is not None else ""
            if isinstance(timestamp_text, datetime.datetime):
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
        if audit_rows:
            history_tree.selection_set("0")
        else:
            changes_tree.insert("", "end", values=[f"No audit records found for this {record_label.lower()}.", "", ""])

        footer_frame = ctk.CTkFrame(audit_window, fg_color="transparent")
        footer_frame.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkButton(footer_frame, text="Close", width=100, command=audit_window.destroy).pack(side="right")

    def delete_selected_disbursement(self):
        selected = self.disbursement_tree.selection()
        if not selected:
            return messagebox.showwarning("Warning", "No disbursement selected.")
        if not messagebox.askyesno("Confirm", "Delete selected disbursement?"):
            return
        disbursement_id = self.disbursement_tree.item(selected[0]).get("tags", [None])[0]
        if disbursement_id:
            try:
                conn = get_connection()
                cursor = conn.cursor()
                #orig
                # cursor.execute("DELETE FROM disbursements WHERE id = ?", disbursement_id)
                # conn.commit()
                # conn.close()
                #orig
                
                #audit
                cursor.execute(
                    "SELECT obligation_id, date_created, dv_no, particulars, amount, remarks FROM disbursements WHERE id = ?",
                    disbursement_id
                )
                snapshot_row = cursor.fetchone()
                deleted_disbursement_details = ""
                if snapshot_row is not None:
                    linked_ors_number = ""
                    try:
                        cursor.execute("SELECT ors_burs_no FROM obligations WHERE id = ?", (snapshot_row[0],))
                        linked_obligation_row = cursor.fetchone()
                        if linked_obligation_row is not None:
                            linked_ors_number = str(linked_obligation_row[0] or "").strip()
                    except Exception as ors_lookup_error:
                        print("ORS LOOKUP ERROR:", ors_lookup_error)
                    deleted_disbursement_details = (
                        f"Reference ORS Number: '{linked_ors_number}'; "
                        f"Date: '{snapshot_row[1] or ''}'; "
                        f"DV No: '{snapshot_row[2] or ''}'; "
                        f"Particulars: '{snapshot_row[3] or ''}'; "
                        f"Amount: '{Decimal(str(snapshot_row[4] or 0)):.2f}'; "
                        f"Remarks: '{snapshot_row[5] or ''}'"
                    )
                cursor.execute("DELETE FROM disbursements WHERE id = ?", disbursement_id)
                conn.commit()
                try:
                    log_audit_event(
                        conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "DELETE",
                        "Cashier and Accounting - Disbursement Table",
                        record_id=str(disbursement_id),
                        details=deleted_disbursement_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
                conn.close()
                #audit 
                self.load_disbursements(self.selected_obligation_id)
                messagebox.showinfo("Success", "🗑️ Disbursement deleted successfully!")
                
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def open_disbursement_popup(self, mode="add", data=None):
        popup = tk.Toplevel(self, bg=self.bg)
        popup.withdraw()
        popup.title("Add Disbursement" if mode == "add" else "Edit Disbursement")
        # popup.geometry("400x420")
        popup.resizable(False, False)
        popup.transient(self)
        popup.grab_set()
        popup.focus_set()

        popup.grid_columnconfigure(0, weight=1, minsize=480)

        if mode == "add":
            header_title_text = "➕ Add Disbursement"
        else:
            header_title_text = "✏️ Edit Disbursement"

        header_bar = tk.Frame(popup, bg="#000066")
        header_bar.grid(row=0, column=0, sticky="ew")
        tk.Label(
            header_bar, text=header_title_text, bg="#000066", fg="white",
            font=("Segoe UI", 13, "bold")
        ).pack(side="left", padx=16, pady=10)

        body_frame = tk.Frame(popup, bg=self.bg)
        body_frame.grid(row=1, column=0, sticky="nsew", padx=16, pady=(12, 0))
        body_frame.grid_columnconfigure(0, weight=1, uniform="field_columns")
        body_frame.grid_columnconfigure(1, weight=1, uniform="field_columns")

        field_border_color = "#bbbbbb"
        field_label_font = ("Segoe UI", 9, "bold")
        field_input_font = ("Segoe UI", 10)

        error_label = tk.Label(body_frame, text="", fg="red", bg=self.bg, justify="left", wraplength=440)
        error_label.grid(row=0, column=0, columnspan=2, sticky="w", padx=4)

        date_card = tk.Frame(body_frame, bg=self.bg)
        date_card.grid(row=1, column=0, sticky="ew", padx=4, pady=4)
        tk.Label(date_card, text="📅 Date", bg=self.bg, fg=self.fg, font=field_label_font, anchor="w").pack(fill="x")
        date_entry = DateEntry(date_card, width=12, date_pattern="yyyy-mm-dd",
                               background=self.entry_bg, foreground=self.entry_fg, bordercolor=self.bg)
        date_entry.pack(fill="x", ipady=2)
        date_entry.focus_set()

        dv_card = tk.Frame(body_frame, bg=self.bg)
        dv_card.grid(row=1, column=1, sticky="ew", padx=4, pady=4)
        tk.Label(dv_card, text="📄 DV No.", bg=self.bg, fg=self.fg, font=field_label_font, anchor="w").pack(fill="x")
        dv_entry = tk.Entry(
            dv_card, width=1, bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg,
            relief="flat", highlightthickness=1, highlightbackground=field_border_color,
            highlightcolor="#039B4A", font=field_input_font
        )
        dv_entry.pack(fill="x", ipady=3)
        dv_entry.insert(0, "")

        particulars_card = tk.Frame(body_frame, bg=self.bg)
        particulars_card.grid(row=2, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        tk.Label(particulars_card, text="📋 Particulars", bg=self.bg, fg=self.fg, font=field_label_font, anchor="w").pack(fill="x")
        particulars_text = tk.Text(
            particulars_card, width=1, height=3, wrap="word",
            bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg,
            relief="flat", highlightthickness=1, highlightbackground=field_border_color,
            highlightcolor="#039B4A", font=field_input_font
        )
        particulars_text.pack(fill="x")

        particulars_counter = tk.Label(particulars_card, text="0/500", fg="gray", bg=self.bg, font=("Segoe UI", 9), anchor="e")
        particulars_counter.pack(fill="x")
        def update_particulars_counter(*_):
            count = len(particulars_text.get("1.0", "end-1c"))
            particulars_counter.config(text=f"{count}/500")
            particulars_counter.config(fg="red" if count > 500 else "gray")
        particulars_text.bind("<KeyRelease>", update_particulars_counter)

        amount_card = tk.Frame(body_frame, bg=self.bg)
        amount_card.grid(row=3, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        tk.Label(amount_card, text="💵 Amount *", bg=self.bg, fg=self.fg, font=field_label_font, anchor="w").pack(fill="x")
        amount_entry = tk.Entry(
            amount_card, width=1, bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg,
            relief="flat", highlightthickness=1, highlightbackground=field_border_color,
            highlightcolor="#039B4A", font=field_input_font
        )
        amount_entry.pack(fill="x", ipady=3)
        amount_entry.insert(0, "")

        remarks_card = tk.Frame(body_frame, bg=self.bg)
        remarks_card.grid(row=4, column=0, columnspan=2, sticky="ew", padx=4, pady=4)
        tk.Label(remarks_card, text="📝 Remarks", bg=self.bg, fg=self.fg, font=field_label_font, anchor="w").pack(fill="x")
        remarks_text = tk.Text(
            remarks_card, width=1, height=3, wrap="word",
            bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg,
            relief="flat", highlightthickness=1, highlightbackground=field_border_color,
            highlightcolor="#039B4A", font=field_input_font
        )
        remarks_text.pack(fill="x")
        remarks_counter = tk.Label(remarks_card, text="0/200", fg="gray", bg=self.bg, font=("Segoe UI", 9), anchor="e")
        remarks_counter.pack(fill="x")
        def update_remarks_counter(*_):
            count = len(remarks_text.get("1.0", "end-1c"))
            remarks_counter.config(text=f"{count}/200")
            remarks_counter.config(fg="red" if count > 200 else "gray")
        remarks_text.bind("<KeyRelease>", update_remarks_counter)
        
        if data:
            date_entry.set_date(data[2])
            dv_entry.insert(0, data[3])
            particulars_text.insert("1.0", data[4])
            amount_entry.insert(0, data[5])
            remarks_text.insert("1.0", data[6])
            update_particulars_counter()
            update_remarks_counter()

        obligation_amount = 0
        if self.selected_obligation_id:
            for row in self.current_filtered:
                if row[0] == self.selected_obligation_id:
                    obligation_amount = row[11] if isinstance(row[11], (int, float)) else float(
                        str(row[11]).replace("₱", "").replace(",", "")
                    )
                    break

        def get_total_disbursed():
            total = 0.0
            try:
                total_conn = get_connection()
                total_cursor = total_conn.cursor()
                if mode == "edit" and data:
                    total_cursor.execute(
                        "SELECT SUM(amount) FROM disbursements WHERE obligation_id = ? AND id <> ?",
                        (self.selected_obligation_id, data[0])
                    )
                else:
                    total_cursor.execute(
                        "SELECT SUM(amount) FROM disbursements WHERE obligation_id = ?",
                        (self.selected_obligation_id,)
                    )
                total = float(total_cursor.fetchone()[0] or 0.0)
                total_cursor.close()
                total_conn.close()
            except Exception as total_error:
                print(f"Failed to compute total disbursed: {total_error}")
            return total

        def validate():
            amount_str = amount_entry.get().replace(",", "").replace("₱", "").strip()
            if not amount_str:
                return "Amount is required."
            try:
                amt = float(amount_str)
            except ValueError:
                return "Amount must be a valid number."

            if amt <= 0:
                return "Amount must be greater than zero."

            if len(particulars_text.get("1.0", "end-1c")) > 500:
                return "Particulars must be at most 500 characters."

            if len(remarks_text.get("1.0", "end-1c")) > 200:
                return "Remarks must be at most 200 characters."

            total_disbursed = get_total_disbursed()

            # Check if adding the new amount exceeds the obligation
            if round(total_disbursed + amt, 2) > round(obligation_amount, 2):
                available = obligation_amount - total_disbursed
                if mode == "edit" and data:
                    available = available - float(data[5] or 0)
                return f"Exceeds obligation.\nYou can only disburse up to ₱{max(available, 0):,.2f}"

            return ""

        def save():
            error = validate()
            if error:
                error_label.config(text=error)
                return
            try:
                values = (
                    date_entry.get_date(),
                    dv_entry.get().strip(),
                    particulars_text.get("1.0", "end-1c").strip(),
                    float(amount_entry.get().replace(",", "").replace("₱", "")),
                    remarks_text.get("1.0", "end-1c").strip(),
                    self.selected_obligation_id
                )
                conn = get_connection()
                cursor = conn.cursor()
                #orig
                # if mode == "add":
                #     cursor.execute(
                #         "INSERT INTO disbursements (date_created, dv_no, particulars, amount, remarks, obligation_id) VALUES (?, ?, ?, ?, ?, ?)",
                #         values
                #     )
                #     success_message = "✅ Disbursement added successfully!"
                # else:
                #     cursor.execute(
                #         "UPDATE disbursements SET date_created=?, dv_no=?, particulars=?, amount=?, remarks=?, obligation_id=? WHERE id=?",
                #         values + (data[0],)
                #     )
                #     success_message = "✅ Disbursement updated successfully!"
                # conn.commit()
                # conn.close()
                #orig
            

                #audit
                old_disbursement_values = {}
                if mode == "add":
                    cursor.execute(
                        "INSERT INTO disbursements (date_created, dv_no, particulars, amount, remarks, obligation_id) OUTPUT INSERTED.id VALUES (?, ?, ?, ?, ?, ?)",
                        values
                    )
                    new_disbursement_id = cursor.fetchone()[0]
                    success_message = "✅ Disbursement added successfully!"
                else:
                    cursor.execute(
                        "SELECT date_created, dv_no, particulars, amount, remarks FROM disbursements WHERE id=?",
                        (data[0],)
                    )
                    old_disbursement_row = cursor.fetchone()
                    if old_disbursement_row is not None:
                        old_disbursement_values["Date"] = str(old_disbursement_row[0] or "")
                        old_disbursement_values["DV No"] = str(old_disbursement_row[1] or "").strip()
                        old_disbursement_values["Particulars"] = str(old_disbursement_row[2] or "").strip()
                        old_disbursement_values["Amount"] = f"{Decimal(str(old_disbursement_row[3] or 0)):.2f}"
                        old_disbursement_values["Remarks"] = str(old_disbursement_row[4] or "").strip()
                    cursor.execute(
                        "UPDATE disbursements SET date_created=?, dv_no=?, particulars=?, amount=?, remarks=?, obligation_id=? WHERE id=?",
                        values + (data[0],)
                    )
                    success_message = "✅ Disbursement updated successfully!"
                conn.commit()

                new_disbursement_values = {
                    "Date": str(values[0] or ""),
                    "DV No": str(values[1] or "").strip(),
                    "Particulars": str(values[2] or "").strip(),
                    "Amount": f"{Decimal(str(values[3])):.2f}",
                    "Remarks": str(values[4] or "").strip(),
                }
                audit_detail_lines = []
                if mode == "add":
                    audit_action_name = "CREATE"
                    disbursement_record_id = str(new_disbursement_id)
                    for field_name, new_text in new_disbursement_values.items():
                        audit_detail_lines.append(f"{field_name}: '{new_text}'")
                    audit_details = "; ".join(audit_detail_lines)
                else:
                    audit_action_name = "UPDATE"
                    disbursement_record_id = str(data[0])
                    for field_name, new_text in new_disbursement_values.items():
                        old_text = old_disbursement_values.get(field_name, "")
                        if old_text != new_text:
                            audit_detail_lines.append(f"{field_name}: '{old_text}' -> '{new_text}'")
                    if len(audit_detail_lines) == 0:
                        audit_details = "No field changes"
                    else:
                        audit_details = "; ".join(audit_detail_lines)
                linked_ors_number = ""
                try:
                    cursor.execute("SELECT ors_burs_no FROM obligations WHERE id = ?", (self.selected_obligation_id,))
                    linked_obligation_row = cursor.fetchone()
                    if linked_obligation_row is not None:
                        linked_ors_number = str(linked_obligation_row[0] or "").strip()
                except Exception as ors_lookup_error:
                    print("ORS LOOKUP ERROR:", ors_lookup_error)
                audit_details = f"Reference ORS Number: '{linked_ors_number}'; " + audit_details

                try:
                    log_audit_event(
                        conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        audit_action_name,
                        "Cashier and Accounting - Disbursement Table",
                        record_id=disbursement_record_id,
                        details=audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
                conn.close()
                #audit
                
                self.load_disbursements(self.selected_obligation_id)
                popup.destroy()
                messagebox.showinfo("Success", success_message)
            except Exception as e:
                messagebox.showerror("Error", str(e))

        def clear_fields():
            date_entry.set_date(datetime.date.today())
            dv_entry.delete(0, tk.END)
            particulars_text.delete("1.0", tk.END)
            amount_entry.delete(0, tk.END)
            remarks_text.delete("1.0", tk.END)
            update_particulars_counter()
            update_remarks_counter()
            error_label.config(text="")

        btn_frame = tk.Frame(popup, bg=self.bg)
        if self.dark_mode:
            footer_bar_color = "#1f2d3a"
        else:
            footer_bar_color = "#dfe3e8"

        footer_bar = tk.Frame(popup, bg=footer_bar_color)
        footer_bar.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        btn_frame.destroy()
        btn_frame = tk.Frame(footer_bar, bg=footer_bar_color)
        btn_frame.pack(side="right", padx=16, pady=12)

        footer_button_width = 11
        footer_button_font = ("Segoe UI", 10, "bold")
        footer_button_vertical_padding = 2

        tk.Button(btn_frame, text="💾 Save", command=save, width=footer_button_width, bg="#16A34A", fg="white", activebackground="#15803D", activeforeground="white", relief="flat", font=footer_button_font, pady=footer_button_vertical_padding, cursor="hand2").pack(side="right", padx=(10, 0))
        if mode == "add":
            tk.Button(btn_frame, text="🧹 Clear", command=clear_fields, width=footer_button_width, bg="#2563EB", fg="white", activebackground="#1D4ED8", activeforeground="white", relief="flat", font=footer_button_font, pady=footer_button_vertical_padding, cursor="hand2").pack(side="right", padx=(10, 0))
        tk.Button(btn_frame, text="❌ Cancel", command=popup.destroy, width=footer_button_width, bg="#dc2626", fg="white", activebackground="#b91c1c", activeforeground="white", relief="flat", font=footer_button_font, pady=footer_button_vertical_padding, cursor="hand2").pack(side="right")

        popup.update_idletasks()
        w = popup.winfo_reqwidth()
        h = popup.winfo_reqheight()
        ws = popup.winfo_screenwidth()
        hs = popup.winfo_screenheight()
        x = max(0, (ws // 2) - (w // 2))
        y = max(0, (hs // 2) - (h // 2))
        popup.geometry(f"{w}x{h}+{x}+{y}")

        popup.deiconify()
        dv_entry.bind("<Return>", lambda e: save())
        amount_entry.bind("<Return>", lambda e: save())
        popup.bind("<Escape>", lambda e: popup.destroy())

        dv_entry.focus_set()
        
    def import_disbursements(self):
        file_path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
        if not file_path:
            return
        try:
            with open(file_path, newline='', encoding='utf-8-sig') as csvfile:
                reader = csv.DictReader(csvfile)
                rows = [
                    (
                        datetime.datetime.strptime(row['date_created'], "%Y-%m-%d"),
                        row['dv_no'],
                        row['particulars'],
                        float(row['amount'].replace("₱", "").replace(",", "")),
                        row['remarks'],
                        self.selected_obligation_id
                    )
                    for row in reader
                ]

            conn = get_connection()
            cursor = conn.cursor()
            cursor.executemany(
                "INSERT INTO disbursements (date_created, dv_no, particulars, amount, remarks, obligation_id) VALUES (?, ?, ?, ?, ?, ?)",
                rows
            )
            conn.commit()
            conn.close()
            self.load_disbursements(self.selected_obligation_id)
        except Exception as e:
            messagebox.showerror("Import Error", str(e))

    def export_disbursements(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files", "*.csv")])
        if not file_path:
            return
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT date_created, dv_no, particulars, amount, remarks FROM disbursements WHERE obligation_id = ?",
                self.selected_obligation_id
            )
            rows = cursor.fetchall()
            conn.close()

            with open(file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(["date_created", "dv_no", "particulars", "amount", "remarks"])
                for row in rows:
                    date_str = row[0].strftime("%Y-%m-%d") if isinstance(row[0], datetime.date) else row[0]
                    amount = f"{row[3]:,.2f}" if isinstance(row[3], (int, float)) else row[3]
                    writer.writerow([date_str, row[1], row[2], amount, row[4]])
            messagebox.showinfo("Export Successful", "Disbursements exported successfully!")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    root.title("Disbursement Manager Interface")
    root.state('zoomed')
    root.resizable(False, False)
    conn = get_connection()
    frame = DisbursementManager(root, conn, dark_mode=True)
    frame.pack(fill="both", expand=True)
    root.mainloop()