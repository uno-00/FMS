import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry
import configparser
import pyodbc
import os
import sys
import time
import session
from datetime import datetime, date
from session import user_role
from decimal import Decimal
from audit_log import log_audit_event
import session
import socket
from tkinter import filedialog
from CTkMessagebox import CTkMessagebox
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties
import customtkinter as ctk
import re



 # ─── CONFIG + DB CONNECTION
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
        #"Network=DBMSSOCN;"
        #"Encrypt=no;"
        #"TrustServerCertificate=yes;"
        "Connection Timeout=3;"
    )

    return pyodbc.connect(conn_str)


# Available Fund Table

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
#         "Connection Timeout=30;"
#     )

#     return pyodbc.connect(conn_str)


TABLE_HEIGHT = 7

ALLOTMENT_COLUMNS = [
    "date_created", "division_office", "funding_source",
    "project_description", "uacs_code", "uacs_description",
    "allotment_amount", "remarks"
]
OBLIGATION_COLUMNS = [
    "id",
    "date_created", "en_no", "ors_burs_no", "payee",
    "particulars", "amount", "remarks"
]
VISIBLE_OBLIGATION_COLUMNS = [
    "date_created", "Earmark No", "ors_burs_no", "payee",
    "particulars", "amount", "remarks"
]
EARMARK_FIELDS = ["date_created", "earmark_no", "requisitionist", "particulars", "amount", "remarks", "status"]

RESTRICTED_ROLES = ["Client User", "Disbursement Staff"]

STATUS_OPTIONS = ["On-going", "Closed", "Cancelled"]

# ─── UTILITIES ──────────────────────────────────────────
def apply_zebra_style(treeview, dark_mode=False):
    if dark_mode:
        treeview.tag_configure("evenrow", background="#324c64", foreground="white")  # Darker blue-gray
        treeview.tag_configure("oddrow", background="#2b3e50", foreground="white")   # Main dark blue
    else:
        treeview.tag_configure("evenrow", background="#f0f4fc")  # Light blue-gray
        treeview.tag_configure("oddrow", background="#ffffff")   # White

def insert_rows(tree, rows):
    for i, row in enumerate(rows):
        tag = "evenrow" if i % 2 == 0 else "oddrow"
        tree.insert("", "end", values=row, tags=(tag,))

def parse_amount(val: str) -> float:
    try:
        return float(val.replace("₱", "").replace(",", "").strip())
    except:
        return 0.0
    
    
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
        """Show a status line (use for phases that aren't per-row, e.g. 'Saving file...')."""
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
        self.status_var.set(f"{text}\n({min(current + 1, total)} of {total})" if text else f"{current} of {total}")
        self.win.update()

    def close(self):
        try:
            if self.win.winfo_exists():
                self.win.grab_release()
                self.win.destroy()
        except tk.TclError:
            pass
    
