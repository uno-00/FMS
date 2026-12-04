import os
import sys
import configparser
from collections import OrderedDict
from datetime import datetime, timedelta

import pyodbc
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry
import socket
import pandas as pd
from tkinter import filedialog, messagebox

import configparser
import os
import pyodbc
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import A3, A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, KeepTogether
)

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
import session
from reportlab.pdfgen import canvas
from audit_log import log_audit_event


#EARMARKED PR MONITORING PAGE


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
#         "Encrypt=no;"
#         "Connection Timeout=5;"
#     )

#     return pyodbc.connect(conn_str)



class NumberedCanvas(canvas.Canvas):
    def __init__(self, *arg, **kwargs):
        canvas.Canvas.__init__(self, *arg, **kwargs)
        self.page_states = []
    
    def showPage(self):
        current_page_state = dict(self.__dict__)
        self.page_states.append(current_page_state)
        self._startPage()
        
    def save(self):
        total_pages = len(self.page_states)
        for page_state in self.page_states:
            self.__dict__.update(page_state)
            self.draw_page_number(total_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)
        
    def draw_page_number(self, total_pages):
        current_page_number = self._pageNumber
        page_label = f"Page {current_page_number} of {total_pages}"
        
        self.setFont("Helvetica", 8)
        self.drawRightString(self._pagesize[0] - 15, 15, page_label)

def apply_zebra_style(treeview, dark_mode=False):
    if dark_mode:
        treeview.tag_configure("evenrow", background="#324c64", foreground="white")
        treeview.tag_configure("oddrow", background="#2b3e50", foreground="white")
    else:
        treeview.tag_configure("evenrow", background="#f0f4fc")
        treeview.tag_configure("oddrow", background="#ffffff")

def insert_rows(tree, rows):
    tree.delete(*tree.get_children())
    for i, row in enumerate(rows):
        tag = "evenrow" if i % 2 == 0 else "oddrow"
        iid = str(row[0]) if len(row) > 0 else ""
        tree.insert("", "end", iid=iid, values=row[1:], tags=(tag,))

