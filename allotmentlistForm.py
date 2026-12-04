import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import configparser
import os
import session
import pyodbc
import customtkinter as ctk
from tkinter import filedialog
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas as _canvas

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import webbrowser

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


# # FOR PRODUCTION SETUP
def get_connection():
    config = configparser.ConfigParser()

    if not os.path.exists("config.ini"):
        raise FileNotFoundError("Missing config.ini")

    config.read("config.ini")

    server = config["database"]["server"]
    database = config["database"]["database"]
    uid = config["database"]["uid"]
    pwd = config["database"]["pwd"]

    conn_str = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
    )

    return pyodbc.connect(conn_str)


class NumberedCanvas(_canvas.Canvas):
    def __init__(self, *args, **kwargs):
        _canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_page_number(num_pages)
            _canvas.Canvas.showPage(self)
        _canvas.Canvas.save(self)

    def _draw_page_number(self, page_count):
        self.setFont('Helvetica-Bold', 9)
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(self._pagesize[0] - (1 * cm), 0.5 * cm, page_text)


class AllotmentListForm(tk.Frame):
    division_cache = None
    funding_source_cache = None
    uacs_cache = None
    def __init__(self, parent, connection=None, dark_mode=False):
        bg_color = "#2c3e50" if dark_mode else "#f0f0f0"
        super().__init__(parent, bg=bg_color)
        self.dark_mode = dark_mode
        self.connection = connection
        self.all_divisions = []

    
        self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
        self.fg = "#ecf0f1" if dark_mode else "#2c3e50"
        self.entry_bg = "#34495e" if dark_mode else "white"
        self.entry_fg = "#ecf0f1" if dark_mode else "black"
        self.tree_bg = "#2c3e50" if dark_mode else "white"
        self.tree_fg = "#ecf0f1" if dark_mode else "black"
        self.sel_bg = "#9370DB"
        self.sel_fg = "#ffffff"
        
        
        

        self.configure(bg=self.bg)

        self.conn = connection or get_connection()

        # session reference — same pattern as other modules (e.g. session.user_office)
        self.session_office = getattr(session, "user_office", None)
        self.load_division_list() 
        self.load_funding_source_list()
        self.load_uacs_list()

            
            
        self.columns = ["Year", "Division", "Funding Source", "Project Description",
                         "UACS Code", "UACS Description", "Amount", "Remarks"]

        self.allotment_current_page = 0
        self._nav_only = False
        self._reuse_page_size = False
        self.allotment_page_cache = {}
        self._ignore_resize = False


        #WITHOUT SIDEBAR
        # self.setup_treeview_style()

        # # --- Wrapper to hold scrollable canvas ---
        # wrapper = tk.Frame(self, bg=self.bg)
        # wrapper.pack(fill="both", expand=True)

        # self.canvas = tk.Canvas(wrapper, borderwidth=0, highlightthickness=0, bg=self.bg)
        # self.v_scroll_main = tk.Scrollbar(wrapper, orient="vertical", command=self.canvas.yview)
        # self.canvas.configure(yscrollcommand=self.v_scroll_main.set)

        # self.v_scroll_main.pack(side="right", fill="y")
        # self.canvas.pack(side="left", fill="both", expand=True)

        # self.main_frame = tk.Frame(self.canvas, bg=self.bg)
        # self.canvas_window = self.canvas.create_window((0, 0), window=self.main_frame, anchor="nw")

        # self.main_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        # self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width, height=e.height))

        # self.create_widgets()
        # # self.load_allotments()
        # self.after(50, self.load_allotments)
        
        self.setup_treeview_style()
        
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color="#1e2a3a")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        
        ctk.CTkLabel(
            self.sidebar, text="📁 Menu", font=("Segoe UI", 15, "bold"),
            text_color="#ecf0f1"
        ).pack(fill="x", padx=15, pady=(20, 15))

        
        self.content_container = tk.Frame(self, bg=self.bg)
        self.content_container.pack(side="left", fill="both", expand=True)
        
        self.nav_allotment_btn = ctk.CTkButton(
            self.sidebar, text="💰 Division Allotments", fg_color="#2563EB", hover_color="#3B82F6",
            text_color="#FFFFFF", corner_radius=8, height=42, anchor="w",
            border_width=1, border_color="#3B82F6",
            font=("Segoe UI", 13, "bold"), command=self.show_allotment_view 
        )
        self.nav_allotment_btn.pack(fill="x", padx=10, pady=(0, 6))
        
        self.nav_comparison_btn = ctk.CTkButton(
            self.sidebar, text="📊 PPMP Comparisons ", fg_color="transparent", hover_color="#293548",
            text_color="#CBD5E1", corner_radius=8, height=42, anchor="w",
            border_width=1, border_color="#334155",
            font=("Segoe UI", 13, "bold"), command=self.show_comparison_view
        )
        self.nav_comparison_btn.pack(fill="x", padx=10, pady=(0, 6))
        
        self.allotment_view_frame = tk.Frame(self.content_container, bg=self.bg)
        self.comparison_view_frame = tk.Frame(self.content_container, bg=self.bg)
        self.setup_comparison_table()
        #self.load_comparison_filters()

        
        wrapper = tk.Frame(self.allotment_view_frame, bg=self.bg)
        wrapper.pack(fill="both", expand=True)
        
        self.canvas = tk.Canvas(wrapper, borderwidth=0, highlightthickness=0, bg=self.bg)
        self.v_scroll_main = tk.Scrollbar(wrapper, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.v_scroll_main.set)

        self.v_scroll_main.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.main_frame = tk.Frame(self.canvas, bg=self.bg)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.main_frame, anchor="nw")

        self.main_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width, height=e.height))

        self.show_allotment_view()

        self.create_widgets()
        # self.load_allotments()
        self.after(50, self.load_allotments)
        

        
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
        self.allotment_page_cache = {}
        self.load_allotments()
        
     #2 functions for sidebar options   
    def show_allotment_view(self):
        self.comparison_view_frame.pack_forget()
        self.allotment_view_frame.pack(fill="both", expand=True)
        self.nav_allotment_btn.configure(fg_color="#2563EB", hover_color="#3B82F6", border_color="#3B82F6", text_color="#FFFFFF")
        self.nav_comparison_btn.configure(fg_color="transparent", hover_color="#293548", border_color="#334155", text_color="#CBD5E1")

    def show_comparison_view(self):
        self.allotment_view_frame.pack_forget()
        self.comparison_view_frame.pack(fill="both", expand=True)

        self.nav_comparison_btn.configure(
            fg_color="#2563EB",
            hover_color="#3B82F6",
            border_color="#3B82F6",
            text_color="#FFFFFF"
        )

        self.nav_allotment_btn.configure(
            fg_color="transparent",
            hover_color="#293548",
            border_color="#334155",
            text_color="#CBD5E1"
        )
        if not getattr(self, "_ppmp_alert_shown", False):
            self.show_ppmp_notice()
            self._ppmp_alert_shown = True

        #self.load_comparison_filters()
        self.load_comparisons()
        
    def show_ppmp_notice(self):
        popup = ctk.CTkToplevel(self)
        popup.withdraw()
        popup.title("Getting Started")
        popup.resizable(False, False)
        popup.transient(self)

        header = ctk.CTkFrame(popup, fg_color="#185FA5", corner_radius=0, height=70)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        ctk.CTkLabel(
            header,
            text="📊 PPMP / Comparisons Page",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="white",
        ).pack(side="left", padx=25)

        # ---------- Body ----------
        body = ctk.CTkFrame(popup, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=30, pady=25)

        ctk.CTkLabel(
            body,
            text="This page allows you to view and compare PPMP records.\n"
                 "To open a specific document, simply click on the link provided\n"
                 "in the table below.",
            font=ctk.CTkFont(family="Calibri", size=16),
            text_color="#000000",
            justify="left",
            wraplength=440
        ).pack(fill="x")

        button_frame = ctk.CTkFrame(popup, fg_color="transparent")
        button_frame.pack(fill="x", padx=30, pady=(0, 20))

        ctk.CTkButton(
            button_frame, text="Got it", fg_color="#1D9E75", hover_color="#17805e",
            font=ctk.CTkFont(size=14, weight="bold"),
            width=120, height=36,
            command=popup.destroy,
        ).pack(side="right")

        popup.update_idletasks()
        popup_width, popup_height = 500, 260
        x = (popup.winfo_screenwidth() // 2) - (popup_width // 2)
        y = int(popup.winfo_screenheight() * 0.25)
        popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        popup.deiconify()
        popup.after(50, popup.grab_set)
        
        
    def on_allotment_year_change(self, event=None):
        self.allotment_current_page = 0
        self.allotment_page_cache = {}
        self._reuse_page_size = True
        self.load_allotments()
        self._reuse_page_size = False
        
    def on_allotment_funding_source_change(self, event=None):
        self.allotment_current_page = 0
        self.allotment_page_cache = {}
        self._reuse_page_size = True
        self.load_allotments()
        self._reuse_page_size = False
        
    def get_actual_funding_source(self):
        display_value = self.allotment_funding_source_var.get()
        return self.funding_source_display_map.get(display_value, display_value)

    def on_allotment_class_change(self, event=None):
        self.allotment_current_page = 0
        self.allotment_page_cache = {}
        self._reuse_page_size = True
        self.load_allotments()
        self._reuse_page_size = False
        
    def on_uacs_key_release(self, event=None):
        if hasattr(self, "_uacs_filter_job"):
            self.after_cancel(self._uacs_filter_job)
        self._uacs_filter_job = self.after(300, self.apply_uacs_filter)

    def apply_uacs_filter(self):
        self.allotment_current_page = 0
        self.allotment_page_cache = {}
        self.load_allotments()
        
    def on_uacs_key_release(self, event=None):
        if event and event.keysym == "Down":
            self.move_uacs_suggestion(1)
            return
        if event and event.keysym == "Up":
            self.move_uacs_suggestion(-1)
            return
        if event and event.keysym == "Return":
            if self.uacs_suggestion_box.winfo_ismapped() and self.uacs_suggestion_box.curselection():
                self.on_uacs_suggestion_select()
            return
        if event and event.keysym == "Escape":
            self.hide_uacs_suggestions()
            return

        typed = self.allotment_uacs_var.get().strip().lower()
        if typed:
            matches = [
                (code, desc) for code, desc in self.all_uacs_entries
                if typed in code.lower() or typed in (desc or "").lower()
            ][:50]
            if matches:
                self.show_uacs_suggestions(matches)
            else:
                self.hide_uacs_suggestions()
        else:
            self.hide_uacs_suggestions()

        if hasattr(self, "_uacs_filter_job"):
            self.after_cancel(self._uacs_filter_job)
        self._uacs_filter_job = self.after(300, self.apply_uacs_filter)

    def show_uacs_suggestions(self, matches):
        self.uacs_suggestion_box.delete(0, tk.END)
        self._uacs_suggestion_map = []
        for code, desc in matches:
            display_text = f"{code} - {desc}" if desc else code
            self.uacs_suggestion_box.insert(tk.END, display_text)
            self._uacs_suggestion_map.append(code)

        self.uacs_suggestion_box.configure(height=min(len(matches), 6))

        entry_x = self.allotment_uacs_entry.winfo_rootx()
        entry_y = self.allotment_uacs_entry.winfo_rooty() + self.allotment_uacs_entry.winfo_height()
        frame_x = self.main_frame.winfo_rootx()
        frame_y = self.main_frame.winfo_rooty()

        x = entry_x - frame_x
        y = entry_y - frame_y

        self.uacs_suggestion_box.place(x=x, y=y, width=max(300, self.allotment_uacs_entry.winfo_width()))
        self.uacs_suggestion_box.lift()

    def move_uacs_suggestion(self, direction):
        if not self.uacs_suggestion_box.winfo_ismapped():
            return
        size = self.uacs_suggestion_box.size()
        if size == 0:
            return

        current = self.uacs_suggestion_box.curselection()
        if current:
            new_index = current[0] + direction
        else:
            new_index = 0 if direction > 0 else size - 1

        new_index = max(0, min(size - 1, new_index))

        self.uacs_suggestion_box.selection_clear(0, tk.END)
        self.uacs_suggestion_box.selection_set(new_index)
        self.uacs_suggestion_box.activate(new_index)
        self.uacs_suggestion_box.see(new_index)

    def hide_uacs_suggestions(self):
        self.uacs_suggestion_box.place_forget()

    def on_uacs_suggestion_select(self, event=None):
        selection = self.uacs_suggestion_box.curselection()
        if not selection:
            return
        index = selection[0]
        selected_text = self.uacs_suggestion_box.get(index)
        self.allotment_uacs_var.set(selected_text)
        self.hide_uacs_suggestions()
        if hasattr(self, "_uacs_filter_job"):
            self.after_cancel(self._uacs_filter_job)
            del self._uacs_filter_job
        self.apply_uacs_filter()

    def apply_uacs_filter(self):
        self.allotment_current_page = 0
        self.allotment_page_cache = {}
        self.load_allotments()

    def create_widgets(self):
        allotment_controls = tk.Frame(self.main_frame, bg=self.bg)
        allotment_controls.pack(fill='x', padx=2, pady=5)
        
    
        tk.Label(allotment_controls, text="Year:", bg=self.bg, fg="#000000", font=("Calibri", 12, "bold")).pack(side="left", padx=(5, 3))
        self.allotment_year_var = tk.StringVar(value=str(datetime.now().year))
        self.allotment_year_combo = ttk.Combobox(
            allotment_controls,
            textvariable=self.allotment_year_var,
            values=["2026", "2025"],
            state="readonly",
            width=6
        )
        self.allotment_year_combo.pack(side="left", padx=3)
        self.allotment_year_combo.bind("<<ComboboxSelected>>", self.on_allotment_year_change)

        tk.Label(allotment_controls, text="Division:", bg=self.bg, fg="#000000", font=("Calibri", 12, "bold")).pack(side="left", padx=(10, 3))
        self.allotment_division_var = tk.StringVar(value="")
        self.allotment_division_entry = tk.Entry(
            allotment_controls,
            textvariable=self.allotment_division_var,
            bg=self.entry_bg, fg=self.entry_fg, width=35
        )
        self.allotment_division_entry.pack(side="left", padx=3)
        self.allotment_division_entry.bind("<KeyRelease>", self.on_division_key_release)
        self.allotment_division_entry.bind("<FocusOut>", lambda e: self.after(150, self.hide_division_suggestions))


        tk.Label(allotment_controls, text="Funding Source:", bg=self.bg, fg="#000000", font=("Calibri", 12, "bold")).pack(side="left", padx=(10, 3))
        self.funding_source_display_map = {
            "All": "All",
            "Current Year": "General Fund (01) 101101",
            "Continuing Appropriations": "General Fund (01) 102101",
        }
        self.allotment_funding_source_var = tk.StringVar(value="All")
        self.allotment_funding_source_combo = ttk.Combobox(
            allotment_controls,
            textvariable=self.allotment_funding_source_var,
            values=["All", "Current Year", "Continuing Appropriations"],
            state="readonly",
            width=20
        )
        self.allotment_funding_source_combo.pack(side="left", padx=3)
        self.allotment_funding_source_combo.bind("<<ComboboxSelected>>", self.on_allotment_funding_source_change)
        
        tk.Label(allotment_controls, text="Allotment Class:", bg=self.bg, fg="#000000", font=("Calibri", 12, "bold")).pack(side="left", padx=(10, 3))
        self.allotment_class_var = tk.StringVar(value="All")
        self.allotment_class_combo = ttk.Combobox(
            allotment_controls,
            textvariable=self.allotment_class_var,
            values=["All", "MOOE", "CO"],
            state="readonly",
            width=7
        )
        self.allotment_class_combo.pack(side="left", padx=3)
        self.allotment_class_combo.bind("<<ComboboxSelected>>", self.on_allotment_class_change)

        self.division_suggestion_box = tk.Listbox(self.main_frame, height=5)
        self.division_suggestion_box.bind("<<ListboxSelect>>", self.on_division_suggestion_select)
        
        tk.Label(allotment_controls, text="UACS:", bg=self.bg, fg="#000000", font=("Calibri", 12, "bold")).pack(side="left", padx=(10, 3))
        self.allotment_uacs_var = tk.StringVar(value="")
        self.allotment_uacs_entry = tk.Entry(
            allotment_controls,
            textvariable=self.allotment_uacs_var,
            bg=self.entry_bg, fg=self.entry_fg, width=36
        )
        self.allotment_uacs_entry.pack(side="left", padx=3)
        self.allotment_uacs_entry.bind("<KeyRelease>", self.on_uacs_key_release)
        self.allotment_uacs_entry.bind("<FocusOut>", lambda e: self.after(150, self.hide_uacs_suggestions))

        self.uacs_suggestion_box = tk.Listbox(self.main_frame, height=5, width=60)
        self.uacs_suggestion_box.bind("<<ListboxSelect>>", self.on_uacs_suggestion_select)
        
        #PDF
        # tk.Button(allotment_controls, text="Generate PDF", bg="#3A7BD5", fg="white", command=self.generate_pdf).pack(side="left", padx=10)
        # tk.Button(allotment_controls, text="Generate Excel", bg="#3A7BD5", fg="white", command=self.generate_excel).pack(side="left", padx=10)
        
        export_menu_btn = tk.Menubutton(allotment_controls, text="📤 Export", bg="#3A7BD5", fg="white", relief="raised", activebackground="#357ABD", activeforeground="white")
        export_menu = tk.Menu(export_menu_btn, tearoff=0)
        export_menu.add_command(label="Generate PDF", command=self.generate_pdf)
        export_menu.add_command(label="Generate Excel", command=self.generate_excel)
        export_menu_btn.configure(menu=export_menu)
        export_menu_btn.pack(side="left", padx=3)
        
        tk.Button(allotment_controls, text="🔄 Refresh", bg="#3A7BD5", fg="white", command=self.refresh_program).pack(side="left", padx=3)

        #
        table_frame = tk.Frame(self.main_frame, bg=self.bg, relief="solid", bd=1)
        table_frame.pack(fill='both', expand=True, padx=10, pady=5)

        self.allotment_total_var = tk.StringVar(value="Total: ₱0.00")
        tk.Label(table_frame, textvariable=self.allotment_total_var, font=("Segoe UI ", 12, "bold"), bg=self.bg, fg="#000000").grid(row=0, column=1, sticky='e', padx=5)

        #v_scroll = tk.Scrollbar(table_frame, orient="vertical")
        #h_scroll = tk.Scrollbar(table_frame, orient="horizontal")

        style = tk.ttk.Style()
        style.configure("allotment.Treeview", background="#f5f5f5", foreground="#000000", rowheight=38, font=("Calibri", 13), borderwidth=0, relief="flat", fieldbackground="#f5f5f5")
        style.configure("allotment.Treeview.Heading", background="#000066", foreground="white", font=("Calibri", 15, "bold"), relief="flat", padding=(0, 8))

        self.tree = tk.ttk.Treeview(
            table_frame,
            style="allotment.Treeview",
            columns=self.columns,
            show='headings',
            #yscrollcommand=v_scroll.set,
            #scrollcommand=h_scroll.set,
            height=15,
            selectmode="extended"
        )
        self.tree.grid(row=1, column=0, columnspan=3, sticky='nsew')
        table_frame.grid_rowconfigure(1, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        self.tree.bind("<Configure>", self._on_allotment_tree_resize)

        for col in self.columns:
            self.tree.heading(col, text=col, anchor="w")
            self.tree.column(col, width=120, anchor="w")

        pagination_frame = tk.Frame(self.main_frame, bg=self.bg)
        pagination_frame.pack(fill='x', padx=10, pady=(0, 10))

        pagination_frame.grid_columnconfigure(0, weight=1)

        self.record_info_var = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(table_frame, textvariable=self.record_info_var, font=("Segoe UI", 12, "bold"), bg=self.bg, fg="#000000").grid(row=0, column=0, sticky='w')

        right_frame = tk.Frame(pagination_frame, bg=self.bg)
        right_frame.grid(row=0, column=1, sticky='e')

        self.allotment_page_info = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.allotment_page_info, font=("Segoe UI", 12, "bold"), bg=self.bg, fg="#000000").pack(side="left", padx=3)

        self.allotment_prev_btn = tk.Button(right_frame, text="◀ Previous", command=self.allotment_prev_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.allotment_prev_btn.pack(side="left", padx=3)
        self.allotment_next_btn = tk.Button(right_frame, text="Next ▶", command=self.allotment_next_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.allotment_next_btn.pack(side="left", padx=3)
        
    def _on_allotment_tree_resize(self, event):
        new_height = event.height
        if not hasattr(self, '_last_allotment_tree_height') or abs(new_height - self._last_allotment_tree_height) > 30:
            self._last_allotment_tree_height = new_height
            self.allotment_current_page = 0
            self.allotment_page_cache = {}
            self.load_allotments()
        
    
    def allotment_next_page(self):
        total_records = getattr(self, "last_total_records", 0)
        page_size = getattr(self, "allotment_last_page_size", 15)
        total_pages = max(1, (total_records + page_size - 1) // page_size)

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
            
    def generate_pdf(self):
        try:
            selected_year = self.allotment_year_var.get()
            where_conditions = ["uacs_code NOT LIKE '501%'"]
            params = []
            if selected_year != "All":
                where_conditions.append("YEAR(date_created) = ?")
                params.append(selected_year)

            selected_division = self.allotment_division_var.get().strip()
            if selected_division:
                where_conditions.append("division_office LIKE ?")
                params.append(f"%{selected_division}%")

            selected_funding_source = self.get_actual_funding_source()
            if selected_funding_source != "All":
                where_conditions.append("funding_source = ?")
                params.append(selected_funding_source)
                
            selected_class = self.allotment_class_var.get()
            if selected_class == "MOOE":
                where_conditions.append("uacs_code LIKE '502%'")
            elif selected_class == "CO":
                where_conditions.append("uacs_code LIKE '506%'")

            selected_uacs = self.allotment_uacs_var.get().strip()
            if selected_uacs:
                if " - " in selected_uacs:
                    uacs_code_part, uacs_desc_part = selected_uacs.split(" - ", 1)
                else:
                    uacs_code_part = uacs_desc_part = selected_uacs
                where_conditions.append("(uacs_code LIKE ? OR uacs_description LIKE ?)")
                params.append(f"%{uacs_code_part.strip()}%")
                params.append(f"%{uacs_desc_part.strip()}%")

            where_sql = " AND ".join(where_conditions)

            cursor = self.conn.cursor()
            data_query = f"""
            SELECT
                date_created,
                division_office,
                funding_source,
                project_description,
                uacs_code,
                uacs_description,
                allotment_amount
            FROM allotments
            WHERE {where_sql}
            ORDER BY division_office ASC, funding_source ASC, uacs_code ASC
            """
            #orig
            # cursor.execute(data_query, params)
            # db_rows = cursor.fetchall()

            # sum_query = f"""
            # SELECT ISNULL(SUM(allotment_amount), 0)
            # FROM allotments
            # WHERE {where_sql}
            # """
            # cursor.execute(sum_query, params)
            # total_amount = cursor.fetchone()[0]
            # cursor.close()
            
            cursor.execute(data_query, params)
            db_rows = cursor.fetchall()
            cursor.close()
            
            total_amount = 0 
            for row in db_rows:
                amount = row[6]
                if amount:
                    total_amount += amount

            if not db_rows:
                messagebox.showinfo("Export", "Nothing to export.")
                return

            headers = ["Division", "Funding Source", "Project Description",
                    "UACS Code", "UACS Description", "Amount"]

            styles = getSampleStyleSheet()
            wrap_style = ParagraphStyle(
                "Normal",
                parent=styles["Normal"],
                wordWrap="CJK",
                fontSize=9,
                leading=11,
            )

            rows = [headers]
            for row in db_rows:
                date_created, division, funding_source, project_description, uacs_code, uacs_description, amount = row
                #date_string = date_created.strftime('%Y-%m-%d') if date_created else ""
                formatted_amount = f"{amount:,.2f}" if amount else "0.00"

                rows.append([
                    #date_string,
                    Paragraph(str(division or ""), wrap_style),
                    funding_source or "",
                    Paragraph(str(project_description or ""), wrap_style),
                    uacs_code or "",
                    Paragraph(str(uacs_description or ""), wrap_style),
                    formatted_amount,
                ])

            rows.append(["Grand Total", "", "", "", "", f"{float(total_amount):,.2f}"])

            file = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile="Allotment Report.pdf",filetypes=[("PDF Files", "*.pdf")])
            if not file:
                return

            #
            page_width, page_height = landscape(A3)
            usable_width = page_width - (2 * cm)

            column_width = {
                #"Date Created": 2.50 * cm,
                "Division": 9 * cm,
                "Funding Source": 5 * cm,
                "Project Description": 10 * cm,
                "UACS Code": 3.00 * cm,
                "UACS Description": 6.50 * cm,
                "Amount": 3.50 * cm,
            }

            col_widths = [column_width.get(h, usable_width / len(headers)) for h in headers]

            doc = SimpleDocTemplate(
                file,
                pagesize=landscape(A3),
                leftMargin=1 * cm, rightMargin=1 * cm, topMargin=1 * cm, bottomMargin=1 * cm
            )

            # story = []
            # story.append(Paragraph("Allotment Report", styles['Title']))
            # story.append(Spacer(1, 12))
            if "101101" in selected_funding_source:
                fund_label = "Current Year"
            elif "102101" in selected_funding_source:
                fund_label = "Continuing Appropriations"
            else:
                fund_label = "Current Year and Continuing Appropriations"
                
            title_text = f"Summary of Allotments for FY {selected_year}"
            subtitle_text = f"({fund_label})"

            subtitle_style = ParagraphStyle(
                "Subtitle",
                parent=styles['Title'],
                fontSize=12,
            )

            story = []
            story.append(Paragraph(title_text, styles['Title']))
            story.append(Paragraph(subtitle_text, subtitle_style))
            story.append(Spacer(1, 12))

            table = Table(rows, colWidths=col_widths, repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#000066")),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 13),
                ('GRID', (0, 0), (-1, -2), 0.5, colors.grey),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor("#f5f5f5")]),
                ('SPAN', (0, -1), (4, -1)),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, -1), (-1, -1), 12),
                ('ALIGN', (0, -1), (4, -1), 'RIGHT'),
            ]))

            story.append(table)
            doc.build(story, canvasmaker=NumberedCanvas)

            messagebox.showinfo("Export", f"PDF report generated:\n{file}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate PDF:\n{e}")
        
    def generate_excel(self):
        try:
            selected_year = self.allotment_year_var.get()
            where_conditions = ["uacs_code NOT LIKE '501%'"]
            params = []
            if selected_year != "All":
                where_conditions.append("YEAR(date_created) = ?")
                params.append(selected_year)

            selected_division = self.allotment_division_var.get().strip()
            if selected_division:
                where_conditions.append("division_office LIKE ?")
                params.append(f"%{selected_division}%")

            selected_funding_source = self.get_actual_funding_source()
            if selected_funding_source != "All":
                where_conditions.append("funding_source = ?")
                params.append(selected_funding_source)
                
            selected_class = self.allotment_class_var.get()
            if selected_class == "MOOE":
                where_conditions.append("uacs_code LIKE '502%'")
            elif selected_class == "CO":
                where_conditions.append("uacs_code LIKE '506%'")

            selected_uacs = self.allotment_uacs_var.get().strip()
            if selected_uacs:
                if " - " in selected_uacs:
                    uacs_code_part, uacs_desc_part = selected_uacs.split(" - ", 1)
                else:
                    uacs_code_part = uacs_desc_part = selected_uacs
                where_conditions.append("(uacs_code LIKE ? OR uacs_description LIKE ?)")
                params.append(f"%{uacs_code_part.strip()}%")
                params.append(f"%{uacs_desc_part.strip()}%")

            where_sql = " AND ".join(where_conditions)

            cursor = self.conn.cursor()
            data_query = f"""
            SELECT
                date_created,
                division_office,
                funding_source,
                project_description,
                uacs_code,
                uacs_description,
                allotment_amount
            FROM allotments
            WHERE {where_sql}
            ORDER BY division_office ASC, funding_source ASC, uacs_code ASC
            """
            cursor.execute(data_query, params)
            db_rows = cursor.fetchall()
            cursor.close()

            if not db_rows:
                messagebox.showinfo("Export", "Nothing to export.")
                return

            file = filedialog.asksaveasfilename(defaultextension=".xlsx", initialfile="Allotment Report.xlsx", filetypes=[("Excel Files", "*.xlsx")])
            if not file:
                return

            headers = ["Division", "Funding Source", "Project Description",
                       "UACS Code", "UACS Description", "Amount"]

            wb = Workbook()
            ws = wb.active
            # ws.title = "Allotment Report"

            # # Title row
            # ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
            # title_cell = ws.cell(row=1, column=1, value="Allotment Report")
            # title_cell.font = Font(name="Calibri", size=14, bold=True)
            # title_cell.alignment = Alignment(horizontal="center")
            
            if "101101" in selected_funding_source:
                fund_label = "Current Year"
            elif "102101" in selected_funding_source:
                fund_label = "Continuing Appropriations"
            else:
                fund_label = "Current Year and Continuing Appropriations"
            title_text = f"Summary of Allotments for FY {selected_year}"
            subtitle_text = f"({fund_label})"

            wb = Workbook()
            ws = wb.active
            ws.title = "Allotment Report"

            # Title row
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
            title_cell = ws.cell(row=1, column=1, value=title_text)
            title_cell.font = Font(name="Calibri", size=14, bold=True)
            title_cell.alignment = Alignment(horizontal="center")

            # Subtitle row
            ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
            subtitle_cell = ws.cell(row=2, column=1, value=subtitle_text)
            subtitle_cell.font = Font(name="Calibri", size=11, italic=True)
            subtitle_cell.alignment = Alignment(horizontal="center")

            # Header row
            header_row = 4
            header_fill = PatternFill(start_color="000066", end_color="000066", fill_type="solid")
            header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
            for col_idx, header in enumerate(headers, start=1):
                cell = ws.cell(row=header_row, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="left", vertical="center")

            # Data rows
            thin_border = Border(bottom=Side(style="thin", color="CCCCCC"))
            data_start_row = header_row + 1
            for i, row in enumerate(db_rows):
                date_created, division, funding_source, project_description, uacs_code, uacs_description, amount = row
                r = data_start_row + i

                ws.cell(row=r, column=1, value=division or "")
                ws.cell(row=r, column=2, value=funding_source or "")
                ws.cell(row=r, column=3, value=project_description or "")
                ws.cell(row=r, column=4, value=uacs_code or "")
                ws.cell(row=r, column=5, value=uacs_description or "")
                amount_cell = ws.cell(row=r, column=6, value=float(amount) if amount else 0.0)
                amount_cell.number_format = '#,##0.00'

                for col_idx in range(1, len(headers) + 1):
                    ws.cell(row=r, column=col_idx).border = thin_border
                    ws.cell(row=r, column=col_idx).alignment = Alignment(vertical="center", wrap_text=True)

            data_end_row = data_start_row + len(db_rows) - 1

            total_row = data_end_row + 1
            ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=5)
            grand_total_label = ws.cell(row=total_row, column=1, value="Grand Total")
            grand_total_label.font = Font(name="Calibri", size=11, bold=True)
            grand_total_label.alignment = Alignment(horizontal="right")

            total_cell = ws.cell(
                row=total_row, column=6,
                value=f"=SUM(F{data_start_row}:F{data_end_row})"
            )
            total_cell.font = Font(name="Calibri", size=11, bold=True)
            total_cell.number_format = '#,##0.00'
            total_cell.border = Border(top=Side(style="thin", color="000000"))
            
            column_values = {
                1: [r[1] for r in db_rows],
                2: [r[2] for r in db_rows],
                3: [r[3] for r in db_rows],
                4: [r[4] for r in db_rows],
                5: [r[5] for r in db_rows],
                6: [r[6] for r in db_rows],
            }
            for col_idx, header in enumerate(headers, start=1):
                col_letter = get_column_letter(col_idx)
                max_len = len(header)
                for val in column_values[col_idx]:
                    val_str = str(val) if val is not None else ""
                    max_len = max(max_len, min(len(val_str), 60))
                ws.column_dimensions[col_letter].width = max_len + 4

            ws.freeze_panes = ws.cell(row=data_start_row, column=1)

            wb.save(file)
            messagebox.showinfo("Export", f"Excel report generated:\n{file}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate Excel:\n{e}")
            
    def load_division_list(self):
        if AllotmentListForm.division_cache is not None:
            self.all_divisions = AllotmentListForm.division_cache
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("Select office_name FROM dbo.offices ORDER BY office_name ASC")
            self.all_divisions = [row[0] for row in cursor.fetchall() if row[0]]
            cursor.close()
        except Exception:
            self.all_divisions = []
            
    def load_funding_source_list(self):
        if AllotmentListForm.funding_source_cache is not None:
            self.all_funding_sources = AllotmentListForm.funding_source_cache
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT DISTINCT funding_source
                FROM allotments
                WHERE funding_source IS NOT NULL AND funding_source <> ''
                ORDER BY funding_source ASC
            """)
            self.all_funding_sources = [row[0] for row in cursor.fetchall()]
            cursor.close()
        except Exception:
            self.all_funding_sources = []
            
    def load_uacs_list(self):
        if AllotmentListForm.uacs_cache is not None:
            self.all_uacs_entries = AllotmentListForm.uacs_cache
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT code, description FROM dbo.uacs ORDER BY code ASC")
            self.all_uacs_entries = [(row[0], row[1]) for row in cursor.fetchall() if row[0]]
            cursor.close()
        except Exception:
            self.all_uacs_entries = []
            
    def get_allotment_class(self, uacs_code):
        if not uacs_code:
            return ""
        code = str(uacs_code)
        if code.startswith("502"):
            return "MOOE"
        if code.startswith("506"):
            return "CO"
        return ""
    
    def on_division_key_release(self, event=None):
        if event and event.keysym == "Down":
            self.move_division_suggestion(1)
            return
        if event and event.keysym == "Up":
            self.move_division_suggestion(-1)
            return
        if event and event.keysym == "Return":
            if self.division_suggestion_box.winfo_ismapped() and self.division_suggestion_box.curselection():
                self.on_division_suggestion_select()
            return
        if event and event.keysym == "Escape":
            self.hide_division_suggestions()
            return

        typed = self.allotment_division_var.get().strip().lower()

        typed = self.allotment_division_var.get().strip().lower()
        if typed:
            matches = [d for d in self.all_divisions if typed in d.lower()][:10]
            if matches:
                self.show_division_suggestions(matches)
            else:
                self.hide_division_suggestions()
        else:
            self.hide_division_suggestions()

        if hasattr(self, "_division_filter_job"):
            self.after_cancel(self._division_filter_job)
        self._division_filter_job = self.after(300, self.apply_division_filter)

    def show_division_suggestions(self, matches):
        self.division_suggestion_box.delete(0, tk.END)
        for m in matches:
            self.division_suggestion_box.insert(tk.END, m)

        self.division_suggestion_box.configure(height=min(len(matches), 5))

        entry_x = self.allotment_division_entry.winfo_rootx()
        entry_y = self.allotment_division_entry.winfo_rooty() + self.allotment_division_entry.winfo_height()
        frame_x = self.main_frame.winfo_rootx()
        frame_y = self.main_frame.winfo_rooty()

        x = entry_x - frame_x
        y = entry_y - frame_y

        self.division_suggestion_box.place(x=x, y=y, width=self.allotment_division_entry.winfo_width())
        self.division_suggestion_box.lift()
            
    def move_division_suggestion(self, direction):
        if not self.division_suggestion_box.winfo_ismapped():
            return
        size = self.division_suggestion_box.size()
        if size == 0:
            return

        current = self.division_suggestion_box.curselection()
        if current:
            new_index = current[0] + direction
        else:
            new_index = 0 if direction > 0 else size - 1

        new_index = max(0, min(size - 1, new_index))

        self.division_suggestion_box.selection_clear(0, tk.END)
        self.division_suggestion_box.selection_set(new_index)
        self.division_suggestion_box.activate(new_index)
        self.division_suggestion_box.see(new_index)

    def hide_division_suggestions(self):
        self.division_suggestion_box.place_forget()

    def on_division_suggestion_select(self, event=None):
        if not self.division_suggestion_box.curselection():
            return
        selected = self.division_suggestion_box.get(self.division_suggestion_box.curselection())
        self.allotment_division_var.set(selected)
        self.hide_division_suggestions()
        if hasattr(self, "_division_filter_job"):
            self.after_cancel(self._division_filter_job)
            del self._division_filter_job
        self.apply_division_filter()


    def apply_division_filter(self):
        self.allotment_current_page = 0
        self.allotment_page_cache = {}
        self.load_allotments()

    def load_allotments(self, reset_page=False):
            #self.tree.delete(*self.tree.get_children())
            cursor = self.conn.cursor()
            
            
            selected_year = self.allotment_year_var.get()
            where_conditions = ["uacs_code NOT LIKE '501%'"]
            year_params = []
            if selected_year != "All":
                where_conditions.append("YEAR(date_created) = ?")
                year_params.append(selected_year)

            selected_division = self.allotment_division_var.get().strip()
            if selected_division:
                where_conditions.append("division_office LIKE ?")
                year_params.append(f"%{selected_division}%")
        
            selected_funding_source = self.get_actual_funding_source()
            if selected_funding_source != "All":
                where_conditions.append("funding_source = ?")
                year_params.append(selected_funding_source)
                
            selected_class = self.allotment_class_var.get()
            if selected_class == "MOOE":
                where_conditions.append("uacs_code LIKE '502%'")
            elif selected_class == "CO":
                where_conditions.append("uacs_code LIKE '506%'")

            selected_uacs = self.allotment_uacs_var.get().strip()
            if selected_uacs:
                if " - " in selected_uacs:
                    uacs_code_part, uacs_desc_part = selected_uacs.split(" - ", 1)
                else:
                    uacs_code_part = uacs_desc_part = selected_uacs

                where_conditions.append("(uacs_code LIKE ? OR uacs_description LIKE ?)")
                year_params.append(f"%{uacs_code_part.strip()}%")
                year_params.append(f"%{uacs_desc_part.strip()}%")

            where_sql = " AND ".join(where_conditions)
            
            count_sum_query = f"""
            SELECT COUNT(*), ISNULL(SUM(allotment_amount), 0)
            FROM allotments
            WHERE {where_sql}
            """

            if not self._nav_only:
                cursor.execute(count_sum_query, year_params)
                total_records, total_amount = cursor.fetchone()
                self.last_total_records = total_records
                self._last_total_amount = total_amount
            else:
                total_records = self.last_total_records
                try:
                    total_amount = self._last_total_amount
                except Exception:
                    cursor.execute(count_sum_query, year_params)
                    total_records, total_amount = cursor.fetchone()
                    self.last_total_records = total_records
                    self._last_total_amount = total_amount

            if (self._nav_only or self._reuse_page_size) and getattr(self, "allotment_last_page_size", None):
                page_size = self.allotment_last_page_size
            else:
                self.update_idletasks()
                row_height = 41
                tree_height = self.tree.winfo_height()
                page_size = max(5, tree_height // row_height)

                if getattr(self, "allotment_last_page_size", None) != page_size:
                    self.allotment_page_cache = {}
                    self.tree.configure(height=page_size)
                self.allotment_last_page_size = page_size

            total_pages = max(1, (total_records + page_size - 1) // page_size)

            if self.allotment_current_page >= total_pages:
                self.allotment_current_page = total_pages - 1

            if self.allotment_current_page < 0:
                self.allotment_current_page = 0

            # sum_query = """
            # SELECT ISNULL(SUM(allotment_amount), 0)
            # FROM allotments
            # WHERE uacs_code NOT LIKE '501%'
            # """
            # if not self._nav_only:
            #     cursor.execute(sum_query)
            #     total_amount = cursor.fetchone()[0]
            #     self._last_total_amount = total_amount
            # else:
            #     try:
            #         total_amount = self._last_total_amount
            #     except Exception:
            #         cursor.execute(sum_query)
            #         total_amount = cursor.fetchone()[0]
            #         self._last_total_amount = total_amount

            offset_value = self.allotment_current_page * page_size

            if self.allotment_current_page in self.allotment_page_cache:
                rows = self.allotment_page_cache[self.allotment_current_page]
            else:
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
                WHERE {where_sql}
                ORDER BY division_office ASC, funding_source ASC, uacs_code ASC
                OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
                """

                cursor.execute(data_query, year_params + [offset_value, page_size])
                rows = cursor.fetchall()
                self.allotment_page_cache[self.allotment_current_page] = rows
            # === END NEW ===

            
            self.tree.delete(*self.tree.get_children())
            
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

                date_string = date_created.strftime('%Y') if date_created else ""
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
                        remarks or ""
                    ]
                )

            cursor.close()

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
    
    def setup_comparison_table(self):
        self.comparison_columns = ["Year", "Division Office", "Link"]

        comparison_table_frame = tk.Frame(
            self.comparison_view_frame,
            bg=self.bg,
            relief="solid",
            bd=1
        )
        comparison_table_frame.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        comparison_filter_frame = tk.Frame(comparison_table_frame, bg=self.bg)
        comparison_filter_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 5))        
        
        tk.Label(comparison_filter_frame,  text="Search:",  bg=self.bg, fg="#000000", font=("Calibri", 12, "bold")).pack(side="left", padx=(5,5))
        
        self.comparison_search_entry = ctk.CTkEntry(
            comparison_filter_frame,
            width=750,
            height=25,
            corner_radius=5,
            placeholder_text="🔍 Search by Year or Division Office",
            placeholder_text_color="#8a8a8a",
            font=("Segoe UI", 12),
            fg_color="white",
            border_color="black",
            border_width=2,
            text_color="#000000"
        )
        self.comparison_search_entry.pack(
            side="left",
            padx=(0, 15)
        )
        self.comparison_search_entry.bind("<FocusIn>", lambda e: self.comparison_search_entry.configure(border_color="#0d3d73", border_width=2))
        self.comparison_search_entry.bind("<FocusOut>", lambda e: self.comparison_search_entry.configure(border_color="black", border_width=2))
        self.comparison_search_entry.bind("<KeyRelease>", self._debounced_load_comparisons)

        style = tk.ttk.Style()

        style.configure(
            "comparison.Treeview",
            background="#f5f5f5",
            foreground="#000000",
            rowheight=38,
            font=("Calibri", 13),
            borderwidth=0,
            relief="flat",
            fieldbackground="#f5f5f5"
        )

        style.configure(
            "comparison.Treeview.Heading",
            background="#000066",
            foreground="white",
            font=("Calibri", 15, "bold"),
            relief="flat",
            padding=(0, 8)
        )

        self.comparison_tree = tk.ttk.Treeview(
            comparison_table_frame,
            style="comparison.Treeview",
            columns=self.comparison_columns,
            show='headings',
            height=15,
            selectmode="extended"
        )
        
        self.comparison_tree.bind("<Button-1>", self.on_comparison_link_click)
        comparison_v_scroll = ttk.Scrollbar(comparison_table_frame, orient="vertical", command=self.comparison_tree.yview)
        
        self.comparison_tree.configure(yscrollcommand=comparison_v_scroll.set)
        self.comparison_tree.grid(row=1, column=0, sticky='nsew')
        comparison_v_scroll.grid(row=1, column=1, sticky='ns')

        comparison_table_frame.grid_rowconfigure(1, weight=1)
        comparison_table_frame.grid_columnconfigure(0, weight=1)

        for col in self.comparison_columns:
            self.comparison_tree.heading(
                col,
                text=col,
                anchor="w"
            )

        self.comparison_tree.column(
            "Year",
            width=100,
            minwidth=80,
            anchor="center"
        )

        self.comparison_tree.column(
            "Division Office",
            width=350,
            minwidth=200,
            anchor="w"
        )

        self.comparison_tree.column(
            "Link",
            width=700,
            minwidth=300,
            anchor="w"
        )
        
    def on_comparison_link_click(self, event):
        item_id = self.comparison_tree.identify_row(event.y)
        column_id = self.comparison_tree.identify_column(event.x)

        if not item_id or column_id != "#3":
            return

        values = self.comparison_tree.item(item_id, "values")

        if len(values) < 3:
            return

        link = str(values[2]).strip()

        if not link:
            return
        if not link.startswith(("http://", "https://")):
            link = "https://" + link

        try:
            webbrowser.open(link)
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Unable to open link:\n{e}"
            )
            
    def load_comparisons(self):
        try:
            cursor = self.conn.cursor()

            where_conditions = []
            params = []

            # # --- Year Filter ---
            # selected_year = self.comparison_year_var.get()

            # if selected_year and selected_year != "All":
            #     where_conditions.append("Year = ?")
            #     params.append(selected_year)

            # # --- Division Filter ---
            # selected_division = self.comparison_division_var.get()

            # if selected_division and selected_division != "All":
            #     where_conditions.append("DivisionOffice = ?")
            #     params.append(selected_division)
            
            search_keyword = self.comparison_search_entry.get().strip()
            
            if search_keyword:
                search_like = f"%{search_keyword}%"
                where_conditions.append(
                    "(CAST(Year AS VARCHAR) LIKE ? OR DivisionOffice LIKE ?)"
                )
                params.append(search_like)
                params.append(search_like)

            if where_conditions:
                where_sql = "WHERE " + " AND ".join(where_conditions)
            else:
                where_sql = ""

            query = f"""
                SELECT
                    Year,
                    DivisionOffice,
                    Links
                FROM dbo.comparison
                {where_sql}
                ORDER BY Year DESC
            """

            cursor.execute(query, params)
            rows = cursor.fetchall()

            self.comparison_tree.delete(
                *self.comparison_tree.get_children()
            )

            # Insert records
            for row in rows:
                self.comparison_tree.insert(
                    "",
                    "end",
                    values=[
                        row[0] or "",
                        row[1] or "",
                        row[2] or ""
                    ]
                )

            cursor.close()

        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to load comparison data:\n{e}"
            )
            
    def on_comparison_filter_change(self, event=None):
        self.load_comparisons()
        
    def _debounced_load_comparisons(self, event=None):
        if hasattr(self, "_comparison_search_after_id"):
            self.after_cancel(self._comparison_search_after_id)
        self._comparison_search_after_id = self.after(300, self.load_comparisons)
        
    # def load_comparison_filters(self):
    #     try:
    #         cursor = self.conn.cursor()

    #         # --- Years ---
    #         cursor.execute("""
    #             SELECT DISTINCT Year
    #             FROM dbo.comparison
    #             WHERE Year IS NOT NULL
    #             ORDER BY Year DESC
    #         """)

    #         years = [
    #             str(row[0])
    #             for row in cursor.fetchall()
    #         ]

    #         self.comparison_year_combo["values"] = [
    #             "All"
    #         ] + years

    #         # --- Divisions ---
    #         cursor.execute("""
    #             SELECT DISTINCT DivisionOffice
    #             FROM dbo.comparison
    #             WHERE DivisionOffice IS NOT NULL
    #             AND DivisionOffice <> ''
    #             ORDER BY DivisionOffice ASC
    #         """)

    #         divisions = [
    #             row[0]
    #             for row in cursor.fetchall()
    #         ]

    #         self.comparison_division_combo["values"] = [
    #             "All"
    #         ] + divisions

    #         cursor.close()

    #     except Exception as e:
    #         messagebox.showerror(
    #             "Error",
    #             f"Failed to load comparison filters:\n{e}"
    #         )

if __name__ == "__main__":
    root = tk.Tk()
    root.title("Allotment List")
    root.state('zoomed')

    main_frame = AllotmentListForm(root)
    main_frame.pack(fill='both', expand=True)

    root.mainloop()