class EarmarkForm(tk.Frame):
    def __init__(self, parent, connection, dark_mode=False):
        super().__init__(parent)
        self.pack(fill="both", expand=True)
        self.connection = connection
        self.dark_mode = dark_mode

        self.audit_column_list = []
        self.audit_cell_values = []
        if session.user_role not in RESTRICTED_ROLES:
            self.audit_column_list = ["audit_trail"]
            self.audit_cell_values = ["🕘 View"]
        self.allotment_tree_columns = ALLOTMENT_COLUMNS + self.audit_column_list
        self.earmark_tree_columns = EARMARK_FIELDS + self.audit_column_list

        self.filters = {
            "division_office": tk.StringVar(value="All"),
            "funding_source": tk.StringVar(value="All"),
            "project_description": tk.StringVar(value=""),
            # "uacs_code": tk.StringVar(value=""),
            # "uacs_description": tk.StringVar(value=""),
            "project_description": tk.StringVar(value=""),
            "year": tk.StringVar(value=str(datetime.now().year))
        }

        self.earmark_filters = {
            "earmark_no": tk.StringVar(),
            "requisitionist": tk.StringVar(),
            "particulars": tk.StringVar(),
            "amount": tk.StringVar(),
            "remarks": tk.StringVar()
        }

        self.comboboxes = {}


        self.header_frame = ttk.Frame(self, style="Header.TFrame") 
        self.header_frame.pack(side="top", fill="x")
        self._build_filters(self.header_frame)

        self.scroll_container = tk.Frame(self)
        self.scroll_container.pack(side="top", fill="both", expand=True)

        self.canvas = tk.Canvas(self.scroll_container, borderwidth=0, highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        
        #NEED TTK TO FIX THE DESIGN FOR SCROLLBAR
        
        # style = ttk.Style()
        
        # style.configure("")

        self.scrollbar = tk.Scrollbar(self.scroll_container, orient="vertical", command=self.canvas.yview)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.content_frame = tk.Frame(self.canvas)
        self.window_id = self.canvas.create_window((0, 0), window=self.content_frame, anchor="nw")

        self.content_frame.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)

        def _on_mousewheel(self, event):
            if self.canvas and self.canvas.winfo_exists():
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self.footer_frame = ttk.Frame(self, style="Footer.TFrame")
        self.footer_frame.pack(side="bottom", fill="x")

        self.alloc_amount_var = tk.StringVar(value=self.format_currency(0))
        self.total_obl_var = tk.StringVar(value=self.format_currency(0))
        self.sum_earmark_bal_var = tk.StringVar(value=self.format_currency(0))
        self.free_balance_var = tk.StringVar(value=self.format_currency(0))
        self.remaining_var = tk.StringVar(value=self.format_currency(0))
        self._build_footer()
    

        self.allotment_current_page = 0
        self.earmark_current_page = 0
        self.allotment_page_size = 12

        self._dependents_cache = {}
        self._cache_max_size = 20

        self._loading_frame = None
        self._loading_label = None
        self._loading_dots = 0
        self._loading_job = None

        self.build_ui()
        self.load_filter_values()
        self.load_allotments()


    def apply_dark_mode_styles(self):
        style = ttk.Style()
        style.theme_use('default')

        # Colors
        bg_color = "#2b3e50"
        fg_color = "#f0f4fc"
        entry_bg = "#3e5870"
        tree_bg = "#2b3e50"
        tree_fg = "#f0f4fc"
        selected_bg = "#5a7da0"
        border_color = "#6b8ab6"
        heading_bg = "#3d5870"

        self.configure(bg=bg_color)
        self.canvas.configure(bg=bg_color, highlightbackground=bg_color, highlightthickness=0)
        self.scroll_container.configure(bg=bg_color)
        self.content_frame.configure(bg=bg_color)

        def apply_frame_bg(widget):
            for child in widget.winfo_children():
                if isinstance(child, tk.Frame):
                    child.configure(bg=bg_color)
                elif isinstance(child, ttk.Frame):
                    child.configure(style="TFrame")
                apply_frame_bg(child)

        # Style ttk widgets
        style.configure("TFrame", background=bg_color)
        style.configure("TLabel", background=bg_color, foreground=fg_color)
        style.configure("TButton", background=bg_color, foreground=fg_color)
        style.configure("TCombobox",
                        fieldbackground=entry_bg,
                        background=entry_bg,
                        foreground=fg_color)
        style.configure("TEntry", fieldbackground=entry_bg, background=entry_bg, foreground=fg_color)
        style.configure("Treeview",
                        background=tree_bg,
                        foreground=tree_fg,
                        fieldbackground=tree_bg,
                        bordercolor=border_color)
        style.configure("Treeview.Heading", background=heading_bg, foreground=fg_color)
        style.map("Treeview",
                  background=[('selected', selected_bg)],
                  foreground=[('selected', '#ffffff')])
        style.configure("TLabelframe", background=bg_color, foreground=fg_color, bordercolor=border_color)
        style.configure("TLabelframe.Label", background=bg_color, foreground=fg_color)

    def _on_frame_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.window_id, width=event.width)
        self._schedule_allotment_resize()
    
    def _apply_allotment_page_size(self):
        if not hasattr(self, "tree") or not hasattr(self, "allotments_table_pagination"):
            return

        self.update_idletasks()

        allotment_row_height = 45
        bottom_padding = 10

        pagination = self.allotments_table_pagination
        extra_top_padding = getattr(self, "_allotment_extra_padding", 0)

        pagination_bottom = pagination.winfo_y() + pagination.winfo_height() + bottom_padding
        free_space = self.canvas.winfo_height() - pagination_bottom + extra_top_padding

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
            self.load_allotments()

            if selected_before and self.tree.exists(selected_before[0]):
                self.tree.selection_set(selected_before[0])

            self._allotment_extra_padding = 0
            pagination.pack_configure(pady=(0, 10))
            self._schedule_allotment_resize()
            return


        leftover = free_space - ((new_page_size - current_rows) * allotment_row_height)
        if leftover < 0:
            leftover = 0
        
        if self._is_client_view():
            self._allotment_extra_padding = leftover
            pagination.pack_configure(pady=(leftover, 10))
        else:
            self._allotment_extra_padding = 0
            pagination.pack_configure(pady=(0, 10))
            
    def _schedule_allotment_resize(self):
        if hasattr(self, "_allotment_resize_after_id"):
            self.after_cancel(self._allotment_resize_after_id)
        self._allotment_resize_after_id = self.after(200, self._apply_allotment_page_size)

    def _on_mousewheel(self, event):
        """Scroll canvas with mouse wheel."""
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    #
    # def build_ui(self):
    #     style = ttk.Style()
        
    #     style.configure("allotment.TLabel",foreground="#000000",)

        
    #     wrapper = self.content_frame
    #     ttk.Label(wrapper, text="ALLOTMENT TABLE", font=("Helvetica", 13, "bold",), style="allotment.TLabel").pack(anchor="w", pady=(5, 0))
    #     self._build_allotment_table(wrapper)

    #     self.obl_filter_value = tk.StringVar()
    #     self.obl_selected_filter_col = tk.StringVar()
    #     self._build_earmark_section(wrapper)

    #     if self.dark_mode:
    #         self.apply_dark_mode_styles()
    
    #DRILL DOWN 
    def build_ui(self):
        style = ttk.Style()
        style.configure("allotment.TLabel", foreground="#000000",)

        wrapper = self.content_frame
        ttk.Label(wrapper, text="ALLOTMENT TABLE", font=("Inter", 14, "bold",), style="allotment.TLabel").pack(anchor="w", pady=(5, 0))
        if self._is_client_view():
            ttk.Label(wrapper, text="💡 Double-click an allotment to choose: View Earmarks and Obligations or View Allotment Details", font=("Calibri", 13, "italic"), foreground="#185FA5").pack(anchor="w", pady=(0, 5))
        self._build_allotment_table(wrapper)

        self.obl_filter_value = tk.StringVar()
        self.obl_selected_filter_col = tk.StringVar()

        if self._is_client_view():
            self._build_client_popup()
            self.tree.bind("<Double-1>", self._on_client_allotment_double)
            self.tree.bind("<Motion>", self._on_client_allotment_hover, add="+")
            self.tree.bind("<Leave>", self._on_client_allotment_leave, add="+")
        else:
            self._build_earmark_section(wrapper)

        if self.dark_mode:
            self.apply_dark_mode_styles()
     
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
            region = tree.identify_region(event.x, event.y)
            if region != "cell":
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

    def _on_client_allotment_hover(self, event):
        region = self.tree.identify_region(event.x, event.y)
        self.tree.configure(cursor="hand2" if region == "cell" else "")
        
    def _on_client_allotment_leave(self, event):
        self.tree.configure(cursor="")  
            
    def _is_client_view(self):
        return session.user_role == "Client User"
    
    def _popup_parent(self):
        if self._is_client_view() and hasattr(self, "client_popup"):
            return self.client_popup
        return self

    def _build_client_popup(self):
        popup = tk.Toplevel(self)
        popup.withdraw()
        popup.title("Earmarks and Obligations")
        # popup.transient(self.winfo_toplevel())
        popup.protocol("WM_DELETE_WINDOW", self._hide_client_popup)
        popup.bind("<Escape>", lambda e: self._hide_client_popup())
        popup.resizable(True, True)
        popup.minsize(900, 400)      
        self.client_popup = popup

        footer = tk.Frame(popup, bg="#12335B")
        footer.pack(side="bottom", fill="x")
        footer_items = [
            ("💰 Allotment Amount:",           self.alloc_amount_var),
            ("📑 Total Obligations:",       self.total_obl_var),
            ("📊 Total Earmarks Balances:", self.sum_earmark_bal_var),
            ("🔻 Selected Earmark Balances:",    self.remaining_var),
            ("🏦 Available Allotment:",     self.free_balance_var),
        ]
        for i, (label, var) in enumerate(footer_items):
            tk.Label(footer, text=label, bg="#2E3B4E", fg="white", font=("Calibri", 12, "bold")).grid(row=0, column=i * 2, padx=(10, 2), pady=6, sticky="e")
            tk.Label(footer, textvariable=var, bg="#2E3B4E", fg="white", font=("Calibri", 12, "bold")).grid(row=0, column=i * 2 + 1, padx=(0, 15), pady=6, sticky="w")

        header = ctk.CTkFrame(popup, fg_color="#185FA5", corner_radius=0, height=80)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        self.client_popup_title = tk.StringVar(value="")
        self.client_popup_title_label = ctk.CTkLabel(header, textvariable=self.client_popup_title, font=ctk.CTkFont(size=18, weight="bold"), text_color="white", justify="left", anchor="w", wraplength=1000)
        self.client_popup_title_label.pack(side="left", fill="x", expand=True, padx=20)
        header.bind("<Configure>", lambda e: self.client_popup_title_label.configure(wraplength=max(300, e.width - 60)))
        
        
        body = ctk.CTkScrollableFrame(popup, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(10, 0))

        self.obligation_page = body
        self._build_earmark_section(body)
    
    
        self.client_loading = tk.Frame(popup, bg="#FFFFFF")
        tk.Label(self.client_loading, text="⏳ Loading earmarks and obligations...", font=("Calibri", 18, "bold"), bg="#FFFFFF", fg="#185FA5").place(relx=0.5, rely=0.5, anchor="center")
        
    

    def _on_client_allotment_click(self, event):
        if getattr(self, "_client_skip_release", False):
            self._client_skip_release = False
            return
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        self._cancel_client_popup_job()
        self._client_popup_job = self.after(300, self._open_client_popup)

    def _on_client_allotment_double(self, event):
        self._cancel_client_popup_job()
        self._client_skip_release = True
        self.after(400, lambda: setattr(self, "_client_skip_release", False))

    def _cancel_client_popup_job(self):
        job = getattr(self, "_client_popup_job", None)
        if job:
            self.after_cancel(job)
            self._client_popup_job = None
            
    def _on_client_allotment_double(self, event):
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        if self._is_audit_column_clicked(self.tree, event, self.allotment_tree_columns):
            return
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return
        self.tree.selection_set(row_id)
        self._show_client_choice_menu(event.x_root, event.y_root)

    def _show_client_choice_menu(self, x_root, y_root):
        menu = tk.Menu(self, tearoff=0, font=("Segoe UI", 11))
        menu.add_command(label="📂  View Earmarks and Obligations", command=self._open_client_popup)
        menu.add_separator()
        menu.add_command(label="👁  View Allotment Details", command=self._view_selected_allotment_details)
        try:
            menu.tk_popup(x_root, y_root)
        finally:
            menu.grab_release()

    def _view_selected_allotment_details(self):
        if not self.tree.selection():
            messagebox.showwarning("No Allotment Selected", "Please select an allotment first.")
            return
        self.open_edit_allotment_popup()

    def _open_client_popup(self):
        self._client_popup_job = None
        selected = self.tree.selection()
        if not selected:
            return

        values = self.tree.item(selected[0], "values")
        project = values[ALLOTMENT_COLUMNS.index("project_description")]
        uacs = values[ALLOTMENT_COLUMNS.index("uacs_code")]
        self.client_popup_title.set(f"{project}   |   UACS {uacs}")

        popup = self.client_popup
        popup.deiconify()
        if popup.state() != "zoomed":
            popup.state("zoomed")
        popup.lift()
        popup.focus_force()

        self.client_loading.place(x=0, y=80, relwidth=1, relheight=1, height=-80)
        self.client_loading.lift()
        popup.update()
        
        def load():
            self._load_allotment_dependents()
            self.client_loading.after(50, self.client_loading.place_forget)

        popup.after(30, load)

    def _hide_client_popup(self):
        self.client_popup.withdraw()

    #DRILLDOWN 

    
    def _build_filters(self, parent):
        filter_frame = ttk.LabelFrame(parent, text="Filters")
        filter_frame.pack(fill="x", pady=5)

        self.FILTER_FONT = ("Segoe UI", 10)
        self.FILTER_LABEL_FONT = ("Segoe UI", 10, "bold")
        self.FILTER_ACCENT = "#185FA5"
        
        filter_style = ttk.Style()
        filter_style.theme_use("default")
        
        filter_style.configure(
            "availfund.TCombobox",
            fieldbackground="white",
            background="white",
            foreground="#222222",
            borderwidth=1,
            relief="flat",
            arrowsize=14,
            padding=4,
        )
        filter_style.map(
            "availfund.TCombobox",
            fieldbackground=[("readonly", "white")],
            bordercolor=[("focus", self.FILTER_ACCENT), ("!focus", "#cccccc")],
        )



        width_map = {
            "year": 5,
            "division_office": 20,
            "funding_source": 22,
            "type": 10,
        }

    
        
        ordered_keys = ["year"] + [k for k in self.filters if k not in ("year", "uacs_code", "uacs_description", "project_description")]

        col = 0

        for label in ordered_keys:
            var = self.filters[label]
            display_label = label.replace("_", " ").title()

            ttk.Label(filter_frame, text=display_label, font=self.FILTER_LABEL_FONT).grid(row=0, column=col, padx=(8, 2), pady=6, sticky="w")
            col += 1

            if label == "division_office" and session.user_role in RESTRICTED_ROLES:
                var.set(session.user_office)
                ttk.Label(filter_frame, text=session.user_office).grid(row=0, column=col, padx=(0, 10), pady=6, sticky="w")

            else:
                cb_width = width_map.get(label, 22)
                cb = ttk.Combobox(filter_frame, textvariable=var, state="readonly", width=cb_width, style="availfund.TCombobox")
                cb.grid(row=0, column=col, padx=(0, 10), pady=6, sticky="w")
                cb.bind("<<ComboboxSelected>>", lambda e: self._on_filter_change())
                self.comboboxes[label] = cb

            col += 1

        # --- Combined dynamic search
        combined_var = self.filters["project_description"]
        ttk.Label(filter_frame, text="Search", font=self.FILTER_LABEL_FONT).grid(row=0, column=col, padx=(8, 2), pady=6, sticky="w")
        col += 1

        allotment_entry = ctk.CTkEntry(
            filter_frame,
            width=280,
            height=25,
            corner_radius=5,
            placeholder_text="🔍 Search by Project Description or UACS Code",
            placeholder_text_color="#8a8a8a",
            font=("Segoe UI", 12),
            fg_color="white",
            border_color="black",
            border_width=2,
            text_color="#000000"
        )
        allotment_entry.grid(row=0, column=col, padx=(0, 10), pady=6, sticky="w")
        self.comboboxes["project_description"] = allotment_entry
        
        allotment_entry.bind("<FocusIn>", lambda e: allotment_entry.configure(border_color="#0d3d73", border_width=2))
        allotment_entry.bind("<FocusOut>", lambda e: allotment_entry.configure(border_color="black", border_width=2))
        allotment_entry.bind("<KeyRelease>", lambda e: self._on_filter_change())
    
        
        col += 1 
        
        button_row = ttk.Frame(filter_frame, style="TFrame")
        button_row.grid(row=1, column=0, columnspan=col, pady=(0, 6), sticky="w")

        if session.user_role in ("Client User", "Administrator", "Moderator", None):
            send_msg_btn = ctk.CTkButton(
                button_row,
                text="📝 Tag User & 📩 Message",
                command=self.open_send_message_popup,
                fg_color="#7F8C8D",
                hover_color="#6C7A7B",
                text_color="white",
                font=("Segoe UI", 12, "bold"),
                corner_radius=5,
                width=200,
                height=28
            )
            send_msg_btn.pack(side="left", padx=(8, 8))
            
        if session.user_role not in RESTRICTED_ROLES or session.user_role == "Client User":
            generate_btn = ctk.CTkButton(
                button_row,
                text="🧾 Generate Available Fund Report",
                command=self.generate_allotment_earmark,
                fg_color="#7F8C8D",
                hover_color="#6C7A7B",
                text_color="white",
                font=("Segoe UI", 12, "bold"),
                corner_radius=5,
                width=220,
                height=28
            )
            generate_btn.pack(side="left", padx=(8, 8))

        filter_frame.grid_columnconfigure(col, weight=1)

    def generate_allotment_earmark(self):
        self.show_generate_report_popup_form()

    # def show_generate_report_popup_form(self):
    #     popup = ctk.CTkToplevel(self)
    #     popup.withdraw()
    #     popup.title("Generate Allotment & Earmark Report")
    #     popup.resizable(False, False)
    #     popup.transient(self)

    #     font_label = ("Segoe UI", 10)
    #     label_font = ctk.CTkFont(family="Calibri", size=14, weight="bold")

    #     header = ctk.CTkFrame(popup, fg_color="#6f42c1", corner_radius=0, height=56)
    #     header.pack(fill="x", side="top")
    #     header.pack_propagate(False)
    #     ctk.CTkLabel(header, text="Generate Allotment & Earmark Report", font=ctk.CTkFont(size=18, weight="bold"), text_color="white",).pack(side="left", padx=20)

    #     body = ctk.CTkFrame(popup, fg_color="transparent")
    #     body.pack(fill="both", expand=True, padx=20, pady=(15, 0))

    #     format_wrapper = ctk.CTkFrame(body, fg_color="transparent")
    #     format_wrapper.pack(fill="x", pady=8)
    #     ctk.CTkLabel(format_wrapper, text="File Format", font=label_font, anchor="w").pack(fill="x", pady=(0, 4))

    #     format_var = tk.StringVar(value="PDF")
    #     format_options_frame = ctk.CTkFrame(format_wrapper, fg_color="transparent")
    #     format_options_frame.pack(fill="x")

    #     ctk.CTkRadioButton(format_options_frame, text="PDF", variable=format_var, value="PDF").pack(side="left", padx=(0, 20))
    #     ctk.CTkRadioButton(format_options_frame, text="Excel", variable=format_var, value="WORD").pack(side="left")

    #     date_wrapper = ctk.CTkFrame(body, fg_color="transparent")
    #     date_wrapper.pack(fill="x", pady=8)
    #     ctk.CTkLabel(date_wrapper, text="Date Range", font=label_font, anchor="w").pack(fill="x", pady=(0, 4))

    #     date_row = ctk.CTkFrame(date_wrapper, fg_color="transparent")
    #     date_row.pack(fill="x")

    #     from_col = ctk.CTkFrame(date_row, fg_color="transparent")
    #     from_col.pack(side="left", padx=(0, 15))
    #     ctk.CTkLabel(from_col, text="From", font=font_label, anchor="w").pack(fill="x", pady=(0, 4))
    #     from_date_entry = DateEntry(from_col, font=font_label, width=18,year=2026, month=1, day=1)
    #     from_date_entry.pack(fill="x")

    #     to_col = ctk.CTkFrame(date_row, fg_color="transparent")
    #     to_col.pack(side="left")
    #     ctk.CTkLabel(to_col, text="To", font=font_label, anchor="w").pack(fill="x", pady=(0, 4))
    #     today = date.today()
    #     to_date_entry = DateEntry(
    #         to_col, font=font_label, width=18,
    #         year=today.year, month=today.month, day=today.day
    #     )
    #     to_date_entry.pack(fill="x")
        
    #     division_wrapper = ctk.CTkFrame(body, fg_color="transparent")
    #     division_wrapper.pack(fill="x", pady=8)
    #     ctk.CTkLabel(division_wrapper, text="Division", font=label_font, anchor="w").pack(fill="x", pady=(0, 4))

    #     if session.user_role in RESTRICTED_ROLES:
    #         division_var = tk.StringVar(value=session.user_office)
    #         ctk.CTkLabel(division_wrapper, text=session.user_office, font=font_label, anchor="w").pack(fill="x")
    #     else:
    #         division_var = tk.StringVar(value="All")
    #         division_cb = ttk.Combobox(
    #             division_wrapper,
    #             textvariable=division_var,
    #             values=self.comboboxes["division_office"]["values"] if "division_office" in self.comboboxes else ["All"],
    #             state="readonly", width=35
    #         )
    #         division_cb.pack(fill="x")
            
    #     funding_source_wrapper = ctk.CTkFrame(body, fg_color="transparent")
    #     funding_source_wrapper.pack(fill="x", pady=8)
    #     ctk.CTkLabel(funding_source_wrapper, text="Funding Source", font=label_font, anchor="w").pack(fill="x", pady=(0, 4))

    #     funding_source_var = tk.StringVar(value="All")
    #     funding_source_cb = ttk.Combobox(
    #         funding_source_wrapper, textvariable=funding_source_var,
    #         values=self.comboboxes["funding_source"]["values"] if "funding_source" in self.comboboxes else ["All"],
    #         state="readonly", width=35
    #     )
    #     funding_source_cb.pack(fill="x")
        

    #     uacs_code_wrapper = ctk.CTkFrame(body, fg_color="transparent")
    #     uacs_code_wrapper.pack(fill="x", pady=8)

    #     ctk.CTkLabel(
    #         uacs_code_wrapper,
    #         text="UACS Code",
    #         font=label_font,
    #         anchor="w"
    #     ).pack(fill="x", pady=(0, 4))

    #     uacs_code_var = tk.StringVar(value="All")
        
    #     expense_class_wrapper = ctk.CTkFrame(body, fg_color="transparent")
    #     expense_class_wrapper.pack(fill="x", pady=8)
    #     ctk.CTkLabel(expense_class_wrapper, text="Allotment Class", font=label_font, anchor="w").pack(fill="x", pady=(0, 4))

    #     expense_class_options_frame = ctk.CTkFrame(expense_class_wrapper, fg_color="transparent")
    #     expense_class_options_frame.pack(fill="x")

    #     ps_var = tk.BooleanVar(value=False)
    #     mooe_var = tk.BooleanVar(value=False)
    #     co_var = tk.BooleanVar(value=False)

    #     ctk.CTkCheckBox(expense_class_options_frame, text="PS", variable=ps_var).pack(side="left", padx=(0, 15))
    #     ctk.CTkCheckBox(expense_class_options_frame, text="MOOE", variable=mooe_var).pack(side="left", padx=(0, 15))
    #     ctk.CTkCheckBox(expense_class_options_frame, text="CO", variable=co_var).pack(side="left")

    #     try:
    #         cur = self.connection.cursor()

    #         cur.execute("""
    #             SELECT DISTINCT
    #                 LTRIM(RTRIM(code)) AS code,
    #                 LTRIM(RTRIM(description)) AS description
    #             FROM dbo.uacs
    #             WHERE code IS NOT NULL
    #             AND LTRIM(RTRIM(code)) <> ''
    #             ORDER BY LTRIM(RTRIM(code))
    #         """)

    #         uacs_rows = cur.fetchall()
    #         cur.close()
    #         uacs_values = ["All"]

    #         uacs_code_mapping = {}

    #         for row in uacs_rows:
    #             code = str(row[0])
    #             description = str(row[1]) if row[1] is not None else ""

    #             display_text = f"{code} - {description}"

    #             uacs_values.append(display_text)
    #             uacs_code_mapping[display_text] = code

    #     except Exception as e:
    #         print("UACS CODE ERROR:", e)
    #         uacs_values = ["All"]
    #         uacs_code_mapping = {}

    #     uacs_code_cb = ttk.Combobox(
    #         uacs_code_wrapper,
    #         textvariable=uacs_code_var,
    #         values=uacs_values,
    #         state="readonly",
    #         width=50
    #     )

    #     uacs_code_cb.pack(fill="x")

    #     status_wrapper = ctk.CTkFrame(body, fg_color="transparent")

    #     status_wrapper = ctk.CTkFrame(body, fg_color="transparent")
    #     ctk.CTkLabel(status_wrapper, text="Earmark Status", font=label_font, anchor="w").pack(fill="x", pady=(0, 4))

    #     status_var = tk.StringVar(value="All")
    #     status_cb = ttk.Combobox(
    #         status_wrapper, textvariable=status_var,
    #         values=["All"] + STATUS_OPTIONS,
    #         state="readonly", width=20
    #     )
    #     #status_cb.pack(fill="x")

    #     button_frame = ctk.CTkFrame(popup, fg_color="transparent")
    #     button_frame.pack(fill="x", padx=20, pady=15)

    #     def run_generate():
    #         selected_format = format_var.get()
    #         from_date = from_date_entry.get_date()
    #         to_date = to_date_entry.get_date()
    #         selected_status = status_var.get()
    #         selected_division = division_var.get()
    #         selected_funding_source = funding_source_var.get()
    #         selected_uacs_display = uacs_code_var.get()
            
    #         selected_uacs = uacs_code_mapping.get(selected_uacs_display, "All")
            
    #         selected_expense_classes = []
    #         if ps_var.get():
    #             selected_expense_classes.append("PS")
    #         if mooe_var.get():
    #             selected_expense_classes.append("MOOE")
    #         if co_var.get():
    #             selected_expense_classes.append("CO")
    #         if not selected_expense_classes:
    #             selected_expense_classes = ["All"]

    #         if from_date > to_date:
    #             messagebox.showerror("Invalid Range", "'From' date cannot be later than 'To' date.")
    #             return

    #         popup.destroy()
    #         self._generate_report_file(selected_format, from_date, to_date, selected_status, selected_funding_source, selected_uacs, selected_expense_classes, selected_division)

    #     def save_and_close():
    #         run_generate()

    #     ctk.CTkButton(
    #         button_frame, text="Cancel", fg_color="transparent", border_width=1,
    #         border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
    #         width=100, command=popup.destroy,
    #     ).pack(side="right", padx=(8, 0))

    #     ctk.CTkButton(
    #         button_frame, text="Generate", fg_color="#1D9E75", hover_color="#17805e",
    #         width=100, command=run_generate,
    #     ).pack(side="right", padx=(8, 0))


    #     popup.update_idletasks()
    #     popup_width = 420
    #     popup_height = popup.winfo_reqheight()
    #     x = (popup.winfo_screenwidth() // 2) - (popup_width // 2)
    #     y = int(popup.winfo_screenheight() * 0.2)
    #     popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
    #     popup.deiconify()
    #     popup.after(50, popup.grab_set)
    
    def show_generate_report_popup_form(self):
        popup = ctk.CTkToplevel(self)
        popup.withdraw()
        popup.title("Generate Report Form")
        popup.resizable(False, False)
        popup.transient(self)

        # ---------- Colors / fonts ----------
        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_label = ("Segoe UI", 10)
        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        label_font = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")

        format_var = tk.StringVar(value="WORD")  # Excel only
        selected_ids = set()
        selected_count_var = tk.StringVar(value="0 selected")

        # ---------- Header ----------
        header = ctk.CTkFrame(popup, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(
            title_box, text="Generate Allotment & Earmark Report",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title_box, text="Choose the filters, then select the allotments to include",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#D6E6F5", anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            header, text="  📊 Excel (.xlsx)  ",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=COLOR_PRIMARY, fg_color="white", corner_radius=12, height=26,
        ).pack(side="right", padx=24)

        # ---------- Footer (packed before body so it always stays visible) ----------
        footer = ctk.CTkFrame(popup, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        ctk.CTkLabel(
            button_frame, textvariable=selected_count_var,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=COLOR_MUTED,
        ).pack(side="left")

        # ---------- Body ----------
        body = ctk.CTkFrame(popup, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(14, 0))
        body.grid_columnconfigure(0, weight=0)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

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

        left_card = make_card(body, "Report Filters", 0, (0, 8))
        right_card = make_card(body, "Allotments", 1, (8, 0))

        left_col = ctk.CTkFrame(left_card, fg_color="transparent")
        left_col.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        def field_label(parent, text):
            ctk.CTkLabel(parent, text=text, font=label_font, text_color=COLOR_MUTED, anchor="w").pack(
                fill="x", pady=(8, 3))

        # ---------- Date range ----------
        field_label(left_col, "Date Range")
        date_row = ctk.CTkFrame(left_col, fg_color="transparent")
        date_row.pack(fill="x")
        date_row.grid_columnconfigure(0, weight=1, uniform="dates")
        date_row.grid_columnconfigure(1, weight=1, uniform="dates")

        from_col = ctk.CTkFrame(date_row, fg_color="transparent")
        from_col.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(from_col, text="From", font=font_label, text_color=COLOR_MUTED, anchor="w").pack(fill="x")
        from_date_entry = DateEntry(from_col, font=font_label, width=14, year=2026, month=1, day=1)
        from_date_entry.pack(fill="x", ipady=3)

        to_col = ctk.CTkFrame(date_row, fg_color="transparent")
        to_col.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        ctk.CTkLabel(to_col, text="To", font=font_label, text_color=COLOR_MUTED, anchor="w").pack(fill="x")
        today = date.today()
        to_date_entry = DateEntry(
            to_col, font=font_label, width=14,
            year=today.year, month=today.month, day=today.day
        )
        to_date_entry.pack(fill="x", ipady=3)

        # ---------- Division ----------
        field_label(left_col, "Division")
        if session.user_role in RESTRICTED_ROLES:
            division_var = tk.StringVar(value=session.user_office)
            ctk.CTkLabel(
                left_col, text=session.user_office,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                text_color=COLOR_TEXT, anchor="w", justify="left", wraplength=320
            ).pack(fill="x")
        else:
            division_var = tk.StringVar(value="All")
            division_cb = ttk.Combobox(
                left_col, textvariable=division_var,
                values=self.comboboxes["division_office"]["values"] if "division_office" in self.comboboxes else ["All"],
                state="readonly", width=35
            )
            division_cb.pack(fill="x", ipady=3)

        # ---------- Funding source ----------
        field_label(left_col, "Funding Source")
        funding_source_var = tk.StringVar(value="All")
        funding_source_cb = ttk.Combobox(
            left_col, textvariable=funding_source_var,
            values=self.comboboxes["funding_source"]["values"] if "funding_source" in self.comboboxes else ["All"],
            state="readonly", width=35
        )
        funding_source_cb.pack(fill="x", ipady=3)

        # ---------- UACS code ----------
        field_label(left_col, "UACS Code")
        uacs_code_var = tk.StringVar(value="All")

        try:
            cur = self.connection.cursor()
            cur.execute("""
                SELECT DISTINCT
                    LTRIM(RTRIM(code)) AS code,
                    LTRIM(RTRIM(description)) AS description
                FROM dbo.uacs
                WHERE code IS NOT NULL
                AND LTRIM(RTRIM(code)) <> ''
                ORDER BY LTRIM(RTRIM(code))
            """)
            uacs_rows = cur.fetchall()
            cur.close()
            uacs_values = ["All"]
            uacs_code_mapping = {}
            for row in uacs_rows:
                code = str(row[0])
                description = str(row[1]) if row[1] is not None else ""
                display_text = f"{code} - {description}"
                uacs_values.append(display_text)
                uacs_code_mapping[display_text] = code
        except Exception as e:
            print("UACS CODE ERROR:", e)
            uacs_values = ["All"]
            uacs_code_mapping = {}

        uacs_code_cb = ttk.Combobox(left_col, textvariable=uacs_code_var, values=uacs_values, state="readonly", width=32)
        uacs_code_cb.pack(fill="x", ipady=3)

        # ---------- Allotment class ----------
        field_label(left_col, "Allotment Class")
        expense_class_options_frame = ctk.CTkFrame(left_col, fg_color="transparent")
        expense_class_options_frame.pack(fill="x")

        ps_var = tk.BooleanVar(value=False)
        mooe_var = tk.BooleanVar(value=False)
        co_var = tk.BooleanVar(value=False)

        ctk.CTkCheckBox(expense_class_options_frame, text="PS", variable=ps_var, width=60).pack(side="left", padx=(0, 12))
        ctk.CTkCheckBox(expense_class_options_frame, text="MOOE", variable=mooe_var, width=70).pack(side="left", padx=(0, 12))
        ctk.CTkCheckBox(expense_class_options_frame, text="CO", variable=co_var, width=60).pack(side="left")

        # (hidden, kept for logic compatibility)
        status_var = tk.StringVar(value="All")

        # ---------- Right card: allotment list ----------
        right_col = ctk.CTkFrame(right_card, fg_color="transparent")
        right_col.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        select_all_var = tk.BooleanVar(value=True)
        select_all_cb = ctk.CTkCheckBox(
            right_card, text="Select All", variable=select_all_var,
            command=lambda: _toggle_select_all()
        )
        select_all_cb.place(relx=1.0, x=-18, y=18, anchor="ne")

        search_var = tk.StringVar()
        search_entry = ctk.CTkEntry(
            right_col,
            height=30,
            corner_radius=6,
            textvariable=search_var,
            placeholder_text="🔍 Search by Project Description or UACS Code",
            placeholder_text_color="#8a8a8a",
            font=("Segoe UI", 12),
            fg_color="white",
            border_color="#C9D1DB",
            border_width=1,
            text_color="#000000"
        )
        search_entry.pack(fill="x", pady=(0, 8))

        preview_frame = ttk.Frame(right_col)
        preview_frame.pack(fill="both", expand=True)

        preview_columns = ("check", "project_description", "uacs_code", "amount")
        preview_tree = ttk.Treeview(preview_frame, columns=preview_columns, show="headings", height=14)
        preview_scroll = ttk.Scrollbar(preview_frame, orient="vertical", command=preview_tree.yview)
        preview_tree.configure(yscrollcommand=preview_scroll.set)
        preview_tree.pack(side="left", fill="both", expand=True)
        preview_scroll.pack(side="right", fill="y")

        preview_tree.heading("check", text="")
        preview_tree.heading("project_description", text="Project Description")
        preview_tree.heading("uacs_code", text="UACS Code")
        preview_tree.heading("amount", text="Amount")
        preview_tree.column("check", width=30, anchor="center", stretch=False)
        preview_tree.column("project_description", width=260, anchor="w")
        preview_tree.column("uacs_code", width=100, anchor="w")
        preview_tree.column("amount", width=110, anchor="e")
        self._attach_cell_tooltip(preview_tree, ["project_description"])

        # ---------- Logic (unchanged) ----------
        def _toggle_select_all():
            if select_all_var.get():
                for iid in preview_tree.get_children():
                    rid = int(iid)
                    selected_ids.add(rid)
                    vals = list(preview_tree.item(iid, "values"))
                    vals[0] = "☑"
                    preview_tree.item(iid, values=vals)
            else:
                for iid in preview_tree.get_children():
                    rid = int(iid)
                    selected_ids.discard(rid)
                    vals = list(preview_tree.item(iid, "values"))
                    vals[0] = "☐"
                    preview_tree.item(iid, values=vals)
            _update_selected_count()

        def _update_selected_count():
            selected_count_var.set(f"{len(selected_ids)} selected")

        def _on_preview_click(event):
            region = preview_tree.identify("region", event.x, event.y)
            if region != "cell":
                return
            col = preview_tree.identify_column(event.x)
            row_id = preview_tree.identify_row(event.y)
            if not row_id or col != "#1":
                return
            rid = int(row_id)
            if rid in selected_ids:
                selected_ids.discard(rid)
            else:
                selected_ids.add(rid)
            vals = list(preview_tree.item(row_id, "values"))
            vals[0] = "☑" if rid in selected_ids else "☐"
            preview_tree.item(row_id, values=vals)

            all_ids_in_view = [int(iid) for iid in preview_tree.get_children()]
            select_all_var.set(bool(all_ids_in_view) and all(i in selected_ids for i in all_ids_in_view))

            _update_selected_count()

        preview_tree.bind("<Button-1>", _on_preview_click)

        def _load_preview_rows(auto_select_all=False):
            preview_tree.delete(*preview_tree.get_children())

            query = "SELECT id, project_description, uacs_code, allotment_amount FROM dbo.allotments"
            conditions = []
            params = []

            conditions.append("YEAR(date_created) BETWEEN ? AND ?")
            params.append(from_date_entry.get_date().year)
            params.append(to_date_entry.get_date().year)

            if session.user_role in RESTRICTED_ROLES:
                conditions.append("division_office = ?")
                params.append(session.user_office)
            elif division_var.get() and division_var.get() != "All":
                conditions.append("division_office = ?")
                params.append(division_var.get())

            keyword = search_var.get().strip()
            if keyword:
                keyword_like = f"%{keyword}%"
                conditions.append("""(
                    project_description LIKE ? OR
                    uacs_code LIKE ? OR
                    CAST(allotment_amount AS VARCHAR) LIKE ?
                )""")
                params.extend([keyword_like, keyword_like, keyword_like])

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            query += " ORDER BY project_description"

            try:
                pcur = self.connection.cursor()
                pcur.execute(query, params)
                rows = pcur.fetchall()
                pcur.close()
            except Exception as e:
                print("PREVIEW LOAD ERROR:", e)
                rows = []

            visible_ids = []
            for row_id, proj_desc, uacs_code_val, amount in rows:
                if amount is not None:
                    try:
                        amount_str = f"{float(amount):,.2f}"
                    except (TypeError, ValueError):
                        amount_str = "0.00"
                else:
                    amount_str = "0.00"

                if auto_select_all:
                    selected_ids.add(row_id)

                visible_ids.append(row_id)

                if row_id in selected_ids:
                    check_glyph = "☑"
                else:
                    check_glyph = "☐"

                preview_tree.insert("", "end", iid=str(row_id), values=(check_glyph, proj_desc or "", uacs_code_val or "", amount_str))

            if visible_ids:
                all_checked = True
                for rid in visible_ids:
                    if rid not in selected_ids:
                        all_checked = False
                        break
                select_all_var.set(all_checked)
            else:
                select_all_var.set(False)

            _update_selected_count()

        def _clear_selection_and_reload():
            selected_ids.clear()
            _load_preview_rows(auto_select_all=True)

        def _debounced_search(event=None):
            if hasattr(self, "_preview_search_after_id"):
                self.after_cancel(self._preview_search_after_id)

            def _run_search_load():
                _load_preview_rows(auto_select_all=False)

            self._preview_search_after_id = self.after(300, _run_search_load)
        search_entry.bind("<KeyRelease>", _debounced_search)

        from_date_entry.bind("<<DateEntrySelected>>", lambda e: _clear_selection_and_reload())
        to_date_entry.bind("<<DateEntrySelected>>", lambda e: _clear_selection_and_reload())
        if session.user_role not in RESTRICTED_ROLES:
            division_cb.bind("<<ComboboxSelected>>", lambda e: _clear_selection_and_reload())

        def run_generate():
            selected_format = format_var.get()
            from_date = from_date_entry.get_date()
            to_date = to_date_entry.get_date()
            selected_status = status_var.get()
            selected_division = division_var.get()
            selected_funding_source = funding_source_var.get()
            selected_uacs_display = uacs_code_var.get()

            selected_uacs = uacs_code_mapping.get(selected_uacs_display, "All")

            selected_expense_classes = []
            if ps_var.get():
                selected_expense_classes.append("PS")
            if mooe_var.get():
                selected_expense_classes.append("MOOE")
            if co_var.get():
                selected_expense_classes.append("CO")
            if not selected_expense_classes:
                selected_expense_classes = ["All"]

            if from_date > to_date:
                messagebox.showerror("Invalid Range", "'From' date cannot be later than 'To' date.")
                return

            selected_allotment_ids = set(selected_ids)
            if not selected_ids:
                messagebox.showwarning("No Selection", "Please select at least one allotment.")
                return

            popup.destroy()
            self._generate_report_file(selected_format, from_date, to_date, selected_status, selected_funding_source, selected_uacs, selected_expense_classes, selected_division, selected_allotment_ids)

        # ---------- Footer buttons ----------
        ctk.CTkButton(
            button_frame, text="📊 Generate Excel", fg_color="#1D9E75", hover_color="#17805e",
            width=150, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=run_generate,
        ).pack(side="right")

        ctk.CTkButton(
            button_frame, text="Cancel", fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            command=popup.destroy,
        ).pack(side="right", padx=(0, 10))

        _load_preview_rows(auto_select_all=True)

        popup.update_idletasks()
        popup_width, popup_height = 1000, 680
        x = (popup.winfo_screenwidth() // 2) - (popup_width // 2)
        y = max(int(popup.winfo_screenheight() * 0.08), 0)
        popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        popup.deiconify()
        popup.after(50, popup.grab_set)
    

    def _generate_report_file(self, file_format, from_date, to_date, earmark_status, funding_source_filter="All", uacs_filter="All", expense_classes=None, division_filter="All", selected_allotment_ids=None):
        self.generate_allotment_excel(from_date, to_date, funding_source_filter, uacs_filter, expense_classes, division_filter, selected_allotment_ids)

    def to_float(self, value):
        if value is None:
            return 0.0
        return float(value)

    def _add_amounts_to_bucket(self, bucket, allotment, obligation, earmark, available):
        bucket["allotment"] += self.to_float(allotment)
        bucket["obligation"] += self.to_float(obligation)
        bucket["earmark"] += self.to_float(earmark)
        bucket["available"] += self.to_float(available)

    def add_to_project_description(self, project_summaries, project_description, uacs_code,
                                allotment_amount, obligation_amount,
                                earmark_balance_amount, available_amount):
        project_name = ""
        if project_description is not None:
            project_name = str(project_description).strip()
        if project_name == "":
            project_name = "N/A"

        uacs_code_text = ""
        if uacs_code is not None:
            uacs_code_text = str(uacs_code).strip()
        if uacs_code_text == "":
            uacs_code_text = "N/A"
            
        if project_name not in project_summaries:
            project_summaries[project_name] = {
                "total": {"allotment": 0.0, "obligation": 0.0, "earmark": 0.0, "available": 0.0},
                "by_uacs": {},
                "uacs_order": [],
            }

        project_entry = project_summaries[project_name]
        if uacs_code_text not in project_entry["by_uacs"]:
            project_entry["by_uacs"][uacs_code_text] = {
                "allotment": 0.0, "obligation": 0.0, "earmark": 0.0, "available": 0.0
            }
            project_entry["uacs_order"].append(uacs_code_text)

        self._add_amounts_to_bucket(
            project_entry["total"],
            allotment_amount, obligation_amount, earmark_balance_amount, available_amount
        )

        self._add_amounts_to_bucket(
            project_entry["by_uacs"][uacs_code_text],
            allotment_amount, obligation_amount, earmark_balance_amount, available_amount
        )

    def project_description_sorted_by_allotment(self, project_summaries):
        allotment_and_name_list = []
        for project_name in project_summaries:
            project_total_allotment = project_summaries[project_name]["total"]["allotment"]
            allotment_and_name_list.append((project_total_allotment, project_name))

        allotment_and_name_list.sort(reverse=True)

        sorted_project_names = []
        for project_total_allotment, project_name in allotment_and_name_list:
            sorted_project_names.append(project_name)
        return sorted_project_names
    #END PROJECT DESCRIPTION
    
    #UACS_SUMMARY
    def add_to_uacs_summary(self, uacs_summaries, uacs_code, uacs_description,
                            allotment_amount, obligation_amount,
                            earmark_balance_amount, available_amount):
        code_text = str(uacs_code).strip() if uacs_code is not None else ""
        if code_text == "":
            code_text = "N/A"

        desc_text = str(uacs_description).strip() if uacs_description is not None else ""

        if code_text not in uacs_summaries:
            uacs_summaries[code_text] = {
                "description": desc_text,
                "total": {"allotment": 0.0, "obligation": 0.0, "earmark": 0.0, "available": 0.0},
            }
        elif not uacs_summaries[code_text]["description"] and desc_text:
            uacs_summaries[code_text]["description"] = desc_text

        self._add_amounts_to_bucket(
            uacs_summaries[code_text]["total"],
            allotment_amount, obligation_amount, earmark_balance_amount, available_amount
        )

    def uacs_label(self, code, description):
        return f"{code} - {description}" if description else code

    def uacs_sorted_by_code(self, uacs_summaries):
        return sorted(uacs_summaries.keys())

    def generate_allotment_excel(self, from_date, to_date, funding_source_filter="All", uacs_filter="All", expense_classes=None, division_filter="All", selected_allotment_ids=None):
        if session.user_role in RESTRICTED_ROLES:
            division_office = session.user_office
        else:
            division_office = (division_filter or "All").strip()
        if not division_office:
            division_office = "All"
    

        division_name = division_office.replace("/", "-").replace("\\", "-")
        original_division_filter = division_office

        if uacs_filter is None or uacs_filter == "" or uacs_filter.lower() == "all":
            uacs_filter = "All"

        save_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"Available Fund Report - {division_name}",
            title="Save Allotment Report"
        )
        if not save_path:
            return

        progress = None
        try:
            progress = ReportProgress(self, "Generating Excel Report")
            progress.message("Fetching allotments...", 0)
            cursor = self.connection.cursor()

            query = """
                SELECT id, date_created, division_office, funding_source, project_description, uacs_code, uacs_description, allotment_amount
                FROM dbo.allotments
                WHERE 1 = 1 
            """
            params = []

            if session.user_role in RESTRICTED_ROLES:
                query += " AND division_office = ?"
                params.append(session.user_office)
            elif division_office and division_office != "All":
                query += " AND division_office = ?"
                params.append(division_office)

            if funding_source_filter and funding_source_filter != "All":
                query += " AND funding_source = ?"
                params.append(funding_source_filter)

            if uacs_filter and uacs_filter != "All":
                query += " AND uacs_code = ?"
                params.append(uacs_filter)

            EXPENSE_CLASS_PREFIXES = {"PS": "501", "MOOE": "502", "CO": "506"}
            if expense_classes and "All" not in expense_classes:
                like_conditions = []
                for ec in expense_classes:
                    if ec in EXPENSE_CLASS_PREFIXES:
                        like_conditions.append("uacs_code LIKE ?")
                        params.append(EXPENSE_CLASS_PREFIXES[ec] + "%")
                if like_conditions:
                    query += " AND (" + " OR ".join(like_conditions) + ")"
                    
            if selected_allotment_ids:
                placeholders = ",".join(["?"] * len(selected_allotment_ids))
                query += f" AND id IN ({placeholders})"
                params.extend(selected_allotment_ids)
                
            query += " ORDER BY division_office, funding_source, allotment_amount DESC"

            cursor.execute(query, params)
            allotment_rows = cursor.fetchall()

            wb = Workbook()
            ws = wb.active
            ws.title = "Allotment & Earmark Report"

            HEADERS = [
                "Date Created", "Division/Office", "Funding Source", "UACS Code", "Project Description", "Allotment",
                "Earmark No", "Requisitionist", "Particulars", "Amount", "Status",
                "Obligation Date", "EN No", "ORS/BURS No", "Payee", "Particulars", "Obligation Amount",
                "Remaining Allotment"
            ]
            COL_COUNT = len(HEADERS)  # 18

            col_widths = [12, 22, 16, 12, 30, 14, 12, 16, 24, 12, 10, 12, 10, 14, 18, 24, 14, 16]
            for i, w in enumerate(col_widths, start=1):
                ws.column_dimensions[get_column_letter(i)].width = w

            thin = Side(style="thin", color="B0B0B0")
            border = Border(left=thin, right=thin, top=thin, bottom=thin)

            def cell_align(centered=True):
                return Alignment(wrap_text=True, vertical="top", horizontal="center" if centered else "left")

            GROUP_COLORS = {
                "allotment": "1F2A44", "earmark": "0F766E", "obligation": "6F42C1", "remaining": "2E3E5C"
            }
            FIELD_COLORS = {
                "allotment": "2E3E5C", "earmark": "14B8A6", "obligation": "8A68C9"
            }

            def write_cell(row_idx, col_idx, value, bold=False, size=9, fill=None, font_color="000000", align_left=False):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.font = Font(size=size, bold=bold, color=font_color)
                cell.alignment = cell_align(centered=not align_left)
                cell.border = border
                if fill:
                    cell.fill = PatternFill("solid", fgColor=fill)
                return cell

            def fill_range(row_idx, col_start, col_end, color):
                for c in range(col_start, col_end + 1):
                    ws.cell(row=row_idx, column=c).fill = PatternFill("solid", fgColor=color)
                    ws.cell(row=row_idx, column=c).border = border

            # ---------- Title block ----------
            r = 1
            write_cell(r, 1, "National Museum of the Philippines", bold=True, size=16, align_left=True)
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=COL_COUNT)
            fill_range(r, 2, COL_COUNT, "FFFFFF")
            r += 1

            division_display = division_office
            if division_office and " - " in division_office:
                division_display = division_office.split(" - ", 1)[1]

            if division_display and division_display.lower() != "all":
                subtitle_text = f"{division_display} - Allotment and Earmark Summary Report"
            else:
                subtitle_text = "Allotment and Earmark Summary Report"
            write_cell(r, 1, subtitle_text, bold=True, size=13, align_left=True)
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=COL_COUNT)
            fill_range(r, 2, COL_COUNT, "FFFFFF")
            r += 1

            funding_source_label = funding_source_filter if funding_source_filter and funding_source_filter != "All" else "All"
            uacs_label = uacs_filter if uacs_filter and uacs_filter != "All" else "All"
            write_cell(r, 1, f"Date Range: {from_date} to {to_date}  |  Funding Source: {funding_source_label}  |  UACS Code: {uacs_label}",
                    size=10, align_left=True)
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=COL_COUNT)
            fill_range(r, 2, COL_COUNT, "FFFFFF")
            r += 2

            show_label_once = (division_office != "All") and bool(funding_source_filter) and (funding_source_filter != "All")

            last_shown_division_office = None
            last_shown_funding_source = None

            total_allotment_amount = 0.0
            total_available_allotment = 0.0
            total_earmark_balance = 0.0
            total_obligations_grand = 0.0
            
            
            uacs_summaries = {}
            uacs_rate_summaries = {}
            division_summaries = {}
            project_summaries = {}
            project_fund_summaries = {}
            division_project_summaries = {}
            division_order = []
            grand_fund_totals = {}
            grand_fund_order = []

            header_start_row = r  # used later for freeze_panes

            if not allotment_rows:
                write_cell(r, 1, "No records found.", align_left=True)
                ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=COL_COUNT)
                r += 1
            else:
                if show_label_once:
                    write_cell(r, 1, f"Division/Office: {division_display or 'N/A'}", bold=True, size=10, align_left=True)
                    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
                    r += 1
                    write_cell(r, 1, f"Funding Source: {funding_source_filter or 'N/A'}", bold=True, size=10, align_left=True)
                    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
                    r += 1

                # ---------- Column headers (written once, mirrors PDF's GROUP_HEADER_ROW / FIELD_HEADER_ROW) ----------
                def write_headers(row_idx):
                    write_cell(row_idx, 1, "ALLOTMENT", bold=True, size=12, fill=GROUP_COLORS["allotment"], font_color="FFFFFF", align_left=True)
                    ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=6)
                    fill_range(row_idx, 2, 6, GROUP_COLORS["allotment"])

                    write_cell(row_idx, 7, "EARMARKS", bold=True, size=12, fill=GROUP_COLORS["earmark"], font_color="FFFFFF", align_left=True)
                    ws.merge_cells(start_row=row_idx, start_column=7, end_row=row_idx, end_column=11)
                    fill_range(row_idx, 8, 11, GROUP_COLORS["earmark"])

                    write_cell(row_idx, 12, "OBLIGATIONS", bold=True, size=12, fill=GROUP_COLORS["obligation"], font_color="FFFFFF", align_left=True)
                    ws.merge_cells(start_row=row_idx, start_column=12, end_row=row_idx, end_column=17)
                    fill_range(row_idx, 13, 17, GROUP_COLORS["obligation"])

                    write_cell(row_idx, 18, "Remaining Allotment", bold=True, size=12, fill=GROUP_COLORS["remaining"], font_color="FFFFFF")
                    ws.merge_cells(start_row=row_idx, start_column=18, end_row=row_idx + 1, end_column=18)

                    field_row = row_idx + 1
                    zone_colors = ([FIELD_COLORS["allotment"]] * 6 + [FIELD_COLORS["earmark"]] * 5 + [FIELD_COLORS["obligation"]] * 6)
                    for c, (label, color) in enumerate(zip(HEADERS[:-1], zone_colors), start=1):
                        write_cell(field_row, c, label, bold=True, size=8, fill=color, font_color="FFFFFF")
                    return field_row + 1

                # r = write_headers(r)

                total_rows = len(allotment_rows)
                for row_number, (allotment_id, date_created, division_office, funding_source, project_description, uacs_code, uacs_description, allotment_amount) in enumerate(allotment_rows, start=1):
                    progress.step(row_number - 1, total_rows, f"Processing: {project_description or 'N/A'}")
                    date_str = date_created.strftime("%Y-%m-%d") if isinstance(date_created, (datetime, date)) else str(date_created)
                    try:
                        amount_val = float(allotment_amount)
                    except (TypeError, ValueError):
                        amount_val = 0.0
                    total_allotment_amount += amount_val
                    amount_str = f"{amount_val:,.2f}"

                    avail_cursor = self.connection.cursor()
                    avail_cursor.execute("SELECT ISNULL(SUM(amount), 0) FROM dbo.obligations WHERE allotment_id = ? AND date_created BETWEEN ? AND ?", (allotment_id, from_date, to_date))
                    total_obligations_for_allotment = avail_cursor.fetchone()[0] or 0
                    avail_cursor.execute("""
                        SELECT ISNULL(SUM(e.amount - ISNULL(ob.total_obl, 0)), 0)
                        FROM dbo.earmarks e
                        OUTER APPLY (
                            SELECT SUM(o.amount) AS total_obl
                            FROM dbo.obligations o
                            WHERE o.allotment_id = e.allotment_id AND o.en_no = e.earmark_no
                                AND o.date_created BETWEEN ? AND ? 
                        ) ob
                        WHERE e.allotment_id = ? AND e.status = 'On-going'
                            AND e.date_created BETWEEN ? AND ? 
                    """, (from_date, to_date, allotment_id, from_date, to_date))
                    sum_earmark_balances_for_allotment = avail_cursor.fetchone()[0] or 0
                    avail_cursor.close()
                    available_allotment = amount_val - float(total_obligations_for_allotment) - float(sum_earmark_balances_for_allotment)
                    available_allotment_str = f"{available_allotment:,.2f}"

                    total_available_allotment += available_allotment
                    total_earmark_balance += float(sum_earmark_balances_for_allotment)
                    total_obligations_grand += float(total_obligations_for_allotment)
                    
                    # Overall Project Summary sheet
                    self.add_to_project_description(
                        project_summaries,
                        project_description,
                        uacs_code,
                        amount_val,
                        total_obligations_for_allotment,
                        sum_earmark_balances_for_allotment,
                        available_allotment
                    )

                    # Project Summary per funding source (separate from project_summaries)
                    project_fund_project_name = str(project_description or "").strip()
                    if project_fund_project_name == "":
                        project_fund_project_name = "N/A"
                    project_fund_uacs_code = str(uacs_code or "").strip()
                    if project_fund_uacs_code == "":
                        project_fund_uacs_code = "N/A"
                    project_fund_source_name = str(funding_source or "").strip()
                    if project_fund_source_name == "":
                        project_fund_source_name = "N/A"

                    project_fund_key = (project_fund_uacs_code, project_fund_project_name, project_fund_source_name)
                    if project_fund_key not in project_fund_summaries:
                        project_fund_summaries[project_fund_key] = {
                            "allotment": 0.0, "obligation": 0.0, "earmark": 0.0, "available": 0.0
                        }
                    self._add_amounts_to_bucket(
                        project_fund_summaries[project_fund_key],
                        amount_val,
                        total_obligations_for_allotment,
                        sum_earmark_balances_for_allotment,
                        available_allotment
                    )

                    # Per-division sheets
                    self.add_to_project_description(
                        division_project_summaries.setdefault(division_office or "N/A", {}),
                        project_description,
                        uacs_code,
                        amount_val,
                        total_obligations_for_allotment,
                        sum_earmark_balances_for_allotment,
                        available_allotment
                    )
                    self.add_to_uacs_summary(
                        uacs_summaries,
                        uacs_code,
                        uacs_description,
                        amount_val,
                        total_obligations_for_allotment,
                        sum_earmark_balances_for_allotment,
                        available_allotment
                    )

                    # ---- Utilization Rate sheet data (per UACS) ----
                    disbursement_cursor = self.connection.cursor()
                    disbursement_cursor.execute("""
                        SELECT ISNULL(SUM(d.amount), 0)
                        FROM dbo.disbursements d
                        INNER JOIN dbo.obligations o ON o.id = d.obligation_id
                        WHERE o.allotment_id = ?
                          AND o.date_created BETWEEN ? AND ?
                          AND d.date_created BETWEEN ? AND ?
                    """, (allotment_id, from_date, to_date, from_date, to_date))
                    total_disbursements_for_allotment = disbursement_cursor.fetchone()[0] or 0
                    disbursement_cursor.close()

                    uacs_rate_code = ""
                    if uacs_code is not None:
                        uacs_rate_code = str(uacs_code).strip()
                    if uacs_rate_code == "":
                        uacs_rate_code = "N/A"

                    uacs_rate_description = ""
                    if uacs_description is not None:
                        uacs_rate_description = str(uacs_description).strip()

                    if uacs_rate_code not in uacs_rate_summaries:
                        uacs_rate_summaries[uacs_rate_code] = {
                            "description": uacs_rate_description,
                            "allotment": 0.0,
                            "obligation": 0.0,
                            "disbursement": 0.0
                        }
                    elif not uacs_rate_summaries[uacs_rate_code]["description"] and uacs_rate_description:
                        uacs_rate_summaries[uacs_rate_code]["description"] = uacs_rate_description

                    uacs_rate_summaries[uacs_rate_code]["allotment"] += amount_val
                    uacs_rate_summaries[uacs_rate_code]["obligation"] += float(total_obligations_for_allotment or 0)
                    uacs_rate_summaries[uacs_rate_code]["disbursement"] += float(total_disbursements_for_allotment or 0)

                    div_key = division_office or "N/A"
                    fund_key = funding_source or "N/A"

                    def _classify_expense(code):
                        code = (str(code).strip() if code else "")
                        if code.startswith("501"):
                            return "PS"
                        elif code.startswith("502"):
                            return "MOOE"
                        elif code.startswith("506"):
                            return "CO"
                        return "Unclassified"

                    class_key = _classify_expense(uacs_code)

                    if div_key not in division_summaries:
                        division_summaries[div_key] = {
                            "total": {"allotment": 0.0, "obligation": 0.0, "earmark": 0.0, "available": 0.0},
                            "by_fund": {},
                            "fund_order": [],
                        }
                        division_order.append(div_key)

                    div_entry = division_summaries[div_key]
                    div_entry["total"]["allotment"] += amount_val
                    div_entry["total"]["obligation"] += float(total_obligations_for_allotment or 0)
                    div_entry["total"]["earmark"] += float(sum_earmark_balances_for_allotment or 0)
                    div_entry["total"]["available"] += available_allotment

                    if fund_key not in div_entry["by_fund"]:
                        div_entry["by_fund"][fund_key] = {
                            "total": {"allotment": 0.0, "obligation": 0.0, "earmark": 0.0, "available": 0.0},
                            "by_class": {},
                            "class_order": [],
                        }
                        div_entry["fund_order"].append(fund_key)

                    fund_entry = div_entry["by_fund"][fund_key]
                    fund_entry["total"]["allotment"] += amount_val
                    fund_entry["total"]["obligation"] += float(total_obligations_for_allotment or 0)
                    fund_entry["total"]["earmark"] += float(sum_earmark_balances_for_allotment or 0)
                    fund_entry["total"]["available"] += available_allotment

                    if class_key not in fund_entry["by_class"]:
                        fund_entry["by_class"][class_key] = {"allotment": 0.0, "obligation": 0.0, "earmark": 0.0, "available": 0.0}
                        fund_entry["class_order"].append(class_key)

                    class_entry = fund_entry["by_class"][class_key]
                    class_entry["allotment"] += amount_val
                    class_entry["obligation"] += float(total_obligations_for_allotment or 0)
                    class_entry["earmark"] += float(sum_earmark_balances_for_allotment or 0)
                    class_entry["available"] += available_allotment

                    if fund_key not in grand_fund_totals:
                        grand_fund_totals[fund_key] = {
                            "total": {"allotment": 0.0, "obligation": 0.0, "earmark": 0.0, "available": 0.0},
                            "by_class": {},
                            "class_order": [],
                        }
                        grand_fund_order.append(fund_key)

                    gf_entry = grand_fund_totals[fund_key]
                    gf_entry["total"]["allotment"] += amount_val
                    gf_entry["total"]["obligation"] += float(total_obligations_for_allotment or 0)
                    gf_entry["total"]["earmark"] += float(sum_earmark_balances_for_allotment or 0)
                    gf_entry["total"]["available"] += available_allotment

                    if class_key not in gf_entry["by_class"]:
                        gf_entry["by_class"][class_key] = {"allotment": 0.0, "obligation": 0.0, "earmark": 0.0, "available": 0.0}
                        gf_entry["class_order"].append(class_key)

                    gf_class_entry = gf_entry["by_class"][class_key]
                    gf_class_entry["allotment"] += amount_val
                    gf_class_entry["obligation"] += float(total_obligations_for_allotment or 0)
                    gf_class_entry["earmark"] += float(sum_earmark_balances_for_allotment or 0)
                    gf_class_entry["available"] += available_allotment

                    earmark_cursor = self.connection.cursor()
                    earmark_cursor.execute("""
                        SELECT date_created, earmark_no, requisitionist, particulars, amount, remarks, status
                        FROM dbo.earmarks
                        WHERE allotment_id = ? AND date_created BETWEEN ? AND ?
                        ORDER BY
                            CASE
                                WHEN status = 'On-going' THEN 0
                                WHEN status = 'Cancelled' THEN 1
                                WHEN status = 'Closed' THEN 2
                                ELSE 3
                            END,
                            earmark_no ASC
                    """, (allotment_id, from_date, to_date))
                    earmark_rows = earmark_cursor.fetchall()
                    earmark_cursor.close()

                    remaining_allotment = amount_val

                    # ---- Division / Funding Source group label (only when NOT shown once globally) ----
                    if not show_label_once:
                        current_label_key = (division_office, funding_source)
                        if current_label_key != (last_shown_division_office, last_shown_funding_source):
                            row_division_display = division_office
                            if division_office and " - " in division_office:
                                row_division_display = division_office.split(" - ", 1)[1]
                            write_cell(r, 1, f"Division/Office: {row_division_display or 'N/A'}", bold=True, size=10, align_left=True)
                            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
                            r += 1
                            write_cell(r, 1, f"Funding Source: {funding_source or 'N/A'}", bold=True, size=10, align_left=True)
                            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
                            r += 1

                            last_shown_division_office = division_office
                            last_shown_funding_source = funding_source

                    r = write_headers(r)
                    allotment_block_start = r
                    zebra_idx = 0
                    allotment_cells_written = False

                    def write_allotment_cells(row_idx):
                        nonlocal allotment_cells_written
                        if not allotment_cells_written:
                            allotment_cells_written = True
                            write_cell(row_idx, 1, date_str, size=10)
                            write_cell(row_idx, 2, division_office or "", size=10, align_left=True)
                            write_cell(row_idx, 3, funding_source or "", size=10)
                            write_cell(row_idx, 4, uacs_code or "", size=10)
                            write_cell(row_idx, 5, project_description or "", size=10, align_left=True)
                            write_cell(row_idx, 6, amount_str, bold=True, size=10)
                        else:
                            for c in range(1, 7):
                                write_cell(row_idx, c, "", size=10)

                    def blank_earmark_cells(row_idx):
                        for c in range(7, 12):
                            write_cell(row_idx, c, "", size=10)

                    def blank_obligation_cells(row_idx):
                        for c in range(12, 18):
                            write_cell(row_idx, c, "", size=10)

                    if not earmark_rows:
                        write_allotment_cells(r)
                        blank_earmark_cells(r)
                        blank_obligation_cells(r)
                        write_cell(r, 18, f"{remaining_allotment:,.2f}", bold=True, size=10)
                        fill_range(r, 1, COL_COUNT, "FFFFFF")
                        r += 1
                    else:
                        for e_date, e_no, e_req, e_particulars, e_amount, e_remarks, e_status in earmark_rows:
                            status_key = (e_status or "").strip().lower()
                            try:
                                e_amount_val = float(e_amount)
                            except (TypeError, ValueError):
                                e_amount_val = 0.0

                            if status_key == "cancelled":
                                e_obligated_total = 0.0
                                remaining_allotment -= e_obligated_total
                            elif status_key == "on-going":
                                remaining_allotment -= e_amount_val
                            else:
                                e_obl_cursor = self.connection.cursor()
                                e_obl_cursor.execute(
                                    "SELECT ISNULL(SUM(amount), 0) FROM dbo.obligations WHERE allotment_id = ? AND en_no = ? AND date_created BETWEEN ? AND ?",
                                    (allotment_id, e_no, from_date, to_date)
                                )
                                e_obligated_total = float(e_obl_cursor.fetchone()[0] or 0)
                                e_obl_cursor.close()
                                remaining_allotment -= e_obligated_total

                            remaining_str = f"{remaining_allotment:,.2f}"

                            obl_cursor = self.connection.cursor()
                            obl_cursor.execute("""
                                SELECT date_created, en_no, ors_burs_no, payee, particulars, amount, remarks
                                FROM dbo.obligations
                                WHERE allotment_id = ? AND en_no = ? AND date_created BETWEEN ? AND ?
                                ORDER BY date_created
                            """, (allotment_id, e_no, from_date, to_date))
                            obligation_rows = obl_cursor.fetchall()
                            obl_cursor.close()

                            earmark_block_start = r
                            earmark_cells_written = False

                            def write_earmark_cells(row_idx):
                                nonlocal earmark_cells_written
                                if not earmark_cells_written:
                                    earmark_cells_written = True
                                    write_cell(row_idx, 7, e_no or "", bold=True, size=10)
                                    write_cell(row_idx, 8, e_req or "", size=10, align_left=True)
                                    write_cell(row_idx, 9, e_particulars or "", size=10, align_left=True)
                                    write_cell(row_idx, 10, f"{e_amount_val:,.2f}", size=10)
                                    write_cell(row_idx, 11, e_status or "", bold=True, size=10)
                                else:
                                    for c in range(7, 12):
                                        write_cell(row_idx, c, "", size=10)

                            if obligation_rows:
                                for o_date, o_en_no, o_ors_burs_no, o_payee, o_particulars, o_amount, o_remarks in obligation_rows:
                                    o_date_str = o_date.strftime("%Y-%m-%d") if isinstance(o_date, (datetime, date)) else str(o_date)
                                    try:
                                        o_amount_val = float(o_amount)
                                    except (TypeError, ValueError):
                                        o_amount_val = 0.0

                                    write_allotment_cells(r)
                                    write_earmark_cells(r)
                                    write_cell(r, 12, o_date_str, size=10)
                                    write_cell(r, 13, o_en_no or "", size=10)
                                    write_cell(r, 14, o_ors_burs_no or "", size=10)
                                    write_cell(r, 15, o_payee or "", size=10, align_left=True)
                                    write_cell(r, 16, o_particulars or "", size=10, align_left=True)
                                    write_cell(r, 17, f"{o_amount_val:,.2f}", size=10)
                                    write_cell(r, 18, remaining_str, bold=True, size=10)

                                    fill_range(r, 1, COL_COUNT, "FFFFFF" if zebra_idx % 2 == 0 else "F2F4F8")
                                    zebra_idx += 1
                                    r += 1
                            else:
                                write_allotment_cells(r)
                                write_earmark_cells(r)
                                blank_obligation_cells(r)
                                write_cell(r, 18, remaining_str, bold=True, size=10)
                                fill_range(r, 1, COL_COUNT, "FFFFFF" if zebra_idx % 2 == 0 else "F2F4F8")
                                zebra_idx += 1
                                r += 1

                            # if r - 1 > earmark_block_start:
                            #     for c in range(7, 12):
                            #         ws.merge_cells(start_row=earmark_block_start, start_column=c, end_row=r - 1, end_column=c)

                    direct_obl_cursor = self.connection.cursor()
                    direct_obl_cursor.execute("""
                        SELECT o.date_created, o.en_no, o.ors_burs_no, o.payee, o.particulars, o.amount, o.remarks
                        FROM dbo.obligations o
                        WHERE o.allotment_id = ?
                        AND o.date_created BETWEEN ? AND ?
                        AND NOT EXISTS (
                            SELECT 1 FROM dbo.earmarks e
                            WHERE e.allotment_id = o.allotment_id AND e.earmark_no = o.en_no
                        )
                        ORDER BY o.date_created
                    """, (allotment_id, from_date, to_date))
                    direct_obligation_rows = direct_obl_cursor.fetchall()
                    direct_obl_cursor.close()

                    for obl_row_idx, (o_date, o_en_no, o_ors_burs_no, o_payee, o_particulars, o_amount, o_remarks) in enumerate(direct_obligation_rows):
                        o_date_str = o_date.strftime("%Y-%m-%d") if isinstance(o_date, (datetime, date)) else str(o_date)
                        try:
                            o_amount_val = float(o_amount)
                        except (TypeError, ValueError):
                            o_amount_val = 0.0

                        remaining_allotment -= o_amount_val
                        remaining_str = f"{remaining_allotment:,.2f}"

                        write_allotment_cells(r)
                        blank_earmark_cells(r)
                        write_cell(r, 12, o_date_str, size=10)
                        write_cell(r, 13, o_en_no or "", size=10)
                        write_cell(r, 14, o_ors_burs_no or "", size=10)
                        write_cell(r, 15, o_payee or "", size=10, align_left=True)
                        write_cell(r, 16, o_particulars or "", size=10, align_left=True)
                        write_cell(r, 17, f"{o_amount_val:,.2f}", size=10)
                        write_cell(r, 18, remaining_str, bold=True, size=10)

                        fill_range(r, 1, COL_COUNT, "FFFFFF" if obl_row_idx % 2 == 0 else "F5F0FA")
                        r += 1

                    # if r - 1 > allotment_block_start:
                    #     for c in range(1, 7):
                    #         ws.merge_cells(start_row=allotment_block_start, start_column=c, end_row=r - 1, end_column=c)

                    # ---- Subtotal row (mirrors PDF's subtotal_row) ----
                    subtotal_label = "SUBTOTAL"
                    total_obligations_str = f"{float(total_obligations_for_allotment):,.2f}"

                    write_cell(r, 1, subtotal_label, bold=True, size=8, fill="E8EDF7", align_left=True)
                    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5)
                    write_cell(r, 6, amount_str, bold=True, size=8, fill="E8EDF7")
                    for c in range(7, 12):
                        write_cell(r, c, "", bold=True, size=8, fill="E8EDF7")
                    write_cell(r, 7, "Earmark Balances:", bold=True, size=8, fill="E8EDF7", align_left=True)
                    ws.merge_cells(start_row=r, start_column=7, end_row=r, end_column=9)
                    write_cell(r, 10, f"{float(sum_earmark_balances_for_allotment):,.2f}", bold=True, size=8, fill="E8EDF7")
                    ws.merge_cells(start_row=r, start_column=10, end_row=r, end_column=11)
                    for c in range(12, 17):
                        write_cell(r, c, "", bold=True, size=8, fill="E8EDF7")
                    ws.merge_cells(start_row=r, start_column=12, end_row=r, end_column=16)
                    write_cell(r, 17, total_obligations_str, bold=True, size=8, fill="E8EDF7")
                    write_cell(r, 18, available_allotment_str, bold=True, size=8, fill="E8EDF7")
                    r += 2  # blank spacer row, mirrors PDF's Spacer(1,12) between allotment blocks

                # ---- Grand total row (mirrors PDF's grand_total_row) ----
                grand_total_label = f"GRAND TOTAL  |  Earmark Balance: {total_earmark_balance:,.2f}"
                write_cell(r, 1, grand_total_label, bold=True, size=9, fill="DCE6F5", align_left=True)
                ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=5)
                write_cell(r, 6, f"{total_allotment_amount:,.2f}", bold=True, size=9, fill="DCE6F5")
                for c in range(7, 12):
                    write_cell(r, c, "", bold=True, size=9, fill="DCE6F5")
                ws.merge_cells(start_row=r, start_column=7, end_row=r, end_column=11)
                for c in range(12, 17):
                    write_cell(r, c, "", bold=True, size=9, fill="DCE6F5")
                ws.merge_cells(start_row=r, start_column=12, end_row=r, end_column=16)
                write_cell(r, 17, f"{total_obligations_grand:,.2f}", bold=True, size=9, fill="DCE6F5")
                write_cell(r, 18, f"{total_available_allotment:,.2f}", bold=True, size=9, fill="DCE6F5")
                r += 1

                # ws.freeze_panes = f"A{header_start_row + 2}"

                
                
                
                if original_division_filter == "All":
                    summary_ws = wb.create_sheet("Summary")
                    summary_headers = ["Division / Funding Source / Allotment Class", "Total Allotment", "Total Obligation",
                                        "Ongoing Earmark Total", "Total Unearmarked Balance"]
                    summary_col_widths = [45, 20, 20, 20, 24]
                    for i, w in enumerate(summary_col_widths, start=1):
                        summary_ws.column_dimensions[get_column_letter(i)].width = w

                    CLASS_SORT_ORDER = {"PS": 0, "MOOE": 1, "CO": 2, "Unclassified": 3}

                    sr = 1
                    for c, label in enumerate(summary_headers, start=1):
                        hcell = summary_ws.cell(row=sr, column=c, value=label)
                        hcell.font = Font(size=9, bold=True)
                        hcell.fill = PatternFill("solid", fgColor="DCE6F5")
                        hcell.border = border
                        hcell.alignment = Alignment(horizontal="right" if c > 1 else "left", vertical="center")
                    sr += 1

                    STYLE_MAP = {
                        "division_total": dict(bold=True, fill="EEF2F9", size=9, color="000000"),
                        "fund_row": dict(bold=True, fill="F7F9FC", size=8.5, color="2E3E5C"),
                        "class_row": dict(bold=False, fill=None, size=7.5, color="555555"),
                        "grand_total": dict(bold=True, fill="DCE6F5", size=10, color="000000"),
                        "grand_fund_row": dict(bold=True, fill="F0F4FA", size=9, color="000000"),
                        "grand_class_row": dict(bold=True, fill="EEF2F9", size=9, color="000000"),
                    }
                    
                    def write_summary_row(row_idx, label, vals, indent=0, style="normal"):
                        st = STYLE_MAP.get(style, dict(bold=False, fill=None, size=9, color="000000"))
                        label_cell = summary_ws.cell(row=row_idx, column=1, value=("    " * indent) + label)
                        label_cell.font = Font(size=st["size"], bold=st["bold"], color=st["color"])
                        label_cell.alignment = Alignment(horizontal="left", vertical="center")
                        label_cell.border = border
                        if st["fill"]:
                            label_cell.fill = PatternFill("solid", fgColor=st["fill"])
                        for c, v in enumerate(vals, start=2):
                            vcell = summary_ws.cell(row=row_idx, column=c, value=v)
                            vcell.font = Font(size=st["size"], bold=st["bold"], color=st["color"])
                            vcell.alignment = Alignment(horizontal="right", vertical="center")
                            vcell.border = border
                            if st["fill"]:
                                vcell.fill = PatternFill("solid", fgColor=st["fill"])
                        return row_idx + 1

                    for div in division_order:
                        entry = division_summaries[div]
                        t = entry["total"]
                        sr = write_summary_row(sr, div or "", [f"{t['allotment']:,.2f}", f"{t['obligation']:,.2f}",
                                                                f"{t['earmark']:,.2f}", f"{t['available']:,.2f}"],
                                                indent=0, style="division_total")
                        for fund in entry["fund_order"]:
                            fund_entry = entry["by_fund"][fund]
                            ft = fund_entry["total"]
                            sr = write_summary_row(sr, fund or "N/A", [f"{ft['allotment']:,.2f}", f"{ft['obligation']:,.2f}",
                                                                        f"{ft['earmark']:,.2f}", f"{ft['available']:,.2f}"],
                                                    indent=1, style="fund_row")
                            sorted_classes = sorted(fund_entry["class_order"], key=lambda c: CLASS_SORT_ORDER.get(c, 99))
                            for cls in sorted_classes:
                                cv = fund_entry["by_class"][cls]
                                sr = write_summary_row(sr, cls, [f"{cv['allotment']:,.2f}", f"{cv['obligation']:,.2f}",
                                                                f"{cv['earmark']:,.2f}", f"{cv['available']:,.2f}"],
                                                        indent=2, style="class_row")

                    sr = write_summary_row(sr, "GRAND TOTAL", [f"{total_allotment_amount:,.2f}", f"{total_obligations_grand:,.2f}",
                                                                f"{total_earmark_balance:,.2f}", f"{total_available_allotment:,.2f}"],
                                            indent=0, style="grand_total")
                    for fund in sorted(grand_fund_order):
                        gf_entry = grand_fund_totals[fund]
                        gft = gf_entry["total"]
                        sr = write_summary_row(sr, fund or "N/A", [f"{gft['allotment']:,.2f}", f"{gft['obligation']:,.2f}",
                                                                    f"{gft['earmark']:,.2f}", f"{gft['available']:,.2f}"],
                                                indent=1, style="grand_fund_row")
                        sorted_gf_classes = sorted(gf_entry["class_order"], key=lambda c: CLASS_SORT_ORDER.get(c, 99))
                        for cls in sorted_gf_classes:
                            cv = gf_entry["by_class"][cls]
                            sr = write_summary_row(sr, cls, [f"{cv['allotment']:,.2f}", f"{cv['obligation']:,.2f}",
                                                            f"{cv['earmark']:,.2f}", f"{cv['available']:,.2f}"],
                                                    indent=2, style="grand_class_row")

                    summary_ws.freeze_panes = "A2"
                    
                                # ─── UACS Summary sheet ───
                uacs_ws = wb.create_sheet("UACS Summary")

                for i, w in enumerate([60, 20, 20, 22, 26], start=1):
                    uacs_ws.column_dimensions[get_column_letter(i)].width = w

                def put_uacs_row(row_idx, label, vals, bold=False, fill=None, size=9):
                    cells = [label] + list(vals)
                    for c, v in enumerate(cells, start=1):
                        cell = uacs_ws.cell(row=row_idx, column=c, value=v)
                        cell.font = Font(size=size, bold=bold)
                        cell.border = border
                        cell.alignment = Alignment(horizontal="left" if c == 1 else "right",
                                                   vertical="center", wrap_text=(c == 1))
                        if c > 1 and isinstance(v, (int, float)):
                            cell.number_format = "#,##0.00"
                        if fill:
                            cell.fill = PatternFill("solid", fgColor=fill)
                    return row_idx + 1

                ur = 1
                ur = put_uacs_row(ur, "UACS Code / Description",
                                  ["Total Allotment", "Total Obligation", "Ongoing Earmark Total", "Total Unearmarked Balance"],
                                  bold=True, fill="DCE6F5")

                for code in self.uacs_sorted_by_code(uacs_summaries):
                    u = uacs_summaries[code]
                    t = u["total"]
                    ur = put_uacs_row(ur, self.uacs_label(code, u["description"]),
                                      [t["allotment"], t["obligation"], t["earmark"], t["available"]])

                ur = put_uacs_row(ur, "GRAND TOTAL",
                                  [total_allotment_amount, total_obligations_grand,
                                   total_earmark_balance, total_available_allotment],
                                  bold=True, fill="DCE6F5", size=10)
                uacs_ws.freeze_panes = "A2"
                #PER OBJECT UTILIZATION RATE
                # rate_ws = wb.create_sheet("Per Object Utilization Rate")

                # for i, w in enumerate([70, 20, 22], start=1):
                #     rate_ws.column_dimensions[get_column_letter(i)].width = w

                # def compute_rate(numerator, denominator):
                #     if denominator:
                #         return numerator / denominator * 100
                #     return None

                # def put_rate_row(row_idx, label, rate_values, bold=False, fill=None, size=9):
                #     cells = [label] + list(rate_values)
                #     for c, v in enumerate(cells, start=1):
                #         cell = rate_ws.cell(row=row_idx, column=c, value=v)
                #         cell.font = Font(size=size, bold=bold)
                #         cell.border = border
                #         if c == 1:
                #             cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                #         else:
                #             cell.alignment = Alignment(horizontal="right", vertical="center")
                #             cell.number_format = '0.00"%"'
                #         if fill:
                #             cell.fill = PatternFill("solid", fgColor=fill)
                #     return row_idx + 1

                # rr = 1
                # rr = put_rate_row(rr, "Object of Expenditure (UACS Code / Description)",
                #                   ["Obligation Rate", "Disbursement Rate"],
                #                   bold=True, fill="DCE6F5")
                # # header labels are text, so reset alignment/format for the header row
                # for c in (2, 3):
                #     rate_ws.cell(row=1, column=c).number_format = "General"
                #     rate_ws.cell(row=1, column=c).alignment = Alignment(horizontal="center", vertical="center")

                # overall_rate_allotment = 0.0
                # overall_rate_obligation = 0.0
                # overall_rate_disbursement = 0.0

                # for rate_code in self.uacs_sorted_by_code(uacs_rate_summaries):
                #     rate_entry = uacs_rate_summaries[rate_code]
                #     rate_allotment = rate_entry["allotment"]
                #     rate_obligation = rate_entry["obligation"]
                #     rate_disbursement = rate_entry["disbursement"]

                #     overall_rate_allotment += rate_allotment
                #     overall_rate_obligation += rate_obligation
                #     overall_rate_disbursement += rate_disbursement

                #     rr = put_rate_row(
                #         rr,
                #         self.uacs_label(rate_code, rate_entry["description"]),
                #         [compute_rate(rate_obligation, rate_allotment),
                #          compute_rate(rate_disbursement, rate_obligation)]
                #     )

                # rr = put_rate_row(
                #     rr, "OVERALL",
                #     [compute_rate(overall_rate_obligation, overall_rate_allotment),
                #      compute_rate(overall_rate_disbursement, overall_rate_obligation)],
                #     bold=True, fill="DCE6F5", size=10
                # )
                # rate_ws.freeze_panes = "A2"
                #PER OBJECT UTILIZATION RATE
                    
                # ─── Funding Source Summary sheet ───
                fund_ws = wb.create_sheet("Funding Source Summary")

                for fund_column_number, fund_column_width in enumerate([45, 20, 20, 22, 26], start=1):
                    fund_ws.column_dimensions[get_column_letter(fund_column_number)].width = fund_column_width

                fund_class_sort_order = {"PS": 0, "MOOE": 1, "CO": 2, "Unclassified": 3}

                def put_fund_summary_row(row_index, label_text, amount_values, is_bold=False,
                                         fill_color=None, font_size=9, font_color="000000", indent_level=0):
                    row_cells = [("    " * indent_level) + label_text] + list(amount_values)
                    for column_number, cell_value in enumerate(row_cells, start=1):
                        fund_cell = fund_ws.cell(row=row_index, column=column_number, value=cell_value)
                        fund_cell.font = Font(size=font_size, bold=is_bold, color=font_color)
                        fund_cell.border = border
                        if column_number == 1:
                            fund_cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                        else:
                            fund_cell.alignment = Alignment(horizontal="right", vertical="center")
                        if column_number > 1 and isinstance(cell_value, (int, float)):
                            fund_cell.number_format = "#,##0.00"
                        if fill_color:
                            fund_cell.fill = PatternFill("solid", fgColor=fill_color)
                    return row_index + 1

                fund_summary_row = 1
                fund_summary_row = put_fund_summary_row(
                    fund_summary_row, "Funding Source / Allotment Class",
                    ["Total Allotment", "Total Obligation", "Ongoing Earmark Total", "Total Unearmarked Balance"],
                    is_bold=True, fill_color="DCE6F5"
                )

                for fund_name in sorted(grand_fund_order):
                    fund_entry_data = grand_fund_totals[fund_name]
                    fund_total_data = fund_entry_data["total"]
                    fund_summary_row = put_fund_summary_row(
                        fund_summary_row, fund_name or "N/A",
                        [fund_total_data["allotment"], fund_total_data["obligation"],
                         fund_total_data["earmark"], fund_total_data["available"]],
                        is_bold=True, fill_color="EEF2F9"
                    )

                    sorted_fund_classes = sorted(
                        fund_entry_data["class_order"],
                        key=lambda class_name: fund_class_sort_order.get(class_name, 99)
                    )
                    for class_name in sorted_fund_classes:
                        class_data = fund_entry_data["by_class"][class_name]
                        fund_summary_row = put_fund_summary_row(
                            fund_summary_row, class_name,
                            [class_data["allotment"], class_data["obligation"],
                             class_data["earmark"], class_data["available"]],
                            font_size=8.5, font_color="555555", indent_level=2
                        )

                fund_summary_row = put_fund_summary_row(
                    fund_summary_row, "GRAND TOTAL",
                    [total_allotment_amount, total_obligations_grand,
                     total_earmark_balance, total_available_allotment],
                    is_bold=True, fill_color="DCE6F5", font_size=10
                )
                fund_ws.freeze_panes = "A2"

                proj_ws = wb.create_sheet("Project Summary")
                
                for i, w in enumerate([75, 20, 20, 22, 26], start=1):
                    proj_ws.column_dimensions[get_column_letter(i)].width = w

                def put_proj_row(row_idx, label, vals, bold=False, fill=None, size=9, color="000000", indent=0):
                    cells = [("    " * indent) + label] + list(vals)
                    for c, v in enumerate(cells, start=1):
                        cell = proj_ws.cell(row=row_idx, column=c, value=v)
                        cell.font = Font(size=size, bold=bold, color=color)
                        cell.border = border
                        cell.alignment = Alignment(horizontal="left" if c == 1 else "right",
                                                vertical="center", wrap_text=(c == 1))
                        if c > 1 and isinstance(v, (int, float)):
                            cell.number_format = "#,##0.00"
                        if fill:
                            cell.fill = PatternFill("solid", fgColor=fill)
                    return row_idx + 1

                pr = 1
                pr = put_proj_row(pr, "Funding Source / UACS Code - Project Description",
                                ["Total Allotment", "Total Obligation", "Ongoing Earmark Total", "Total Unearmarked Balance"],
                                bold=True, fill="DCE6F5")
                #with 2 rows with uacs code 
                #for project_name in self.project_description_sorted_by_allotment(project_summaries):
                    # entry = project_summaries[project_name]
                    # t = entry["total"]
                    # pr = put_proj_row(pr, project_name,
                    #                 [t["allotment"], t["obligation"], t["earmark"], t["available"]],
                    #                 bold=True, fill="EEF2F9")
                    # for uacs_text in sorted(entry["uacs_order"]):
                    #     u = entry["by_uacs"][uacs_text]
                    #     pr = put_proj_row(pr, uacs_text,
                    #                     [u["allotment"], u["obligation"], u["earmark"], u["available"]],
                    #                     size=7.5, color="555555", indent=2)
                    
                rows_by_funding_source = {}
                for project_fund_key, project_fund_amounts in project_fund_summaries.items():
                    row_uacs_text, row_project_name, row_fund_name = project_fund_key
                    if row_fund_name not in rows_by_funding_source:
                        rows_by_funding_source[row_fund_name] = []
                    rows_by_funding_source[row_fund_name].append((row_uacs_text, row_project_name, project_fund_amounts))

                for fund_group_name in sorted(rows_by_funding_source.keys()):
                    fund_group_rows = rows_by_funding_source[fund_group_name]
                    fund_group_rows.sort(key=lambda item: (item[0], -item[2]["allotment"], item[1]))

                    fund_group_allotment = 0.0
                    fund_group_obligation = 0.0
                    fund_group_earmark = 0.0
                    fund_group_available = 0.0
                    for group_uacs_text, group_project_name, group_amounts in fund_group_rows:
                        fund_group_allotment += group_amounts["allotment"]
                        fund_group_obligation += group_amounts["obligation"]
                        fund_group_earmark += group_amounts["earmark"]
                        fund_group_available += group_amounts["available"]

                    pr = put_proj_row(pr, fund_group_name,
                                    [fund_group_allotment, fund_group_obligation, fund_group_earmark, fund_group_available],
                                    bold=True, fill="EEF2F9")

                    for group_uacs_text, group_project_name, group_amounts in fund_group_rows:
                        pr = put_proj_row(pr, group_uacs_text + " - " + group_project_name,
                                        [group_amounts["allotment"], group_amounts["obligation"],
                                         group_amounts["earmark"], group_amounts["available"]],
                                        indent=2)

                pr = put_proj_row(pr, "GRAND TOTAL",
                                [total_allotment_amount, total_obligations_grand,
                                total_earmark_balance, total_available_allotment],
                                bold=True, fill="DCE6F5", size=10)
                proj_ws.freeze_panes = "A2"
                
                if original_division_filter == "All":
                    used_sheet_names = {n.lower() for n in wb.sheetnames}

                    def make_sheet_name(div_name):
                        base = div_name.split(" - ", 1)[0].strip() if " - " in div_name else div_name.strip()
                        for ch in '[]:*?/\\':
                            base = base.replace(ch, "-")
                        base = (base or "N-A")[:31]
                        name = base
                        n = 2
                        while name.lower() in used_sheet_names:
                            suffix = f" ({n})"
                            name = base[:31 - len(suffix)] + suffix
                            n += 1
                        used_sheet_names.add(name.lower())
                        return name

                    def put_div_row(sheet, row_idx, label, vals, bold=False, fill=None,
                                    size=9, color="000000", indent=0):
                        cells = [("    " * indent) + label] + list(vals)
                        for c, v in enumerate(cells, start=1):
                            cell = sheet.cell(row=row_idx, column=c, value=v)
                            cell.font = Font(size=size, bold=bold, color=color)
                            cell.border = border
                            cell.alignment = Alignment(horizontal="left" if c == 1 else "right",
                                                       vertical="center", wrap_text=(c == 1))
                            if c > 1 and isinstance(v, (int, float)):
                                cell.number_format = "#,##0.00"
                            if fill:
                                cell.fill = PatternFill("solid", fgColor=fill)
                        return row_idx + 1

                    for div in division_order:
                        div_ws = wb.create_sheet(make_sheet_name(div))
                        for i, w in enumerate([75, 20, 20, 22, 26], start=1):
                            div_ws.column_dimensions[get_column_letter(i)].width = w

                        dr = 1
                        # Header
                        dr = put_div_row(
                            div_ws, dr, "Division / UACS Code - Project Description",
                            ["Total Allotment", "Total Obligation",
                             "Ongoing Earmark Total", "Total Unearmarked Balance"],
                            bold=True, fill="DCE6F5"
                        )

                        div_proj = division_project_summaries.get(div or "N/A", {})
                        rows = []
                        for pname, pentry in div_proj.items():
                            for uacs_text in pentry["uacs_order"]:
                                rows.append((uacs_text, pname, pentry["by_uacs"][uacs_text]))
                        rows.sort(key=lambda item: (item[0], -item[2]["allotment"], item[1]))

                        for uacs_text, pname, u in rows:
                            dr = put_div_row(
                                div_ws, dr, f"{uacs_text} - {pname}",
                                [u["allotment"], u["obligation"], u["earmark"], u["available"]]
                            )

                        # Division total at the BOTTOM
                        dt = division_summaries[div]["total"]
                        dr = put_div_row(
                            div_ws, dr, f"GRAND TOTAL - {div or 'N/A'}",
                            [dt["allotment"], dt["obligation"], dt["earmark"], dt["available"]],
                            bold=True, fill="DCE6F5", size=10
                        )

                        div_ws.freeze_panes = "A2"

            ws.page_setup.orientation = "landscape"
            ws.page_setup.paperSize = ws.PAPERSIZE_A3
            ws.page_setup.fitToWidth = 1
            ws.page_setup.fitToHeight = 0
            ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)

            progress.message("Saving Excel file...", 100)
            wb.save(save_path)
            progress.close()
            messagebox.showinfo("Success", f"Allotment & Earmark report saved to:\n{save_path}")

        except Exception as e:
            if progress:
                progress.close()
            messagebox.showerror("Excel Generation Error", str(e))
        finally:
            if progress:
                progress.close()

    def _build_allotment_table(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=(0, 10))
        
        style = ttk.Style()
        
        style.configure("allotment.Treeview", font=("Calibri", 13),rowheight=45)
        style.configure("allotment.Treeview.Heading", background="#004A77", foreground="white", font=("Calibri", 15, "bold"), padding=(0,5))

        self.tree = ttk.Treeview(frame, columns=self.allotment_tree_columns, show="headings", height=14, style="allotment.Treeview")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="x", expand=True)
        scroll.pack(side="right", fill="y")
        for col in self.allotment_tree_columns:
            self.tree.heading(col, text=col.replace("_", " ").title(), anchor="center")
            width = 0 if col == "date_created" else 250 if col in ["project_description", "remarks"] else 200 if col == "allotment_amount" else 150
            self.tree.column(col, anchor="center", width=width, stretch=col != "date_created")
        if self.audit_column_list:  
            self.tree.column("audit_trail", anchor="center", width=110, stretch=False)
        self.tree.pack(fill="x", pady=(0, 10))
        apply_zebra_style(self.tree, dark_mode=self.dark_mode)
        self.tree.bind("<Double-1>", self.open_edit_allotment_popup)
        self.tree.bind("<ButtonRelease-1>", self.on_allotment_audit_click, add="+")
        #self.tree.bind("<<TreeviewSelect>>", lambda e: (self.reset_footer(), self.load_earmarks(), self.load_obligations()))
        
        self.tree.bind("<<TreeviewSelect>>", self._on_allotment_select)
        self._attach_cell_tooltip(self.tree, ["project_description", "remarks"])
        
        allotments_table_pagination = tk.Frame(parent)
        allotments_table_pagination.pack(fill="x", padx=10, pady=(0,10))
        self.allotments_table_pagination = allotments_table_pagination
        
        allotments_table_pagination.grid_columnconfigure(0, weight=1)
        
        self.allotment_table_record = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(allotments_table_pagination, textvariable=self.allotment_table_record, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        
        right_frame = tk.Frame(allotments_table_pagination)
        right_frame.grid(row=0, column=1, sticky="e")
        
        self.allotment_table_page = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.allotment_table_page, font=("Segoe UI", 10, "bold")).pack(side="left", padx=3)
        
        self.allotment_table_prev = tk.Button(right_frame, text="◀ Previous", command=self.allotment_table_prev_page, bg="#005C99", fg="white", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.allotment_table_prev.pack(side="left", padx=3)
        self.allotment_table_next = tk.Button(right_frame, text="Next ▶", command=self.allotment_table_next_page, bg="#005C99", fg="white", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.allotment_table_next.pack(side="left", padx=3)
        

    def _build_earmark_section(self, parent):
        
        style = ttk.Style()
        
        style.configure("earmark.TLabel", foreground="#000000")
        
        
        ttk.Label(parent, text="EARMARKS TABLE", font=("Helvetica", 13, "bold",), style="earmark.TLabel").pack(anchor="w", pady=(5, 0))

        # Apply style for control frame
        control_frame = ttk.Frame(parent, style="TFrame")  # FIXED: use parent
        control_frame.pack(fill="x", pady=5)

        ttk.Label(control_frame, text="Search", font=self.FILTER_LABEL_FONT).grid(row=0, column=4, padx=5, sticky="e")
        earmark_entry = ctk.CTkEntry(
            control_frame,
            width=400,
            height=25,
            corner_radius=5,
            placeholder_text="🔍 Search by Earmark No., Requisitionist, Particulars, Amount, or Remarks",
            placeholder_text_color="#8a8a8a",
            font=("Segoe UI", 12),
            fg_color="white",
            border_color="black",
            border_width=2,
            text_color="#000000"
        )
        earmark_entry.grid(row=0, column=5, padx=5)
        self.comboboxes["earmark_search"] = earmark_entry

        earmark_entry.bind("<FocusIn>", lambda e: earmark_entry.configure(border_color="#0d3d73", border_width=2))
        earmark_entry.bind("<FocusOut>", lambda e: earmark_entry.configure(border_color="black", border_width=2))
        earmark_entry.bind("<KeyRelease>", lambda e: self.load_earmarks())
                


        if session.user_role not in RESTRICTED_ROLES:
            add_earmark_btn = ctk.CTkButton(
                control_frame,
                text="➕ Add Earmark",
                command=self.open_add_popup,
                fg_color="#1D9E75",
                hover_color="#17805f",
                text_color="white",
                font=("Segoe UI", 12, "bold"),
                corner_radius=5,
                width=130,
                height=28
            )
            add_earmark_btn.grid(row=0, column=7, padx=5, pady=6)

            delete_earmark_btn = ctk.CTkButton(
                control_frame,
                text="🗑️ Delete Selected",
                command=self.delete_selected_earmark,
                fg_color="#dc3545",
                hover_color="#c82333",
                text_color="white",
                font=("Segoe UI", 12, "bold"),
                corner_radius=5,
                width=140,
                height=28
            )
            delete_earmark_btn.grid(row=0, column=8, padx=5, pady=6)
            
            
        # Earmark Table
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=(5, 10))
        
        style = ttk.Style()
        
        style.configure("earmark.Treeview", font=("Calibri", 13), rowheight=33)
        style.configure("earmark.Treeview.Heading", background="#004A77", foreground="white", font=("Calibri", 15, "bold"), padding=(0,5))

        self.earmark_tree = ttk.Treeview(frame, columns=self.earmark_tree_columns, show="headings", height=TABLE_HEIGHT, style="earmark.Treeview")        
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.earmark_tree.yview)
        self.earmark_tree.configure(yscrollcommand=scroll.set)
        self.earmark_tree.pack(side="left", fill="x", expand=True)
        scroll.pack(side="right", fill="y")
        for col in self.earmark_tree_columns:
            self.earmark_tree.heading(col, text=col.replace("_", " ").title(), anchor="center")
            width = 120 if col == "date_created" else 150
            self.earmark_tree.column(col, anchor="center", width=width)
        if self.audit_column_list:
            self.earmark_tree.column("audit_trail", anchor="center", width=110, stretch=False)
            
        self.earmark_tree.pack(fill="x", pady=(5, 10))
        apply_zebra_style(self.earmark_tree, dark_mode=self.dark_mode)
        self.earmark_tree.bind("<Double-1>", self.open_edit_popup)
        self.earmark_tree.bind("<ButtonRelease-1>", self.on_earmark_audit_click, add="+")
        self.earmark_tree.bind("<<TreeviewSelect>>", self._on_earmark_select)
        self._attach_cell_tooltip(self.earmark_tree, ["particulars", "requisitionist", "remarks"])
        
        
        earmark_table_pagination = tk.Frame(parent)
        earmark_table_pagination.pack(fill="x", padx=10, pady=(0,10))
        
        earmark_table_pagination.grid_columnconfigure(0, weight=1)
        
        self.earmark_table_record = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(earmark_table_pagination, textvariable=self.earmark_table_record, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        
        right_frame = tk.Frame(earmark_table_pagination)
        right_frame.grid(row=0, column=1, sticky="e")
        
        self.earmark_table_page = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.earmark_table_page, font=("Segoe UI", 10, "bold")).pack(side="left", padx=3)
        
        self.earmark_table_prev = tk.Button(right_frame, text="◀ Previous", command=self.earmark_table_prev_page, bg="#005C99", fg="white", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.earmark_table_prev.pack(side="left", padx=3)
        self.earmark_table_next = tk.Button(right_frame, text="Next ▶", command=self.earmark_table_next_page, bg="#005C99", fg="white", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.earmark_table_next.pack(side="left", padx=3)
        


        # ─────────── OBLIGATIONS ───────────
        style = ttk.Style()
        
        style.configure("obligations.TLabel", foreground="#000000")
        
        ttk.Label(parent, text="OBLIGATIONS TABLE", font=("Helvetica", 13, "bold"), style="obligations.TLabel").pack(anchor="w", pady=(5, 0))

        obl_control_frame = ttk.Frame(parent, style="TFrame")
        obl_control_frame.pack(fill="x", pady=5)

        self.VISIBLE_COLUMNS = [col for col in OBLIGATION_COLUMNS if col != "id"]
        
        ttk.Label(obl_control_frame, text="Search", font=self.FILTER_LABEL_FONT).grid(row=0, column=0, padx=5, sticky="e")
        obligation_entry = ctk.CTkEntry(
            obl_control_frame,
            width=415,
            height=25,
            corner_radius=5,
            placeholder_text="🔍 Search by EN No., ORS/BURS No., Payee, Particulars, Amount, or Remarks.",
            placeholder_text_color="#8a8a8a",
            font=("Segoe UI", 12),
            fg_color="white",
            border_color="black",
            border_width=2,
            text_color="#000000"
        )
        obligation_entry.grid(row=0, column=1, padx=5)
        self.comboboxes["obligation_search"] = obligation_entry

        obligation_entry.bind("<FocusIn>", lambda e: obligation_entry.configure(border_color="#0d3d73", border_width=2))
        obligation_entry.bind("<FocusOut>", lambda e: obligation_entry.configure(border_color="black", border_width=2))
        obligation_entry.bind("<KeyRelease>", lambda e: self._debounced_load_obligations())

        if self._is_client_view():
            show_all_obligations_btn = ctk.CTkButton(
                obl_control_frame,
                text="📋 Show All Obligations",
                command=self.show_all_obligations,
                fg_color="#7F8C8D",
                hover_color="#6C7A7B",
                text_color="white",
                font=("Segoe UI", 12, "bold"),
                corner_radius=5,
                width=170,
                height=28
            )
            show_all_obligations_btn.grid(row=0, column=2, padx=5, pady=6)
        
        if session.user_role not in RESTRICTED_ROLES and session.user_role != "Budget Staff":
            add_obligation_btn = ctk.CTkButton(
                obl_control_frame,
                text="➕ Add Obligation",
                command=self.open_add_obligation,
                fg_color="#1D9E75",
                hover_color="#17805f",
                text_color="white",
                font=("Segoe UI", 12, "bold"),
                corner_radius=5,
                width=140,
                height=28
            )
            add_obligation_btn.grid(row=0, column=3, padx=10, pady=6)

            delete_obligation_btn = ctk.CTkButton(
                obl_control_frame,
                text="🗑️ Delete Selected",
                command=self.delete_selected_obligation,
                fg_color="#dc3545",
                hover_color="#c82333",
                text_color="white",
                font=("Segoe UI", 12, "bold"),
                corner_radius=5,
                width=140,
                height=28
            )
            delete_obligation_btn.grid(row=0, column=4, padx=5, pady=6)
    
        
        # Tree
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=(5, 10))
        
        style = ttk.Style()
        
        style.configure("obligations.Treeview", font=("Calibri", 13), rowheight=33)
        style.configure("obligations.Treeview.Heading", background="#004A77", foreground="white", font=("Calibri", 15, "bold"), padding=(0,5))
        

        self.obligation_tree_columns = self.VISIBLE_COLUMNS + self.audit_column_list
        self.obligation_tree = ttk.Treeview(frame, columns=self.obligation_tree_columns, show="headings", height=TABLE_HEIGHT, style="obligations.Treeview")        
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.obligation_tree.yview)
        self.obligation_tree.configure(yscrollcommand=scroll.set)
        self.obligation_tree.pack(side="left", fill="x", expand=True)
        scroll.pack(side="right", fill="y")

        for col in self.obligation_tree_columns:
            heading_text = col.replace("_", " ").title()
            if col == "en_no":
                heading_text = "Earmark No"
            elif col == "ors_burs_no":
                heading_text = "ORS/BURS No"    

            self.obligation_tree.heading(col, text=heading_text, anchor="center")
            self.obligation_tree.column(col, anchor="center", width=150)
        if self.audit_column_list:
            self.obligation_tree.column("audit_trail", anchor="center", width=110, stretch=False)

        apply_zebra_style(self.obligation_tree, dark_mode=self.dark_mode)
        self.obligation_tree.bind("<Double-1>", self._on_obligation_double_click)
        self.obligation_tree.bind("<ButtonRelease-1>", self.on_obligation_audit_click, add="+")
        self._attach_cell_tooltip(self.obligation_tree, ["particulars", "payee"])


        # ─────────── ALLOTMENT FOOTER (always shown) ───────────
        footer_frame = ttk.Frame(self, style="Footer.TFrame")
        footer_frame.pack(side="bottom", fill="x", pady=(5, 0))
        
        
        obligation_table_pagination = tk.Frame(parent)
        obligation_table_pagination.pack(fill="x", padx=10, pady=(0,10))
        
        obligation_table_pagination.grid_columnconfigure(0, weight=1)
        
        self.obligation_table_record = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(obligation_table_pagination, textvariable=self.obligation_table_record, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        
        right_frame = tk.Frame(obligation_table_pagination)
        right_frame.grid(row=0, column=1, sticky="e")
        
        self.obligation_table_page = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.obligation_table_page, font=("Segoe UI", 10, "bold")).pack(side="left", padx=3)
        
        self.obligation_table_prev = tk.Button(right_frame, text="◀ Previous", command=self.obligation_table_prev_page, bg="#005C99", fg="white", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.obligation_table_prev.pack(side="left", padx=3)
        self.obligation_table_next = tk.Button(right_frame, text="Next ▶", command=self.obligation_table_next_page, bg="#005C99", fg="white", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.obligation_table_next.pack(side="left", padx=3)

    def _build_footer(self):
        def add_row(label, var, col):
            tk.Label(
                self.footer_frame,
                text=label,
                bg="#2E3B4E",
                fg="white",
                font=("Segoe UI", 10, "bold")
            ).grid(row=0, column=col*2, padx=(10, 2), sticky="e")

            tk.Label(
                self.footer_frame,
                textvariable=var,
                bg="#2E3B4E",
                fg="white",
                font=("Segoe UI", 10, "bold")
            ).grid(row=0, column=col*2+1, padx=(0, 15), sticky="w")

        # Initialize footer variables
        self.alloc_amount_var    = tk.StringVar(value=self.format_currency(0))
        self.total_obl_var       = tk.StringVar(value=self.format_currency(0))
        self.sum_earmark_bal_var = tk.StringVar(value=self.format_currency(0))
        self.free_balance_var    = tk.StringVar(value=self.format_currency(0))
        self.remaining_var       = tk.StringVar(value=self.format_currency(0))

        # Add rows to footer
        add_row("💰 Allotment Amt:",     self.alloc_amount_var,    0)
        add_row("📑 Total Obligations:",    self.total_obl_var,       1)
        add_row("📊 Total Earmarks Balances:", self.sum_earmark_bal_var, 2)
        add_row("🔻 Selected Earmark Bal:",      self.remaining_var,       3)
        add_row("🏦 Available Allotment:",  self.free_balance_var,    4)


    # ─── DATA LOADERS ───────────────────────────────────
    def load_filter_values(self):
        cursor = self.connection.cursor()

        for field in self.filters:
            # Skip free-text entries; no dropdown needed
            if field in ["project_description", "uacs_combined"]:
                continue

            if field == "year":
                cursor.execute("SELECT DISTINCT YEAR(date_created) FROM dbo.allotments ORDER BY 1 DESC")
                values = [str(row[0]) for row in cursor.fetchall() if row[0]]
            else:
                cursor.execute(f"SELECT DISTINCT {field} FROM dbo.allotments ORDER BY {field}")
                values = ["All"] + [row[0] for row in cursor.fetchall() if row[0]]

            cb = self.comboboxes.get(field)
            if cb:
                cb["values"] = values

    def _on_filter_change(self):
        # Reload data
        self.load_allotments()

        # Reset footer values to zero
        self.alloc_amount_var.set(self.format_currency(0))
        self.total_obl_var.set(self.format_currency(0))
        self.sum_earmark_bal_var.set(self.format_currency(0))
        self.free_balance_var.set(self.format_currency(0))
        self.remaining_var.set(self.format_currency(0))

    # def load_allotments(self):
    #     self.tree.delete(*self.tree.get_children())
    #     cursor = self.connection.cursor()
    #     query = "SELECT id, " + ", ".join(ALLOTMENT_COLUMNS) + " FROM dbo.allotments"
    #     conditions, params = [], []

    #     # Apply filters
    #     for col, var in self.filters.items():
    #         val = var.get().strip()

    #         if not val or val == "All":
    #             continue  # skip empty or "All"

    #         # Year filter (combobox)
    #         if col == "year":
    #             conditions.append("YEAR(date_created) = ?")
    #             params.append(val)

    #         # Project Description (text entry, use LIKE)
    #         elif col == "project_description":
    #             conditions.append("project_description LIKE ?")
    #             params.append(f"%{val}%")

    #         # UACS combined (text entry, match code or description)
    #         elif col == "uacs_combined":
    #             conditions.append("(uacs_code LIKE ? OR uacs_description LIKE ?)")
    #             val_like = f"%{val}%"
    #             params.extend([val_like, val_like])

    #         # Other combobox filters
    #         else:
    #             conditions.append(f"{col} = ?")
    #             params.append(val)

    #     # Add WHERE clause if filters exist
    #     if conditions:
    #         query += " WHERE " + " AND ".join(conditions)

    #     try:
    #         cursor.execute(query, params)
    #         rows = cursor.fetchall()
    #         for i, row in enumerate(rows):
    #             row = list(row)

    #             # Format the allotment_amount column
    #             if "allotment_amount" in ALLOTMENT_COLUMNS:
    #                 amt_idx = ALLOTMENT_COLUMNS.index("allotment_amount") + 1  # +1 since row[0] is id
    #                 try:
    #                     row[amt_idx] = f"₱{float(row[amt_idx]):,.2f}" if row[amt_idx] is not None else "₱0.00"
    #                 except (TypeError, ValueError):
    #                     row[amt_idx] = "₱0.00"

    #             tag = "evenrow" if i % 2 == 0 else "oddrow"
    #             # Insert row skipping the 'id' column
    #             self.tree.insert("", "end", values=row[1:], tags=(tag,), iid=str(row[0]))

    #     except Exception as e:
    #         messagebox.showerror("Database Error", f"An error occurred while loading allotments:\n\n{e}")
    
    def load_allotments(self):
        self.tree.delete(*self.tree.get_children())

        cursor = self.connection.cursor()

        query = "SELECT id, " + ", ".join(ALLOTMENT_COLUMNS) + " FROM dbo.allotments"
        conditions, params = [], []
        
        for col, var in self.filters.items():
            if col == "project_description":
                val = self.comboboxes["project_description"].get().strip()
            else:
                val = var.get().strip()

            if not val or val.lower() == "all":
                continue

            if col == "year":
                conditions.append("YEAR(date_created) = ?")
                params.append(val)
            elif col == "project_description":
                if val == getattr(self, "search_placeholder", None):
                    continue
                val_like = f"%{val}%"
                conditions.append("(project_description LIKE ? OR uacs_code LIKE ? OR uacs_description LIKE ?)")
                params.extend([val_like, val_like, val_like])
            elif col == "uacs_combined":
                continue
            else:
                conditions.append(f"{col} = ?")
                params.append(val)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        try:

            count_query = "SELECT COUNT(*)  FROM dbo.allotments"
            
            if conditions:
                count_query += " WHERE " + " AND ".join(conditions)
                
            cursor.execute(count_query, params) 
            self.allotment_total_records = cursor.fetchone()[0]

            page_size = self.allotment_page_size
            total_pages = max(1, (self.allotment_total_records + page_size - 1) // page_size)
            self.allotment_current_page = min(max(getattr(self, 'allotment_current_page', 0), 0), total_pages - 1)
            offset = self.allotment_current_page * page_size

            query_page = query + " ORDER BY allotment_amount DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
            cursor.execute(query_page, params + [offset, page_size])
            rows = cursor.fetchall()


            items_to_insert = []
            for i, row in enumerate(rows):
                row = list(row)

                if "allotment_amount" in ALLOTMENT_COLUMNS:
                    amt_idx = ALLOTMENT_COLUMNS.index("allotment_amount") + 1
                    try:
                        row[amt_idx] = f"₱{float(row[amt_idx]):,.2f}" if row[amt_idx] is not None else "₱0.00"
                    except (TypeError, ValueError):
                        row[amt_idx] = "₱0.00"
                tag = "evenrow" if i % 2 == 0 else "oddrow"
                items_to_insert.append((str(row[0]), list(row[1:]) + self.audit_cell_values, tag))

            self.tree.delete(*self.tree.get_children())
            for iid, values, tag in items_to_insert:
                self.tree.insert("", "end", iid=iid, values=values, tags=(tag,))

            start_record = offset + 1 if self.allotment_total_records > 0 else 0
            end_record = offset + len(rows)
            self.allotment_table_record.set(f"Showing {start_record}-{end_record} of {self.allotment_total_records}")
            self.allotment_table_page.set(f"Page {self.allotment_current_page + 1} of {total_pages}")

        except Exception as e:
            messagebox.showerror("Database Error", f"An error occurred while loading allotments:\n\n{e}")
        finally:
            cursor.close()


    def allotment_table_prev_page(self):
        if self.allotment_current_page > 0:
            self.allotment_current_page -= 1
            self.load_allotments()


    def allotment_table_next_page(self):
        page_size = self.allotment_page_size
        total_pages = max(1, (self.allotment_total_records + page_size - 1) // page_size)
        if self.allotment_current_page < total_pages - 1:
            self.allotment_current_page += 1
            self.load_allotments()
            
    # def load_earmarks(self):
    #     try:
    #         self.earmark_tree.delete(*self.earmark_tree.get_children())

    #         selected = self.tree.selection()
    #         if not selected:
    #             print("No allotment selected.")
    #             return
    #         allotment_id = selected[0]

    #         cursor = self.connection.cursor()
    #         conditions = ["allotment_id = ?"]
    #         params = [allotment_id]

    #         keyword = self.filter_value.get().strip()
    #         selected_column = self.selected_filter_col.get().lower().replace(" ", "_")
    #         if keyword and selected_column:
    #             conditions.append(f"{selected_column} LIKE ?")
    #             params.append(f"%{keyword}%")

    #         query = f"""
    #             SELECT id, {', '.join(EARMARK_FIELDS)}
    #             FROM dbo.earmarks
    #             WHERE {' AND '.join(conditions)}
    #             ORDER BY earmark_no DESC
    #         """
    #         cursor.execute(query, params)
    #         rows = cursor.fetchall()

    #         self.earmark_data = {}  # reset only when we actually load new data

    #         for i, row in enumerate(rows):
    #             row = list(row)

    #             # Format date
    #             if isinstance(row[1], datetime):
    #                 row[1] = row[1].strftime("%Y-%m-%d")

    #             # Format amount if exists
    #             if "amount" in EARMARK_FIELDS:
    #                 amt_idx = EARMARK_FIELDS.index("amount") + 1  # +1 since row[0] is id
    #                 try:
    #                     row[amt_idx] = f"₱{float(row[amt_idx]):,.2f}" if row[amt_idx] is not None else "₱0.00"
    #                 except (TypeError, ValueError):
    #                     row[amt_idx] = "₱0.00"

    #             tag = "evenrow" if i % 2 == 0 else "oddrow"
    #             self.earmark_tree.insert("", "end", values=row[1:], tags=(tag,), iid=str(row[0]))

    #             self.earmark_data[str(row[0])] = {
    #                 "allotment_id": allotment_id,
    #                 "earmark_no": row[EARMARK_FIELDS.index("earmark_no") + 1],
    #                 "amount": row[amt_idx] if "amount" in EARMARK_FIELDS else 0,
    #                 "date_created": row[1]
    #             }

    #     except Exception as e:
    #         messagebox.showerror("Load Earmarks Error", str(e))

    #     # Replace this at the end of load_earmarks():
    #     self.update_allotment_footer()
        
        
    def load_earmarks(self):
        self.earmark_tree.delete(*self.earmark_tree.get_children())

        selected = self.tree.selection()
        if not selected:
            print("No allotment selected.")
            return
        allotment_id = selected[0]

        cursor = self.connection.cursor()
        conditions = ["allotment_id = ?"]
        params = [allotment_id]


        keyword = self.comboboxes["earmark_search"].get().strip()
        if keyword:
            keyword_like = f"%{keyword}%"
            conditions.append("""(
                earmark_no LIKE ? OR
                requisitionist LIKE ? OR
                particulars LIKE ? OR
                CAST(amount AS VARCHAR) LIKE ? OR
                remarks LIKE ?
            )""")
            params.extend([keyword_like] * 5)

        
        query_base = "SELECT id, " + ", ".join(EARMARK_FIELDS) + " FROM dbo.earmarks"
        if conditions:
            query_base += " WHERE " + " AND ".join(conditions)

        try:
            count_query = "SELECT COUNT(*) FROM dbo.earmarks"
            if conditions:
                count_query += " WHERE " + " AND ".join(conditions)
            cursor.execute(count_query, params)
            self.earmark_total_records = cursor.fetchone()[0]

            page_size = 7
            total_pages = max(1, (self.earmark_total_records + page_size - 1) // page_size)

            if not hasattr(self, 'earmark_current_page'):
                self.earmark_current_page = 0
            if self.earmark_current_page >= total_pages:
                self.earmark_current_page = total_pages - 1
            if self.earmark_current_page < 0:
                self.earmark_current_page = 0

            offset = self.earmark_current_page * page_size
            query_page = query_base + " ORDER BY earmark_no DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
            cursor.execute(query_page, params + [offset, page_size])
            rows = cursor.fetchall()

            self.earmark_data = {}

            rows_to_insert = []
            for i, row in enumerate(rows):
                row = list(row)

                if isinstance(row[1], datetime):
                    row[1] = row[1].strftime("%Y-%m-%d")

                if "amount" in EARMARK_FIELDS:
                    amt_idx = EARMARK_FIELDS.index("amount") + 1
                    try:
                        row[amt_idx] = f"₱{float(row[amt_idx]):,.2f}" if row[amt_idx] is not None else "₱0.00"
                    except (TypeError, ValueError):
                        row[amt_idx] = "₱0.00"

                tag = "evenrow" if i % 2 == 0 else "oddrow"
                rows_to_insert.append((str(row[0]), list(row[1:]) + self.audit_cell_values, tag))

                self.earmark_data[str(row[0])] = {
                    "allotment_id": allotment_id,
                    "earmark_no": row[EARMARK_FIELDS.index("earmark_no") + 1],
                    "amount": row[amt_idx] if "amount" in EARMARK_FIELDS else 0,
                    "date_created": row[1]
                }

            self.earmark_tree.delete(*self.earmark_tree.get_children())
            for iid, values, tag in rows_to_insert:
                self.earmark_tree.insert("", "end", iid=iid, values=values, tags=(tag,))

            start_record = offset + 1 if self.earmark_total_records > 0 else 0
            end_record = offset + len(rows)
            earmark_record_label = f"Showing {start_record}-{end_record} of {self.earmark_total_records}"
            earmark_page_label = f"Page {self.earmark_current_page + 1} of {total_pages}"
            if hasattr(self, 'earmark_table_record'):
                self.earmark_table_record.set(earmark_record_label)
            if hasattr(self, 'earmark_table_page'):
                self.earmark_table_page.set(earmark_page_label)

            self.update_allotment_footer()

            # Cache the results for this allotment
            self._cache_dependents(allotment_id, {
                "earmarks_rows": rows_to_insert,
                "earmark_data": self.earmark_data,
                "earmark_total_records": self.earmark_total_records,
                "earmark_record_label": earmark_record_label,
                "earmark_page_label": earmark_page_label,
            })

        except Exception as e:
            messagebox.showerror("Load Earmarks Error", str(e))

        finally:
            cursor.close()


    def earmark_table_prev_page(self):
        if self.earmark_current_page > 0:
            self.earmark_current_page -= 1
            self.load_earmarks()


    def earmark_table_next_page(self):
        page_size = 7
        total_pages = max(1, (self.earmark_total_records + page_size - 1) // page_size)
        if self.earmark_current_page < total_pages - 1:
            self.earmark_current_page += 1
            self.load_earmarks()



    from decimal import Decimal

    # def load_obligations(self):
    #     try:
    #         self.obligation_tree.delete(*self.obligation_tree.get_children())
    #         selected = self.tree.selection()
    #         if not selected:
    #             return

    #         allotment_id = selected[0]
    #         cursor = self.connection.cursor()

    #         conditions = ["allotment_id = ?"]
    #         params = [allotment_id]

    #         keyword = self.obl_filter_value.get().strip()
    #         selected_column = self.obl_selected_filter_col.get().lower().replace(" ", "_")
    #         if keyword and selected_column:
    #             conditions.append(f"{selected_column} LIKE ?")
    #             params.append(f"%{keyword}%")

    #         query = f"""
    #             SELECT {', '.join(OBLIGATION_COLUMNS)}
    #             FROM dbo.obligations
    #             WHERE {' AND '.join(conditions)}
    #             ORDER BY date_created DESC
    #         """

    #         cursor.execute(query, params)
    #         rows = cursor.fetchall()

    #         for index, row in enumerate(rows):
    #             row_data = dict(zip(OBLIGATION_COLUMNS, row))

    #             # Format date
    #             if "date_created" in row_data and isinstance(row_data["date_created"], (datetime, date)):
    #                 row_data["date_created"] = row_data["date_created"].strftime("%Y-%m-%d")

    #             # Format amount (handle Decimal as well)
    #             if "amount" in row_data:
    #                 try:
    #                     row_data["amount"] = f"₱{float(row_data['amount']):,.2f}"
    #                 except (TypeError, ValueError):
    #                     row_data["amount"] = "₱0.00"

    #             # Prepare values
    #             visible_values = [row_data.get(col, "") for col in self.VISIBLE_COLUMNS]
    #             tag = "evenrow" if index % 2 == 0 else "oddrow"
    #             self.obligation_tree.insert("", "end", iid=row_data["id"], values=visible_values, tags=(tag,))

    #     except Exception as e:
    #         messagebox.showerror("Load Obligations Error", str(e))
    
    def show_all_obligations(self):
        selected_earmarks = self.earmark_tree.selection()
        if selected_earmarks:
            self.earmark_tree.selection_remove(selected_earmarks)
        self.obligation_current_page = 0
        self.load_obligations()
        self.reset_footer()

    def _debounced_load_obligations(self, event=None):
        if hasattr(self, "_obl_search_after_id"):
            self.after_cancel(self._obl_search_after_id)
        self._obl_search_after_id = self.after(300, self.load_obligations)

    def _on_allotment_select(self, event=None):
        self.reset_footer()
        if self._is_client_view():
            self.update_allotment_footer()
            return
        if hasattr(self, "_allotment_select_after_id"):
            self.after_cancel(self._allotment_select_after_id)
        self._allotment_select_after_id = self.after(150, self._load_allotment_dependents)

    # ─── Loading Indicator ──────────────────────────────────────
    def _show_loading(self, message="Loading earmarks and obligations..."):
        """Show a loading indicator overlay on the main content area."""
        if self._loading_frame is not None:
            self._hide_loading()

        # Match UI colors for consistency
        bg_color = "#f0f4fc" if not self.dark_mode else "#2b3e50"
        fg_color = "#185FA5" if not self.dark_mode else "#f0f4fc"

        self._loading_frame = tk.Frame(self, bg=bg_color)
        self._loading_frame.place(relx=0.5, rely=0.5, anchor="center", width=320, height=70)

        self._loading_label = tk.Label(
            self._loading_frame,
            text=message,
            font=("Segoe UI", 12, "bold"),
            bg=bg_color,
            fg=fg_color,
            highlightthickness=1,
            highlightbackground="#185FA5",
            padx=12,
            pady=8
        )
        self._loading_label.pack(fill="both", expand=True)

        # Start the animated dots
        self._loading_dots = 0
        self._update_loading_dots()

    def _update_loading_dots(self):
        """Animate the loading message with dots."""
        if self._loading_label is None:
            return
        self._loading_dots = (self._loading_dots + 1) % 4
        dots = "." * self._loading_dots
        # Use the base message stored on the label
        base_text = self._loading_label.cget("text")
        # Strip any existing dots from the end
        base_text = base_text.rstrip(".")
        self._loading_label.config(text=base_text + dots)
        self._loading_job = self.after(500, self._update_loading_dots)

    def _hide_loading(self):
        """Hide the loading indicator."""
        if self._loading_job is not None:
            self.after_cancel(self._loading_job)
            self._loading_job = None
        if self._loading_label is not None:
            self._loading_label.destroy()
            self._loading_label = None
        if self._loading_frame is not None:
            self._loading_frame.destroy()
            self._loading_frame = None

    def _load_allotment_dependents(self):
        selected = self.tree.selection()
        if not selected:
            return
        allotment_id = selected[0]

        # Check cache first
        cached = self._dependents_cache.get(allotment_id, {})
        if "earmarks_rows" in cached and "obligations_rows" in cached:
            self._populate_from_cache(cached)
            return

        # Show loading indicator immediately
        if self._is_client_view():
            self._show_loading("Loading earmarks and obligations...")

        self.earmark_current_page = 0
        self.obligation_current_page = 0

        # Use after(0) to let the loading indicator render before blocking operations
        self.after(0, self._do_load_dependents)

    def _do_load_dependents(self):
        """Actually load the earmarks and obligations (called after UI renders loading)."""
        try:
            self.load_earmarks()
            self.load_obligations()
        finally:
            self._hide_loading()

    def _populate_from_cache(self, cached):
        """Populate earmarks, obligations trees and footer from cached data."""
        # Populate earmarks tree
        self.earmark_tree.delete(*self.earmark_tree.get_children())
        for iid, values, tag in cached.get("earmarks_rows", []):
            self.earmark_tree.insert("", "end", iid=iid, values=values, tags=(tag,))
        self.earmark_data = cached.get("earmark_data", {})
        self.earmark_total_records = cached.get("earmark_total_records", 0)
        self.earmark_current_page = 0
        if hasattr(self, 'earmark_table_record'):
            self.earmark_table_record.set(cached.get("earmark_record_label", "Showing 0-0 of 0"))
        if hasattr(self, 'earmark_table_page'):
            self.earmark_table_page.set(cached.get("earmark_page_label", "Page 1 of 1"))

        # Populate obligations tree
        self.obligation_earmark_filter = None
        self.obligation_tree.delete(*self.obligation_tree.get_children())
        for iid, values, tag in cached.get("obligations_rows", []):
            self.obligation_tree.insert("", "end", iid=iid, values=values, tags=(tag,))
        self.obligation_total_records = cached.get("obligation_total_records", 0)
        self.obligation_current_page = 0
        self.obligation_table_record.set(cached.get("obligation_record_label", "Showing 0-0 of 0"))
        self.obligation_table_page.set(cached.get("obligation_page_label", "Page 1 of 1"))

        # Restore footer
        footer = cached.get("footer", {})
        self.alloc_amount_var.set(footer.get("alloc_amount", self.format_currency(0)))
        self.total_obl_var.set(footer.get("total_obl", self.format_currency(0)))
        self.sum_earmark_bal_var.set(footer.get("sum_earmark_bal", self.format_currency(0)))
        self.free_balance_var.set(footer.get("free_balance", self.format_currency(0)))
     
    def load_obligations(self, earmark_no=None):
        self.obligation_earmark_filter = earmark_no
        cursor = None
        try:
            self.obligation_tree.delete(*self.obligation_tree.get_children())
            selected = self.tree.selection()
            if not selected:
                return

            allotment_id = selected[0]
            cursor = self.connection.cursor()

            # --- Base filter condition ---
            conditions = ["allotment_id = ?"]
            params = [allotment_id]

            
            if earmark_no is not None:
                conditions.append("en_no = ?")
                params.append(earmark_no)

            # Combined dynamic search
            keyword = self.comboboxes["obligation_search"].get().strip()
            if keyword and earmark_no is None:
                keyword_like = f"%{keyword}%"
                conditions.append("""(
                    en_no LIKE ? OR
                    ors_burs_no LIKE ? OR
                    payee LIKE ? OR
                    particulars LIKE ? OR
                    CAST(amount AS VARCHAR) LIKE ? OR
                    remarks LIKE ?
                )""")
                params.extend([keyword_like] * 6)
            

            # --- Base query ---
            query_base = f"SELECT {', '.join(OBLIGATION_COLUMNS)} FROM dbo.obligations"
            if conditions:
                query_base += " WHERE " + " AND ".join(conditions)

            count_query = "SELECT COUNT(*) FROM dbo.obligations"
            if conditions:
                count_query += " WHERE " + " AND ".join(conditions)
            cursor.execute(count_query, params)
            self.obligation_total_records = cursor.fetchone()[0]

            # --- Pagination setup ---
            page_size = 7
            total_pages = max(1, (self.obligation_total_records + page_size - 1) // page_size)
            if not hasattr(self, 'obligation_current_page'):
                self.obligation_current_page = 0

            # Clamp current page
            self.obligation_current_page = max(0, min(self.obligation_current_page, total_pages - 1))
            offset = self.obligation_current_page * page_size

            sort_direction = "DESC"
            if earmark_no is not None:
                sort_direction = "ASC"
            query_page = query_base + f" ORDER BY date_created {sort_direction} OFFSET {offset} ROWS FETCH NEXT {page_size} ROWS ONLY"
            cursor.execute(query_page, params)
            rows = cursor.fetchall()

            # Build all rows in memory first
            rows_to_insert = []
            for index, row in enumerate(rows):
                row_data = dict(zip(OBLIGATION_COLUMNS, row))

                # Format date using original logic
                if "date_created" in row_data and isinstance(row_data["date_created"], (datetime, date)):
                    row_data["date_created"] = row_data["date_created"].strftime("%Y-%m-%d")

                # Format amount using original logic
                if "amount" in row_data:
                    try:
                        row_data["amount"] = f"₱{float(row_data['amount']):,.2f}" if row_data["amount"] is not None else "₱0.00"
                    except (TypeError, ValueError):
                        row_data["amount"] = "₱0.00"

                visible_values = [row_data.get(col, "") for col in self.VISIBLE_COLUMNS] + self.audit_cell_values
                tag = "evenrow" if index % 2 == 0 else "oddrow"
                rows_to_insert.append((row_data["id"], visible_values, tag))

            self.obligation_tree.delete(*self.obligation_tree.get_children())
            for iid, values, tag in rows_to_insert:
                self.obligation_tree.insert("", "end", iid=iid, values=values, tags=(tag,))

            # --- Update pagination labels ---
            start_record = offset + 1 if self.obligation_total_records > 0 else 0
            end_record = offset + len(rows)
            obligation_record_label = f"Showing {start_record}-{end_record} of {self.obligation_total_records}"
            obligation_page_label = f"Page {self.obligation_current_page + 1} of {total_pages}"
            self.obligation_table_record.set(obligation_record_label)
            self.obligation_table_page.set(obligation_page_label)

            # Cache the results for this allotment
            if earmark_no is None:
                self._cache_dependents(allotment_id, {
                    "obligations_rows": rows_to_insert,
                    "obligation_total_records": self.obligation_total_records,
                    "obligation_record_label": obligation_record_label,
                    "obligation_page_label": obligation_page_label,
                })

        except Exception as e:
            messagebox.showerror("Load Obligations Error", str(e))
        finally:
            if cursor:
                cursor.close()

    def obligation_table_prev_page(self):
        if getattr(self, 'obligation_current_page', 0) > 0:
            self.obligation_current_page -= 1
            self.load_obligations(getattr(self, "obligation_earmark_filter", None))


    def obligation_table_next_page(self):
        page_size = 7
        total_pages = max(1, (getattr(self, 'obligation_total_records', 0) + page_size - 1) // page_size)
        if getattr(self, 'obligation_current_page', 0) < total_pages - 1:
            self.obligation_current_page += 1
            self.load_obligations(getattr(self, "obligation_earmark_filter", None))

    def _cache_dependents(self, allotment_id, data):
        allotment_id = str(allotment_id)
        if allotment_id not in self._dependents_cache:
            self._dependents_cache[allotment_id] = {}

        self._dependents_cache[allotment_id].update(data)

        if "footer" not in self._dependents_cache[allotment_id]:
            pass

        if len(self._dependents_cache) > self._cache_max_size:
            oldest_key = next(iter(self._dependents_cache))
            del self._dependents_cache[oldest_key]

    def format_currency(self, value):
        try:
            return f"₱{float(value):,.2f}"
        except (TypeError, ValueError):
            return "₱0.00"


    def _is_audit_column_clicked(self, tree, event, tree_columns):
        if not self.audit_column_list:
            return False
        return tree.identify_column(event.x) == f"#{len(tree_columns)}"

    def _on_audit_cell_click(self, tree, event, tree_columns, audit_table_name, record_label, audit_field_names):
        if tree.identify_region(event.x, event.y) != "cell":
            return
        if not self._is_audit_column_clicked(tree, event, tree_columns):
            return
        clicked_record_id = tree.identify_row(event.y)
        if not clicked_record_id:
            return
        self.open_audit_trail(audit_table_name, clicked_record_id, record_label, audit_field_names)

    def on_allotment_audit_click(self, event):
        self._on_audit_cell_click(
            self.tree, event, self.allotment_tree_columns,
            "Available Fund - Allotment Table", "Allotment", list(ALLOTMENT_COLUMNS)
        )

    def on_earmark_audit_click(self, event):
        earmark_field_names = [
            "Allotment ID", "Date Created", "Earmark No", "Requisitionist",
            "Particulars", "Amount", "Remarks", "Status"
        ]
        self._on_audit_cell_click(
            self.earmark_tree, event, self.earmark_tree_columns,
            "Available Fund - Earmark Table", "Earmark", earmark_field_names
        )

    def on_obligation_audit_click(self, event):
        obligation_field_names = [
            "date_created", "en_no", "ors_burs_no", "payee", "particulars", "amount", "remarks",
            "Allotment ID", "Date Created", "EN No", "ORS/BURS No", "Payee",
            "Particulars", "Amount", "Remarks"
        ]
        self._on_audit_cell_click(
            self.obligation_tree, event, self.obligation_tree_columns,
            "Available Fund - Obligation Table", "Obligation", obligation_field_names
        )

    def open_audit_trail(self, table_name, record_id, record_label="Allotment", audit_field_names=None):
        try:
            audit_cursor = self.connection.cursor()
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
            audit_field_names = list(ALLOTMENT_COLUMNS)
        field_names_pattern = "|".join(
            re.escape(name) for name in sorted(audit_field_names, key=len, reverse=True)
        )
        next_field_lookahead = rf"(?=; (?:{field_names_pattern}): '|$)"
        # Matches:  field: 'old' -> 'new'   OR   field: 'value'
        field_pattern = re.compile(
            rf"({field_names_pattern}): '(.*?)'(?: -> '(.*?)')?{next_field_lookahead}",
            flags=re.DOTALL
        )

        field_display_labels = {
            "date_created": "Date Created",
            "division_office": "Division",
            "funding_source": "Funding Source",
            "project_description": "Project Description",
            "uacs_code": "UACS Code",
            "uacs_description": "UACS Description",
            "allotment_amount": "Amount",
            "amount": "Amount",
            "remarks": "Remarks",
            "en_no": "EN No",
            "ors_burs_no": "ORS/BURS No",
            "payee": "Payee",
            "particulars": "Particulars",
        }

        def display_field_name(field_name):
            return field_display_labels.get(field_name, field_name)

        def parse_audit_details(details_text):
            """Return list of (field_name, old_value, new_value). Old is '' for snapshots."""
            parsed_fields = []
            for match in field_pattern.finditer(str(details_text or "")):
                field_name, first_value, second_value = match.group(1), match.group(2), match.group(3)
                if second_value is not None:
                    parsed_fields.append((field_name, first_value, second_value))
                else:
                    parsed_fields.append((field_name, "", first_value))
            return parsed_fields

        def format_audit_value(field_name, raw_value):
            if raw_value == "":
                return "—"
            if display_field_name(field_name) == "Amount":
                try:
                    return f"₱{float(raw_value.replace(',', '')):,.2f}"
                except Exception:
                    return raw_value
            return raw_value.replace("\n", " ")

        def find_column_index(*candidate_names):
            lowered_index = {name.lower(): position for name, position in column_index_by_name.items()}
            for candidate_name in candidate_names:
                if candidate_name.lower() in lowered_index:
                    return lowered_index[candidate_name.lower()]
            return None

        action_index = find_column_index("action_name", "action", "action_type", "operation")
        user_index = find_column_index("user_full_name", "user_name", "username", "user", "name")
        details_index = find_column_index("details", "detail", "description")

        def cell_value(audit_row, column_index):
            if column_index is None:
                return ""
            value = audit_row[column_index]
            return "" if value is None else value

        action_display_labels = {"CREATE": "Created", "UPDATE": "Updated", "DELETE": "Deleted"}

        # ---- Close any previous audit window ----
        previous_audit_window = getattr(self, "_audit_window", None)
        if previous_audit_window is not None and previous_audit_window.winfo_exists():
            previous_audit_window.destroy()

        # ---- Window ----
        parent_window = self.winfo_toplevel()
        audit_window = ctk.CTkToplevel(self)
        self._audit_window = audit_window
        audit_window.title("Audit Trail")
        audit_window.resizable(False, False)
        audit_window.transient(parent_window)

        window_width, window_height = 950, 650
        audit_window.update_idletasks()
        window_x = (audit_window.winfo_screenwidth() - window_width) // 2
        window_y = int(audit_window.winfo_screenheight() * 0.15)
        audit_window.geometry(f"{window_width}x{window_height}+{window_x}+{window_y}")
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

        history_tree.tag_configure("CREATE", background="#e8f5e9", foreground="#000000")
        history_tree.tag_configure("UPDATE", background="#fff8e1", foreground="#000000")
        history_tree.tag_configure("DELETE", background="#fdecea", foreground="#000000")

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

            timestamp_value = cell_value(audit_row, timestamp_column_index)
            if isinstance(timestamp_value, datetime):
                timestamp_text = timestamp_value.strftime("%b %d, %Y  %I:%M %p")
            else:
                timestamp_text = str(timestamp_value)

            action_code = str(cell_value(audit_row, action_index)).upper()
            details_text = str(cell_value(audit_row, details_index))
            field_changes = parse_audit_details(details_text)
            parsed_changes_by_row[row_iid] = (action_code, field_changes, details_text)

            if action_code == "UPDATE":
                if field_changes:
                    summary_text = "Changed: " + ", ".join(
                        display_field_name(field_name) for field_name, _, _ in field_changes)
                else:
                    summary_text = details_text or "No field changes"
            elif action_code == "CREATE":
                summary_text = f"New {record_label.lower()} created"
            elif action_code == "DELETE":
                summary_text = f"{record_label} deleted"
            else:
                summary_text = ""

            history_tree.insert("", "end", iid=row_iid, tags=(action_code,), values=[
                timestamp_text,
                cell_value(audit_row, user_index),
                action_display_labels.get(action_code, action_code),
                summary_text
            ])

        def on_history_row_selected(_event):
            selected_history_rows = history_tree.selection()
            changes_tree.delete(*changes_tree.get_children())
            if not selected_history_rows:
                return
            action_code, field_changes, details_text = parsed_changes_by_row[selected_history_rows[0]]
            if not field_changes:
                changes_tree.insert("", "end", values=[details_text or "No field changes", "", ""])
                return
            for field_name, old_value, new_value in field_changes:
                label = display_field_name(field_name)
                if action_code == "DELETE":
                    changes_tree.insert("", "end", values=[
                        label, format_audit_value(field_name, new_value), "—"])
                elif action_code == "CREATE":
                    changes_tree.insert("", "end", values=[
                        label, "—", format_audit_value(field_name, new_value)])
                else:
                    changes_tree.insert("", "end", values=[
                        label,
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



    def open_edit_allotment_popup(self, event=None):
        if event is not None and self._is_audit_column_clicked(self.tree, event, self.allotment_tree_columns):
            return
        selected = self.tree.selection()
        if not selected:
            return

        values = self.tree.item(selected[0], "values")
        allotment_id = selected[0]

        popup = ctk.CTkToplevel(self)
        popup.withdraw()
        popup.title("Edit Allotment")
        popup.resizable(False, False)
        popup.transient(self)

        font_label = ("Segoe UI", 10)
        entries = {}
        is_restricted = (session.user_role in RESTRICTED_ROLES) if session.user_role not in (None, "") else False

# ---------- Colors and fonts (same as Edit Earmark) ----------
        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        label_font = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")

        # ---------- Header ----------
        header = ctk.CTkFrame(popup, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(
            title_box, text="Edit Allotment",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title_box, text="Update the allotment details below",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#D6E6F5", anchor="w",
        ).pack(fill="x")

        if is_restricted:
            ctk.CTkLabel(
                header, text="  Limited access: remarks only  ",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color=COLOR_PRIMARY, fg_color="white", corner_radius=12, height=26,
            ).pack(side="right", padx=24)

        # ---------- Footer (packed before the body so it always stays visible) ----------
        footer = ctk.CTkFrame(popup, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        # ---------- Body ----------
        content_frame = ctk.CTkScrollableFrame(popup, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(14, 0))

        details_card = ctk.CTkFrame(
            content_frame, fg_color=COLOR_CARD, corner_radius=10,
            border_width=1, border_color=COLOR_CARD_BORDER,
        )
        details_card.pack(fill="x", padx=8)
        ctk.CTkLabel(details_card, text="Allotment Details", font=font_title, text_color=COLOR_TEXT, anchor="w").pack(
            fill="x", padx=18, pady=(16, 4)
        )
        ctk.CTkFrame(details_card, height=2, width=36, fg_color=COLOR_PRIMARY, corner_radius=1).pack(
            anchor="w", padx=18, pady=(0, 6)
        )

        body = ctk.CTkFrame(details_card, fg_color="transparent")
        body.pack(fill="x", padx=10, pady=(0, 12))
        body.grid_columnconfigure(0, weight=1, uniform="form")
        body.grid_columnconfigure(1, weight=1, uniform="form")

        def add_field(field, row, col, colspan=1):
            value = values[ALLOTMENT_COLUMNS.index(field)]
            is_long = len(str(value)) > 40
            is_editable = not is_restricted or field.lower() == "remarks"

            wrapper = ctk.CTkFrame(body, fg_color="transparent")
            wrapper.grid(row=row, column=col, columnspan=colspan, sticky="nsew", padx=8, pady=6)
            ctk.CTkLabel(wrapper, text=field.replace("_", " ").title(), font=label_font, text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))

            if is_long:
                widget = tk.Text(
                    wrapper, font=font_label, height=3, wrap="word",
                    relief="solid", borderwidth=1, padx=6, pady=5,
                    highlightthickness=1, highlightbackground="#C9D1DB", highlightcolor=COLOR_PRIMARY,
                )
                widget.insert("1.0", value)
                if not is_editable:
                    widget.configure(state="disabled", bg="#EEF1F5")
                widget.pack(fill="x")
            else:
                widget = ttk.Entry(wrapper, font=font_label)
                widget.insert(0, value)
                if not is_editable:
                    widget.configure(state="readonly")
                widget.pack(fill="x", ipady=3)

            entries[field] = widget

        row = 0
        col = 0
        for field in ALLOTMENT_COLUMNS:
            value = values[ALLOTMENT_COLUMNS.index(field)]
            is_long = len(str(value)) > 40

            if is_long:
                if col == 1:
                    row += 1
                    col = 0
                add_field(field, row, 0, colspan=2)
                row += 1
                col = 0
            else:
                add_field(field, row, col)
                col += 1
                if col > 1:
                    col = 0
                    row += 1



        def save():
            updated_values = []
            for col in ALLOTMENT_COLUMNS:
                widget = entries[col]
                if isinstance(widget, tk.Text):
                    val = widget.get("1.0", "end").strip()
                else:
                    val = widget.get().strip()

                if "amount" in col.lower():  # Handle currency fields
                    val = parse_amount(val)

                updated_values.append(val)

            try:
                #old values
                cursor = self.connection.cursor()

                old_allotment_values = {}
                cursor.execute("SELECT " + ", ".join(ALLOTMENT_COLUMNS) + " FROM dbo.allotments WHERE id = ?", (allotment_id,))
                old_allotment_row = cursor.fetchone()
                if old_allotment_row is not None:
                    for column_index, column_name in enumerate(ALLOTMENT_COLUMNS):
                        old_allotment_values[column_name] = old_allotment_row[column_index]
                        #old values end

                #orig
                update_query = f"""
                    UPDATE dbo.allotments
                    SET {', '.join(f"{col} = ?" for col in ALLOTMENT_COLUMNS)}
                    WHERE id = ?
                """
                # cursor.execute(update_query, (*updated_values, allotment_id))
                # self.connection.commit()
                
                #orig   
                cursor.execute(update_query, (*updated_values, allotment_id))
                self.connection.commit()

                audit_detail_lines = []
                for column_index, column_name in enumerate(ALLOTMENT_COLUMNS):
                    old_raw_value = old_allotment_values.get(column_name)
                    new_raw_value = updated_values[column_index]
                    if column_name == "allotment_amount":
                        old_text = f"{Decimal(str(old_raw_value or 0)):.2f}"
                        new_text = f"{Decimal(str(new_raw_value or 0)):.2f}"
                    else:
                        old_text = str(old_raw_value or "").strip()
                        new_text = str(new_raw_value or "").strip()
                    if old_text != new_text:
                        audit_detail_lines.append(f"{column_name}: '{old_text}' -> '{new_text}'")
                if len(audit_detail_lines) == 0:
                    audit_details = "No field changes"
                else:
                    audit_details = "; ".join(audit_detail_lines)

                try:
                    log_audit_event(
                        self.connection,
                        session.user_data["id"],
                        session.user_data["name"],
                        "UPDATE",
                        "Available Fund - Allotment Table",
                        record_id=str(allotment_id),
                        details=audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
                messagebox.showinfo("Success", "Allotment updated successfully!", parent=popup)

                self.load_allotments()
                if self.tree.exists(allotment_id):
                    self.tree.selection_set(allotment_id)
                self.update_allotment_footer()
                # Invalidate cache for this allotment
                if allotment_id in self._dependents_cache:
                    del self._dependents_cache[allotment_id]

                popup.destroy()
            except Exception as e:
                messagebox.showerror("Database Error", str(e))

        ctk.CTkButton(
            button_frame, text="Cancel", fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            command=popup.destroy,
        ).pack(side="right", padx=(10, 0))

        if not is_restricted:
            ctk.CTkButton(
                button_frame, text="Save", fg_color="#1D9E75", hover_color="#17805e",
                width=110, height=36, corner_radius=8,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                command=save,
            ).pack(side="right")

        popup.update_idletasks()
        popup_width, popup_height = 760, 660

        main_window = self.winfo_toplevel()
        main_window.update_idletasks()
        main_window_x = main_window.winfo_rootx()
        main_window_y = main_window.winfo_rooty()
        main_window_width = main_window.winfo_width()
        main_window_height = main_window.winfo_height()

        x = main_window_x + (main_window_width - popup_width) // 2
        y = main_window_y + (main_window_height - popup_height) // 2

        if x < 0:
            x = 0
        if y < 0:
            y = 0
        popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        popup.deiconify()
        popup.after(50, popup.grab_set)

    def _on_obligation_double_click(self, event):
        if self._is_audit_column_clicked(self.obligation_tree, event, self.obligation_tree_columns):
            return
        item_id = self.obligation_tree.identify_row(event.y)
        if not item_id:
            return

        obligation_id = item_id
        values = self.obligation_tree.item(item_id, "values")

        self._show_obligation_popup(mode="edit", values=values, obligation_id=obligation_id)

    def _show_obligation_popup(self, mode, values=None, obligation_id=None):
        popup_parent = self._popup_parent()
        popup = ctk.CTkToplevel(popup_parent)
        popup.withdraw()
        popup.title("Edit Obligation" if mode == "edit" else "Add Obligation")
        popup.resizable(False, False)
        popup.transient(popup_parent)

        font_label = ("Segoe UI", 10)
        font_entry = ("Segoe UI", 10)


        self.entries = {}
        is_restricted = session.user_role in RESTRICTED_ROLES

        fields = [col for col in OBLIGATION_COLUMNS if col != "id"]
        date_fields = ["date_created"]

        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        label_font = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")

        # ---------- Header ----------
        header = ctk.CTkFrame(popup, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(
            title_box,
            text="Edit Obligation" if mode == "edit" else "Add Obligation",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title_box,
            text="Update the obligation details below" if mode == "edit"
                 else "Fill in the details to record an obligation for the selected allotment",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#D6E6F5", anchor="w",
        ).pack(fill="x")

        if is_restricted:
            ctk.CTkLabel(
                header, text="  Limited access: remarks only  ",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color=COLOR_PRIMARY, fg_color="white", corner_radius=12, height=26,
            ).pack(side="right", padx=24)

        # ---------- Footer (packed before the body so it always stays visible) ----------
        footer = ctk.CTkFrame(popup, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        # ---------- Body ----------
        content_frame = ctk.CTkScrollableFrame(popup, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(14, 0))

        details_card = ctk.CTkFrame(
            content_frame, fg_color=COLOR_CARD, corner_radius=10,
            border_width=1, border_color=COLOR_CARD_BORDER,
        )
        details_card.pack(fill="x", padx=8)
        ctk.CTkLabel(details_card, text="Obligation Details", font=font_title, text_color=COLOR_TEXT, anchor="w").pack(
            fill="x", padx=18, pady=(16, 4)
        )
        ctk.CTkFrame(details_card, height=2, width=36, fg_color=COLOR_PRIMARY, corner_radius=1).pack(
            anchor="w", padx=18, pady=(0, 6)
        )

        form_frame = ctk.CTkFrame(details_card, fg_color="transparent")
        form_frame.pack(fill="x", padx=10, pady=(0, 12))
        form_frame.grid_columnconfigure(0, weight=1, uniform="form")
        form_frame.grid_columnconfigure(1, weight=1, uniform="form")

        # Date Created field (first, own row like earmark form)
        existing_date = values[fields.index("date_created")] if values else ""
        date_wrapper = ctk.CTkFrame(form_frame, fg_color="transparent")
        date_wrapper.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        ctk.CTkLabel(date_wrapper, text="Date Created", font=label_font, text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
        date_created_entry = DateEntry(
            date_wrapper, font=font_entry, width=27,
            background=COLOR_PRIMARY, foreground="white", borderwidth=1,
        )
        date_created_entry.pack(fill="x", ipady=3)

        if values:
            try:
                parsed_date = datetime.strptime(str(existing_date), "%Y-%m-%d").date()
                date_created_entry.set_date(parsed_date)
            except ValueError:
                print(f"Invalid date: {existing_date}")

        if is_restricted:
            date_created_entry.config(state="disabled")
        self.entries["date_created"] = date_created_entry

        # Remaining fields
        row, col = 0, 1
        remaining_fields = [f for f in fields if f != "date_created"]
        for idx, field in enumerate(remaining_fields):
            existing_value = values[fields.index(field)] if values else ""
            is_long = field in ("remarks", "particulars")
            is_editable = not is_restricted or field == "remarks"

            if is_long and col == 1:
                row += 1
                col = 0

            wrapper = ctk.CTkFrame(form_frame, fg_color="transparent")
            colspan = 2 if is_long else 1
            wrapper.grid(row=row, column=col, columnspan=colspan, sticky="nsew", padx=8, pady=8)
            ctk.CTkLabel(wrapper, text=field.replace("_", " ").title(), font=label_font, text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))

            if is_long:
                widget = tk.Text(
                    wrapper, height=3, width=40, font=font_entry, wrap="word",
                    relief="solid", borderwidth=1, padx=6, pady=5,
                    highlightthickness=1, highlightbackground="#C9D1DB", highlightcolor=COLOR_PRIMARY,
                )
                widget.insert("1.0", existing_value)
                if not is_editable:
                    widget.config(state="disabled", bg="#EEF1F5")
                widget.pack(fill="x")
            else:
                widget = ttk.Entry(wrapper, font=font_entry, width=40)
                widget.insert(0, existing_value)
                if not is_editable:
                    widget.config(state="disabled")
                widget.pack(fill="x", ipady=3)

            self.entries[field] = widget
            
            

            if is_long:
                row += 1
                col = 0
            else:
                col += 1
                if col > 1:
                    col = 0
                    row += 1

        # ─── STYLES (kept, ttk buttons no longer used but harmless) ─────
        style = ttk.Style()
        style.configure("Green.TButton", font=("Segoe UI", 10, "bold"), foreground="white", background="#28a745")
        style.map("Green.TButton", background=[("active", "#218838")])

        style.configure("Red.TButton", font=("Segoe UI", 10, "bold"), foreground="white", background="#dc3545")
        style.map("Red.TButton", background=[("active", "#c82333")])

        # ─── FUNCTIONS (unchanged logic) ─────────────────────────────
        def save_obligation():
            data = {}
            for field, widget in self.entries.items():
                if field == "date_created":
                    val = widget.get_date()
                elif isinstance(widget, tk.Text):
                    val = widget.get("1.0", "end").strip()
                else:
                    val = widget.get().strip()

                if isinstance(val, str) and "amount" in field.lower():
                    val = parse_amount(val)

                data[field] = val

            try:
                # cursor = self.connection.cursor()
                # if mode == "edit":
                #     update_fields = ", ".join(f"{col}=?" for col in data.keys())
                #     values = list(data.values()) + [obligation_id]
                #     cursor.execute(f"UPDATE dbo.obligations SET {update_fields} WHERE id=?", values)
                # else:
                #     columns = ", ".join(data.keys()) + ", allotment_id"
                #     placeholders = ", ".join("?" for _ in data) + ", ?"
                #     cursor.execute(
                #         f"INSERT INTO dbo.obligations ({columns}) VALUES ({placeholders})",
                #         list(data.values()) + [self.tree.selection()[0]]
                #     )
                # self.connection.commit()
                # popup.destroy()
                # self.load_obligations()
                # self.update_allotment_footer()
                
                
                
                #old values
                cursor = self.connection.cursor()

                old_obligation_values = {}
                if mode == "edit":
                    cursor.execute("SELECT " + ", ".join(data.keys()) + " FROM dbo.obligations WHERE id=?", (obligation_id,))
                    old_obligation_row = cursor.fetchone()
                    if old_obligation_row is not None:
                        for column_index, column_name in enumerate(data.keys()):
                            old_obligation_values[column_name] = old_obligation_row[column_index]

                if mode == "edit":
                    update_fields = ", ".join(f"{col}=?" for col in data.keys())
                    values = list(data.values()) + [obligation_id]
                    cursor.execute(f"UPDATE dbo.obligations SET {update_fields} WHERE id=?", values)
                else:
                    columns = ", ".join(data.keys()) + ", allotment_id"
                    placeholders = ", ".join("?" for _ in data) + ", ?"
                    cursor.execute(
                        f"INSERT INTO dbo.obligations ({columns}) OUTPUT INSERTED.id VALUES ({placeholders})",
                        list(data.values()) + [self.tree.selection()[0]]
                    )
                    new_obligation_id = cursor.fetchone()[0]
                self.connection.commit()

                audit_detail_lines = []
                for column_name, new_raw_value in data.items():
                    if column_name == "amount":
                        new_text = f"{Decimal(str(new_raw_value or 0)):.2f}"
                    else:
                        new_text = str(new_raw_value or "").strip()

                    if mode == "edit":
                        old_raw_value = old_obligation_values.get(column_name)
                        if column_name == "amount":
                            old_text = f"{Decimal(str(old_raw_value or 0)):.2f}"
                        else:
                            old_text = str(old_raw_value or "").strip()
                        if old_text != new_text:
                            audit_detail_lines.append(f"{column_name}: '{old_text}' -> '{new_text}'")
                    else:
                        audit_detail_lines.append(f"{column_name}: '{new_text}'")

                selected_allotment = self.tree.selection()
                linked_allotment_id = selected_allotment[0] if selected_allotment else ""
                if mode == "edit":
                    audit_action_name = "UPDATE"
                    obligation_record_id = str(obligation_id)
                    if len(audit_detail_lines) == 0:
                        audit_details = "No field changes"
                    else:
                        audit_details = "; ".join(audit_detail_lines)
                    audit_details = (
                        f"Reference ORS Number: '{str(data.get('ors_burs_no') or '').strip()}'; "
                        f"Allotment ID: '{linked_allotment_id}'; "
                        + audit_details
                    )
                else:
                    audit_action_name = "CREATE"
                    obligation_record_id = str(new_obligation_id)
                    audit_details = f"Allotment ID: '{linked_allotment_id}'; " + "; ".join(audit_detail_lines)

                try:
                    log_audit_event(
                        self.connection,
                        session.user_data["id"],
                        session.user_data["name"],
                        audit_action_name,
                        "Available Fund - Obligation Table",
                        record_id=obligation_record_id,
                        details=audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

                if mode == "edit":
                    messagebox.showinfo("Success", "Obligation updated successfully!", parent=popup)
                else:
                    messagebox.showinfo("Success", "Obligation added successfully!", parent=popup)
                    
                #old values end

                popup.destroy()
                self.load_obligations()
                self.update_allotment_footer()
                # Invalidate cache for this allotment
                selected_allotment = self.tree.selection()
                if selected_allotment:
                    allotment_id = selected_allotment[0]
                    if allotment_id in self._dependents_cache:
                        del self._dependents_cache[allotment_id]

            except Exception as e:
                messagebox.showerror("Error", str(e))

        def save_remarks_only():
            remarks = self.entries["remarks"].get("1.0", "end").strip()
            try:
                cursor = self.connection.cursor()
                cursor.execute("UPDATE dbo.obligations SET remarks=? WHERE id=?", (remarks, obligation_id))
                self.connection.commit()
                messagebox.showinfo("Success", "Remarks updated successfully!", parent=popup)
                popup.destroy()
                self.load_obligations()
                self.update_allotment_footer()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        def cancel_popup():
            popup.destroy()

        if mode == "edit":
            ctk.CTkButton(
                button_frame, text="Cancel", fg_color="transparent", border_width=1,
                border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
                width=110, height=36, corner_radius=8,
                font=ctk.CTkFont(family="Segoe UI", size=13),
                command=cancel_popup,
            ).pack(side="right", padx=(10, 0))

            ctk.CTkButton(button_frame, text="Save", fg_color="#1D9E75", hover_color="#17805e", width=110, height=36, corner_radius=8, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), command=save_remarks_only if is_restricted else save_obligation,).pack(side="right")
        else:
            if not is_restricted:
                ctk.CTkButton(
                    button_frame, text="Cancel", fg_color="transparent", border_width=1,
                    border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
                    width=110, height=36, corner_radius=8,
                    font=ctk.CTkFont(family="Segoe UI", size=13),
                    command=cancel_popup,
                ).pack(side="right", padx=(10, 0))

                ctk.CTkButton(
                    button_frame, text="Add", fg_color="#1D9E75", hover_color="#17805e",
                    width=110, height=36, corner_radius=8,
                    font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                    command=save_obligation,
                ).pack(side="right")
            else:
                messagebox.showinfo("Permission Denied", "You are not allowed to add obligations.")
                popup.destroy()
                return

        popup.update_idletasks()
        popup_width, popup_height = 700, 550

        # Center over the parent window (client popup for Client Users, otherwise the main window)
        anchor_window = popup_parent.winfo_toplevel()
        anchor_window.update_idletasks()
        anchor_x = anchor_window.winfo_rootx()
        anchor_y = anchor_window.winfo_rooty()
        anchor_width = anchor_window.winfo_width()
        anchor_height = anchor_window.winfo_height()

        x = anchor_x + (anchor_width - popup_width) // 2
        y = anchor_y + (anchor_height - popup_height) // 2

        x = max(0, min(x, popup.winfo_screenwidth() - popup_width))
        y = max(0, min(y, popup.winfo_screenheight() - popup_height))

        popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        popup.deiconify()
        popup.after(50, popup.grab_set)

    def open_add_popup(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Allotment Selected", "Please select an allotment first.")
            return
        values = self.tree.item(selected[0], "values")
        self._show_earmark_popup(mode="add", values=[""] * 6, allotment_id=selected[0], allotment_info=values)

    def open_add_obligation(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Allotment Selected", "Please select an allotment first.")
            return
        self._show_obligation_popup(mode="add", values=[""] * (len(OBLIGATION_COLUMNS) - 1), obligation_id=None)


    def open_edit_popup(self, event=None):
        if event is not None and self._is_audit_column_clicked(self.earmark_tree, event, self.earmark_tree_columns):
            return
        selected = self.earmark_tree.selection()
        if not selected:
            return

        selected_id = selected[0]  # This is the 'iid' from Treeview, which you set to be the DB 'id'
        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT id, date_created, earmark_no, requisitionist, particulars, amount, remarks, status
            FROM dbo.earmarks WHERE id = ?
        """, (selected_id,))
        record = cursor.fetchone()

        if record:
            earmark_id = record[0]
            self._show_earmark_popup(
                mode="edit",
                values=record[1:],
                earmark_id=earmark_id
            )
        else:
            messagebox.showerror("Error", "Earmark not found.")

    def _show_earmark_popup(self, mode, values, earmark_id=None, allotment_id=None, allotment_info=None):
        popup_parent = self._popup_parent()
        popup = ctk.CTkToplevel(popup_parent)
        popup.withdraw()
        popup.title("Edit Earmark" if mode == "edit" else "Add Earmark")
        popup.resizable(False, False)
        popup.transient(popup_parent)

        is_restricted = session.user_role in RESTRICTED_ROLES if session.user_role else False
        if session.user_role is None:
            is_restricted = False 

        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_label = ("Segoe UI", 10)                                        
        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")   
        font_field = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")   
        font_value = ctk.CTkFont(family="Segoe UI", size=13)                

        fields = ["earmark_no", "requisitionist", "particulars", "amount", "remarks"]
        entries = {}

        header = ctk.CTkFrame(popup, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(title_box,text="Edit Earmark" if mode == "edit" else "Add Earmark", font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),text_color="white", anchor="w",).pack(fill="x")
        ctk.CTkLabel(
            title_box,
            text="Update the earmark details below" if mode == "edit"
                 else "Fill in the details to earmark funds from the linked allotment",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#D6E6F5", anchor="w",
        ).pack(fill="x")

        if is_restricted:
            ctk.CTkLabel(
                header, text="  Limited access: remarks only  ",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color=COLOR_PRIMARY, fg_color="white", corner_radius=12, height=26,
            ).pack(side="right", padx=24)

        footer = ctk.CTkFrame(popup, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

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
                fill="x", padx=18, pady=(16, 4)
            )
            ctk.CTkFrame(card, height=2, width=36, fg_color=COLOR_PRIMARY, corner_radius=1).pack(
                anchor="w", padx=18, pady=(0, 6)
            )
            return card

        # --- Linked Allotment Section (left column) ---
        if allotment_info:
            left_panel = make_card(columns_row, "Linked Allotment", 0, (0, 8))

            allot_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
            allot_frame.pack(fill="x", padx=18, pady=(0, 12))

            for i, val in enumerate(allotment_info[:7]):
                wrapper = ctk.CTkFrame(allot_frame, fg_color="transparent")
                wrapper.pack(fill="x", pady=6)
                ctk.CTkLabel(
                    wrapper, text=ALLOTMENT_COLUMNS[i].replace("_", " ").title(),
                    font=font_field, text_color=COLOR_MUTED, anchor="w",
                ).pack(fill="x", pady=(0, 2))
                ctk.CTkLabel(
                    wrapper, text=val, font=font_value, text_color=COLOR_TEXT,
                    anchor="w", justify="left", wraplength=230,
                ).pack(fill="x")

            details_column = 1
        else:
            details_column = 0
            columns_row.grid_columnconfigure(0, weight=1, uniform="")

        # --- Earmark Details Form (right column) ---
        right_panel = make_card(
            columns_row, "Earmark Details", details_column, (8 if allotment_info else 0, 0)
        )
        if not allotment_info:
            columns_row.grid_columnconfigure(1, weight=0)

        form_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        form_frame.pack(fill="x", padx=10, pady=(0, 12))
        form_frame.grid_columnconfigure(0, weight=1, uniform="form")
        form_frame.grid_columnconfigure(1, weight=1, uniform="form")

        # Date Created Field
        row_dict = dict(zip(self.earmark_tree["columns"], values)) if mode == "edit" else {}

        date_str = row_dict.get("date_created", "")
        if isinstance(date_str, (datetime, date)):  # Already a date object
            default_date = date_str
        else:
            try:
                default_date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else date.today()
            except ValueError:
                default_date = date.today()

        date_wrapper = ctk.CTkFrame(form_frame, fg_color="transparent")
        date_wrapper.grid(row=0, column=0, sticky="nsew", padx=8, pady=6)
        ctk.CTkLabel(date_wrapper, text="Date Created", font=font_field, text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
        date_created_entry = DateEntry(
            date_wrapper, width=27,
            background=COLOR_PRIMARY, foreground="white",
            borderwidth=1, year=default_date.year,
            month=default_date.month, day=default_date.day,
            date_pattern="yyyy-mm-dd",
            font=font_label,
        )
        date_created_entry.pack(fill="x", ipady=3)

        # Get current Treeview column names (same as what's displayed)
        tree_columns = self.earmark_tree["columns"]
        row_dict = dict(zip(tree_columns, values)) if mode == "edit" else {}

        # Input Fields
        row = 0
        col = 1
        for i, field in enumerate(fields):
            value = row_dict.get(field, "")
            is_long = field in ("remarks", "particulars") or len(str(value)) > 40
            is_editable = not is_restricted or field == "remarks"

            if is_long and col == 1:
                row += 1
                col = 0

            wrapper = ctk.CTkFrame(form_frame, fg_color="transparent")
            colspan = 2 if is_long else 1
            wrapper.grid(row=row, column=col, columnspan=colspan, sticky="nsew", padx=8, pady=6)
            ctk.CTkLabel(wrapper, text=field.replace("_", " ").title(), font=font_field, text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))

            if is_long:
                widget = tk.Text(
                    wrapper, font=font_label, height=3, wrap="word",
                    relief="solid", borderwidth=1, padx=6, pady=5,
                    highlightthickness=1, highlightbackground="#C9D1DB", highlightcolor=COLOR_PRIMARY,
                )
                widget.insert("1.0", value)
                if not is_editable:
                    widget.config(state="disabled", bg="#EEF1F5")
                widget.pack(fill="x")
            else:
                widget = ttk.Entry(wrapper, font=font_label)
                widget.insert(0, value)
                if not is_editable:
                    widget.config(state="readonly")
                widget.pack(fill="x", ipady=3)

            entries[field] = widget

            if is_long:
                row += 1
                col = 0
            else:
                col += 1
                if col > 1:
                    col = 0
                    row += 1

        # Status Dropdown
        if col > 0:
            row += 1
            col = 0
        status_wrapper = ctk.CTkFrame(form_frame, fg_color="transparent")
        status_wrapper.grid(row=row, column=0, sticky="nsew", padx=8, pady=6)
        ctk.CTkLabel(status_wrapper, text="Status", font=font_field, text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
        status_var = tk.StringVar(value=values[-1] if mode == "edit" else STATUS_OPTIONS[0])
        status_cb = ttk.Combobox(
            status_wrapper, textvariable=status_var,
            values=STATUS_OPTIONS,
            state="readonly" if not is_restricted else "disabled",
            font=font_label,
        )
        status_cb.pack(fill="x", ipady=3)

        # --- Tab key navigation across fields (Text widgets eat Tab by default) ---
        tab_order = [date_created_entry] + [entries[f] for f in fields] + [status_cb]

        def make_tab_handler(next_widget):
            def handler(event):
                next_widget.focus_set()
                return "break"
            return handler

        for idx, widget in enumerate(tab_order):
            if idx + 1 < len(tab_order):
                widget.bind("<Tab>", make_tab_handler(tab_order[idx + 1]))

        # --- Button Section (logic below is unchanged) ---
        def save():
            try:
                data = []
                for f in fields:
                    widget = entries[f]
                    value = widget.get("1.0", "end").strip() if isinstance(widget, tk.Text) else widget.get().strip()
                    data.append(value)

                if not data[3].replace(".", "", 1).isdigit():
                    messagebox.showerror("Invalid Input", "Amount must be a number.")
                    return
                
                selected_date = date_created_entry.get_date()

                cursor = self.connection.cursor()

                old_earmark_values = {}
                if mode == "edit":
                    cursor.execute("""
                        SELECT date_created, earmark_no, requisitionist, particulars, amount, remarks, status
                        FROM dbo.earmarks WHERE id = ?
                    """, (earmark_id,))
                    old_earmark_row = cursor.fetchone()
                    if old_earmark_row is not None:
                        old_earmark_values["Date Created"] = str(old_earmark_row[0] or "")
                        old_earmark_values["Earmark No"] = str(old_earmark_row[1] or "").strip()
                        old_earmark_values["Requisitionist"] = str(old_earmark_row[2] or "").strip()
                        old_earmark_values["Particulars"] = str(old_earmark_row[3] or "").strip()
                        old_earmark_values["Amount"] = f"{Decimal(str(old_earmark_row[4] or 0)):.2f}"
                        old_earmark_values["Remarks"] = str(old_earmark_row[5] or "").strip()
                        old_earmark_values["Status"] = str(old_earmark_row[6] or "").strip()
                        #old values end

                #orig
                if mode == "edit":
                    cursor.execute("""
                        UPDATE dbo.earmarks
                        SET date_created=?, earmark_no=?, requisitionist=?, particulars=?, amount=?, remarks=?, status=?
                        WHERE id=?
                    """, (selected_date, *data, status_var.get(), earmark_id))
                else:
                    cursor.execute("""
                        INSERT INTO dbo.earmarks
                        (date_created, earmark_no, requisitionist, particulars, amount, remarks, status, allotment_id)
                        OUTPUT INSERTED.id
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (selected_date, *data, status_var.get(), allotment_id))
                    new_earmark_id = cursor.fetchone()[0]

                self.connection.commit()

                new_earmark_values = {
                    "Date Created": str(selected_date or ""),
                    "Earmark No": str(data[0] or "").strip(),
                    "Requisitionist": str(data[1] or "").strip(),
                    "Particulars": str(data[2] or "").strip(),
                    "Amount": f"{Decimal(str(data[3] or 0)):.2f}",
                    "Remarks": str(data[4] or "").strip(),
                    "Status": str(status_var.get() or "").strip(),
                }


                audit_detail_lines = []
                if mode == "edit":
                    audit_action_name = "UPDATE"
                    earmark_record_id = str(earmark_id)
                    for field_name, new_text in new_earmark_values.items():
                        old_text = old_earmark_values.get(field_name, "")
                        if old_text != new_text:
                            audit_detail_lines.append(f"{field_name}: '{old_text}' -> '{new_text}'")
                    if len(audit_detail_lines) == 0:
                        audit_details = "No field changes"
                    else:
                        audit_details = "; ".join(audit_detail_lines)
                else:
                    audit_action_name = "CREATE"
                    earmark_record_id = str(new_earmark_id)
                    audit_detail_lines.append(f"Allotment ID: '{allotment_id}'")
                    for field_name, new_text in new_earmark_values.items():
                        audit_detail_lines.append(f"{field_name}: '{new_text}'")
                    audit_details = "; ".join(audit_detail_lines)

                try:
                    log_audit_event(
                        self.connection,
                        session.user_data["id"],
                        session.user_data["name"],
                        audit_action_name,
                        "Available Fund - Earmark Table",
                        record_id=earmark_record_id,
                        details=audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

                if mode == "edit":
                    messagebox.showinfo("Success", "Earmark updated successfully!", parent=popup)
                else:
                    messagebox.showinfo("Success", "Earmark added successfully!", parent=popup)
                    #audit end

                popup.destroy()
                self.load_earmarks()
                self.update_allotment_footer()
                if allotment_id and allotment_id in self._dependents_cache:
                    del self._dependents_cache[allotment_id]
            except Exception as e:
                messagebox.showerror("Error", str(e))

        ctk.CTkButton(button_frame, text="Cancel", fg_color="transparent", border_width=1, border_color="#dc3545", text_color="#dc3545",
            hover_color="#f8d7da", width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            command=popup.destroy,
        ).pack(side="right", padx=(10, 0))

        # Save Button
        if not is_restricted:
            ctk.CTkButton(button_frame, text="Save", fg_color="#1D9E75", hover_color="#17805e", width=110, height=36, corner_radius=8, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), command=save,).pack(side="right")

        popup.update_idletasks()
        popup_width, popup_height = 900, 620

        # Center over the parent window (the client popup for Client Users, otherwise the main window)
        anchor_window = popup_parent.winfo_toplevel()
        anchor_window.update_idletasks()
        anchor_x = anchor_window.winfo_rootx()
        anchor_y = anchor_window.winfo_rooty()
        anchor_width = anchor_window.winfo_width()
        anchor_height = anchor_window.winfo_height()

        x = anchor_x + (anchor_width - popup_width) // 2
        y = anchor_y + (anchor_height - popup_height) // 2

        x = max(0, min(x, popup.winfo_screenwidth() - popup_width))
        y = max(0, min(y, popup.winfo_screenheight() - popup_height))

        popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")

        def show_earmark_popup_after_titlebar_setup():
            if not popup.winfo_exists():
                return
            popup.deiconify()
            popup.after(50, popup.grab_set)

        popup.after(250, show_earmark_popup_after_titlebar_setup)
    def delete_selected_earmark(self):
        selected = self.earmark_tree.selection()
        if not selected:
            return

        # Get earmark_no from column name mapping
        item = self.earmark_tree.item(selected[0])
        col_names = self.earmark_tree["columns"]
        row_dict = dict(zip(col_names, item["values"]))
        earmark_no = row_dict.get("earmark_no", "this record")

        if messagebox.askyesno("Confirm Delete", f"Delete earmark #{earmark_no}?"):
            cursor = self.connection.cursor()

            cursor.execute("""
                SELECT allotment_id, date_created, earmark_no, requisitionist, particulars, amount, remarks, status
                FROM dbo.earmarks WHERE id = ?
            """, (selected[0],))
            snapshot_row = cursor.fetchone()
            deleted_earmark_details = ""
            if snapshot_row is not None:
                deleted_earmark_details = (
                    f"Allotment ID: '{snapshot_row[0]}'; "
                    f"Date Created: '{snapshot_row[1] or ''}'; "
                    f"Earmark No: '{snapshot_row[2] or ''}'; "
                    f"Requisitionist: '{snapshot_row[3] or ''}'; "
                    f"Particulars: '{snapshot_row[4] or ''}'; "
                    f"Amount: '{Decimal(str(snapshot_row[5] or 0)):.2f}'; "
                    f"Remarks: '{snapshot_row[6] or ''}'; "
                    f"Status: '{snapshot_row[7] or ''}'"
                )

            cursor.execute("DELETE FROM dbo.earmarks WHERE id = ?", (selected[0],))
            self.connection.commit()

            try:
                log_audit_event(
                    self.connection,
                    session.user_data["id"],
                    session.user_data["name"],
                    "DELETE",
                    "Available Fund - Earmark Table",
                    record_id=str(selected[0]),
                    details=deleted_earmark_details
                )
            except Exception as audit_error:
                print("AUDIT LOG ERROR:", audit_error)

            self.load_earmarks()
            self.update_allotment_footer()
            # Invalidate cache for this allotment
            if snapshot_row:
                allotment_id = str(snapshot_row[0])
                if allotment_id in self._dependents_cache:
                    del self._dependents_cache[allotment_id]

    def delete_selected_obligation(self):
        selected = self.obligation_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select an obligation to delete.")
            return

        obligation_id = selected[0]
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this obligation?"):
            try:
                cursor = self.connection.cursor()

                cursor.execute("""
                    SELECT allotment_id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks
                    FROM dbo.obligations WHERE id = ?
                """, (obligation_id,))
                snapshot_row = cursor.fetchone()
                deleted_obligation_details = ""
                if snapshot_row is not None:
                    deleted_obligation_details = (
                        f"Allotment ID: '{snapshot_row[0]}'; "
                        f"Date Created: '{snapshot_row[1] or ''}'; "
                        f"EN No: '{snapshot_row[2] or ''}'; "
                        f"ORS/BURS No: '{snapshot_row[3] or ''}'; "
                        f"Payee: '{snapshot_row[4] or ''}'; "
                        f"Particulars: '{snapshot_row[5] or ''}'; "
                        f"Amount: '{Decimal(str(snapshot_row[6] or 0)):.2f}'; "
                        f"Remarks: '{snapshot_row[7] or ''}'"
                    )

                cursor.execute("DELETE FROM dbo.obligations WHERE id = ?", (obligation_id,))
                self.connection.commit()

                try:
                    log_audit_event(
                        self.connection,
                        session.user_data["id"],
                        session.user_data["name"],
                        "DELETE",
                        "Available Fund - Obligation Table",
                        record_id=str(obligation_id),
                        details=deleted_obligation_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

                self.load_obligations()
                self.update_allotment_footer()
                # Invalidate cache for this allotment
                if snapshot_row:
                    allotment_id = str(snapshot_row[0])
                    if allotment_id in self._dependents_cache:
                        del self._dependents_cache[allotment_id]
            except Exception as e:
                messagebox.showerror("Database Error", str(e))


    def _on_earmark_select(self, event=None):
        selected = self.earmark_tree.selection()
        if not selected:
            return

        earmark_id = str(selected[0])  # Force to string

        info = self.earmark_data.get(earmark_id)
        if not info:
            print(f"No info found for earmark_id: {earmark_id}")
            return

        # --- Load obligations for this earmark ---
        self._load_filtered_obligations(info["allotment_id"], info["earmark_no"])

        # --- Update footer balance ---
        self.update_footer(info["allotment_id"], info["earmark_no"], earmark_id)

    def _load_filtered_obligations(self, allotment_id, earmark_no):
        if earmark_no is None:
            self.obligation_tree.delete(*self.obligation_tree.get_children())
            return
        self.obligation_current_page = 0
        self.load_obligations(earmark_no)


    def open_send_message_popup(self):
        
        popup = tk.Toplevel(self)
        popup.title("Send Message")
        popup.geometry("1000x600")
        popup.transient(self)
        popup.grab_set()
        popup.resizable(False, False)
        
        tag_user_message_header = ctk.CTkFrame(popup, fg_color="#1f2a44", corner_radius=0, height=48)
        tag_user_message_header.pack(fill="x", side="top")
        tag_user_message_header.pack_propagate(False)
        ctk.CTkLabel(tag_user_message_header, text="Concern Inquiries", font=("Calibri", 16, "bold"), text_color="#ffffff", anchor="w").pack(fill="both", expand=True, padx=20)
        
        tag_user_body = ctk.CTkFrame(popup, fg_color="transparent")
        tag_user_body.pack(fill="both", expand=True, padx=24, pady=(20, 20))
        
        left_column = ctk.CTkScrollableFrame(tag_user_body, fg_color="#ffffff", corner_radius=10, border_width=1, border_color="#d7dbe0", width=380)
        left_column.pack(side="left", fill="y", anchor="n", padx=(0, 16), ipadx=8, ipady=8)
        
        right_column = ctk.CTkScrollableFrame(tag_user_body, fg_color="#ffffff", corner_radius=10, border_width=1, border_color="#d7dbe0")
        right_column.pack(side="left", fill="both", expand=True, ipadx=8, ipady=8)
        

        # canvas = tk.Canvas(popup, bg="#f0f2f5")
        # scrollbar = tk.Scrollbar(popup, orient="vertical", command=canvas.yview)
        # scroll_frame = tk.Frame(canvas, bg="#f0f2f5")

        # scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        # canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        # canvas.configure(yscrollcommand=scrollbar.set)
        # canvas.pack(side="left", fill="both", expand=True)
        # scrollbar.pack(side="right", fill="y")

        def add_field(parent, label_text, value_text):
            frame = tk.Frame(parent, bg="#f0f2f5")
            frame.pack(fill="x", padx=5, pady=2)
            
            hide_label = {"id", "allotment_id"}
            
            if label_text.lower() in hide_label:
                return
            
            message_label = {"date_created": "Date Created", "en_no": "Earmark No"}

            display_label = message_label.get(
                label_text.lower(),
                label_text.replace("_", " ").title()
            )

            label = tk.Label(frame, text=display_label, font=("Inter", 10, "bold"),width=20, anchor="w", bg="#f0f2f5")
            label.pack(side="left")

            if value_text is None:
                value_text = ""
            value_str = str(value_text)

            height = 3 if len(value_str) > 40 or "\n" in value_str else 1

            text_widget = tk.Text(frame, height=height, width=41, wrap="word", bg="#ffffff")
            text_widget.insert("1.0", value_str)
            text_widget.config(state="disabled")
            text_widget.pack(side="left")

        tree_table_map = {
            getattr(self, "tree", None): "Allotments",
            getattr(self, "earmark_tree", None): "Earmarks",
            getattr(self, "obligation_tree", None): "Obligations"
        }

        cursor = self.connection.cursor()
        try:
            any_selection = False
            for tree, tbl in tree_table_map.items():
                if not tree:
                    continue
                selected_items = tree.selection()
                if not selected_items:
                    continue
                any_selection = True

                tk.Label(left_column, text=f"Selected {tbl}", font=("Inter", 10, "bold"),
                         bg="#d9edf7").pack(fill="x", pady=5)

                for iid in selected_items:
                    try:
                        record_id = int(iid)
                    except Exception:
                        cursor.execute(f"SELECT id FROM {tbl} WHERE id = ?", (iid,))
                        row_id = cursor.fetchone()
                        record_id = row_id[0] if row_id else None
                    if record_id:
                        cursor.execute(f"SELECT * FROM {tbl} WHERE id = ?", (record_id,))
                        row = cursor.fetchone()
                        if row:
                            for idx, col in enumerate(cursor.description):
                                add_field(left_column, col[0], row[idx])
        finally:
            cursor.close()

        if not any_selection:
            tk.Label(left_column, text="No records selected.", bg="#f8d7da").pack(fill="x", pady=5)

        recipient_frame = tk.Frame(right_column, bg="#f0f2f5")
        recipient_frame.pack(fill="x", padx=5, pady=5)
        tk.Label(recipient_frame, text="Recipient:", width=20, anchor="w",
                 bg="#f0f2f5", font=("Inter", 10, "bold")).pack(side="left")
        recipient_combo = ttk.Combobox(recipient_frame, width=30, state="readonly")
        user_map = {}
        cursor = self.connection.cursor()
        cursor.execute("SELECT user_id, name FROM dbo.Users ORDER BY name")
        for uid, name in cursor.fetchall():
            user_map[name] = uid
        cursor.close()
        recipient_combo["values"] = list(user_map.keys())
        if user_map:
            recipient_combo.current(0)
        recipient_combo.pack(side="left", fill="x", expand=True)

        tk.Label(right_column, text="Message:", font=("Inter", 10, "bold"),
                 bg="#f0f2f5").pack(pady=5, anchor="w")
        message_text = tk.Text(right_column, height=5, width=62)
        message_text.pack(pady=5, padx=5)

        def send_message():
            recipient_name = recipient_combo.get().strip()
            recipient_id = user_map.get(recipient_name)
            message_content = message_text.get("1.0", tk.END).strip()

            if not recipient_id or not message_content:
                messagebox.showerror("Error", "Recipient and message are required.")
                return

            selected_table = None
            record_id = None
            if self.obligation_tree and self.obligation_tree.selection():
                selected_table = "Obligations"
                record_id = int(self.obligation_tree.selection()[0])
            elif self.earmark_tree and self.earmark_tree.selection():
                selected_table = "Earmarks"
                record_id = int(self.earmark_tree.selection()[0])
            elif self.tree and self.tree.selection():
                selected_table = "Allotments"
                record_id = int(self.tree.selection()[0])
            else:
                messagebox.showerror("Error", "No record selected to attach the message.")
                return

            sender = session.current_user.get("user_id") if isinstance(session.current_user, dict) else session.current_user
            if not sender:
                messagebox.showerror("Error", "No sender is logged in.")
                return

            cursor = self.connection.cursor()
            try:
                cursor.execute(
                    "INSERT INTO Messages (table_name, record_id, sender, recipient, message, status) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (selected_table, record_id, sender, recipient_id, message_content, "Pending")
                )
                self.connection.commit()
                CTkMessagebox(
                    title="Success",
                    message=f"Message sent to {recipient_name}.",
                    icon="check",
                )
                left_column.unbind_all("<MouseWheel>")
                right_column.unbind_all("<MouseWheel>")
                left_column.unbind_all("<Button-4>")
                left_column.unbind_all("<Button-5>")
                right_column.unbind_all("<Button-4>")
                right_column.unbind_all("<Button-5>")

                popup.after(50, popup.destroy)
            finally:
                cursor.close()

        tk.Button(right_column, text="📤 Send", command=send_message, bg="#28a745", fg="white",
                  font=("Inter", 10, "bold")).pack(pady=10)


    def update_allotment_footer(self):
        selected = self.tree.selection()
        if not selected:
            self.alloc_amount_var.set("0.00")
            self.total_obl_var.set("0.00")
            self.sum_earmark_bal_var.set("0.00")
            self.free_balance_var.set("0.00")
            return

        allotment_id = int(selected[0])

        try:
            cursor = self.connection.cursor()

            # 1) Allotment amount
            cursor.execute("SELECT allotment_amount FROM dbo.allotments WHERE id = ?", (allotment_id,))
            allotment_amount = cursor.fetchone()
            allotment_amount = allotment_amount[0] if allotment_amount and allotment_amount[0] is not None else 0

            # 2) Total obligations under this allotment
            cursor.execute("SELECT ISNULL(SUM(amount), 0) FROM dbo.obligations WHERE allotment_id = ?", (allotment_id,))
            total_obligations = cursor.fetchone()[0] or 0

            # 3) Sum of remaining balances for earmarks with status = 'On-going'
            cursor.execute("""
                SELECT ISNULL(SUM(e.amount - ISNULL(ob.total_obl, 0)), 0)
                FROM dbo.earmarks e
                OUTER APPLY (
                    SELECT SUM(o.amount) AS total_obl
                    FROM dbo.obligations o
                    WHERE o.allotment_id = e.allotment_id AND o.en_no = e.earmark_no
                ) ob
                WHERE e.allotment_id = ? AND e.status = 'On-going'
            """, (allotment_id,))
            sum_earmark_balances = cursor.fetchone()[0] or 0

            # 4) Compute free balance
            free_balance = allotment_amount - total_obligations - sum_earmark_balances

            # Update footer variables
            self.alloc_amount_var.set(f"{allotment_amount:,.2f}")
            self.total_obl_var.set(f"{total_obligations:,.2f}")
            self.sum_earmark_bal_var.set(f"{sum_earmark_balances:,.2f}")
            self.free_balance_var.set(f"{free_balance:,.2f}")

            # Cache footer data
            self._cache_dependents(allotment_id, {
                "footer": {
                    "alloc_amount": f"{allotment_amount:,.2f}",
                    "total_obl": f"{total_obligations:,.2f}",
                    "sum_earmark_bal": f"{sum_earmark_balances:,.2f}",
                    "free_balance": f"{free_balance:,.2f}",
                }
            })

        except Exception as e:
            messagebox.showerror("Footer Error", str(e))

    def reset_footer(self):
        self.remaining_var.set(self.format_currency(0))

    def update_footer_totals(self, allotment_id):
        try:
            cursor = self.connection.cursor()

            # Total earmarks for this allotment
            cursor.execute("SELECT SUM(amount) FROM dbo.earmarks WHERE allotment_id = ?", (allotment_id,))
            total_earmarks = cursor.fetchone()[0] or 0

            # Total obligations for all earmarks under this allotment
            cursor.execute("SELECT SUM(amount) FROM dbo.obligations WHERE allotment_id = ?", (allotment_id,))
            total_obligations = cursor.fetchone()[0] or 0

            remaining = total_earmarks - total_obligations

            self.total_earmarks_var.set(self.format_currency(total_earmarks))
            self.total_obligations_var.set(self.format_currency(total_obligations))
            self.remaining_balance_var.set(self.format_currency(remaining))

        except Exception as e:
            messagebox.showerror("Footer Update Error", str(e))


    def update_footer(self, allotment_id, earmark_no, earmark_id):
        cursor = self.connection.cursor()

        # If no earmark is selected, reset to 0
        if not earmark_no or not earmark_id:
            self.remaining_var.set(self.format_currency(0))
            return

        # Fetch amount and status
        cursor.execute("SELECT amount, status FROM dbo.earmarks WHERE id = ?", (earmark_id,))
        result = cursor.fetchone()
        if not result:
            self.remaining_var.set(self.format_currency(0))
            return

        earmark_amount, status = result
        earmark_amount = earmark_amount or 0

        # Fetch total obligations linked to this earmark
        cursor.execute("""
            SELECT SUM(amount) 
            FROM dbo.obligations
            WHERE allotment_id = ? AND en_no = ?
        """, (allotment_id, earmark_no))
        total_obligations = cursor.fetchone()[0] or 0

        # Only compute if status is 'On-going'
        if status.lower() == "on-going":
            remaining = earmark_amount - total_obligations
            self.remaining_var.set(self.format_currency(remaining))
        else:
            self.remaining_var.set(self.format_currency(0))


# ─── RUN APP ───────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Earmarks Monitoring")

    conn = get_connection() 
    app = EarmarkForm(root, connection=conn, dark_mode=True)
    app.pack(fill="both", expand=True)

    root.mainloop()