class EarmarkObligationLinkForm(tk.Frame):
    def __init__(self, parent, dark_mode=False, connection=None):
        super().__init__(parent)
        self.connection = connection if connection is not None else get_connection()
        self.dark_mode = dark_mode
        self.pack(fill="both", expand=True, padx=10, pady=10)

        self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
        self.fg = "#ecf0f1" if dark_mode else "#2c3e50"

        # ---- Main Scrollable Canvas ----
        self.canvas = tk.Canvas(self, borderwidth=0, highlightthickness=0)    
        # style = ttk.Style()

        # style.configure(
        #     "Vertical.TScrollbar",
        #     troughcolor="lightgray",
        #     background="red",
        #     arrowcolor="black"
        # )
        
        vscrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vscrollbar.set)

        # Use grid so they expand properly
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        vscrollbar.grid(row=0, column=1, sticky="ns")

        # Frame inside canvas
        self.inner_frame = ttk.Frame(self.canvas)

        # Keep scrollregion updated
        self.inner_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        # Create window inside canvas
        self.canvas_window = self.canvas.create_window((0, 0), window=self.inner_frame, anchor="nw")

        # Bind canvas resize → stretch inner frame
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width)
        )

        self.canvas.bind("<Enter>", self._enable_canvas_scroll)
        self.canvas.bind("<Leave>", self._disable_canvas_scroll)

        # ---- Widgets go inside inner_frame ----
        self.earmark_current_page = 0 
        self.earmark_overlays = 0 
        self.date_filter_active = True
        
        
        
        self._setup_styles()
        self.create_widgets(self.inner_frame)
        self.load_filter_values()
        self.load_earmarks()
        
    

    def clear_earmark_overlays(self):
        if not isinstance(self.earmark_overlays, list):
            self.earmark_overlays = []

        for widget in self.earmark_overlays:
            widget.destroy()

        self.earmark_overlays.clear()
        
        
    def color_status_display(self):
        self.clear_earmark_overlays()
        self.update_idletasks()

        for item in self.earmark_tree.get_children():

            if int(item) not in self.earmark_data:
                continue

            status = self.earmark_data[int(item)]["status"]

            bbox = self.earmark_tree.bbox(item, "#13")

            if not bbox:
                continue

            x, y, width, height = bbox

            colors = {
                      "On-going": "#facc15", 
                      "Closed": "#22c55e",
                      "Cancelled": "#ef4444"
                      }

            bg = colors.get(status, "#f4f4f5")

            lbl = tk.Label(self.earmark_tree, text=status, bg=bg, fg="black", font=("Segoe UI", 10, "bold"),bd=0)

            lbl.place(x=x + 2, y=y + 1, width=width - 4, height=height - 2)

            self.earmark_overlays.append(lbl)
            
    def _on_earmark_tree_configure(self, event=None):
        if hasattr(self, "_earmark_configure_after_id") and self._earmark_configure_after_id:
            self.after_cancel(self._earmark_configure_after_id)
        self._earmark_configure_after_id = self.after(50, self.color_status_display)
            
    def _enable_canvas_scroll(self, event=None):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _disable_canvas_scroll(self, event=None):
        self.canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        if not hasattr(self, "canvas"):
            return
        try:
            if self.canvas.winfo_exists():
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except tk.TclError:
            pass

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("default")

        if self.dark_mode:
            bg_color = "#2b3e50"
            fg_color = "#f0f4fc"
            entry_bg = "#3e5870"
            tree_bg = "#2b3e50"
            selected_bg = "#5a7da0"
            border_color = "#6b8ab6"
            heading_bg = "#3d5870"
        else:
            bg_color = "#f0f4fc"
            fg_color = "#000000"
            entry_bg = "#ffffff"
            tree_bg = "#ffffff"
            selected_bg = "#3399ff"
            border_color = "#cccccc"
            heading_bg = "#e1e4f0"

        self.configure(bg=bg_color)
        style.configure("TFrame", background=bg_color)
        style.configure("TLabel", background=bg_color, foreground=fg_color, font=("Segoe UI", 10))
        style.configure("TButton", background=bg_color, foreground=fg_color, font=("Segoe UI", 10))
        style.configure("TCombobox",
                        fieldbackground=entry_bg,
                        background=entry_bg,
                        foreground=fg_color,
                        font=("Segoe UI", 10))
        style.configure("TEntry",
                        fieldbackground=entry_bg,
                        background=entry_bg,
                        foreground=fg_color,
                        font=("Segoe UI", 10))
        style.configure("Treeview",
                        background=tree_bg,
                        foreground=fg_color,
                        fieldbackground=tree_bg,
                        bordercolor=border_color,
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading",
                        background=heading_bg,
                        foreground=fg_color,
                        font=("Segoe UI", 10, "bold"))
        style.map("Treeview",
                  background=[('selected', selected_bg)],
                  foreground=[('selected', '#ffffff')])
        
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

    def create_widgets(self, parent):
        filter_frame = ttk.Frame(parent)
        filter_frame.pack(fill="x", pady=(10, 5), padx=10, anchor="w")
        
        label_font = ("Calibri", 12, "bold")


        # Comboboxes
        #ttk.Label(filter_frame, text="Year:", font=label_font).pack(side="left", padx=5)
        self.year_var = tk.StringVar()
        self.year_cb = ttk.Combobox(filter_frame, textvariable=self.year_var, state="readonly", width=6)
        #self.year_cb.pack(side="left", padx=5)
        
        current_year = datetime.now().year
        
        ttk.Label(filter_frame, text="From:", font=label_font).pack(side="left", padx=5)
        self.date_from_entry = DateEntry(
            filter_frame, 
            width=20, 
            date_pattern="yyyy-mm-dd",
            background="#185FA5",
            foreground="white", 
            borderwidth=2, 
            year=current_year, 
            month=1, 
            day=1
        )
        self.date_from_entry.pack(side="left", padx=5)
        
        ttk.Label(filter_frame, text="To:", font=label_font).pack(side="left", padx=5)
        self.date_to_entry = DateEntry(
            filter_frame, width=20, date_pattern="yyyy-mm-dd",
            background="#185FA5", foreground="white", borderwidth=2
        )
        self.date_to_entry.pack(side="left", padx=5)
        
        self.apply_date_btn = ctk.CTkButton(
            filter_frame,
            text="Apply",
            command=self.apply_date_filter,
            fg_color="#185FA5",
            hover_color="#134876",
            text_color="white",
            font=("Segoe UI", 11),
            width=50, 
            corner_radius=3
        )
        self.apply_date_btn.pack(side="left", padx=(0, 10))

        ttk.Label(filter_frame, text="Division:", font=label_font).pack(side="left")
        self.division_var = tk.StringVar()
        self.division_cb = ttk.Combobox(filter_frame, textvariable=self.division_var, state="readonly", width=30)
        self.division_cb.pack(side="left", padx=5)
        
        
        ttk.Label(filter_frame, text="Funding Source:", font=label_font).pack(side="left", padx=5)
        self.funding_var = tk.StringVar()
        self.funding_cb = ttk.Combobox(filter_frame, textvariable=self.funding_var, state="readonly", width=25)
        self.funding_cb.pack(side="left", padx=5)


        row2 = ttk.Frame(parent)
        row2.pack(fill="x", pady=(5,5), padx=10, anchor="w")
    

        ttk.Label(row2, text="Search:", font=label_font).pack(side="left", padx=(0, 5))

        self.flex_value_entry = ctk.CTkEntry(
            row2,
            width=500,
            height=25,
            corner_radius=5,
            placeholder_text="🔍 Search UACS Code/Description, Requisitionist, Particulars, Earmark, Project, UACS Code/Description...",
            placeholder_text_color="#8a8a8a",
            font=("Calibri", 12, "bold"),
            fg_color="white",
            border_color="black",
            border_width=2,
            text_color="#000000"
        )
        self.flex_value_entry.pack(side="left", padx=(0, 15))

        
        self.flex_value_entry.bind("<FocusIn>", lambda e: self.flex_value_entry.configure(border_color="#0d3d73", border_width=2))
        self.flex_value_entry.bind("<FocusOut>", lambda e: self.flex_value_entry.configure(border_color="black", border_width=2))
        self.flex_value_entry.bind("<KeyRelease>", self._on_flex_filter_change)
        
        #new add
        self.sort_label = ttk.Label(row2, text="Sort By Amount:", font=label_font)
        
        self.sort_var = tk.StringVar()
        self.sort_cb = ttk.Combobox(
            row2,
            textvariable=self.sort_var,
            values=["Default", "Highest to Lowest", "Lowest to Highest"],
            state="readonly",
            width=16
        )
        self.sort_cb.current(0)
        self.sort_cb.bind("<<ComboboxSelected>>", lambda e: self.on_filter_change())
        
        if session.user_role == "Client User":
            pass
        else:
            self.sort_label.pack(side="left", padx=(0,5))
            self.sort_cb.pack(side="left", padx=(0,5))
        
        ttk.Label(row2, text="Allotment Class:", font=label_font).pack(side="left", padx=5)
        self.allotment_class_var = tk.StringVar()
        self.allotment_class_cb = ttk.Combobox(row2, textvariable=self.allotment_class_var, values=["All", "PS", "MOOE", "CO"], state="readonly", width=15)
        self.allotment_class_cb.pack(side="left", padx=5)
        self.allotment_class_cb.current(0)

        ttk.Label(row2, text="Status:", font=label_font).pack(side="left", padx=5)
        self.status_var = tk.StringVar()
        self.status_cb = ttk.Combobox(row2, textvariable=self.status_var, state="readonly", width=15)
        self.status_cb.pack(side="left", padx=7)
        
    
        
        # Bind with debounce (short delay)
        self._flex_filter_after_id = None


        # Bind comboboxes to filter change
        self.date_from_entry.bind("<<DateEntrySelected>>", self._on_date_filter_change)
        self.date_to_entry.bind("<<DateEntrySelected>>", self._on_date_filter_change)
        self.date_from_entry.bind("<FocusOut>", self._on_date_filter_change)
        self.date_to_entry.bind("<FocusOut>", self._on_date_filter_change)
        self.date_from_entry.bind("<Return>", self._on_date_filter_change)
        self.date_to_entry.bind("<Return>", self._on_date_filter_change)
        self.year_cb.bind("<<ComboboxSelected>>", lambda e: self.on_filter_change())
        self.division_cb.bind("<<ComboboxSelected>>", lambda e: self.on_filter_change())
        self.funding_cb.bind("<<ComboboxSelected>>", lambda e: self.on_filter_change())
        self.status_cb.bind("<<ComboboxSelected>>", lambda e: self.on_filter_change())
        self.allotment_class_cb.bind("<<ComboboxSelected>>", lambda e: self.on_filter_change())

        #ttk.Button(filter_frame, text="Export Excel", command=self.export_displayed_earmarks_to_excel).grid(row=1, column=6, padx=5)

        # # Buttons
        # if session.user_role != "Client User":
        #     self.compute_btn = ttk.Button(
        #         filter_frame, text="Compute Savings", command=self.compute_savings_report
        #     )
        #     self.compute_btn.grid(row=1, column=5, padx=10, sticky="e") 
        
        # row3 - ttk.Frame(parent)
        # row3.pack(fill="x", pady=(5,10), padx=10, anchor="w")
        
        action_frame = ttk.Frame(parent)
        action_frame.pack(fill="x", padx=10, pady=(0, 10), anchor="w")

        if session.user_role != "Client User":
            self.compute_btn = ctk.CTkButton(action_frame, text="Compute Savings", command=self.compute_savings_report, fg_color="#185FA5", hover_color="#134876", text_color="white", font=("Segoe UI", 12), corner_radius=6)
            self.compute_btn.pack(side="left", padx=(0, 10))

        ctk.CTkButton(action_frame, text="Export Excel", command=self.export_displayed_earmarks_to_excel, fg_color="#1D9E75", hover_color="#167A5C", text_color="white", font=("Segoe UI", 12), corner_radius=6).pack(side="left", padx=5)

        self.generate_report_btn = ctk.CTkButton(action_frame, text="Generate Report", command=self.generate_en_obligation_report, fg_color="#8E44AD", hover_color="#6C3483", text_color="white", font=("Segoe UI", 12), corner_radius=6)
        self.generate_report_btn.pack(side="left", padx=5)
        
        self.aging_btn = ctk.CTkButton(action_frame, text="Overdue Earmarks", command=self.show_aging_earmarks_report, fg_color = "#D97706", hover_color = "#B45386", text_color = "white", font=("Segoe UI", 12), corner_radius=6)
        self.aging_btn.pack(side="left", padx=5)
        

        earmark_frame = ttk.Frame(parent)
        earmark_frame.pack(fill="both", expand=True, pady=(10,5))

        ttk.Label(earmark_frame, text="Earmarks Table", font=("Helvetica", 18, "bold")).pack(anchor="center", padx=5, pady=(0,5))

        table_container = ttk.Frame(earmark_frame)
        table_container.pack(fill="both", expand=True)
        
        style = ttk.Style()
        
        style.configure("earmark_table.Treeview", font=("Calibri", 13), rowheight=33)
        style.configure("earmark_table.Treeview.Heading", background="#000066", foreground="white", font=("Calibri", 15, "bold"), padding=(0,5))

        self.earmark_tree = ttk.Treeview(
            table_container,
            columns=("division_office", "funding_source", "project_description",
                     "uacs_code", "uacs_description", "allotment_amount",
                     "date_created", "earmark_no", "requisitionist", "particulars",
                     "amount", "remarks", "status"),
            show="headings",
            height=12,
            style="earmark_table.Treeview"
        )
        self.earmark_tree.bind("<<TreeviewSelect>>", self._on_earmark_select)
        self.earmark_tree.bind("<Double-1>", self.show_earmark_details)
        self.earmark_tree.bind("<Configure>", self._on_earmark_tree_configure)
        self.earmark_tree.bind("<B1-Motion>", self._on_earmark_tree_configure)
        self.earmark_tree.bind("<ButtonRelease-1>", self._on_earmark_tree_configure)
        self._attach_cell_tooltip(self.earmark_tree, ["requisitionist", "particulars"])

        self.earmark_vscroll = ttk.Scrollbar(table_container, orient="vertical", command=self.earmark_tree.yview)
        self.earmark_hscroll = ttk.Scrollbar(table_container, orient="horizontal", command=self.earmark_tree.xview)
        self.earmark_tree.configure(yscrollcommand=self.earmark_vscroll.set, xscrollcommand=self.earmark_hscroll.set)

        self.earmark_tree.grid(row=0, column=0, sticky="nsew")
        self.earmark_vscroll.grid(row=0, column=1, sticky="ns")
        self.earmark_hscroll.grid(row=1, column=0, sticky="ew")

        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)

        headers = {
            "division_office": "Division",
            "funding_source": "Funding Source",
            "project_description": "Project",
            "uacs_code": "UACS Code",
            "uacs_description": "UACS Description",
            "allotment_amount": "Allotment",
            "date_created": "Date Created",
            "earmark_no": "Earmark No",
            "requisitionist": "Requisitionist",
            "particulars": "Particulars",
            "amount": "Amount",
            "remarks": "Remarks",
            "status": "Status"
        }
        for col, heading in headers.items():
            self.earmark_tree.heading(col, text=heading)
            if col in ("allotment_amount", "amount"):
                self.earmark_tree.column(col, anchor="e", width=100)
            elif col == "status":
                self.earmark_tree.column(col, anchor="center", width=90)
            elif col == "remarks":
                self.earmark_tree.column(col, anchor="center", width=50)
            else:
                self.earmark_tree.column(col, anchor="w", width=90)

        apply_zebra_style(self.earmark_tree, self.dark_mode)

        obligation_frame = ttk.Frame(parent)
        obligation_frame.pack(fill="both", expand=True, pady=(10,5))

        ttk.Label(obligation_frame, text="Obligations Table", font=("Helvetica", 18, "bold")).pack(anchor="center", padx=5, pady=(0,5))
        
        style = ttk.Style()
        
        style.configure("obligation.Treeview", font=("Calibri", 13), rowheight=33)
        style.configure("obligation.Treeview.Heading", background="#000066", foreground="white", font=("Calibri", 15, "bold"), padding=(0,5))

        self.obligation_tree = ttk.Treeview(obligation_frame, columns=(
            "date_created", "en_no", "ors_burs_no", "payee", "particulars", "amount", "remarks"
        ), show="headings", height=12, style="obligation.Treeview")

        self.obligation_scroll = ttk.Scrollbar(obligation_frame, orient="vertical", command=self.obligation_tree.yview)
        self.obligation_tree.configure(yscrollcommand=self.obligation_scroll.set)

        self.obligation_tree.pack(side="left", fill="both", expand=True)
        self.obligation_scroll.pack(side="left", fill="y")

        obligation_headers = {
            "date_created": "Date Created",
            "en_no": "EN No",
            "ors_burs_no": "ORS/BURS No",
            "payee": "Payee",
            "particulars": "Particulars",
            "amount": "Amount",
            "remarks": "Remarks"
        }
        for col, heading in obligation_headers.items():
            self.obligation_tree.heading(col, text=heading)
            if col == "amount":
                self.obligation_tree.column(col, anchor="e", width=120)
            else:
                self.obligation_tree.column(col, anchor="w", width=120)

        apply_zebra_style(self.obligation_tree, self.dark_mode)
        self.obligation_tree.bind("<Double-1>", self.show_obligation_details)

        footer_frame = ttk.Frame(self)
        footer_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(5,5))

        self.remaining_var = tk.StringVar(value="0.00")
        self.remaining_label = ttk.Label(footer_frame, textvariable=self.remaining_var, font=("Segoe UI", 11))
        self.remaining_label.pack(side="right", padx=(0, 10))
        ttk.Label(footer_frame, text="Remaining Balance: ₱", font=("Segoe UI", 13, "bold")).pack(side="right", padx=(10, 5))
        
        self.total_var = tk.StringVar(value="0.00")
        self.total_label = ttk.Label(footer_frame, textvariable=self.total_var, font=("Segoe UI", 11))
        self.total_label.pack(side="right", padx=(0, 10))
        ttk.Label(footer_frame, text="Total Earmarks: ₱", font=("Segoe UI", 13, "bold")).pack(side="right", padx=(10, 5))
        
        pagination_frame = tk.Frame(earmark_frame, bg=self.bg)
        pagination_frame.pack(fill='x', padx=10, pady=(0,10))
        
        pagination_frame.grid_columnconfigure(0, weight=1)
        
        #INFO
        self.earmark_record_info_var = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(pagination_frame, textvariable=self.earmark_record_info_var, font=("Segoe UI", 10, "bold"), bg=self.bg, fg="#000000").grid(row=0, column=0, sticky='w')
        
        #COntrols 
        right_frame = tk.Frame(pagination_frame, bg=self.bg)
        right_frame.grid(row=0, column=1, sticky='e')
        
        self.earmark_page_info_var = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.earmark_page_info_var, font=("Segoe UI", 10, "bold"), bg=self.bg, fg="#000000").pack(side="left", padx=3)
        
        self.earmark_prev_btn = tk.Button(right_frame, text="◀ Previous", command=self.earmark_prev_page, bg="#185FA5", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.earmark_prev_btn.pack(side="left", padx=3)
        self.earmark_next_btn = tk.Button(right_frame, text="Next ▶", command=self.earmark_next_page, bg="#185FA5", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.earmark_next_btn.pack(side="left", padx=3)

    def on_filter_change(self, event=None):
        try:
            self.load_earmarks()
            self.obligation_tree.delete(*self.obligation_tree.get_children())
            self.remaining_var.set("0.00")
        except Exception as e:
            messagebox.showerror("Filter Error", str(e))
            
    def _on_date_filter_change(self, event=None):
        self.date_filter_active = True
        self.after(50, self.on_filter_change)
        
    def apply_date_filter(self):
        self.date_filter_active = True
        self.on_filter_change()
        
    
    def days_bucket(self, days_overdue):
        if days_overdue < 14:
            return "1 Week"
        elif days_overdue < 21:
            return "2 Weeks"
        elif days_overdue < 30:
            return "3 Weeks"
        elif days_overdue < 60:
            return "1 Month"
        elif days_overdue < 90:
            return "2 Months"
        else:
            return "3+ Months"
        
        
    #OVERDUE EARMARKS
    def show_aging_earmarks_report(self):
        try:
            overdue_earmarks = self.fetch_overdue_earmarks()
            if not overdue_earmarks:
                CTkMessagebox(
                title="No data",
                message="No overdue earmarks found",
                icon="info"
            )
                return
            self.show_overdue_earmarks_table(overdue_earmarks)
        except Exception as error:
            CTkMessagebox(title="Overdue Earmarks Error", message=str(error), icon="cancel")
            
    def fetch_overdue_earmarks(self):
        database_cursor = self.connection.cursor()

        overdue_threshold_days = 7
        current_year = datetime.now().year
        overdue_cutoff_date = datetime.now() - timedelta(days=overdue_threshold_days)

        if session.user_role == "Client User":
            overdue_earmarks_query = """
                SELECT
                    e.earmark_no,
                    e.allotment_id,
                    a.division_office,
                    a.funding_source,
                    a.project_description,
                    a.uacs_code,
                    e.particulars,
                    e.amount,
                    e.date_created,
                    DATEDIFF(DAY, e.date_created, GETDATE()) AS days_overdue,
                    ISNULL(ob.total_obligated, 0) AS obligated_amount,
                    e.amount - ISNULL(ob.total_obligated, 0) AS balance
                FROM dbo.earmarks e
                LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
                OUTER APPLY (
                    SELECT SUM(o.amount) AS total_obligated
                    FROM dbo.obligations o
                    WHERE o.allotment_id = e.allotment_id AND o.en_no = e.earmark_no
                ) ob
                WHERE e.status = 'On-going'
                    AND YEAR(e.date_created) = ?
                    AND e.date_created <= ?
                    AND a.division_office = ?
                ORDER BY e.date_created ASC
            """
            query_parameters = [current_year, overdue_cutoff_date, session.user_office]

        else:
            overdue_earmarks_query = """
                SELECT
                    e.earmark_no,
                    e.allotment_id,
                    a.division_office,
                    a.funding_source,
                    a.project_description,
                    a.uacs_code,
                    e.particulars,
                    e.amount,
                    e.date_created,
                    DATEDIFF(DAY, e.date_created, GETDATE()) AS days_overdue,
                    ISNULL(ob.total_obligated, 0) AS obligated_amount,
                    e.amount - ISNULL(ob.total_obligated, 0) AS balance
                FROM dbo.earmarks e
                LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
                OUTER APPLY (
                    SELECT SUM(o.amount) AS total_obligated
                    FROM dbo.obligations o
                    WHERE o.allotment_id = e.allotment_id AND o.en_no = e.earmark_no
                ) ob
                WHERE e.status = 'On-going'
                    AND YEAR(e.date_created) = ?
                    AND e.date_created <= ?
                ORDER BY e.date_created ASC
            """
            query_parameters = [current_year, overdue_cutoff_date]

        database_cursor.execute(overdue_earmarks_query, query_parameters)
        return database_cursor.fetchall()
    
    
    
    def on_overdue_search_change(self, event=None):
        if hasattr(self, "_overdue_search_after_id") and self._overdue_search_after_id:
            self.after_cancel(self._overdue_search_after_id)
        self._overdue_search_after_id = self.after(300, self.filter_overdue_earmarks)

    def filter_overdue_earmarks(self):
        query = self.overdue_search_entry.get().strip().lower()
        aging_filter = self.overdue_aging_filter_var.get() if hasattr(self, "overdue_aging_filter_var") else "All"

        filtered = []
        for earmark_row in self.overdue_earmarks_data:
            (earmark_no, allotment_id, division, funding_source, project_description, uacs_code,
            particulars, amount, date_created, days_overdue,
            obligated_amount, balance) = earmark_row

            if query:
                searchable = " ".join([
                    str(earmark_no or ""),
                    str(division or ""),
                    str(funding_source or ""),
                    str(project_description or ""),
                    str(uacs_code or ""),
                    str(particulars or ""),
                    str(amount or ""),
                    str(date_created or "")
                ]).lower()

                if query not in searchable:
                    continue

            if aging_filter == "30 days or less" and not (days_overdue <= 30):
                continue
            elif aging_filter == "More than 1 month but less than 2 months" and not (30 < days_overdue < 60):
                continue
            elif aging_filter == "2 months or more" and not (days_overdue >= 60):
                continue

            filtered.append(earmark_row)

        self.overdue_filtered_data = filtered
        self.populate_overdue_tree(filtered)
        self.overdue_count_var.set(str(len(filtered)) + " record(s) found")

    def populate_overdue_tree(self, data):
        self.overdue_tree.delete(*self.overdue_tree.get_children())

        row_index = 0
        for earmark_row in data:
            (earmark_no, allotment_id, division, funding_source, project_description, uacs_code,
            particulars, amount, date_created, days_overdue,
            obligated_amount, balance) = earmark_row
            
            en_with_obligated = float(obligated_amount or 0) > 0

            if en_with_obligated:
                row_tag = "obligated"
            elif days_overdue >= 60:
                row_tag = "critical"
            elif days_overdue >= 30:
                row_tag = "warning"
            else:
                row_tag = "evenrow" if row_index % 2 == 0 else "oddrow"

            self.overdue_tree.insert("", "end", values=(
                date_created,
                earmark_no,
                division,
                funding_source,
                project_description,
                uacs_code,
                particulars,
                "₱" + format(float(amount or 0), ",.2f"),
                "₱" + format(float(obligated_amount or 0), ",.2f"),
                "₱" + format(float(balance or 0), ",.2f"),
                self.days_bucket(days_overdue)
            ), tags=(row_tag,))

            row_index += 1
            
    def compute_overdue_summary(self, data):
        no_obligation = 0
        with_obligation = 0
        total_amount = 0
        total_obligation = 0
        total_balance = 0

        for row in data:
            amount = row[7] 
            obligated = row[10]
            balance = row[11]

            if amount:
                total_amount += float(amount)

            if obligated:
                obligated_value = float(obligated)
            else:
                obligated_value = 0

            if obligated_value == 0:
                no_obligation += 1
            else:
                with_obligation += 1

            total_obligation += obligated_value

            if balance:
                total_balance += float(balance)

        return {
            "no_obligation": no_obligation,
            "with_obligation": with_obligation,
            "total_amount": total_amount,
            "total_obligation": total_obligation,
            "total_balance": total_balance,
        }
    
    def show_overdue_summary_popup(self):
        data = getattr(self, "overdue_filtered_data", self.overdue_earmarks_data)
        summary = self.compute_overdue_summary(data)
        
        popup = ctk.CTkToplevel(self)
        popup.title("Overdue Earmarks Summary")
        popup.transient(self)

        popup_width = 520
        popup_height = 420
        self.center_popup_on_parent(popup, popup_width, popup_height)
        popup.resizable(False, False)
        popup.lift()
        popup.focus_force()
        popup.grab_set()

        header_frame = ctk.CTkFrame(popup, fg_color="#8B0000", corner_radius=0, height=60)
        header_frame.pack(fill="x", side="top")
        header_frame.pack_propagate(False)

        ctk.CTkLabel(
            header_frame, text="⚠ Overdue Summary",
            font=("Segoe UI", 16, "bold"), text_color="white"
        ).pack(side="left", padx=20)

        body_frame = ctk.CTkFrame(popup, fg_color="transparent")
        body_frame.pack(fill="both", expand=True, padx=15, pady=15)
        body_frame.grid_columnconfigure((0, 1, 2), weight=1)

        cards = [
            ("No Obligation Yet", str(summary["no_obligation"]), "#ef4444"),
            ("With Obligation", str(summary["with_obligation"]), "#f97316"),
            ("Total Amount", f"₱{summary['total_amount']:,.2f}", "#8B0000"),
            ("Total Obligation", f"₱{summary['total_obligation']:,.2f}", "#22c55e"),
            ("Total Balance", f"₱{summary['total_balance']:,.2f}", "#185FA5"),
        ]
        
        current_row = 0
        current_col = 0

        for label_text, value_text, color in cards:
            card = ctk.CTkFrame(body_frame, fg_color=color, corner_radius=8)
            card.grid(row=current_row, column=current_col, padx=6, pady=6, sticky="nsew")
            ctk.CTkLabel(card, text=value_text, font=("Segoe UI", 16, "bold"), text_color="white").pack(padx=8, pady=(12, 0))
            ctk.CTkLabel(card, text=label_text, font=("Segoe UI", 10), text_color="white", wraplength=100, justify="center").pack(padx=8, pady=(4, 12))

            current_col += 1
            if current_col >= 3:
                current_col = 0
                current_row += 1

        footer_frame = ctk.CTkFrame(popup, fg_color="transparent", height=50)
        footer_frame.pack(fill="x", side="bottom", padx=15, pady=(0, 15))

        ctk.CTkButton(
            footer_frame, text="Close", command=popup.destroy,
            fg_color="#8B0000", hover_color="#6B0000", text_color="white",
            font=("Segoe UI", 12, "bold"), corner_radius=6, width=120
        ).pack(side="right")
    
    def show_overdue_earmarks_table(self, overdue_earmarks):
        popup_window = ctk.CTkToplevel(self)
        popup_window.title("Overdue Earmarks Form")
        popup_window.transient(self)

        popup_width = 1200
        popup_height = 600
        self.center_popup_on_parent(popup_window, popup_width, popup_height)

        popup_window.lift()
        popup_window.focus_force()

        header_frame = ctk.CTkFrame(popup_window, fg_color="#8B0000", corner_radius=0, height=70)
        header_frame.pack(fill="x", side="top")
        header_frame.pack_propagate(False)

        ctk.CTkLabel(header_frame, text="⚠ Earmark Aging", font=("Segoe UI", 20, "bold"), text_color="white").pack(side="left", padx=20)

        total_overdue_count = len(overdue_earmarks)
        
        needs_attention_count = 0
        for row in overdue_earmarks:
            obligated_value = float(row[9] or 0)
            if obligated_value <= 0:
                needs_attention_count += 1

        if session.user_role == "Client User" and needs_attention_count > 0:
                reminder_msg = CTkMessagebox(title="⚠ Reminder", message="You have pending earmarks that require your attention.", icon="warning")
                reminder_msg.get()
                
        self.overdue_count_var = tk.StringVar(value=str(total_overdue_count) + " record(s) found")
        ctk.CTkLabel(header_frame, textvariable=self.overdue_count_var, font=("Segoe UI", 13), text_color="#f0dede").pack(side="right", padx=20)

        main_container = ctk.CTkFrame(popup_window, corner_radius=0)
        main_container.pack(fill="both", expand=True, padx=15, pady=15)
        
        search_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        search_frame.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(search_frame, text="Search:", font=("Segoe UI", 12, "bold")).pack(side="left", padx=(0, 8))
        
        self.overdue_search_entry = ctk.CTkEntry(
            search_frame,
            width=600,
            placeholder_text="🔍 Search Earmark No, Division, Funding Source, Project, UACS Code, Particulars, Amount, Date..."
        )
        self.overdue_search_entry.pack(side="left")
        self.overdue_search_entry.bind("<KeyRelease>", self.on_overdue_search_change)
        
        
        #
        ctk.CTkLabel(search_frame, text="Aging:", font=("Segoe UI", 12, "bold")).pack(side="left", padx=(15, 8))

        self.overdue_aging_filter_var = tk.StringVar(value="All")
        self.overdue_aging_filter_cb = ctk.CTkComboBox(
            search_frame,
            variable=self.overdue_aging_filter_var,
            values=["All", "30 days or less", "More than 1 month but less than 2 months", "2 months or more"],
            state="readonly",
            width=280,
            command=lambda choice: self.filter_overdue_earmarks()
        )
        self.overdue_aging_filter_cb.pack(side="left")
        
        
        # export_button = ctk.CTkButton(
        #     search_frame,
        #     text="Export",
        #     fg_color="#2c2c2c",
        #     hover_color="#1a1a1a",
        #     text_color="white",
        #     font=("Segoe UI", 12, "bold"),
        #     corner_radius=6,
        #     width=120
        # )
        # export_button.pack(side="right", padx=(0,5))
        # export_button.configure(command=lambda: self.show_overdue_export_menu(export_button))

        # self.overdue_export_menu = tk.Menu(popup_window, tearoff=0)
        # self.overdue_export_menu.add_command(label="📄 Export as PDF", command=self.export_overdue_earmarks_to_pdf)
        # self.overdue_export_menu.add_command(label="📊 Export as Excel", command=self.export_overdue_earmarks_to_excel)
        
        if session.user_role != "Client User":
            export_button = ctk.CTkButton(
                search_frame,
                text="Export",
                fg_color="#2c2c2c",
                hover_color="#1a1a1a",
                text_color="white",
                font=("Segoe UI", 12, "bold"),
                corner_radius=6,
                width=120
            )
            export_button.pack(side="right", padx=(0,5))
            export_button.configure(command=lambda: self.show_overdue_export_menu(export_button))

            self.overdue_export_menu = tk.Menu(popup_window, tearoff=0)
            self.overdue_export_menu.add_command(label="📄 Export as PDF", command=self.export_overdue_earmarks_to_pdf)
            self.overdue_export_menu.add_command(label="📊 Export as Excel", command=self.export_overdue_earmarks_to_excel)
            
        if session.user_role == "Client User":
            summary_button = ctk.CTkButton(
                search_frame, 
                text="Generate Summary",
                fg_color="#2c2c2c",
                hover_color="#1a1a1a",
                text_color="white",
                font=("Segoe UI", 12, "bold"),
                corner_radius=6,
                width=120
            )
            summary_button.pack(side="right", padx=(0,5))
            summary_button.configure(command=self.show_overdue_summary_popup)

        # ---------- Legend ----------
        legend_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        legend_frame.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(legend_frame, text="Legend:", font=("Segoe UI", 12, "bold")).pack(side="left", padx=(0, 10))

        legend_items = [
            ("#bae6fd", "Already has an obligation"),
            ("#fca5a5", "No obligation: 2+ months (urgent)"),
            ("#fdba74", "No obligation: 1 month"),
            ("#f7f7f7", "No obligation: under 1 month"),
        ]
        for legend_color, legend_text in legend_items:
            legend_item = ctk.CTkFrame(legend_frame, fg_color="transparent")
            legend_item.pack(side="left", padx=(0, 15))
            ctk.CTkFrame(
                legend_item, width=16, height=16, corner_radius=3,
                fg_color=legend_color, border_width=1, border_color="#999999"
            ).pack(side="left", padx=(0, 5))
            ctk.CTkLabel(legend_item, text=legend_text, font=("Segoe UI", 11)).pack(side="left")
    
        tree_style = ttk.Style()
        tree_style.theme_use("default")

        tree_style.configure(
            "Overdue.Treeview",
            background="#ffffff",
            foreground="#1a1a1a",
            fieldbackground="#ffffff",
            rowheight=32,
            font=("Segoe UI", 10),
            borderwidth=0
        )
        tree_style.configure(
            "Overdue.Treeview.Heading",
            background="#2c2c2c",
            foreground="white",
            font=("Segoe UI", 11, "bold"),
            padding=(0, 8)
        )
        tree_style.map(
            "Overdue.Treeview",
            background=[("selected", "#8B0000")],
            foreground=[("selected", "white")]
        )

        tree_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True)

        tree_vertical_scroll = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_vertical_scroll.pack(side="right", fill="y")

        overdue_tree = ttk.Treeview(
            tree_frame,
            columns=("date_created", "earmark_no", "division", "funding", "project",
                    "uacs_code", "particulars", "amount", "obligated", "balance", "days_overdue"),
            show="headings",
            yscrollcommand=tree_vertical_scroll.set,
            style="Overdue.Treeview"
        )
        overdue_tree.pack(fill="both", expand=True)
        tree_vertical_scroll.config(command=overdue_tree.yview)
        overdue_tree.bind("<Double-1>", self.show_overdue_earmark_details)
        
        column_headers = {
            "date_created": "Date Created",
            "earmark_no": "Earmark No",
            "division": "Division",
            "funding": "Funding Source",
            "project": "Project",
            "uacs_code": "UACS Code",
            "particulars": "Particulars",
            "amount": "Amount",
            "obligated": "Obligated Amount",
            "balance": "Balance",
            "days_overdue": "Aging"
        }
        for column_key, header_text in column_headers.items():
            overdue_tree.heading(column_key, text=header_text)
            overdue_tree.column(column_key, anchor="w", width=100)

        overdue_tree.column("amount", anchor="e")
        overdue_tree.column("obligated", anchor="e")
        overdue_tree.column("balance", anchor="e")
        overdue_tree.column("days_overdue", anchor="center", width=90)

        overdue_tree.tag_configure("evenrow", background="#f7f7f7")
        overdue_tree.tag_configure("oddrow", background="#ffffff")
        overdue_tree.tag_configure("warning", background="#fdba74") 
        overdue_tree.tag_configure("critical", background="#fca5a5")
        overdue_tree.tag_configure("obligated", background="#bae6fd")
        
        self.overdue_tree = overdue_tree
        self.overdue_earmarks_data = overdue_earmarks

        self.populate_overdue_tree(overdue_earmarks)
        footer_frame = ctk.CTkFrame(popup_window, fg_color="transparent", height=60)
        footer_frame.pack(fill="x", side="bottom", padx=15, pady=(0, 15))

        ctk.CTkButton(footer_frame, text="Close", command=popup_window.destroy, fg_color="#8B0000", hover_color="#6B0000", text_color="white", font=("Segoe UI", 12, "bold"), corner_radius=6, width=120).pack(side="right")
        
    def show_overdue_export_menu(self, anchor_widget):
        x = anchor_widget.winfo_rootx()
        y = anchor_widget.winfo_rooty() + anchor_widget.winfo_height()
        self.overdue_export_menu.tk_popup(x, y)
        
        
    def export_overdue_earmarks_to_pdf(self):
        try:
            data = getattr(self, "overdue_filtered_data", self.overdue_earmarks_data)

            if not data:
                CTkMessagebox(title="No Data", message="There are no overdue earmarks to export.", icon="info")
                return

            def format_date(val):
                if not val:
                    return ""
                try:
                    return val.strftime("%Y-%m-%d") if hasattr(val, "strftime") else str(val)
                except Exception:
                    return str(val)

            body_style = ParagraphStyle('body_cell', fontSize=9, leading=11)
            header_style = ParagraphStyle('header_cell', fontSize=9, leading=10, alignment=1, textColor=colors.white)

            def wrap_text(txt):
                return Paragraph("" if txt is None else str(txt), body_style)

            def wrap_header(txt):
                return Paragraph(str(txt), header_style)

            if hasattr(self, "overdue_aging_filter_var"):
                aging_filter = self.overdue_aging_filter_var.get()
            else:
                aging_filter = "All"

            if aging_filter and aging_filter != "All":
                aging_suffix = f" - {aging_filter}"
            else:
                aging_suffix = ""

            if session.user_role == "Client User":
                division_suffix = f" - {session.user_office}"
            else:
                division_suffix = ""


            file_path = filedialog.asksaveasfilename(
                title="Save PDF",
                defaultextension=".pdf",
                initialfile=f"Overdue Earmarks Report{division_suffix}{aging_suffix}.pdf",
                filetypes=[("PDF Files", "*.pdf")]
            )
            if not file_path:
                return

            doc = SimpleDocTemplate(
                file_path,
                pagesize=landscape(A3),
                leftMargin=15, rightMargin=15, topMargin=25, bottomMargin=20
            )
            styles = getSampleStyleSheet()
            elements = []

            elements.append(Paragraph("<b>National Museum of the Philippines</b>", styles['Title']))
            elements.append(Spacer(1, 0.1 * inch))
            if session.user_role == "Client User":
                report_title = f"Overdue Earmarks Report — {session.user_office}"
            else:
                report_title = "Overdue Earmarks Report"
            if aging_filter and aging_filter != "All":
                report_title += f" ({aging_filter})"
            elements.append(Paragraph(f"<b>{report_title}</b>", styles['Heading2']))
            elements.append(Spacer(1, 0.2 * inch))

            table_header = [
                wrap_header("Date Created"),
                wrap_header("Earmark No"),
                wrap_header("Division"),
                wrap_header("Funding Source"),
                wrap_header("Project"),
                wrap_header("UACS Code"),
                wrap_header("Particulars"),
                wrap_header("Amount"),
                wrap_header("Obligated Amount"),
                wrap_header("Balance"),
                wrap_header("Aging"),
            ]
                         #date earmark_no division funding_source project uacs_code particulars amount obligated amount balance aging
            col_ratios = [0.05, 0.06, 0.12, 0.11, 0.13, 0.06, 0.13, 0.08, 0.07, 0.07, 0.06]
            
            
            available_width = doc.width
            col_widths = [available_width * ratio for ratio in col_ratios]

            table_data = [table_header]

            grand_total_amount = 0
            grand_total_obligated = 0
            grand_total_balance = 0

            for earmark_row in data:
                (earmark_no, allotment_id, division, funding_source, project_description, uacs_code,
                particulars, amount, date_created, days_overdue,
                obligated_amount, balance) = earmark_row

                amount = float(amount or 0)
                obligated_amount = float(obligated_amount or 0)
                balance = float(balance or 0)

                grand_total_amount += amount
                grand_total_obligated += obligated_amount
                grand_total_balance += balance

                table_data.append([
                    format_date(date_created),
                    earmark_no,
                    wrap_text(division),
                    wrap_text(funding_source),
                    wrap_text(project_description),
                    wrap_text(uacs_code),
                    wrap_text(particulars),
                    f"{amount:,.2f}",
                    f"{obligated_amount:,.2f}",
                    f"{balance:,.2f}",
                    self.days_bucket(days_overdue)
                ])

            table = Table(table_data, colWidths=col_widths, repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#8B0000')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('ALIGN', (7, 1), (9, -1), 'RIGHT'),
                ('ALIGN', (10, 1), (10, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            elements.append(table)
            elements.append(Spacer(1, 0.3 * inch))

            elements.append(Paragraph(
                f"<b>Total Amount: {grand_total_amount:,.2f}</b> | "
                f"<b>Total Obligated: {grand_total_obligated:,.2f}</b> | "
                f"<b>Total Balance: {grand_total_balance:,.2f}</b>",
                styles['Heading2']
            ))

            doc.build(elements, canvasmaker=NumberedCanvas)

            CTkMessagebox(title="Success", message=f"PDF saved as:\n{file_path}", icon="check")

        except Exception as e:
            CTkMessagebox(title="PDF Error", message=str(e), icon="cancel")
            
        
    
    def export_overdue_earmarks_to_excel(self):
        try:
            data = getattr(self, "overdue_filtered_data", self.overdue_earmarks_data)

            if not data:
                CTkMessagebox(title="No Data", message="There are no overdue earmarks to export.", icon="info")
                return

            def format_date(val):
                if not val:
                    return ""
                try:
                    return val.strftime("%Y-%m-%d") if hasattr(val, "strftime") else str(val)
                except Exception:
                    return str(val)

            if hasattr(self, "overdue_aging_filter_var"):
                aging_filter = self.overdue_aging_filter_var.get()
            else:
                aging_filter = "All"

            if aging_filter and aging_filter != "All":
                aging_suffix = f" - {aging_filter}"
            else:
                aging_suffix = ""

            if session.user_role == "Client User":
                division_suffix = f" - {session.user_office}"
            else:
                division_suffix = ""


            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel Files", "*.xlsx")],
                initialfile=f"Overdue Earmarks Report{division_suffix}{aging_suffix}.xlsx",
                title="Save Overdue Earmarks Excel"
            )
            if not file_path:
                return

            wb = Workbook()
            ws = wb.active
            ws.title = "Overdue Earmarks"

            header_fill = PatternFill(start_color="8B0000", end_color="8B0000", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True, size=10)
            title_font = Font(bold=True, size=14)
            total_font = Font(bold=True, size=11)
            thin_border = Border(
                left=Side(style="thin", color="CCCCCC"),
                right=Side(style="thin", color="CCCCCC"),
                top=Side(style="thin", color="CCCCCC"),
                bottom=Side(style="thin", color="CCCCCC"),
            )
            warning_fill = PatternFill(start_color="FDBA74", end_color="FDBA74", fill_type="solid")
            critical_fill = PatternFill(start_color="FCA5A5", end_color="FCA5A5", fill_type="solid")

            table_header = [
                "Date Created", "Earmark No", "Division", "Funding Source", "Project",
                "UACS Code", "Particulars", "Amount", "Obligated Amount", "Balance", "Aging"
            ]
            num_cols = len(table_header)

            ws.cell(row=1, column=1, value="National Museum of the Philippines").font = title_font
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=num_cols)
            if session.user_role == "Client User":
                report_title = f"Overdue Earmarks Report — {session.user_office}"
            else:
                report_title = "Overdue Earmarks Report"
            if aging_filter and aging_filter != "All":
                report_title += f" ({aging_filter})"
            ws.cell(row=2, column=1, value=report_title)
            ws.cell(row=2, column=1).font = Font(bold=True, size=12)
            ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=num_cols)

            row_idx = 4

            for col_num, htext in enumerate(table_header, start=1):
                cell = ws.cell(row=row_idx, column=col_num, value=htext)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = thin_border
            row_idx += 1


            grand_total_amount = 0
            grand_total_obligated = 0
            grand_total_balance = 0

            for earmark_row in data:
                (earmark_no, allotment_id, division, funding_source, project_description, uacs_code,
                particulars, amount, date_created, days_overdue,
                obligated_amount, balance) = earmark_row

                amount = float(amount or 0)
                obligated_amount = float(obligated_amount or 0)
                balance = float(balance or 0)

                grand_total_amount += amount
                grand_total_obligated += obligated_amount
                grand_total_balance += balance

                row_values = [
                    format_date(date_created),
                    earmark_no,
                    division,
                    funding_source,
                    project_description,
                    uacs_code,
                    particulars,
                    amount,
                    obligated_amount,
                    balance,
                    self.days_bucket(days_overdue)
                ]

                if days_overdue >= 60:
                    row_fill = critical_fill
                elif days_overdue >= 30:
                    row_fill = warning_fill
                else:
                    row_fill = None

                for col_num, val in enumerate(row_values, start=1):
                    cell = ws.cell(row=row_idx, column=col_num, value=val)
                    cell.border = thin_border
                    if col_num in (8, 9, 10):  
                        cell.number_format = "#,##0.00"
                        cell.alignment = Alignment(horizontal="right")
                    elif col_num == 11:  
                        cell.alignment = Alignment(horizontal="center")
                    if row_fill:
                        cell.fill = row_fill

                row_idx += 1

            row_idx += 1
            ws.cell(row=row_idx, column=7, value="TOTAL:").font = total_font
            ws.cell(row=row_idx, column=8, value=grand_total_amount).font = total_font
            ws.cell(row=row_idx, column=8).number_format = "#,##0.00"
            ws.cell(row=row_idx, column=9, value=grand_total_obligated).font = total_font
            ws.cell(row=row_idx, column=9).number_format = "#,##0.00"
            ws.cell(row=row_idx, column=10, value=grand_total_balance).font = total_font
            ws.cell(row=row_idx, column=10).number_format = "#,##0.00"

            col_widths = [12, 14, 16, 16, 22, 12, 26, 14, 16, 14, 12]
            for i, width in enumerate(col_widths, start=1):
                ws.column_dimensions[get_column_letter(i)].width = width

            wb.save(file_path)

            CTkMessagebox(
                title="Export Complete",
                message=f"Overdue earmarks exported to:\n{file_path}\n\nTotal records: {len(data)}",
                icon="check"
            )

        except Exception as e:
            CTkMessagebox(title="Excel Error", message=str(e), icon="cancel")
                
            
    

    def load_filter_values(self):
        cursor = self.connection.cursor()

        # Year filter
        # cursor.execute("SELECT DISTINCT YEAR(date_created) FROM dbo.earmarks ORDER BY YEAR(date_created) DESC")
        # years = [str(row[0]) for row in cursor.fetchall()]
        # if not years:
        #     years = [str(datetime.now().year)]
        # self.year_cb['values'] = ["All"] + years
        # self.year_cb.set(str(datetime.now().year))

        # Division filter
        if session.user_role == "Client User":
            # Force set to user's office
            self.division_cb['values'] = [session.user_office]
            self.division_cb.set(session.user_office)
            self.division_cb.config(state="disabled")  # disable combobox editing
        else:
            cursor.execute("SELECT DISTINCT division_office FROM dbo.allotments ORDER BY division_office")
            divisions = [row[0] for row in cursor.fetchall() if row[0]]
            self.division_cb['values'] = ["All"] + divisions
            self.division_cb.set("All")

        # Funding filter
        cursor.execute("SELECT DISTINCT funding_source FROM dbo.allotments ORDER BY funding_source")
        funds = [row[0] for row in cursor.fetchall() if row[0]]
        self.funding_cb['values'] = ["All"] + funds
        self.funding_cb.set("All")


        # Status filter
        cursor.execute("SELECT DISTINCT status FROM dbo.earmarks ORDER BY status")
        statuses = [row[0] for row in cursor.fetchall() if row[0]]
        self.status_cb['values'] = ["All"] + statuses
        self.status_cb.set("All")

    def _on_flex_filter_change(self, *args):
        # cancel previous scheduled update
        if self._flex_filter_after_id:
            self.after_cancel(self._flex_filter_after_id)

        # schedule a new update after 500ms
        self._flex_filter_after_id = self.after(500, self.load_earmarks)
        
    def center_popup_on_parent(self, popup, popup_width, popup_height):
        popup.update_idletasks()

        screen_width = popup.winfo_screenwidth()
        screen_height = popup.winfo_screenheight()

        center_x = (screen_width // 2) - (popup_width // 2)
        center_y = (screen_height // 2) - (popup_height // 2)

        popup.geometry(str(popup_width) + "x" + str(popup_height) + "+" + str(center_x) + "+" + str(center_y))
            
    # def load_earmarks(self):
    #     self.earmark_tree.delete(*self.earmark_tree.get_children())
    #     self.earmark_data = {}

    #     filters = []
    #     params = []

    #     year = self.year_var.get()    
    #     if year and year != "All":
    #         filters.append("YEAR(e.date_created) = ?")
    #         params.append(int(year))

    #     division = self.division_var.get()
    #     if session.user_role == "Client User":
    #         division = session.user_office  # enforce division
    #     if division != "All" and division != "":
    #         filters.append("a.division_office = ?")
    #         params.append(division)

    #     funding = self.funding_var.get()
    #     if funding and funding != "All":
    #         filters.append("a.funding_source = ?")
    #         params.append(funding)

    #     uacs_combined = self.uacs_combined_var.get()
    #     if uacs_combined and uacs_combined != "All":
    #         code, desc = uacs_combined.split(" - ", 1)
    #         filters.append("a.uacs_code = ? AND a.uacs_description = ?")
    #         params.extend([code, desc])

    #     # --- Flexible filter (combobox + textbox) ---
    #     flex_field = self.flex_field_var.get()
    #     flex_value = self.flex_value_var.get().strip()

    #     if flex_field and flex_value:
    #         if flex_field == "Earmark No.":
    #             filters.append("e.earmark_no LIKE ?")
    #             params.append(f"%{flex_value}%")
    #         elif flex_field == "Requisitionist":
    #             filters.append("e.requisitionist LIKE ?")
    #             params.append(f"%{flex_value}%")
    #         elif flex_field == "Particulars":
    #             filters.append("e.particulars LIKE ?")
    #             params.append(f"%{flex_value}%")
    #         elif flex_field == "Remarks":
    #             filters.append("e.remarks LIKE ?")
    #             params.append(f"%{flex_value}%")
    #         elif flex_field == "Project Description":
    #             filters.append("a.project_description LIKE ?")
    #             params.append(f"%{flex_value}%")

    #     status = self.status_var.get()
    #     if status and status != "All":
    #         filters.append("e.status = ?")
    #         params.append(status)

    #     where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

    #     query = f"""
    #         SELECT 
    #             e.id, e.allotment_id,
    #             a.division_office, a.funding_source, a.project_description,
    #             a.uacs_code, a.uacs_description, a.allotment_amount,
    #             e.date_created, e.earmark_no, e.requisitionist, e.particulars,
    #             e.amount, e.remarks, e.status
    #         FROM dbo.earmarks e
    #         LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
    #         {where_clause}
    #         ORDER BY e.date_created DESC
    #     """

    #     cursor = self.connection.cursor()
    #     cursor.execute(query, params)
    #     rows = cursor.fetchall()

    #     for row in rows:
    #         (
    #             earmark_id, allotment_id,
    #             division_office, funding_source, project_description,
    #             uacs_code, uacs_description, allotment_amount,
    #             date_created, earmark_no, requisitionist, particulars,
    #             amount, remarks, status
    #         ) = row

    #         # keep the "id" and other quick lookups here
    #         self.earmark_data[earmark_id] = {
    #             "allotment_id": allotment_id,
    #             "earmark_no": earmark_no
    #         }

    #         # match exactly the 13 columns you created
    #         values = (
    #             division_office, funding_source, project_description,
    #             uacs_code, uacs_description, f"₱{float(allotment_amount):,.2f}",
    #             date_created, earmark_no, requisitionist, particulars,
    #             f"₱{float(amount):,.2f}", remarks, status
    #         )

    #         # use the DB id as iid so you can retrieve it later on selection
    #         self.earmark_tree.insert("", "end", iid=earmark_id, values=values)

    #         # --- NEW: calculate total of currently displayed earmarks ---
    #         total_earmarks = 0
    #         for iid in self.earmark_tree.get_children():
    #             row_values = self.earmark_tree.item(iid, "values")
    #             # "Allotment" column is index 5
    #             amt_str = str(row_values[10]).replace("₱", "").replace(",", "")
    #             try:
    #                 total_earmarks += float(amt_str)
    #             except Exception:
    #                 pass

    #         self.total_var.set(f"{total_earmarks:,.2f}")
    
    def generate_en_obligation_report(self):
        self.report_popup = ctk.CTkToplevel(self)
        popup = self.report_popup
        popup.title("EN & Obligations Report")
        popup.transient(self)

        bg_color = "#2e2e2e" if self.dark_mode else "#f5f5f5"
        popup.configure(fg_color=bg_color)

        header_frame = ctk.CTkFrame(popup, fg_color="#8E44AD", corner_radius=0, height=60)
        header_frame.pack(fill="x", side="top")
        header_frame.pack_propagate(False)

        ctk.CTkLabel(
            header_frame,
            text="📄 Generate Earmark & Obligations Report",
            font=("Segoe UI", 16, "bold"),
            text_color="white"
        ).pack(side="left", padx=20)

        container = ctk.CTkFrame(popup, fg_color=bg_color, corner_radius=0)
        container.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            container, text="Earmark Status:",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(0, 5))

        self.report_status_var = tk.StringVar(value="All")
        self.report_status_cb = ctk.CTkComboBox(
            container,
            variable=self.report_status_var,
            values=["All", "On-going", "Closed", "Cancelled"],
            state="readonly",
            width=250,
            command=self.on_report_status_change
        )
        self.report_status_cb.pack(anchor="w", pady=(0, 15))

        ctk.CTkLabel(
            container, text="Allotment Class:",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(0, 5))

        self.report_allotment_class_var = tk.StringVar(value="All")
        self.report_allotment_class_cb = ctk.CTkComboBox(
            container,
            variable=self.report_allotment_class_var,
            values=["All", "501 - Personnel Services", "502 - Maintenance and Other Operating Expenses", "506 - Capital Outlay"],
            state="readonly",
            width=350
        )
        self.report_allotment_class_cb.pack(anchor="w", pady=(0, 15))

        ctk.CTkLabel(container, text="Funding Source:", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 5))

        self.report_funding_var = tk.StringVar(value="All")
        self.report_funding_cb = ctk.CTkComboBox(container, variable=self.report_funding_var, values=self.funding_cb["values"], state="readonly", width=350)
        self.report_funding_cb.pack(anchor="w", pady=(0,15))
        
        self.report_division_var = tk.StringVar(value="All")
        if session.user_role == "Budget Staff":
            ctk.CTkLabel(container, text="Division:", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 5))

            division_values = list(self.division_cb["values"])

            self.report_division_cb = ctk.CTkButton(
                container,
                textvariable=self.report_division_var,
                width=350,
                anchor="w",
                fg_color=("#F9F9FA", "#343638"),
                hover_color=("#E5E5E5", "#3d3f41"),
                text_color=("#1a1a1a", "#DCE4EE"),
                border_width=2,
                border_color=("#979DA2", "#565B5E"),
                font=("Segoe UI", 13),
                corner_radius=6
            )
            self.report_division_cb.pack(anchor="w", pady=(0, 15))

            def open_division_dropdown():
                if hasattr(self, "_division_dropdown") and self._division_dropdown.winfo_exists():
                    self._division_dropdown.destroy()
                    return

                dropdown = ctk.CTkToplevel(popup)
                self._division_dropdown = dropdown
                dropdown.overrideredirect(True)
                dropdown.attributes("-topmost", True)

                x = self.report_division_cb.winfo_rootx()
                y = self.report_division_cb.winfo_rooty() + self.report_division_cb.winfo_height()
                dropdown.geometry(f"420x240+{x}+{y}")

                scroll = ctk.CTkScrollableFrame(dropdown, corner_radius=0)
                scroll.pack(fill="both", expand=True)

                def choose(value):
                    self.report_division_var.set(value)
                    dropdown.destroy()

                for value in division_values:
                    item_btn = ctk.CTkButton(
                        scroll, text=value, anchor="w", height=36,
                        fg_color="transparent",
                        hover_color=("#E5E5E5", "#3d3f41"),
                        text_color=("#1a1a1a", "#DCE4EE"),
                        font=("Segoe UI", 12),
                        command=lambda v=value: choose(v)
                    )
                    item_btn.pack(fill="x", pady=1)
                    item_btn._text_label.configure(wraplength=360, justify="left")
                dropdown.bind("<FocusOut>", lambda e: dropdown.destroy())
                dropdown.focus_force()

            self.report_division_cb.configure(command=open_division_dropdown)
        
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(20, 0))

        ctk.CTkButton(
            btn_frame, text="Generate PDF", command=self.generate_en_obligation_pdf,
            fg_color="#185FA5", hover_color="#134876",
            text_color="white", font=("Segoe UI", 12, "bold"), corner_radius=6,
            width=140
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame, text="Generate Excel", command=self.generate_en_obligation_excel,
            fg_color="#1D9E75", hover_color="#167A5C",
            text_color="white", font=("Segoe UI", 12, "bold"), corner_radius=6,
            width=140
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame, text="Close", command=popup.destroy,
            fg_color="#6c757d", hover_color="#565e64",
            text_color="white", font=("Segoe UI", 12), corner_radius=6,
            width=100
        ).pack(side="left")

        popup.update_idletasks()

        actual_popup_width = popup.winfo_reqwidth()
        actual_popup_height = popup.winfo_reqheight()

        self.center_popup_on_parent(popup, actual_popup_width, actual_popup_height)

        popup.lift()
        popup.focus_force()

    def on_report_status_change(self, event=None):
        status = self.report_status_var.get()
        CTkMessagebox(
            title="Report Status",
            message=f"Generated Earmark Report with {status} status.",
            icon="info"
        )

    def generate_en_obligation_pdf(self):
        try:
            cursor = self.connection.cursor()

            def format_date(val):
                if not val:
                    return ""
                try:
                    if hasattr(val, "strftime"):
                        return val.strftime("%Y-%m-%d")
                    return str(val)
                except Exception:
                    return str(val)

            body_style = ParagraphStyle('body_cell', fontSize=8, leading=10)
            header_style = ParagraphStyle('header_cell', fontSize=8, leading=9, alignment=1, textColor=colors.white)
            report_title_style = ParagraphStyle('report_title', fontSize=14, leading=16, alignment=1)

            def wrap_text(txt):
                return Paragraph("" if txt is None else str(txt), body_style)

            def wrap_header(txt):
                return Paragraph(str(txt), header_style)

            # ORig code
            # status_filter = self.report_status_var.get()
            # filters = []
            # params = []
            # if status_filter and status_filter != "All":
            #     filters.append("e.status = ?")
            #     params.append(status_filter)

            # where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

            status_filter = self.report_status_var.get()
            filters = []
            params = []
            
            if status_filter and status_filter != "All":
                filters.append("e.status = ?")
                params.append(status_filter)
                
            division = self.division_var.get()
            if session.user_role == "Budget Staff":
                division = self.report_division_var.get()
            if session.user_role == "Client User":
                division = session.user_office
                
            if division and division != "All":
                filters.append("a.division_office = ?")
                params.append(division)
                
            funding_source = self.report_funding_var.get()
            if funding_source and funding_source != "All":
                filters.append("a.funding_source = ?")
                params.append(funding_source)
            
            allotment_class = self.report_allotment_class_var.get()
            if allotment_class and allotment_class != "All":
                uacs_map = {
                    "501 - Personnel Services": "501",
                    "502 - Maintenance and Other Operating Expenses": "502",
                    "506 - Capital Outlay": "506"
                }
                prefix = uacs_map.get(allotment_class)
                if prefix:
                    filters.append("a.uacs_code LIKE ?")
                    params.append(f"{prefix}%")
                
                
            if filters:
                where_clause = "WHERE " + " AND ".join(filters)
            else:
                where_clause = " "
            
            cursor.execute(f"""
                SELECT e.id, e.earmark_no, a.project_description,
                       a.uacs_code, a.uacs_description, e.date_created,
                       e.particulars, e.amount, a.division_office,
                       a.funding_source, e.allotment_id, e.status
                FROM dbo.earmarks e
                LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
                {where_clause}
                ORDER BY e.date_created DESC
            """, params)
            earmarks = cursor.fetchall()

            if not earmarks:
                CTkMessagebox(title="No Data", message="No earmarks found for selected status.", icon="info")
                return

            #Earmark Report File name 
            status_text = status_filter if status_filter != "All" else "ALL"
            class_label_map = {
                "501 - Personnel Services": "PS",
                "502 - Maintenance and Other Operating Expenses": "MOOE",
                "506 - Capital Outlay": "Capital Outlay"
            }
            class_text = class_label_map.get(allotment_class, "")

            if class_text:
                default_filename = f"Earmark Report - {class_text} - {status_text}.pdf"
            else:
                default_filename = f"Earmark Report - {status_text}.pdf"
                
            filename = filedialog.asksaveasfilename(
                title="Save PDF",
                defaultextension=".pdf",
                initialfile=default_filename,
                filetypes=[("PDF Files", "*.pdf")]
            )
            if not filename:
                return

            # ---------- PDF setup ----------
            doc = SimpleDocTemplate(
                filename,
                pagesize=landscape(A3),
                leftMargin=30, rightMargin=30, topMargin=40, bottomMargin=30
            )
            styles = getSampleStyleSheet()
            elements = []
            
            elements.append(Paragraph("<b>National Museum of the Philippines</b>", styles['Title']))
            elements.append(Spacer(1, 0.1 * inch))
            
            if division and division != "All":
                title_line = f"{division} - Earmark and Obligations Summary Report"
            else:
                title_line = "Earmark and Obligations Summary Report"

            if class_text:
                title_line += f" - {class_text}"

            elements.append(Paragraph(f"<b>{title_line}</b>", report_title_style))
            elements.append(Spacer(1, 0.25 * inch))
            
            table_header = [
                wrap_header("Earmark No."),
                wrap_header("Division"),
                wrap_header("Funding Source"),
                wrap_header("Project"),
                wrap_header("UACS Code"),
                wrap_header("Date Created"),
                wrap_header("Particulars"),
                wrap_header("Earmark Amount"),
                wrap_header("Status"),
                wrap_header("ORS/BURS No."),
                wrap_header("ORS Date"),
                wrap_header("Payee"),
                wrap_header("Obligation Particulars"),
                wrap_header("Obligation Amount"),
            ]
            col_widths = [70, 90, 90, 110, 60, 65, 110, 70, 60, 120, 65, 80, 100, 70]

            data = [table_header]
            grand_total_earmark = 0

            for e in earmarks:
                (earmark_id, earmark_no, project, uacs_code, uacs_desc, date_created,
                 particulars, earmark_amount, division, funding, allotment_id, status) = e

                earmark_amount = earmark_amount or 0
                grand_total_earmark += earmark_amount

                cursor.execute("""
                    SELECT ors_burs_no, date_created, payee, particulars, amount
                    FROM dbo.obligations
                    WHERE allotment_id = ? AND en_no = ?
                    ORDER BY date_created
                """, (allotment_id, earmark_no))
                obligations = cursor.fetchall()

                if obligations:
                    first_row = True
                    for ob in obligations:
                        ors_no, ors_date, payee, ob_particulars, ob_amount = ob
                        row = [
                            earmark_no if first_row else "",
                            wrap_text(division) if first_row else "",
                            wrap_text(funding) if first_row else "",
                            wrap_text(project) if first_row else "",
                            wrap_text(uacs_code) if first_row else "",
                            format_date(date_created) if first_row else "",
                            wrap_text(particulars) if first_row else "",
                            f"{earmark_amount:,.2f}" if first_row else "",
                            status if first_row else "",
                            ors_no,
                            format_date(ors_date),
                            wrap_text(payee),
                            wrap_text(ob_particulars),
                            f"{(ob_amount or 0):,.2f}",
                        ]
                        data.append(row)
                        first_row = False
                else:
                    row = [
                        earmark_no, wrap_text(division), wrap_text(funding), wrap_text(project),
                        wrap_text(uacs_code), format_date(date_created), wrap_text(particulars), f"{earmark_amount:,.2f}",
                        status, "-", "-", "-", "-", "0.00"
                    ]
                    data.append(row)

            table = Table(data, colWidths=col_widths, repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#324c64')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('ALIGN', (6, 1), (6, -1), 'RIGHT'),
                ('ALIGN', (12, 1), (12, -1), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            elements.append(table)
            elements.append(Spacer(1, 0.3 * inch))

            elements.append(Paragraph(
                f"<b>Total Earmarks: {grand_total_earmark:,.2f}</b>",
                styles['Heading2']
            ))

            doc.build(elements)

            if hasattr(self, "report_popup") and self.report_popup.winfo_exists():
                self.report_popup.destroy()

            CTkMessagebox(title="Success", message=f"PDF saved as:\n{filename}", icon="check")

        except Exception as e:
            CTkMessagebox(title="PDF Error", message=str(e), icon="cancel")



    def generate_en_obligation_excel(self):
        try:
            cursor = self.connection.cursor()

            def format_date(val):
                if not val:
                    return ""
                try:
                    if hasattr(val, "strftime"):
                        return val.strftime("%Y-%m-%d")
                    return str(val)
                except Exception:
                    return str(val)

            # ---------- same filters as generate_en_obligation_pdf ----------
            status_filter = self.report_status_var.get()
            filters = []
            params = []

            if status_filter and status_filter != "All":
                filters.append("e.status = ?")
                params.append(status_filter)

            if self.date_filter_active:
                date_from = self.date_from_entry.get_date()
                date_to = self.date_to_entry.get_date()
                filters.append("CAST(e.date_created AS DATE) BETWEEN ? AND ?")
                params.append(date_from)
                params.append(date_to)

            division = self.division_var.get()
            if session.user_role == "Budget Staff":
                division = self.report_division_var.get()
            if session.user_role == "Client User":
                division = session.user_office

            if division and division != "All":
                filters.append("a.division_office = ?")
                params.append(division)

            funding_source = self.report_funding_var.get()
            if funding_source and funding_source != "All":
                filters.append("a.funding_source = ?")
                params.append(funding_source)

            allotment_class = self.report_allotment_class_var.get()
            if allotment_class and allotment_class != "All":
                uacs_map = {
                    "501 - Personnel Services": "501",
                    "502 - Maintenance and Other Operating Expenses": "502",
                    "506 - Capital Outlay": "506"
                }
                prefix = uacs_map.get(allotment_class)
                if prefix:
                    filters.append("a.uacs_code LIKE ?")
                    params.append(f"{prefix}%")

            if filters:
                where_clause = "WHERE " + " AND ".join(filters)
            else:
                where_clause = " "

            cursor.execute(f"""
                SELECT e.id, e.earmark_no, a.project_description,
                       a.uacs_code, a.uacs_description, e.date_created,
                       e.particulars, e.amount, a.division_office,
                       a.funding_source, e.allotment_id, e.status
                FROM dbo.earmarks e
                LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
                {where_clause}
                ORDER BY e.date_created DESC
            """, params)
            earmarks = cursor.fetchall()

            if not earmarks:
                CTkMessagebox(title="No Data", message="No earmarks found for selected status.", icon="info")
                return

            # ---------- same file name logic ----------
            status_text = status_filter if status_filter != "All" else "ALL"
            class_label_map = {
                "501 - Personnel Services": "PS",
                "502 - Maintenance and Other Operating Expenses": "MOOE",
                "506 - Capital Outlay": "Capital Outlay"
            }
            class_text = class_label_map.get(allotment_class, "")

            if class_text:
                default_filename = f"Earmark Report - {class_text} - {status_text}.xlsx"
            else:
                default_filename = f"Earmark Report - {status_text}.xlsx"

            filename = filedialog.asksaveasfilename(
                title="Save Excel",
                defaultextension=".xlsx",
                initialfile=default_filename,
                filetypes=[("Excel Files", "*.xlsx")]
            )
            if not filename:
                return

            # ---------- Excel setup ----------
            wb = Workbook()
            ws = wb.active
            ws.title = "Earmark Report"

            header_fill = PatternFill(start_color="324c64", end_color="324c64", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True, size=10)
            title_font = Font(bold=True, size=14)
            total_font = Font(bold=True, size=11)
            thin_border = Border(
                left=Side(style="thin", color="CCCCCC"),
                right=Side(style="thin", color="CCCCCC"),
                top=Side(style="thin", color="CCCCCC"),
                bottom=Side(style="thin", color="CCCCCC"),
            )

            table_header = [
                "Earmark No.", "Division", "Funding Source", "Project", "UACS Code",
                "Date Created", "Particulars", "Earmark Amount", "Status",
                "ORS/BURS No.", "ORS Date", "Payee", "Obligation Particulars",
                "Obligation Amount"
            ]
            num_cols = len(table_header)

            if division and division != "All":
                title_line = f"{division} - Earmark and Obligations Summary Report"
            else:
                title_line = "Earmark and Obligations Summary Report"

            if class_text:
                title_line += f" - {class_text}"

            ws.cell(row=1, column=1, value="National Museum of the Philippines").font = title_font
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=num_cols)
            ws.cell(row=2, column=1, value=title_line).font = Font(bold=True, size=12)
            ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=num_cols)

            row_idx = 4

            obligation_group_fill = PatternFill(start_color="2E7D8C", end_color="2E7D8C", fill_type="solid")
            group_font = Font(color="FFFFFF", bold=True, size=11)

            ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=9)
            ws.merge_cells(start_row=row_idx, start_column=10, end_row=row_idx, end_column=14)

            for col_num in range(1, num_cols + 1):
                group_cell = ws.cell(row=row_idx, column=col_num)
                group_cell.border = thin_border
                if col_num <= 9:
                    group_cell.fill = header_fill
                else:
                    group_cell.fill = obligation_group_fill

            earmark_group_cell = ws.cell(row=row_idx, column=1, value="EARMARK")
            earmark_group_cell.font = group_font
            earmark_group_cell.alignment = Alignment(horizontal="center", vertical="center")

            obligation_group_cell = ws.cell(row=row_idx, column=10, value="OBLIGATION")
            obligation_group_cell.font = group_font
            obligation_group_cell.alignment = Alignment(horizontal="center", vertical="center")

            row_idx += 1

            for col_num, htext in enumerate(table_header, start=1):
                cell = ws.cell(row=row_idx, column=col_num, value=htext)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = thin_border
            row_idx += 1

            def write_row(row_data):
                nonlocal row_idx
                for col_num, val in enumerate(row_data, start=1):
                    cell = ws.cell(row=row_idx, column=col_num, value=val)
                    cell.border = thin_border
                    if col_num in (8, 14) and isinstance(val, (int, float)):
                        cell.number_format = "#,##0.00"
                        cell.alignment = Alignment(horizontal="right", vertical="center", wrap_text=(col_num <= 9))
                    elif col_num <= 9:
                        cell.alignment = Alignment(vertical="center", wrap_text=True)
                row_idx += 1

            grand_total_earmark = 0

            for e in earmarks:
                (earmark_id, earmark_no, project, uacs_code, uacs_desc, date_created,
                 particulars, earmark_amount, division, funding, allotment_id, status) = e

                earmark_amount = float(earmark_amount or 0)
                grand_total_earmark += earmark_amount

                cursor.execute("""
                    SELECT ors_burs_no, date_created, payee, particulars, amount
                    FROM dbo.obligations
                    WHERE allotment_id = ? AND en_no = ?
                    ORDER BY date_created
                """, (allotment_id, earmark_no))
                obligations = cursor.fetchall()

                earmark_start_row = row_idx
                if obligations:
                    first_row = True
                    for ob in obligations:
                        ors_no, ors_date, payee, ob_particulars, ob_amount = ob
                        write_row([
                            earmark_no if first_row else "",
                            division if first_row else "",
                            funding if first_row else "",
                            project if first_row else "",
                            uacs_code if first_row else "",
                            format_date(date_created) if first_row else "",
                            particulars if first_row else "",
                            earmark_amount if first_row else None,
                            status if first_row else "",
                            ors_no,
                            format_date(ors_date),
                            payee,
                            ob_particulars,
                            float(ob_amount or 0),
                        ])
                        first_row = False
                    earmark_end_row = row_idx - 1
                    if earmark_end_row > earmark_start_row:
                        for merge_col in range(1, 10):
                            ws.merge_cells(
                                start_row=earmark_start_row, start_column=merge_col,
                                end_row=earmark_end_row, end_column=merge_col
                            )
                else:
                    write_row([
                        earmark_no, division, funding, project,
                        uacs_code, format_date(date_created), particulars, earmark_amount,
                        status, "-", "-", "-", "-", 0.0
                    ])

            row_idx += 1
            ws.cell(row=row_idx, column=7, value="Total Earmarks:").font = total_font
            total_cell = ws.cell(row=row_idx, column=8, value=grand_total_earmark)
            total_cell.font = total_font
            total_cell.number_format = "#,##0.00"

            col_widths = [14, 18, 18, 24, 12, 12, 28, 16, 12, 20, 12, 20, 26, 16]
            for i, width in enumerate(col_widths, start=1):
                ws.column_dimensions[get_column_letter(i)].width = width

            wb.save(filename)

            if hasattr(self, "report_popup") and self.report_popup.winfo_exists():
                self.report_popup.destroy()

            CTkMessagebox(title="Success", message=f"Excel saved as:\n{filename}", icon="check")

        except Exception as e:
            CTkMessagebox(title="Excel Error", message=str(e), icon="cancel")

    def load_earmarks(self, reset_page=False):

        self.earmark_tree.delete(*self.earmark_tree.get_children())
        self.earmark_data = {}

        filters = []
        params = []
        filters_active = False
        
        #orig
        # year = self.year_var.get()
        # if year and year != "All":
        #     filters_active = True
        #     filters.append("YEAR(e.date_created) = ?")
        #     params.append(int(year))
        
        
        year = self.year_var.get()
        if year and year != "All":
            filters_active = True
            filters.append("YEAR(e.date_created) = ?")
            params.append(int(year))

        if self.date_filter_active:
            filters_active = True
            date_from = self.date_from_entry.get_date()
            date_to = self.date_to_entry.get_date()
            filters.append("CAST(e.date_created AS DATE) BETWEEN ? AND ?")
            params.append(date_from)
            params.append(date_to)

        division = self.division_var.get()
        if session.user_role == "Client User":
            division = session.user_office

        if division != "All" and division != "":
            filters_active = True
            filters.append("a.division_office = ?")
            params.append(division)

        funding = self.funding_var.get()
        if funding and funding != "All":
            filters_active = True
            filters.append("a.funding_source = ?")
            params.append(funding)


        # flex_field = self.flex_field_var.get()
        # flex_value = self.flex_value_var.get().strip()

        # if flex_field and flex_value:
        #     filters_active = True

        #     if flex_field == "Earmark No.":
        #         filters.append("e.earmark_no LIKE ?")
        #         params.append(f"%{flex_value}%")
        #     elif flex_field == "Requisitionist":
        #         filters.append("e.requisitionist LIKE ?")
        #         params.append(f"%{flex_value}%")
        #     elif flex_field == "Particulars":
        #         filters.append("e.particulars LIKE ?")
        #         params.append(f"%{flex_value}%")
        #     elif flex_field == "Remarks":
        #         filters.append("e.remarks LIKE ?")
        #         params.append(f"%{flex_value}%")
        #     elif flex_field == "Project Description":
        #         filters.append("a.project_description LIKE ?")
        #         params.append(f"%{flex_value}%")
        
        flex_value = self.flex_value_entry.get().strip()

        if flex_value:
            filters_active = True
            flex_like = f"%{flex_value}%"
            filters.append("""(
                e.earmark_no LIKE ? OR
                e.requisitionist LIKE ? OR
                e.particulars LIKE ? OR
                e.remarks LIKE ? OR
                a.project_description LIKE ? OR
                a.uacs_code LIKE ? OR
                a.uacs_description LIKE ?
            )""")
            params.extend([flex_like] * 7)

        status = self.status_var.get()
        if status and status != "All":
            filters_active = True
            filters.append("e.status = ?")
            params.append(status)
            
        allotment_class = self.allotment_class_var.get()
        if allotment_class and allotment_class != "All":
            filters_active = True
            uacs_map = {
                "PS": "501",
                "MOOE": "502",
                "CO": "506"
            }
            prefix = uacs_map.get(allotment_class)
            if prefix:
                filters.append("a.uacs_code LIKE ?")
                params.append(f"{prefix}%")


        # RESET PAGE
        if filters_active and reset_page:
            self.earmark_current_page = 0

        where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

        cursor = self.connection.cursor()

        # COUNT QUERY
        count_query = f"""
            SELECT COUNT(*)
            FROM dbo.earmarks e
            LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
            {where_clause}
        """

        cursor.execute(count_query, params)
        total_records = cursor.fetchone()[0]

        self.last_earmark_total_records = total_records
        
        # SUM QUERY GLOBAL TOTAL 
        sum_query = f"""
            SELECT ISNULL(SUM(e.amount), 0)
            FROM dbo.earmarks e
            LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
            {where_clause}
        """

        cursor.execute(sum_query, params)
        total_earmarks = cursor.fetchone()[0]

        # PAGE SIZE
        page_size = 12

        # VALIDATE PAGE
        total_pages = max(1, (total_records + page_size - 1) // page_size)

        if self.earmark_current_page >= total_pages:
            self.earmark_current_page = total_pages - 1

        if self.earmark_current_page < 0:
            self.earmark_current_page = 0

        offset_value = self.earmark_current_page * page_size
        
        sort_option = self.sort_var.get()
        if sort_option == "Highest to Lowest":
            order_by = "CAST(e.amount AS DECIMAL(18,2)) DESC"
        elif sort_option == "Lowest to Highest":
            order_by = "CAST(e.amount AS DECIMAL(18,2)) ASC"
        else:
            order_by = "e.date_created DESC"

        # DATA QUERY
        # query = f"""
        #     SELECT 
        #         e.id, e.allotment_id,
        #         a.division_office, a.funding_source, a.project_description,
        #         a.uacs_code, a.uacs_description, a.allotment_amount,
        #         e.date_created, e.earmark_no, e.requisitionist, e.particulars,
        #         e.amount, e.remarks, e.status
        #     FROM dbo.earmarks e
        #     LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
        #     {where_clause}
        #     ORDER BY e.date_created DESC
        #     OFFSET ? ROWS FETCH NEXT 12 ROWS ONLY
        # """
        
        query = f"""
            SELECT 
                e.id, e.allotment_id, 
                a.division_office, a.funding_source, a.project_description, 
                a.uacs_code, a.uacs_description, a.allotment_amount,
                e.date_created, e.earmark_no, e.requisitionist, e.particulars, 
                e.amount, e.remarks, e.status
            FROM dbo.earmarks e 
            LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
            {where_clause}
            ORDER BY {order_by}
            OFFSET ? ROWS FETCH NEXT 12 ROWS ONLY    
        """

        cursor.execute(query, params + [offset_value])
        rows = cursor.fetchall()


        for row in rows:

            (
                earmark_id, allotment_id,
                division_office, funding_source, project_description,
                uacs_code, uacs_description, allotment_amount,
                date_created, earmark_no, requisitionist, particulars,
                amount, remarks, status
            ) = row

            self.earmark_data[earmark_id] = {
                "allotment_id": allotment_id,
                "earmark_no": earmark_no,
                #add status for overlay color
                "status": status
            }

            values = (
                division_office, funding_source, project_description,
                uacs_code, uacs_description, f"₱{float(allotment_amount):,.2f}",
                date_created, earmark_no, requisitionist, particulars,
                # f"₱{float(amount):,.2f}", remarks, status
                
                #remove status for overlay color
                f"₱{float(amount):,.2f}", remarks, status
            )

            self.earmark_tree.insert("", "end", iid=earmark_id, values=values)

        cursor.close()

        # TOTAL DISPLAY
        self.total_var.set(f"{total_earmarks:,.2f}")

        # PAGINATION LABELS

        start_record = (self.earmark_current_page * page_size) + 1
        end_record = (self.earmark_current_page + 1) * page_size

        if end_record > total_records:
            end_record = total_records

        self.earmark_page_info_var.set(f"Page {self.earmark_current_page + 1} of {total_pages}")

        if total_records == 0:
            self.earmark_record_info_var.set("Showing 0–0 of 0")
        else:
            self.earmark_record_info_var.set(f"Showing {start_record}–{end_record} of {total_records}")
            
            
        #overlay color    
        self.after(50, self.color_status_display)

    def earmark_next_page(self):
        total_records = getattr(self, "last_earmark_total_records", 0)
        total_pages = max(1, (total_records + 12 - 1) // 12)

        if self.earmark_current_page + 1 < total_pages:
            self.earmark_current_page += 1
            self.load_earmarks()
    
    def earmark_prev_page(self):
        if self.earmark_current_page > 0:
            self.earmark_current_page -= 1
            self.load_earmarks()

        
    def show_obligation_details_form(self, earmark_no, allotment_id, parent_popup=None):
        parent_window = parent_popup if parent_popup is not None else self
        obligation_popup = ctk.CTkToplevel(self)
        obligation_popup.title("Obligations Form")
        obligation_popup.transient(parent_window)
        
        def close_obligation_popup():
            try:
                obligation_popup.grab_release()
            except tk.TclError:
                pass
            obligation_popup.after(250, obligation_popup.destroy)

        obligation_popup.protocol("WM_DELETE_WINDOW", close_obligation_popup)

        popup_width = 900
        popup_height = 500
        self.center_popup_on_parent(obligation_popup, popup_width, popup_height)
        obligation_popup.lift()
        obligation_popup.focus_force()
        obligation_popup.grab_set()

        obligation_popup_header = ctk.CTkFrame(obligation_popup, fg_color="#8B0000", corner_radius=0, height=60)
        obligation_popup_header.pack(fill="x", side="top")
        obligation_popup_header.pack_propagate(False)

        ctk.CTkLabel(obligation_popup_header, text=f"Obligations under earmark {earmark_no}", font=("Calibri", 16, "bold"), text_color="#f0dede").pack(side="left", padx=20)
        self.obligation_layout_total_label = ctk.CTkLabel(obligation_popup_header, text="Obligation Amount: ₱0.00", font=("Calibri", 14, "bold"), text_color="#f0dede")
        self.obligation_layout_total_label.pack(side="right", padx=20)

        obligation_table_frame = ttk.Frame(obligation_popup)
        obligation_table_frame.pack(fill="both", expand=True, padx=15, pady=15)

        obligation_table_scrollbar = ttk.Scrollbar(obligation_table_frame, orient="vertical")
        obligation_table_scrollbar.pack(side="right", fill="y")

        obligation_tree_style = ttk.Style()
        obligation_tree_style.configure(
            "Obligation.Treeview.Heading",
            background="#8B0000",
            foreground="#f0dede",
            font=("Calibri", 11, "bold"),
            relief="flat",
            borderwidth=0
        )
        obligation_tree_style.map(
            "Obligation.Treeview.Heading",
            background=[("active", "#6B0000")]
        )
        obligation_tree_style.configure(
            "Obligation.Treeview",
            rowheight=26,
            font=("Segoe UI", 10),
            borderwidth=0
        )

        obligation_layout_tree = ttk.Treeview(
            obligation_table_frame,
            columns=("date_created", "en_no", "ors_burs_no", "payee", "particulars", "amount", "remarks"),
            show="headings",
            style="Obligation.Treeview",
            yscrollcommand=obligation_table_scrollbar.set
        )
        obligation_layout_tree.pack(fill="both", expand=True)
        obligation_table_scrollbar.config(command=obligation_layout_tree.yview)


        obligation_table_headers = {
            "date_created": "Date Created",
            "en_no": "Earmark No",
            "ors_burs_no": "ORS/BURS No",
            "payee": "Payee",
            "particulars": "Particulars",
            "amount": "Amount",
            "remarks": "Remarks"
        }
        for column_key, header_text in obligation_table_headers.items():
            obligation_layout_tree.heading(column_key, text=header_text)
            if column_key == "amount":
                obligation_layout_tree.column(column_key, anchor="e", width=120)
            else:
                obligation_layout_tree.column(column_key, anchor="w", width=120)

        apply_zebra_style(obligation_layout_tree, self.dark_mode)

        self.obligation_layout_tree = obligation_layout_tree
        self.load_obligation_details_data(allotment_id, earmark_no)
        
        obligation_popup_footer = ctk.CTkFrame(obligation_popup, fg_color="transparent", height=50)
        obligation_popup_footer.pack(fill="x", side="bottom", padx=15, pady=(0, 15))

        ctk.CTkButton(obligation_popup_footer, text="Close", command=obligation_popup.destroy, fg_color="#8B0000", hover_color="#6B0000", text_color="white", font=("Segoe UI", 12, "bold"), corner_radius=6, width=120).pack(side="right")
    
        if not obligation_layout_tree.get_children():
            notif = CTkMessagebox(title="No Obligations", message=f"No obligations found under earmark no {earmark_no}", icon="info", master=obligation_popup)
            notif.get()
            close_obligation_popup()
            
    def load_obligation_details_data(self, allotment_id, earmark_no):
        try:
            cursor = self.connection.cursor()
            self.obligation_layout_tree.delete(*self.obligation_layout_tree.get_children())

            cursor.execute("""
                SELECT id, allotment_id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks 
                FROM dbo.obligations
                WHERE allotment_id = ? AND en_no = ?
            """, (allotment_id, earmark_no))
            rows = cursor.fetchall()

            total = 0

            for row in rows:
                (obligation_id, allotment_id, date_created, en_no,
                ors_burs_no, payee, particulars, amount, remarks) = row

                amount_str = f"₱{float(amount):,.2f}"
                total += float(amount)

                self.obligation_layout_tree.insert("", "end", values=(
                    date_created,
                    en_no,
                    ors_burs_no,
                    payee,
                    particulars,
                    amount_str,
                    remarks
                ))

            self.obligation_layout_total_label.configure(text=f"Obligation Amount: ₱{total:,.2f}")

        except Exception as e:
            CTkMessagebox(title="Load Obligations Error", message=str(e), icon="cancel")
            
    def _on_earmark_select(self, event):
        selected = self.earmark_tree.selection()
        if not selected:
            return

        earmark_id = selected[0]
        try:
            info = self.earmark_data.get(int(earmark_id))
        except ValueError:
            return

        if not info:
            return

        self._load_filtered_obligations(info["allotment_id"], info["earmark_no"])
        self.update_footer(info["allotment_id"], info["earmark_no"], earmark_id)


    def _load_filtered_obligations(self, allotment_id, earmark_no):
        cursor = self.connection.cursor()
        try:
            cursor.execute("""
                SELECT id, allotment_id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks 
                FROM dbo.obligations
                WHERE allotment_id = ? AND en_no = ?
            """, (allotment_id, earmark_no))
            rows = cursor.fetchall()

            values_list = []
            for row in rows:
                values = (
                    row[0],                            # id (for iid if needed)
                    row[2],                            # date_created
                    row[3],                            # en_no
                    row[4],                            # ors_burs_no
                    row[5],                            # payee
                    row[6],                            # particulars
                    f"₱{float(row[7]):,.2f}",          # amount with formatting
                    row[8],                            # remarks
                )
                values_list.append(values)

            insert_rows(self.obligation_tree, values_list)

        except Exception as e:
            messagebox.showerror("Load Obligations Error", str(e))

    def _show_savings_popup(self, data):
        self.popup = tk.Toplevel(self)
        popup = self.popup
        popup.title("Savings Report")
        #popup.geometry("850x400")
        popup.transient(self)
        
        popup_width = 850
        popup_height = 400
        self.center_popup_on_parent(popup, popup_width, popup_height)

        popup.lift()
        popup.focus_force()

        # Re-lift if deiconified or focused
        # def on_raise(event):
        #     popup.lift()
        #     popup.focus_force()
        # popup.bind("<Visibility>", on_raise)
        # popup.bind("<FocusIn>", on_raise)

        # ---------- Frame + Canvas for scrollable Treeview ----------
        container = ttk.Frame(popup)
        container.pack(fill="both", expand=True, padx=10, pady=10)

        # Treeview frame
        tree_frame = ttk.Frame(container)
        tree_frame.pack(fill="both", expand=True)

        # Vertical scrollbar
        tree_scroll = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scroll.pack(side="right", fill="y")

        # Treeview
        tree = ttk.Treeview(
            tree_frame,
            columns=("earmark_no", "division", "funding",
                     "earmark_amount", "obligations", "balance", "date_created"),
            show="headings",
            yscrollcommand=tree_scroll.set
        )
        tree.pack(fill="both", expand=True)
        tree_scroll.config(command=tree.yview)

        # Headers
        headers = {
            "earmark_no": "Earmark No",
            "division": "Division",
            "funding": "Funding Source",
            "earmark_amount": "Earmark Amount",
            "obligations": "Total Obligations",
            "balance": "Balance",
            "date_created": "Date Created"
        }
        for col, text in headers.items():
            tree.heading(col, text=text)
            tree.column(col, width=120, anchor="w")

        # Insert data
        for row in data:
            tree.insert("", "end", values=row)

        apply_zebra_style(tree, self.dark_mode)

        # PDF button below
        # self.generate_excel_btn = ttk.Button(popup, text="Generate Excel", command=self.generate_excel_savings_report)
        # self.generate_excel_btn.pack(pady=10)
        
        self.generate_excel_btn = ctk.CTkButton(
            popup, text="Generate Excel", command=self.generate_excel_savings_report,
            fg_color="#1D9E75", hover_color="#167A5C",
            text_color="white", font=("Segoe UI", 12),
            corner_radius=6
        )
        self.generate_excel_btn.pack(pady=10)
        
        # self.pdf_btn = ttk.Button(popup, text="Generate PDF", command=self.generate_savings_pdf)
        # self.pdf_btn.pack(pady=10)
        
        self.pdf_btn = ctk.CTkButton(
            popup, text="Generate PDF", command=self.generate_savings_pdf,
            fg_color="#185FA5", hover_color="#134876",
            text_color="white", font=("Segoe UI", 12),
            corner_radius=6
        )
        self.pdf_btn.pack(pady=10)


    # def export_displayed_earmarks_to_excel(self):
    #     # --- Get headers ---
    #     headers = [self.earmark_tree.heading(col)["text"] for col in self.earmark_tree["columns"]]

    #     # --- Get rows ---
    #     data = []
    #     for iid in self.earmark_tree.get_children():
    #         row = self.earmark_tree.item(iid, "values")
    #         data.append(row)

    #     if not data:
    #         messagebox.showinfo("No Data", "There are no earmarks to export.")
    #         return

    #     # --- Ask user where to save ---
    #     file_path = filedialog.asksaveasfilename(
    #         defaultextension=".xlsx",
    #         filetypes=[("Excel Files", "*.xlsx")],
    #         title="Save Earmarks Excel"
    #     )
    #     if not file_path:
    #         return

    #     # --- Create DataFrame and export ---
    #     df = pd.DataFrame(data, columns=headers)
    #     try:
    #         df.to_excel(file_path, index=False)
    #         messagebox.showinfo("Export Complete", f"Earmarks exported to:\n{file_path}")
    #     except Exception as e:
    #         messagebox.showerror("Export Error", str(e))
    
    def export_displayed_earmarks_to_excel(self):
        try:
            # ---------- Rebuild SAME filters as load_earmarks (walang pagination) ----------
            filters = []
            params = []


            #Orig
            # year = self.year_var.get()
            # if year and year != "All":
            #     filters.append("YEAR(e.date_created) = ?")
            #     params.append(int(year))
            
            year = self.year_var.get()
            if year and year != "All":
                filters.append("YEAR(e.date_created) = ?")
                params.append(int(year))

            if self.date_filter_active:
                date_from = self.date_from_entry.get_date()
                date_to = self.date_to_entry.get_date()
                filters.append("CAST(e.date_created AS DATE) BETWEEN ? AND ?")
                params.append(date_from)
                params.append(date_to)
            

            division = self.division_var.get()
            if session.user_role == "Client User":
                division = session.user_office
            if division != "All" and division != "":
                filters.append("a.division_office = ?")
                params.append(division)

            funding = self.funding_var.get()
            if funding and funding != "All":
                filters.append("a.funding_source = ?")
                params.append(funding)

            # uacs_combined = self.uacs_combined_var.get()
            # if uacs_combined and uacs_combined != "All":
            #     code, desc = uacs_combined.split(" - ", 1)
            #     filters.append("a.uacs_code = ? AND a.uacs_description = ?")
            #     params.extend([code, desc])

            # flex_field = self.flex_field_var.get()
            # flex_value = self.flex_value_var.get().strip()

            # if flex_field and flex_value:
            #     if flex_field == "Earmark No.":
            #         filters.append("e.earmark_no LIKE ?")
            #         params.append(f"%{flex_value}%")
            #     elif flex_field == "Requisitionist":
            #         filters.append("e.requisitionist LIKE ?")
            #         params.append(f"%{flex_value}%")
            #     elif flex_field == "Particulars":
            #         filters.append("e.particulars LIKE ?")
            #         params.append(f"%{flex_value}%")
            #     elif flex_field == "Remarks":
            #         filters.append("e.remarks LIKE ?")
            #         params.append(f"%{flex_value}%")
            #     elif flex_field == "Project Description":
            #         filters.append("a.project_description LIKE ?")
            #         params.append(f"%{flex_value}%")
            
            flex_value = self.flex_value_entry.get().strip()

            if flex_value:
                flex_like = f"%{flex_value}%"
                filters.append("""(
                    e.earmark_no LIKE ? OR
                    e.requisitionist LIKE ? OR
                    e.particulars LIKE ? OR
                    e.remarks LIKE ? OR
                    a.project_description LIKE ? OR
                    a.uacs_code LIKE ? OR
                    a.uacs_description LIKE ?
                )""")
                params.extend([flex_like] * 7)

            status = self.status_var.get()
            if status and status != "All":
                filters.append("e.status = ?")
                params.append(status)

            allotment_class = self.allotment_class_var.get()
            if allotment_class and allotment_class != "All":
                uacs_map = {
                    "PS": "501",
                    "MOOE": "502",
                    "CO": "506"
                }
                prefix = uacs_map.get(allotment_class)
                if prefix:
                    filters.append("a.uacs_code LIKE ?")
                    params.append(f"{prefix}%")

            where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

            sort_option = self.sort_var.get()
            if sort_option == "Highest to Lowest":
                order_by = "CAST(e.amount AS DECIMAL(18,2)) DESC"
            elif sort_option == "Lowest to Highest":
                order_by = "CAST(e.amount AS DECIMAL(18,2)) ASC"
            else:
                order_by = "e.date_created DESC"

            # ---------- Fetch ALL matching records (walang OFFSET/FETCH) ----------
            cursor = self.connection.cursor()
            query = f"""
                SELECT 
                    a.division_office, a.funding_source, a.project_description,
                    a.uacs_code, a.uacs_description, a.allotment_amount,
                    e.date_created, e.earmark_no, e.requisitionist, e.particulars,
                    e.amount, e.remarks, e.status
                FROM dbo.earmarks e
                LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
                {where_clause}
                ORDER BY {order_by}
            """
            cursor.execute(query, params)
            rows = cursor.fetchall()
            cursor.close()

            if not rows:
                # messagebox.showinfo("No Data", "There are no earmarks to export.")
                CTkMessagebox(title="No Data", message="There are no Earmarks to export.", icon="info")
                return

            # ---------- Format same way as treeview display ----------
            headers = [self.earmark_tree.heading(col)["text"] for col in self.earmark_tree["columns"]]

            data = []
            grand_total = 0
            for row in rows:
                (division_office, funding_source, project_description,
                 uacs_code, uacs_description, allotment_amount,
                 date_created, earmark_no, requisitionist, particulars,
                 amount, remarks, status) = row

                amount = float(amount) if amount is not None else 0
                grand_total += amount

                data.append((
                    division_office, funding_source, project_description,
                    uacs_code, uacs_description, f"₱{float(allotment_amount):,.2f}",
                    date_created, earmark_no, requisitionist, particulars,
                    f"₱{amount:,.2f}", remarks, status
                ))

            #
            total_row = [""] * len(headers)
            total_row[-4] = "TOTAL:" 
            total_row[-3] = f"₱{grand_total:,.2f}"  
            data.append(tuple(total_row))

            # 

            
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel Files", "*.xlsx")],
                initialfile="Earmarked Report.xlsx",
                title="Save Earmarks Excel"
                
            )
            if not file_path:
                return

            df = pd.DataFrame(data, columns=headers)
            df.to_excel(file_path, index=False)
            CTkMessagebox(title="Export Complete", message=f"Earmarks exported to:\n{file_path}\n\nTotal records:{len(rows)}", icon="check")
        except Exception as e:
            CTkMessagebox(title="Export Error", message=str(e), icon="cancel")


    def compute_savings_report(self):
        try:
            status = self.status_var.get()
            if status not in ("Closed", "All"):
                CTkMessagebox(title="Cannot Compute Savings", message="Cannot compute savings: only 'Closed' earmarks are allowed", icon="warning")
                return 

            cursor = self.connection.cursor()

            # 
            filters = ["e.status = 'Closed'"] 
            params = []

            year = self.year_var.get()
            if year and year != "All":
                filters.append("YEAR(e.date_created) = ?")
                params.append(int(year))
                
            if self.date_filter_active:
                date_from = self.date_from_entry.get_date()
                date_to = self.date_to_entry.get_date()
                filters.append("CAST(e.date_created AS DATE) BETWEEN ? AND ?")    
                params.append(date_from)
                params.append(date_to)

            division = self.division_var.get()
            if division and division != "All":
                filters.append("a.division_office = ?")
                params.append(division)

            funding = self.funding_var.get()
            if funding and funding != "All":
                filters.append("a.funding_source = ?")
                params.append(funding)


            where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

            # -
            cursor.execute(f"""
                SELECT e.id, e.earmark_no, a.division_office, a.funding_source,
                       e.amount, e.date_created, e.allotment_id
                FROM dbo.earmarks e
                LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
                {where_clause}
                ORDER BY a.division_office, e.earmark_no
            """, params)
            closed_earmarks = cursor.fetchall()

            if not closed_earmarks:
                CTkMessagebox(title="No Data", message="No closed Earmarks found for Current Filters.", icon="info")
                return

            # -
            report_data = []
            for earmark in closed_earmarks:
                earmark_id, earmark_no, division, funding, earmark_amount, date_created, allotment_id = earmark


                cursor.execute("""
                    SELECT SUM(amount) FROM dbo.obligations
                    WHERE allotment_id = ? AND en_no = ?
                """, (allotment_id, earmark_no))
                total_obligations = cursor.fetchone()[0] or 0

                balance = earmark_amount - total_obligations
                report_data.append((
                    earmark_no, division, funding,
                    earmark_amount, total_obligations, balance, date_created
                ))  

            # ---------- Show popup ----------
            self._show_savings_popup(report_data)

        except Exception as e:
            CTkMessagebox(title="Compute Savings Error", message=f"Error Computing Savings:\n{str(e)}", icon="cancel")

    def can_edit_status(self):
        return session.user_role not in ("Disbursement Staff", "Client User")

    # def show_earmark_details(self, event):
    #     selected = self.earmark_tree.focus()
    #     if not selected:
    #         return

    #     earmark_id = int(selected)
    #     values = self.earmark_tree.item(selected, "values")

    #     headers = [
    #         "Division", "Funding Source", "Project", "UACS Code", "UACS Description",
    #         "Allotment", "Date Created", "Earmark No", "Requisitionist",
    #         "Particulars", "Amount", "Remarks", "Status"
    #     ]

    #     popup = tk.Toplevel(self)
    #     popup.title("Details Form")
    #     popup.geometry("450x550")
    #     popup.transient(self)
    #     popup.lift()
    #     popup.focus_force()

    #     bg_color = "#2e2e2e" if self.dark_mode else "#f0f0f0"
    #     fg_color = "white" if self.dark_mode else "black"
    #     popup.configure(bg=bg_color)

    #     container = ttk.Frame(popup)
    #     container.pack(fill="both", expand=True, padx=15, pady=15)

        
    #     #overlay color
    #     earmark_id = int(selected)
    #     values = self.earmark_tree.item(selected, "values")
    #     status_value = self.earmark_data[earmark_id]["status"]
    #     status_var = tk.StringVar(value=status_value)

    #     for i, (label, val) in enumerate(zip(headers, values)):
    #         ttk.Label(
    #             container,
    #             text=label + ":",
    #             font=("Segoe UI", 10, "bold")
    #         ).grid(row=i, column=0, sticky="nw", pady=5, padx=(0, 10))

    #         # 🔑 STATUS FIELD LOGIC
    #         if label == "Status" and self.can_edit_status():
    #             status_cb = ttk.Combobox(
    #                 container,
    #                 textvariable=status_var,
    #                 values=["On-going", "Closed", "Cancelled"],
    #                 state="readonly",
    #                 width=20
    #             )
    #             status_cb.grid(row=i, column=1, sticky="w")
    #         else:
    #             if len(str(val)) > 40:
    #                 txt = tk.Text(
    #                     container,
    #                     height=3,
    #                     wrap="word",
    #                     bg=bg_color,
    #                     fg=fg_color,
    #                     relief="flat"
    #                 )
    #                 txt.insert("1.0", val)
    #                 txt.config(state="disabled")
    #                 txt.grid(row=i, column=1, sticky="w")
    #             else:
    #                 ttk.Label(container, text=val).grid(row=i, column=1, sticky="w")

    #     # ---- SAVE BUTTON (only if editable) ----
    #     if self.can_edit_status():
    #         def save_status():
    #             try:
    #                 cursor = self.connection.cursor()
    #                 cursor.execute(
    #                     "UPDATE dbo.earmarks SET status = ? WHERE id = ?",
    #                     (status_var.get(), earmark_id)
    #                 )
    #                 self.connection.commit()
    #                 popup.destroy()
    #                 self.load_earmarks()
    #                 CTkMessagebox(title="Success", message="Status updated Successfully.", icon="check")
    #             except Exception as e:
    #                 CTkMessagebox(title="Update Error", message=str(e), icon="cancel")

    #         ttk.Button(container, text="Save", command=save_status).grid(
    #             row=len(headers), column=0, pady=20
    #         )

    #     ttk.Button(container, text="Close", command=popup.destroy).grid(
    #         row=len(headers), column=1, pady=20
    #     )

    #     container.columnconfigure(1, weight=1)
    
    def show_earmark_details(self, event):
        selected = self.earmark_tree.focus()
        if not selected:
            return

        earmark_id = int(selected)
        values = self.earmark_tree.item(selected, "values")

        headers = [
            "Division", "Funding Source", "Project", "UACS Code", "UACS Description",
            "Allotment", "Date Created", "Earmark No", "Requisitionist",
            "Particulars", "Amount", "Remarks", "Status"
        ]

        status_value = self.earmark_data[earmark_id]["status"]
        status_var = tk.StringVar(value=status_value)

        popup = ctk.CTkToplevel(self)
        popup.withdraw()
        popup.title("Earmark Details")
        popup.resizable(False, False)
        popup.transient(self)

        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_label = ("Segoe UI", 10)
        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        font_field = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")
        font_value = ctk.CTkFont(family="Segoe UI", size=13)

        can_edit = self.can_edit_status()

        # ---------- Header ----------
        header = ctk.CTkFrame(popup, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(
            title_box, text="Earmark Details",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title_box,
            text="Review the details and update the status below" if can_edit
                 else "Review the earmark details below",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#D6E6F5", anchor="w",
        ).pack(fill="x")

        if not can_edit:
            ctk.CTkLabel(
                header, text="  View only  ",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color=COLOR_PRIMARY, fg_color="white", corner_radius=12, height=26,
            ).pack(side="right", padx=24)

        footer = ctk.CTkFrame(popup, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        # ---------- Body ----------
        content_frame = ctk.CTkScrollableFrame(popup, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(14, 0))

        columns_row = ctk.CTkFrame(content_frame, fg_color="transparent")
        columns_row.pack(fill="both", expand=True)
        columns_row.grid_columnconfigure(0, weight=2, uniform="cols")
        columns_row.grid_columnconfigure(1, weight=3, uniform="cols")
        columns_row.grid_rowconfigure(0, weight=1)

        def make_card(parent, title, column, padx):
            card = ctk.CTkFrame(
                parent, fg_color=COLOR_CARD, corner_radius=10,
                border_width=1, border_color=COLOR_CARD_BORDER,
            )
            card.grid(row=0, column=column, sticky="nsew", padx=padx)
            ctk.CTkLabel(card, text=title, font=font_title, text_color=COLOR_TEXT, anchor="w").pack(
                fill="x", padx=18, pady=(16, 4))
            ctk.CTkFrame(card, height=2, width=36, fg_color=COLOR_PRIMARY, corner_radius=1).pack(
                anchor="w", padx=18, pady=(0, 6))
            return card

        def add_value_row(card, label, val, wrap):
            wrapper = ctk.CTkFrame(card, fg_color="transparent")
            wrapper.pack(fill="x", padx=18, pady=6)
            ctk.CTkLabel(wrapper, text=label, font=font_field,
                         text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 2))
            ctk.CTkLabel(wrapper, text=str(val), font=font_value, text_color=COLOR_TEXT,
                         anchor="w", justify="left", wraplength=wrap).pack(fill="x")
            
        def forward_scroll(event):
            content_frame._parent_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"


        left_card = make_card(columns_row, "Linked Allotment", 0, (0, 8))
        for i in range(0, 6):
            add_value_row(left_card, headers[i], values[i], 250)
        ctk.CTkFrame(left_card, height=8, fg_color="transparent").pack()

        right_card = make_card(columns_row, "Earmark Details", 1, (8, 0))
        for i in range(6, len(headers)):
            label = headers[i]
            val = values[i]
            if label == "Status" and can_edit:
                wrapper = ctk.CTkFrame(right_card, fg_color="transparent")
                wrapper.pack(fill="x", padx=18, pady=6)
                ctk.CTkLabel(wrapper, text=label, font=font_field,
                             text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
                status_cb = ttk.Combobox(
                    wrapper, textvariable=status_var,
                    values=["On-going", "Closed", "Cancelled"],
                    state="readonly", font=font_label,
                )
                status_cb.pack(fill="x", ipady=3)
                status_cb.bind("<MouseWheel>", forward_scroll)
            else:
                add_value_row(right_card, label, val, 380)
        ctk.CTkFrame(right_card, height=8, fg_color="transparent").pack()

        ctk.CTkButton(
            button_frame, text="Close", command=popup.destroy,
            fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
        ).pack(side="right", padx=(10, 0))

        if self.can_edit_status():
            def save_status():
                #original code
                # try:
                #     cursor = self.connection.cursor()
                #     cursor.execute(
                #         "UPDATE dbo.earmarks SET status = ? WHERE id = ?",
                #         (status_var.get(), earmark_id)
                #     )
                #     self.connection.commit()
                #     popup.destroy()
                #     self.load_earmarks()
                #     CTkMessagebox(title="Success", message="Status updated Successfully.", icon="check")
                #end code
                
                #audit trail
                try:
                    cursor = self.connection.cursor()
                    old_status_text = ""
                    earmark_label_text = ""
                    try:
                        cursor.execute("SELECT status, earmark_no, allotment_id FROM dbo.earmarks WHERE id = ?", (earmark_id,))
                        old_status_row = cursor.fetchone()
                        if old_status_row is not None:
                            old_status_text = str(old_status_row[0] or "").strip()
                            earmark_label_text = f"Earmark No: '{old_status_row[1] or ''}'; Allotment ID: '{old_status_row[2] or ''}'; "
                    except Exception as old_values_error:
                        print("AUDIT OLD VALUES ERROR:", old_values_error)

                    cursor.execute(
                        "UPDATE dbo.earmarks SET status = ? WHERE id = ?",
                        (status_var.get(), earmark_id)
                    )
                    self.connection.commit()

                    new_status_text = str(status_var.get() or "").strip()
                    if old_status_text != new_status_text:
                        status_audit_details = earmark_label_text + f"Status: '{old_status_text}' -> '{new_status_text}'"
                    else:
                        status_audit_details = earmark_label_text + "No field changes"
                    try:
                        log_audit_event(
                            self.connection,
                            session.user_data["id"],
                            session.user_data["name"],
                            "UPDATE",
                            "Earmarked PR Monitoring",
                            record_id=str(earmark_id),
                            details=status_audit_details
                        )
                    except Exception as audit_error:
                        print("AUDIT LOG ERROR:", audit_error)

                    popup.destroy()
                    self.load_earmarks()
                    CTkMessagebox(title="Success", message="Status updated Successfully.", icon="check")
                    #audit trail end

                
                except Exception as e:
                    CTkMessagebox(title="Update Error", message=str(e), icon="cancel")

            ctk.CTkButton(
                button_frame, text="Save", command=save_status,
                fg_color="#1D9E75", hover_color="#17805e",
                width=110, height=36, corner_radius=8,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            ).pack(side="right")

        popup_width, popup_height = 900, 620
        self.center_popup_on_parent(popup, popup_width, popup_height)
        popup.deiconify()   
        popup.lift()    
        popup.focus_force()
        popup.after(50, popup.grab_set)

    def show_obligation_details(self, event):
        selected = self.obligation_tree.focus()
        if not selected:
            return

        values = self.obligation_tree.item(selected, "values")
        headers = ["Date Created", "EN No", "ORS/BURS No", "Payee", "Particulars", "Amount", "Remarks"]

        self._show_popup("Obligation Details", headers, values)
    
    def show_overdue_earmark_details(self, event):
        selected = self.overdue_tree.focus()
        if not selected:
            return

        values = self.overdue_tree.item(selected, "values")
        headers = [
            "Date Created", "Earmark No", "Division", "Funding Source", "Project",
            "UACS Code", "Particulars", "Amount", "Obligated Amount", "Balance", "Aging"
        ]

        popup = ctk.CTkToplevel(self)
        popup.title("Earmark Details")
        popup.transient(self)

        popup_width = 480
        popup_height = 560
        self.center_popup_on_parent(popup, popup_width, popup_height)
        popup.resizable(False, False)
        popup.lift()
        popup.focus_force()
        popup.grab_set()

        header_frame = ctk.CTkFrame(popup, fg_color="#8B0000", corner_radius=0, height=60)
        header_frame.pack(fill="x", side="top")
        header_frame.pack_propagate(False)

        ctk.CTkLabel(
            header_frame,
            text="⚠ Earmark Details",
            font=("Segoe UI", 16, "bold"),
            text_color="white"
        ).pack(side="left", padx=20)

        scroll_frame = ctk.CTkScrollableFrame(popup, corner_radius=0, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, padx=15, pady=15)
        scroll_frame.grid_columnconfigure(1, weight=1)
        
        earmark_no = values[1]
        
        allotment_id = None
        for raw_row in self.overdue_earmarks_data:
            if str(raw_row[0]) == str(earmark_no):
                allotment_id = raw_row[1] 
                break

        for i, (label, val) in enumerate(zip(headers, values)):
            row_card = ctk.CTkFrame(
                scroll_frame,
                corner_radius=8,
                fg_color=("#f7f7f7" if i % 2 == 0 else "#ffffff")
            )
            row_card.pack(fill="x", pady=4)
            row_card.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(row_card, text=label + ":", font=("Segoe UI", 11, "bold"), text_color="black", anchor="w").grid(row=0, column=0, sticky="w", padx=(12, 8), pady=8)
            if label == "Obligated Amount":
                value_frame = ctk.CTkFrame(row_card, fg_color="transparent")
                value_frame.grid(row=0, column=1, sticky="w", padx=(0, 12), pady=8)

                ctk.CTkLabel(value_frame, text=str(val), font=("Segoe UI", 11), text_color="#1a1a1a").pack(side="left")

                view_obligation_icon = tk.Label(
                    value_frame,
                    text="👁",
                    font=("Segoe UI", 13),
                    cursor="hand2"
                )
                view_obligation_icon.pack(side="left", padx=(8, 0))
                view_obligation_icon.bind("<Button-1>", lambda e: self.show_obligation_details_form(earmark_no, allotment_id, popup))
            else:
                ctk.CTkLabel(row_card, text=str(val), font=("Segoe UI", 11), text_color="#1a1a1a", anchor="w", justify="left", wraplength=260).grid(row=0, column=1, sticky="w", padx=(0, 12), pady=8)

            
        footer_frame = ctk.CTkFrame(popup, fg_color="transparent", height=60)
        footer_frame.pack(fill="x", side="bottom", padx=15, pady=(0, 15))

        ctk.CTkButton(footer_frame, text="Close", command=popup.destroy, fg_color="#8B0000", hover_color="#6B0000", text_color="white", font=("Segoe UI", 12, "bold"), corner_radius=6,width=120).pack(side="right")
        
    def generate_excel_savings_report(self):
        try:
            cursor = self.connection.cursor()

            def format_date(val):
                if not val:
                    return ""
                try:
                    if hasattr(val, "strftime"):
                        return val.strftime("%Y-%m-%d")
                    return str(val)
                except Exception:
                    return str(val)

            # ---------- build filters (same as generate_savings_pdf) ----------
            filters = ["e.status = 'Closed'"]
            params = []

            year = self.year_var.get()
            division_filter = self.division_var.get()
            funding_filter = self.funding_var.get()
            
            if self.date_filter_active:
                date_from = self.date_from_entry.get_date()
                date_to = self.date_to_entry.get_date()
                filters.append("CAST(e.date_created AS DATE) BETWEEN ? AND ?")
                params.append(date_from)
                params.append(date_to)

            if year and year != "All":
                filters.append("YEAR(e.date_created) = ?")
                params.append(int(year))
            if division_filter and division_filter != "All":
                filters.append("a.division_office = ?")
                params.append(division_filter)
            if funding_filter and funding_filter != "All":
                filters.append("a.funding_source = ?")
                params.append(funding_filter)

            where_clause = "WHERE " + " AND ".join(filters)

            # ---------- fetch earmarks (same as PDF) ----------
            cursor.execute(f"""
                SELECT e.id, e.earmark_no, a.project_description,
                    a.uacs_code, a.uacs_description, e.date_created,
                    e.particulars, e.amount, a.division_office,
                    a.funding_source, e.allotment_id
                FROM dbo.earmarks e
                LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
                {where_clause}
                ORDER BY a.funding_source, a.division_office, e.earmark_no
            """, params)
            earmarks = cursor.fetchall()

            if not earmarks:
                # messagebox.showinfo("No Data", "No closed earmarks found for current filters.")
                CTkMessagebox(title="No Data", message="No closed earmarks found for current filters.", icon="info")
                return

            # ---------- group by funding -> division (same as PDF) ----------
            grouped = OrderedDict()
            for e in earmarks:
                (earmark_id, earmark_no, project, uacs_code, uacs_desc, date_created,
                particulars, earmark_amount, division, funding, allotment_id) = e

                grouped.setdefault(funding, OrderedDict()).setdefault(division, []).append({
                    "earmark_id": earmark_id,
                    "earmark_no": earmark_no,
                    "project": project,
                    "uacs_code": uacs_code,
                    "uacs_desc": uacs_desc,
                    "date_created": date_created,
                    "particulars": particulars,
                    "earmark_amount": earmark_amount or 0,
                    "division": division,
                    "funding": funding,
                    "allotment_id": allotment_id,
                })

            # ---------- ask file name ----------
            # filename = filedialog.asksaveasfilename(
            #     title="Save Excel",
            #     defaultextension=".xlsx",
            #     initialfile=f"Agency_Savings_Summary_FY_{year if year != 'All' else 'ALL'}.xlsx",
            #     filetypes=[("Excel Files", "*.xlsx")]
            # ---------- ask file name ----------
            if self.date_filter_active:
                date_range_text = f"{self.date_from_entry.get_date().strftime('%Y%m%d')}_to_{self.date_to_entry.get_date().strftime('%Y%m%d')}"
            else:
                date_range_text = "ALL"

            filename = filedialog.asksaveasfilename(
                title="Save Excel",
                defaultextension=".xlsx",
                initialfile=f"Agency Savings Summary - {date_range_text}.xlsx",
                filetypes=[("Excel Files", "*.xlsx")]
            )
            if not filename:
                return

            # ---------- Excel setup ----------
            wb = Workbook()
            ws = wb.active
            ws.title = "Savings Summary"

            fy_text = year if year != "All" else "ALL"

            header_fill = PatternFill(start_color="324c64", end_color="324c64", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True, size=9)
            title_font = Font(bold=True, size=14)
            subheader_font = Font(bold=True, size=11)
            subtotal_font = Font(bold=True, size=9)
            thin_border = Border(
                left=Side(style="thin", color="CCCCCC"),
                right=Side(style="thin", color="CCCCCC"),
                top=Side(style="thin", color="CCCCCC"),
                bottom=Side(style="thin", color="CCCCCC"),
            )

            table_header = [
                "Project", "UACS Code & Description", "Date Created", "Earmark No.",
                "Particulars", "Earmark Amount", "ORS/BURS No.", "ORS Date", "Payee",
                "Obligation Particulars", "Obligation Amount", "Earmark Balance"
            ]
            num_cols = len(table_header)
            row_idx = 1

            # Title
            ws.cell(row=row_idx, column=1, value=f"Agency Savings Summary (Earmarks vs Obligations) FY {fy_text}")
            ws.cell(row=row_idx, column=1).font = title_font
            ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=num_cols)
            row_idx += 1

            filters_line = [
                f"Funding Source: {funding_filter if funding_filter and funding_filter != 'All' else 'All'}",
                f"Division: {division_filter if division_filter and division_filter != 'All' else 'All'}"
            ]
            ws.cell(row=row_idx, column=1, value=" | ".join(filters_line))
            ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=num_cols)
            row_idx += 2

            grand_total_earmark = 0
            grand_total_obligations = 0
            grand_total_balance = 0

            for funding, divisions in grouped.items():
                ws.cell(row=row_idx, column=1, value=f"Funding Source: {funding}").font = subheader_font
                row_idx += 1

                funding_total_earmark = 0
                funding_total_obligations = 0
                funding_total_balance = 0

                for division, e_rows in divisions.items():
                    ws.cell(row=row_idx, column=1, value=division).font = subheader_font
                    row_idx += 1

                    # table header row per division
                    for col_num, htext in enumerate(table_header, start=1):
                        cell = ws.cell(row=row_idx, column=col_num, value=htext)
                        cell.fill = header_fill
                        cell.font = header_font
                        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                        cell.border = thin_border
                    row_idx += 1

                    division_total_earmark = 0
                    division_total_obligations = 0
                    division_total_balance = 0

                    # for r in e_rows:
                    #     earmark_amount = r["earmark_amount"]
                    #     division_total_earmark += earmark_amount

                    #     cursor.execute("""
                    #         SELECT ors_burs_no, date_created, payee, particulars, amount
                    #         FROM dbo.obligations
                    #         WHERE allotment_id = ? AND en_no = ?
                    #         ORDER BY date_created
                    #     """, (r["allotment_id"], r["earmark_no"]))
                    #     obligations = cursor.fetchall()

                    #     remaining = earmark_amount
                    #     total_obligations = 0
                    
                    for r in e_rows:
                        earmark_amount = r["earmark_amount"]
                        division_total_earmark += earmark_amount

                        # fetch obligations for this earmark
                        if self.date_filter_active:
                            date_from = self.date_from_entry.get_date()
                            date_to = self.date_to_entry.get_date()
                            cursor.execute("""
                                SELECT ors_burs_no, date_created, payee, particulars, amount
                                FROM dbo.obligations
                                WHERE allotment_id = ? AND en_no = ?
                                AND CAST(date_created AS DATE) BETWEEN ? AND ?
                                ORDER BY date_created
                            """, (r["allotment_id"], r["earmark_no"], date_from, date_to))
                        elif year and year != "All":
                            cursor.execute("""
                                SELECT ors_burs_no, date_created, payee, particulars, amount
                                FROM dbo.obligations
                                WHERE allotment_id = ? AND en_no = ?
                                AND YEAR(date_created) = ?
                                ORDER BY date_created
                            """, (r["allotment_id"], r["earmark_no"], int(year)))
                        else:
                            cursor.execute("""
                                SELECT ors_burs_no, date_created, payee, particulars, amount
                                FROM dbo.obligations
                                WHERE allotment_id = ? AND en_no = ?
                                ORDER BY date_created
                            """, (r["allotment_id"], r["earmark_no"]))
                        obligations = cursor.fetchall()

                        remaining = earmark_amount
                        total_obligations = 0

                        def write_row(row_data):
                            nonlocal row_idx
                            for col_num, val in enumerate(row_data, start=1):
                                cell = ws.cell(row=row_idx, column=col_num, value=val)
                                cell.border = thin_border
                                if col_num in (6, 11, 12) and isinstance(val, (int, float)):
                                    cell.number_format = "#,##0.00"
                                    cell.alignment = Alignment(horizontal="right")
                            row_idx += 1

                        if obligations:
                            first_row = True
                            for ob in obligations:
                                ors_no, ors_date, payee, ob_particulars, ob_amount = ob
                                ob_amount = ob_amount or 0
                                remaining -= ob_amount
                                total_obligations += ob_amount

                                write_row([
                                    r["project"] if first_row else "",
                                    f"{r['uacs_code']} - {r['uacs_desc']}" if first_row else "",
                                    format_date(r["date_created"]) if first_row else "",
                                    r["earmark_no"] if first_row else "",
                                    r["particulars"] if first_row else "",
                                    earmark_amount if first_row else None,
                                    ors_no, format_date(ors_date), payee, ob_particulars,
                                    ob_amount, remaining,
                                ])
                                first_row = False
                        else:
                            write_row([
                                r["project"], f"{r['uacs_code']} - {r['uacs_desc']}",
                                format_date(r["date_created"]), r["earmark_no"], r["particulars"],
                                earmark_amount, "-", "-", "-", "-", 0, earmark_amount
                            ])
                            remaining = earmark_amount

                        division_total_obligations += total_obligations
                        division_total_balance += remaining

                        # subtotal row (per earmark)
                        ws.cell(row=row_idx, column=5, value="Subtotal:").font = subtotal_font
                        for col, val in ((6, earmark_amount), (11, total_obligations), (12, remaining)):
                            c = ws.cell(row=row_idx, column=col, value=val)
                            c.font = subtotal_font
                            c.number_format = "#,##0.00"
                        row_idx += 2  # blank row, same spacing as PDF

                    funding_total_earmark += division_total_earmark
                    funding_total_obligations += division_total_obligations
                    funding_total_balance += division_total_balance

                    ws.cell(row=row_idx, column=5, value="Division Total:").font = subtotal_font
                    for col, val in ((6, division_total_earmark), (11, division_total_obligations), (12, division_total_balance)):
                        c = ws.cell(row=row_idx, column=col, value=val)
                        c.font = subtotal_font
                        c.number_format = "#,##0.00"
                    row_idx += 2

                ws.cell(row=row_idx, column=1,
                        value=f"{funding} Total: Earmarks {funding_total_earmark:,.2f} | "
                            f"Obligations {funding_total_obligations:,.2f} | Savings {funding_total_balance:,.2f}").font = subheader_font
                row_idx += 2

                grand_total_earmark += funding_total_earmark
                grand_total_obligations += funding_total_obligations
                grand_total_balance += funding_total_balance

            row_idx += 1
            ws.cell(row=row_idx, column=1,
                    value=f"Grand Total: Earmarks {grand_total_earmark:,.2f} | "
                        f"Obligations {grand_total_obligations:,.2f} | Savings {grand_total_balance:,.2f}").font = Font(bold=True, size=12)

            col_widths = [22, 26, 12, 12, 22, 14, 16, 12, 16, 22, 14, 14]
            for i, width in enumerate(col_widths, start=1):
                ws.column_dimensions[get_column_letter(i)].width = width

            wb.save(filename)
            # messagebox.showinfo("Success", f"Excel saved as:\n{filename}")
            if hasattr(self, "popup") and self.popup.winfo_exists():
                self.popup.destroy()
            CTkMessagebox(title="Success", message=f"Excel saved as:\n{filename}", icon="check")

        except Exception as e:
            # messagebox.showerror("Excel Error", str(e))
            CTkMessagebox(title="Excel Error", message=str(e), icon="cancel")


    def generate_savings_pdf(self):
        try:
            cursor = self.connection.cursor()

            # ---------- helpers ----------
            def format_date(val):
                if not val:
                    return ""
                try:
                    if hasattr(val, "strftime"):
                        return val.strftime("%Y-%m-%d")
                    return str(val)
                except Exception:
                    return str(val)

            body_style = ParagraphStyle('body_cell', fontSize=8, leading=10)
            header_style = ParagraphStyle('header_cell', fontSize=8, leading=9, alignment=1, textColor=colors.white)

            def wrap_text(txt):
                return Paragraph("" if txt is None else str(txt), body_style)

            def wrap_header(txt):
                return Paragraph(str(txt), header_style)

            # ---------- build filters ----------
            filters = ["e.status = 'Closed'"]
            params = []

            year = self.year_var.get()
            division_filter = self.division_var.get()
            funding_filter = self.funding_var.get()
            
            if self.date_filter_active:
                date_from = self.date_from_entry.get_date()
                date_to = self.date_to_entry.get_date()
                filters.append("CAST(e.date_created AS DATE) BETWEEN ? AND ?")
                params.append(date_from)
                params.append(date_to)

            if year and year != "All":
                filters.append("YEAR(e.date_created) = ?")
                params.append(int(year))
            if division_filter and division_filter != "All":
                filters.append("a.division_office = ?")
                params.append(division_filter)
            if funding_filter and funding_filter != "All":
                filters.append("a.funding_source = ?")
                params.append(funding_filter)


            where_clause = "WHERE " + " AND ".join(filters)

            # ---------- fetch earmarks ----------
            cursor.execute(f"""
                SELECT e.id, e.earmark_no, a.project_description,
                       a.uacs_code, a.uacs_description, e.date_created,
                       e.particulars, e.amount, a.division_office,
                       a.funding_source, e.allotment_id
                FROM dbo.earmarks e
                LEFT JOIN dbo.allotments a ON e.allotment_id = a.id
                {where_clause}
                ORDER BY a.funding_source, a.division_office, e.earmark_no
            """, params)
            earmarks = cursor.fetchall()

            if not earmarks:
                # messagebox.showinfo("No Data", "No closed earmarks found for current filters.")
                CTkMessagebox(title="No Data", message="No closed earmarks found for current filters.", icon="info")
                return

            # 
            grouped = OrderedDict() 
            for e in earmarks:
                (earmark_id, earmark_no, project, uacs_code, uacs_desc, date_created,
                 particulars, earmark_amount, division, funding, allotment_id) = e

                grouped.setdefault(funding, OrderedDict()).setdefault(division, []).append({
                    "earmark_id": earmark_id,
                    "earmark_no": earmark_no,
                    "project": project,
                    "uacs_code": uacs_code,
                    "uacs_desc": uacs_desc,
                    "date_created": date_created,
                    "particulars": particulars,
                    "earmark_amount": earmark_amount or 0,
                    "division": division,
                    "funding": funding,
                    "allotment_id": allotment_id,
                })

            # ---------- ask file name ----------
            # filename = filedialog.asksaveasfilename(
            #     title="Save PDF",
            #     defaultextension=".pdf",
            #     initialfile=f"Agency_Savings_Summary_FY_{year if year != 'All' else 'ALL'}.pdf",
            #     filetypes=[("PDF Files", "*.pdf")]
            # )
            if self.date_filter_active:
                date_range_text = f"{self.date_from_entry.get_date().strftime('%Y%m%d')}_to_{self.date_to_entry.get_date().strftime('%Y%m%d')}"
            else:
                date_range_text = "ALL"

            filename = filedialog.asksaveasfilename(
                title="Save PDF",
                defaultextension=".pdf",
                initialfile=f"Agency Savings Summary{date_range_text}.pdf",
                filetypes=[("PDF Files", "*.pdf")]
            )
            if not filename:
                return

            # ---------- PDF setup ----------
            doc = SimpleDocTemplate(
                filename,
                pagesize=landscape(A3),
                leftMargin=30, rightMargin=30, topMargin=40, bottomMargin=30
            )
            styles = getSampleStyleSheet()
            elements = []

            fy_text = year if year != "All" else "ALL"
            elements.append(Paragraph(f"<b>Agency Savings Summary (Earmarks vs Obligations) FY {fy_text}</b>", styles['Title']))
            elements.append(Spacer(1, 0.15 * inch))

            filters_line = []
            if funding_filter and funding_filter != "All":
                filters_line.append(f"Funding Source: {funding_filter}")
            else:
                filters_line.append("Funding Source: All")
            if division_filter and division_filter != "All":
                filters_line.append(f"Division: {division_filter}")
            else:
                filters_line.append("Division: All")
            elements.append(Paragraph(" | ".join(filters_line), styles['Normal']))
            elements.append(Spacer(1, 0.25 * inch))

            # headers
            table_header = [
                wrap_header("Project"),
                wrap_header("UACS Code & Description"),
                wrap_header("Date Created"),
                wrap_header("Earmark No."),
                wrap_header("Particulars"),
                wrap_header("Earmark Amount"),
                wrap_header("ORS/BURS No."),
                wrap_header("ORS Date"),
                wrap_header("Payee"),
                wrap_header("Obligation Particulars"),
                wrap_header("Obligation Amount"),
                wrap_header("Earmark Balance"),
            ]

            # col widths for A3 landscape
            col_widths = [120, 120, 65, 65, 120, 70, 110, 65, 80, 120, 70, 80]

            # grand totals
            grand_total_earmark = 0
            grand_total_obligations = 0
            grand_total_balance = 0

            # ---------- loop funding sources ----------
            for funding, divisions in grouped.items():
                # Funding header
                elements.append(Paragraph(f"<b>Funding Source: {funding}</b>", styles['Heading2']))
                elements.append(Spacer(1, 0.1 * inch))

                # funding-level totals
                funding_total_earmark = 0
                funding_total_obligations = 0
                funding_total_balance = 0

                # ---------- loop divisions ----------
                for division, e_rows in divisions.items():
                    elements.append(Paragraph(f"<b>{division}</b>", styles['Heading3']))
                    elements.append(Spacer(1, 0.05 * inch))

                    data = [table_header]

                    division_total_earmark = 0
                    division_total_obligations = 0
                    division_total_balance = 0

                    # each earmark
                    for r in e_rows:
                        earmark_amount = r["earmark_amount"]
                        division_total_earmark += earmark_amount

                        # fetch obligations for this earmark
                        if self.date_filter_active:
                            date_from = self.date_from_entry.get_date()
                            date_to = self.date_to_entry.get_date()
                            cursor.execute("""
                                SELECT ors_burs_no, date_created, payee, particulars, amount
                                FROM dbo.obligations
                                WHERE allotment_id = ? AND en_no = ?
                                AND CAST(date_created AS DATE) BETWEEN ? AND ?
                                ORDER BY date_created
                            """, (r["allotment_id"], r["earmark_no"], date_from, date_to))
                        elif year and year != "All":
                            cursor.execute("""
                                SELECT ors_burs_no, date_created, payee, particulars, amount
                                FROM dbo.obligations
                                WHERE allotment_id = ? AND en_no = ?
                                AND YEAR(date_created) = ?
                                ORDER BY date_created
                            """, (r["allotment_id"], r["earmark_no"], int(year)))
                        else:
                            cursor.execute("""
                                SELECT ors_burs_no, date_created, payee, particulars, amount
                                FROM dbo.obligations
                                WHERE allotment_id = ? AND en_no = ?
                                ORDER BY date_created
                            """, (r["allotment_id"], r["earmark_no"]))
                        obligations = cursor.fetchall()

                        remaining = earmark_amount
                        total_obligations = 0

                        if obligations:
                            first_row = True
                            for ob in obligations:
                                ors_no, ors_date, payee, ob_particulars, ob_amount = ob
                                ob_amount = ob_amount or 0
                                remaining -= ob_amount
                                total_obligations += ob_amount

                                row = [
                                    wrap_text(r["project"]) if first_row else "",
                                    wrap_text(f"{r['uacs_code']} - {r['uacs_desc']}") if first_row else "",
                                    format_date(r["date_created"]) if first_row else "",
                                    r["earmark_no"] if first_row else "",
                                    wrap_text(r["particulars"]) if first_row else "",
                                    f"{earmark_amount:,.2f}" if first_row else "",
                                    ors_no,
                                    format_date(ors_date),
                                    wrap_text(payee),
                                    wrap_text(ob_particulars),
                                    f"{ob_amount:,.2f}",
                                    f"{remaining:,.2f}",
                                ]
                                data.append(row)
                                first_row = False
                        else:
                            # no obligations
                            row = [
                                wrap_text(r["project"]),
                                wrap_text(f"{r['uacs_code']} - {r['uacs_desc']}"),
                                format_date(r["date_created"]),
                                r["earmark_no"],
                                wrap_text(r["particulars"]),
                                f"{earmark_amount:,.2f}",
                                "-", "-", "-", "-",
                                "0.00",
                                f"{earmark_amount:,.2f}",
                            ]
                            data.append(row)
                            remaining = earmark_amount

                        division_total_obligations += total_obligations
                        division_total_balance += remaining

                        # subtotal (per earmark)
                        data.append(["", "", "", "", "Subtotal:",
                                     f"{earmark_amount:,.2f}", "", "", "", "",
                                     f"{total_obligations:,.2f}", f"{remaining:,.2f}"])
                        data.append([""] * len(table_header))

                    # division totals
                    funding_total_earmark += division_total_earmark
                    funding_total_obligations += division_total_obligations
                    funding_total_balance += division_total_balance

                    data.append(["", "", "", "", "Division Total:",
                                 f"{division_total_earmark:,.2f}", "", "", "", "",
                                 f"{division_total_obligations:,.2f}", f"{division_total_balance:,.2f}"])

                    table = Table(data, colWidths=col_widths, repeatRows=1)
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#324c64')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                        ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 8),
                        ('ALIGN', (5, 1), (5, -1), 'RIGHT'),
                        ('ALIGN', (10, 1), (11, -1), 'RIGHT'),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ]))
                    elements.append(KeepTogether(table))
                    elements.append(Spacer(1, 0.2 * inch))

                # funding totals
                elements.append(Paragraph(
                    f"<b>{funding} Total</b>: "
                    f"Earmarks <b>{funding_total_earmark:,.2f}</b> | "
                    f"Obligations <b>{funding_total_obligations:,.2f}</b> | "
                    f"Savings <b>{funding_total_balance:,.2f}</b>",
                    styles['Normal']
                ))
                elements.append(Spacer(1, 0.25 * inch))

                # accumulate grand
                grand_total_earmark += funding_total_earmark
                grand_total_obligations += funding_total_obligations
                grand_total_balance += funding_total_balance

            # grand totals
            elements.append(Spacer(1, 0.3 * inch))
            elements.append(Paragraph(
                f"<b>Grand Total</b>: "
                f"Earmarks <b>{grand_total_earmark:,.2f}</b> | "
                f"Obligations <b>{grand_total_obligations:,.2f}</b> | "
                f"Savings <b>{grand_total_balance:,.2f}</b>",
                styles['Heading2']
            ))

            doc.build(elements)
            # messagebox.showinfo("Success", f"PDF saved as:\n{filename}")
            
            if hasattr(self, "popup") and self.popup.winfo_exists():
                self.popup.destroy()
            
            CTkMessagebox(
                title="Success",
                message=f"PDF saved as:\n{filename}",
                icon="check"
            )


        except Exception as e:
            # messagebox.showerror("PDF Error", str(e))
            
            CTkMessagebox(
                title="PDF Error",
                message=str(e),
                icon="cancel"
            )

    def update_footer(self, allotment_id, earmark_no, earmark_id):
        try:
            cursor = self.connection.cursor()

            # Get earmark amount and status
            cursor.execute("SELECT amount, status FROM dbo.earmarks WHERE id = ?", (earmark_id,))
            result = cursor.fetchone()
            if not result:
                self.remaining_var.set("0.00")
                return

            earmark_amount, status = result
            earmark_amount = earmark_amount or 0

            # Only compute if status is 'On-going'
            if status.lower() != "on-going":
                self.remaining_var.set("0.00")
                return

            # Get total obligations linked
            cursor.execute("""
                SELECT SUM(amount) FROM dbo.obligations
                WHERE allotment_id = ? AND en_no = ?
            """, (allotment_id, earmark_no))
            total_obligations = cursor.fetchone()
            total_obligations = total_obligations[0] if total_obligations and total_obligations[0] is not None else 0

            # Compute remaining
            remaining = earmark_amount - total_obligations
            self.remaining_var.set(f"{remaining:,.2f}")

        except Exception as e:
            # messagebox.showerror("Footer Update Error", str(e))
            CTkMessagebox(
                title="Footer Update Error",
                message=str(e),
                icon="cancel"
            )


if __name__ == "__main__":
    
    root = tk.Tk()
    root.title("Earmarked PRs")
    root.geometry("1200x750")

    app = EarmarkObligationLinkForm(parent=root, dark_mode=True)
    app.pack(fill="both", expand=True, padx=10, pady=10)

    root.mainloop()


