# CentrallyManagedForm.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry
import pyodbc
import configparser
import os
import session
import pandas as pd
from datetime import date, datetime
import socket
    
import configparser
import os
import pyodbc

# --- Your existing get_connection() ---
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


class CentrallyManagedForm(tk.Frame):
    def __init__(self, parent, connection=None, dark_mode=False):
        super().__init__(parent)
        self.connection = connection or get_connection()
        self.dark_mode = dark_mode

        # Colors & fonts to match your OBDisViewFrame
        self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
        self.fg = "white" if dark_mode else "black"
        self.entry_bg = "#34495e" if self.dark_mode else "white"
        self.entry_fg = "#ecf0f1" if self.dark_mode else "black"
        self.config(bg=self.bg)

        # columns (ids included for internal calculations)
        self.columns = [
            "allotment_id", "division_office", "funding_source", "project_description",
            "uacs_code", "uacs_description", "obligation_date_created",
            "en_no", "ors_burs_no", "payee", "obligation_particulars",
            "obligation_amount", "obligation_id",
            "disbursement_date_created", "dv_no", "disbursement_particulars",
            "disbursement_amount", "disbursement_id"
        ]
        # visible columns exclude internal _id columns
        self.visible_columns = [col for col in self.columns if not col.endswith("_id")]
        self.row_data_map = {}
        self.filter_vars = {}
        
        
        self.FILTER_FONT = ("Calibri", 10)
        self.FILTER_LABEL_FONT = ("Calibri", 11, "bold")
        self.FILTER_ACCENT = "#185FA5"

        filter_style = ttk.Style()
        filter_style.theme_use("default")

        filter_style.configure(
            "centrallymanaged_design.TCombobox",
            fieldbackground="white",
            background="white",
            foreground="#222222",
            borderwidth=1,
            relief="flat",
            arrowsize=14,
            padding=4,
        )
        filter_style.map(
            "centrallymanaged_design.TCombobox",
            fieldbackground=[("readonly", "white")],
            bordercolor=[("focus", self.FILTER_ACCENT), ("!focus", "#cccccc")],
        )
        
        #pagination 
        self.cmc_current_page = 0
        
        #DATA QUERY FOR PAGE
        self._cmc_nav_only = False

        self.setup_ui()
        # self.load_data()
        self.after(10, self.load_data)

    def safe_sql_columns(self):
        # Map friendly column names to actual SQL selection expressions
        # We'll use aliases to match the columns list exactly
        sql_cols = [
            "a.id AS allotment_id",
            "a.division_office",
            "a.funding_source",
            "a.project_description",
            "a.uacs_code",
            "a.uacs_description",
            "o.date_created AS obligation_date_created",
            "o.en_no",
            "o.ors_burs_no",
            "o.payee",
            "o.particulars AS obligation_particulars",
            "o.amount AS obligation_amount",
            "o.id AS obligation_id",
            "d.date_created AS disbursement_date_created",
            "d.dv_no",
            "d.particulars AS disbursement_particulars",
            "d.amount AS disbursement_amount",
            "d.id AS disbursement_id"
        ]
        return ", ".join(sql_cols)
    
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

    def setup_ui(self):
        # --- Top-right button frame ---
        # button_frame = tk.Frame(self, bg=self["bg"])
        # button_frame.pack(side="top", anchor="ne", padx=10, pady=(10, 0))

        # # Refresh button
        # refresh_btn = tk.Button(button_frame, text="🔄 Refresh", command=self.load_data, bg="#27ae60", fg="white", font=("Segoe UI", 9), relief="raised")
        # refresh_btn.pack(side="right", padx=4)

        # # Export dropdown
        # export_btn = tk.Menubutton(
        #     button_frame, text="⬇️ Export", bg="#2980b9", fg="white",
        #     font=("Segoe UI", 9), relief="raised"
        # )
        # export_btn.menu = tk.Menu(export_btn, tearoff=0)
        # export_btn["menu"] = export_btn.menu
        # export_btn.menu.add_command(label="📤 Export as CSV", command=self.export_csv)
        # export_btn.menu.add_command(label="📊 Export as Excel", command=self.export_excel)
        # export_btn.pack(side="left", padx=4)

        # --- Filter Frame ---
        filter_frame = tk.Frame(self, bg=self["bg"], bd=1, relief="solid")
        filter_frame.pack(fill="x", padx=10, pady=(6,2))

        top_filter_frame = tk.Frame(filter_frame, bg=self["bg"])
        top_filter_frame.pack(fill="x", pady=(2, 8))

        date_label_fg = "white" if self.dark_mode else "black"
        label_font = ("Segoe UI", 8, "bold")
        entry_width = 20


        #newadd
        style = ttk.Style()
        style.configure(
            "year.TCombobox",
            fieldbackground="#FFFFFF",
            background="#00F0A4",
            foreground="#000000",
            selectbackground="#178C67",
            selectforeground="#FFFFFF",
            arrowcolor="#FFFFFF",
            relief="solid",
            borderwidth=1,
        )

        # Year combobox
        tk.Label(top_filter_frame, text="Year", bg=self["bg"], fg=date_label_fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=0, padx=(4,2), sticky="w")
        self.year_var = tk.StringVar()
        self.year_combo = ttk.Combobox(top_filter_frame, textvariable=self.year_var, width=7, state="readonly", style="centrallymanaged_design.TCombobox")
        self.year_combo.grid(row=0, column=1, padx=(0,12), sticky="w")
        self.year_combo.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        # Get available years from join query
        def get_available_years():
            try:
                cur = self.connection.cursor()
                # fetch distinct years from both obligation and disbursement dates (joined source)
                cur.execute("""
                    SELECT DISTINCT YEAR(o.date_created) AS y
                    FROM dbo.obligations o
                    WHERE o.centrally_managed = 'Yes'
                    UNION
                    SELECT DISTINCT YEAR(d.date_created) AS y
                    FROM dbo.disbursements d
                    INNER JOIN dbo.obligations o2 ON d.obligation_id = o2.id
                    WHERE o2.centrally_managed = 'Yes'
                    ORDER BY y DESC
                """)
                return [str(r[0]) for r in cur.fetchall() if r[0]]
            except Exception as e:
                print("Year fetch error:", e)
                return []

        years = get_available_years()
        current_year = str(date.today().year)
        self.year_combo["values"] = ["All"] + years if years else ["All"]
        self.year_var.set(current_year if current_year in years else "All")

        # Combo filters (division, funding, uacs combined)
        combo_fields = ["division_office", "funding_source", "uacs_combined"]

        def get_unique_values(column):
            try:
                cur = self.connection.cursor()
                if column == "division_office":
                    cur.execute("""
                        SELECT DISTINCT a.division_office
                        FROM dbo.allotments a
                        INNER JOIN dbo.obligations o ON o.allotment_id = a.id
                        WHERE o.centrally_managed = 'Yes'
                        ORDER BY a.division_office
                    """)
                elif column == "funding_source":
                    cur.execute("""
                        SELECT DISTINCT a.funding_source
                        FROM dbo.allotments a
                        INNER JOIN dbo.obligations o ON o.allotment_id = a.id
                        WHERE o.centrally_managed = 'Yes'
                        ORDER BY a.funding_source
                    """)
                else:
                    return []
                return [r[0] for r in cur.fetchall() if r[0]]
            except Exception as e:
                print(f"Error fetching values for {column}:", e)
                return []

        def get_unique_uacs_values():
            try:
                cur = self.connection.cursor()
                cur.execute("""
                    SELECT DISTINCT a.uacs_code, a.uacs_description
                    FROM dbo.allotments a
                    INNER JOIN dbo.obligations o ON o.allotment_id = a.id
                    WHERE o.centrally_managed = 'Yes'
                    ORDER BY a.uacs_code
                """)
                return [f"{r[0]} - {r[1]}" for r in cur.fetchall() if r[0] and r[1]]
            except Exception as e:
                print("Error fetching UACS:", e)
                return []

        field_widths = {"division_office": 30, "funding_source": 30, "uacs_combined": 27}
        self.filter_vars = {}
        col = 2

        for field in combo_fields:
            label_text = field.replace("_", " ").title()
            if field == "uacs_combined":
                label_text = "UACS"

            tk.Label(top_filter_frame, text=label_text, bg=self["bg"], fg=date_label_fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=col, padx=(4,2), sticky="w")

            var = tk.StringVar()
            combo_width = field_widths.get(field, entry_width)
            combo = ttk.Combobox(top_filter_frame, textvariable=var, width=combo_width, state="readonly", style="centrallymanaged_design.TCombobox")

            # cbbox = f"cmc_{field}.TCombobox"
            # style.configure(
            #     cbbox,
            #     fieldbackground="#FFFFFF",
            #     background="#00F0A4",
            #     foreground="#000000",
            #     selectbackground="#178C67",
            #     selectforeground="#FFFFFF",
            #     arrowcolor="#FFFFFF",
            #     relief="solid",
            #     borderwidth=1,
            # )
            # combo.configure(style=cbbox)

            if field == "uacs_combined":
                values = get_unique_uacs_values()
                values.insert(0, "")
                var.set("")
            else:
                values = get_unique_values(field)
                values.insert(0, "")
                var.set("")

            combo["values"] = values
            combo.bind("<<ComboboxSelected>>", lambda e: self.load_data())
            combo.grid(row=0, column=col + 1, padx=(0,12), pady=(2,4), sticky="w")

            self.filter_vars[field] = var
            col += 2

        export_btn = tk.Menubutton(
        top_filter_frame, text="⬇️ Export", bg="#16B316", fg="white",
        font=("Segoe UI", 9, "bold"), relief="solid",
        activebackground="#16B316",
        activeforeground="white",
        bd=1,
        width=15
        )
        export_btn.menu = tk.Menu(export_btn, tearoff=0)
        export_btn["menu"] = export_btn.menu
        export_btn.menu.add_command(label="📤 Export as CSV", command=self.export_csv)
        export_btn.menu.add_command(label="📊 Export as Excel", command=self.export_excel)
        export_btn.grid(row=0, column=col, padx=(8, 2), sticky="w")

        refresh_btn = tk.Button(
            top_filter_frame, text="🔄 Refresh", command=self.load_data,
            bg="#16B316", activebackground="#16B316", activeforeground="black", fg="white", font=("Segoe UI", 9, "bold"), relief="solid", bd=1,
            width=15
        )
        refresh_btn.grid(row=0, column=col + 1, padx=(2, 8), sticky="w")

        # --- Bottom filter frame: field selector + text entry (debounced) ---
        bottom_filter_frame = tk.Frame(filter_frame, bg=self["bg"])
        bottom_filter_frame.pack(fill="x", pady=(0, 5))

        # fields = {
        #     "Payee": "payee",
        #     "Obligation Particulars": "obligation_particulars",
        #     "Disbursement Particulars": "disbursement_particulars",
        #     "Project Description": "project_description",
        #     "DV No": "dv_no",
        #     "EN No": "en_no",
        #     "ORS/BURS No": "ors_burs_no",
        # }
        
        fields = {
                "Payee": "o.payee",
                "Obligation Particulars": "o.particulars",
                "Disbursement Particulars": "d.particulars",
                "Project Description": "a.project_description",
                "DV No": "d.dv_no",
                "EN No": "o.en_no",
                "ORS/BURS No": "o.ors_burs_no",
        }

        tk.Label(bottom_filter_frame, text="Filter by:", bg=self["bg"], fg=date_label_fg, font=self.FILTER_LABEL_FONT).pack(side="left", padx=(0, 5))
        self.selected_field = tk.StringVar()
        field_cb = ttk.Combobox(bottom_filter_frame, textvariable=self.selected_field, values=list(fields.keys()), state="readonly", width=20, style="centrallymanaged_design.TCombobox")
        field_cb.pack(side="left", padx=(0, 10))
        field_cb.set("Payee")

        def on_field_change(event):
            self.filter_value.set("")
            self.load_data()

        field_cb.bind("<<ComboboxSelected>>", on_field_change)

        self.filter_value = tk.StringVar()
        entry = tk.Entry(bottom_filter_frame, textvariable=self.filter_value, width=50)
        entry.pack(side="left")

        self.filter_delay = None
        def on_filter_key(event):
            if self.filter_delay:
                entry.after_cancel(self.filter_delay)
            self.filter_delay = entry.after(500, self.load_data)
        entry.bind("<KeyRelease>", on_filter_key)

        self.field_mapping = fields

        # --- Treeview container ---
        tree_frame = tk.Frame(self, bg=self["bg"])
        #tree_frame.pack(fill="both", expand=True, padx=10, pady=(5, 0))

        y_scroll = ttk.Scrollbar(tree_frame, orient="vertical")
        x_scroll = ttk.Scrollbar(tree_frame, orient="horizontal")

        self.tree = ttk.Treeview(
            tree_frame,
            columns=self.visible_columns,
            show="headings",
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set,
            style="centrally_managed.Treeview"
        )
        y_scroll.config(command=self.tree.yview)
        x_scroll.config(command=self.tree.xview)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        for col_name in self.visible_columns:
            self.tree.heading(col_name, text=col_name.replace("_", " ").title())
            self.tree.column(col_name, width=150, anchor="w")

        self.tree.bind("<Double-1>", self.on_row_double_click)
        self._attach_cell_tooltip(self.tree, ["payee", "obligation_particulars", "disbursement_particulars"])
        
        #new add
        self.tree.bind("<Configure>", self._on_tree_resize)
        

        style = ttk.Style()
        # style.configure("Treeview", rowheight=24)
        # style.map("Treeview", background=[("selected", "#1abc9c")])
        # style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        
        
        style.configure("centrally_managed.Treeview", rowheight=41, font=("Calibri", 14), foreground="#000000")
        style.map("centrally_managed.Treeview", background=[("selected", "#1abc9c")])
        style.configure("centrally_managed.Treeview.Heading", font=("Segoe UI", 13, "bold"), background="#000066", foreground="white", padding=(0,5))
        

        
         #pagination ui 
        pagination_frame = tk.Frame(self)
        pagination_frame.pack(fill="x", side="bottom", padx=10)
        
        pagination_frame.grid_columnconfigure(0, weight=1)
        
        self.cmc_record_info_var = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(pagination_frame, textvariable=self.cmc_record_info_var, font=("Calibri", 13, "bold"), bg=self.bg, fg=self.fg).grid(row=0, column=0, sticky="w")
        
        #COntrols 
        # right_frame = tk.Frame(pagination_frame, bg=self.bg)
        # right_frame.grid(row=0, column=1, sticky='e', pady=(0,10))
        
        # self.cmc_page_info_var = tk.StringVar(value="Page 1 of 1")
        # tk.Label(right_frame, textvariable=self.cmc_page_info_var, font=("Calibri", 13, "bold"), bg=self.bg, fg=self.fg).pack(side="left", padx=3)
        
        # cmc_pagination_prev_btn = tk.Button(right_frame, text="◀ Previous", command=self.cmc_prev_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        # cmc_pagination_prev_btn.pack(side="left", padx=3)
        # cmc_pagination_next_btn = tk.Button(right_frame, text="Next ▶", command=self.cmc_next_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        # cmc_pagination_next_btn.pack(side="left", padx=3)


        right_frame = tk.Frame(pagination_frame, bg=self.bg)
        right_frame.grid(row=0, column=1, sticky='e', pady=(0,10))
        
        self.cmc_page_info_var = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.cmc_page_info_var, font=("Calibri", 13, "bold" ) , bg=self.bg, fg=self.fg).pack(side="left", padx=3)
        
        cmc_pagination_prev_btn = tk.Button(right_frame, text="◀ Previous", command=self.cmc_prev_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        cmc_pagination_prev_btn.pack(side="left", padx=3)
        cmc_pagination_next_btn = tk.Button(right_frame, text="Next ▶", command=self.cmc_next_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        cmc_pagination_next_btn.pack(side="left", padx=3)
        
        
        # --- Footer for totals ---
        self.footer_frame = tk.Frame(self, bg=self["bg"])
        self.footer_frame.pack(fill="x", side="bottom", pady=6, anchor="center")

        self.unpaid_lbl = tk.Label(self.footer_frame, text="Unpaid Obligations: ₱0.00", bg=self["bg"], fg=self.fg, font=("Calibri", 13, "bold"))
        self.unpaid_lbl.pack(side="right", padx=10)

        self.total_disbursement_lbl = tk.Label(self.footer_frame, text="Total Disbursements: ₱0.00", bg=self["bg"], fg=self.fg, font=("Calibri", 13, "bold"))
        self.total_disbursement_lbl.pack(side="right", padx=10)

        self.total_obligation_lbl = tk.Label(self.footer_frame, text="Total Obligations: ₱0.00", bg=self["bg"], fg=self.fg, font=("Calibri", 13, "bold"))
        self.total_obligation_lbl.pack(side="right", padx=10)
        
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(5, 0))
    
    
    def _on_tree_resize(self, event):
        new_height = event.height
        if not hasattr(self, '_last_tree_height') or abs(new_height - self._last_tree_height) > 30:
            self._last_tree_height = new_height
            self.cmc_current_page = 0
            self.load_data()
        
        
        
    # def load_data(self):
    #     try:
    #         cur = self.connection.cursor()

    #         # core query: join allotments -> obligations (inner) -> disbursements (left)
    #         base_query = f"""
    #             SELECT {self.safe_sql_columns()}
    #             FROM dbo.allotments a
    #             INNER JOIN dbo.obligations o ON o.allotment_id = a.id
    #             LEFT JOIN dbo.disbursements d ON d.obligation_id = o.id
    #             WHERE o.centrally_managed = 'Yes'
    #         """

    #         # --- Apply year filter ---
    #         params = []
    #         selected_year = self.year_var.get()
    #         if selected_year and selected_year != "All":
    #             # match either obligation or disbursement year
    #             base_query += " AND (YEAR(o.date_created) = ? OR YEAR(d.date_created) = ?)"
    #             params.extend([int(selected_year), int(selected_year)])

    #         # --- Apply combobox filters ---
    #         # If session.user_role indicates a Client, DO NOT restrict division_office (user asked to remove default division restriction)
    #         # We still allow the user to manually pick a division from the combo filter if they wish.
    #         div_filter_val = self.filter_vars.get("division_office").get().strip() if self.filter_vars.get("division_office") else ""
    #         funding_filter_val = self.filter_vars.get("funding_source").get().strip() if self.filter_vars.get("funding_source") else ""
    #         uacs_filter_val = self.filter_vars.get("uacs_combined").get().strip() if self.filter_vars.get("uacs_combined") else ""

    #         if div_filter_val:
    #             base_query += " AND a.division_office = ?"
    #             params.append(div_filter_val)
    #         if funding_filter_val:
    #             base_query += " AND a.funding_source = ?"
    #             params.append(funding_filter_val)
    #         if uacs_filter_val:
    #             # uacs_combined is "code - description"
    #             code = uacs_filter_val.split(" - ")[0].strip()
    #             base_query += " AND a.uacs_code = ?"
    #             params.append(code)

    #         base_query += " ORDER BY a.division_office, o.date_created"

    #         cur.execute(base_query, params)
    #         rows = cur.fetchall()

    #         self.tree.delete(*self.tree.get_children())
    #         self.row_data_map.clear()

    #         # --- Apply text field filter and formatting while inserting to tree ---
    #         text_filter_label = self.selected_field.get()
    #         text_filter_col = self.field_mapping.get(text_filter_label)
    #         text_filter_value = self.filter_value.get().strip().lower()

    #         for row in rows:
    #             # Convert row to dict keyed by self.columns
    #             row_values = [("" if v is None else v) for v in row]
    #             row_dict = dict(zip(self.columns, row_values))

    #             # Text filter
    #             if text_filter_col and text_filter_value:
    #                 cell = (row_dict.get(text_filter_col) or "")
    #                 if text_filter_value not in str(cell).lower():
    #                     continue

    #             # Format amounts to currency strings for display
    #             if row_dict.get("obligation_amount") is not None and row_dict["obligation_amount"] != "":
    #                 try:
    #                     row_dict["obligation_amount"] = f"₱{float(row_dict['obligation_amount']):,.2f}"
    #                 except Exception:
    #                     pass
    #             else:
    #                 row_dict["obligation_amount"] = ""

    #             if row_dict.get("disbursement_amount") is not None and row_dict["disbursement_amount"] != "":
    #                 try:
    #                     row_dict["disbursement_amount"] = f"₱{float(row_dict['disbursement_amount']):,.2f}"
    #                 except Exception:
    #                     pass
    #             else:
    #                 row_dict["disbursement_amount"] = ""

    #             # Normalize dates to ISO-like format if date objects
    #             for date_col in ("obligation_date_created", "disbursement_date_created"):
    #                 val = row_dict.get(date_col)
    #                 if isinstance(val, (datetime, date)):
    #                     row_dict[date_col] = val.strftime("%Y-%m-%d")
    #                 elif val is None:
    #                     row_dict[date_col] = ""
    #                 else:
    #                     row_dict[date_col] = str(val)

    #             # Ensure other None => empty string
    #             for k, v in row_dict.items():
    #                 if v is None:
    #                     row_dict[k] = ""

    #             values = [row_dict[col] for col in self.visible_columns]
    #             item_id = self.tree.insert("", "end", values=values,
    #                                        tags=('evenrow',) if len(self.tree.get_children()) % 2 == 0 else ('oddrow',))
    #             self.row_data_map[item_id] = row_dict

    #         # zebra striping
    #         if self.dark_mode:
    #             self.tree.tag_configure('evenrow', background='#4c7fb0')
    #             self.tree.tag_configure('oddrow', background='#5a8fc0')
    #         else:
    #             self.tree.tag_configure('evenrow', background='#d0e4f5')
    #             self.tree.tag_configure('oddrow', background='#e3f0fb')

    #         # --- Totals calculations ---
    #         unique_obligations = {}
    #         total_disbursement = 0.0

    #         for item_id in self.tree.get_children():
    #             row = self.row_data_map[item_id]
    #             ob_id = row.get("obligation_id")

    #             # parse disbursement amount from string or numeric
    #             disb_amt = 0.0
    #             dab = row.get("disbursement_amount")
    #             if isinstance(dab, str) and dab.startswith("₱"):
    #                 try:
    #                     disb_amt = float(dab.replace("₱", "").replace(",", ""))
    #                 except Exception:
    #                     disb_amt = 0.0
    #             else:
    #                 try:
    #                     disb_amt = float(dab) if dab else 0.0
    #                 except Exception:
    #                     disb_amt = 0.0

    #             total_disbursement += disb_amt

    #             if ob_id and ob_id not in unique_obligations:
    #                 amt = 0.0
    #                 oamt = row.get("obligation_amount")
    #                 if isinstance(oamt, str) and oamt.startswith("₱"):
    #                     try:
    #                         amt = float(oamt.replace("₱", "").replace(",", ""))
    #                     except Exception:
    #                         amt = 0.0
    #                 else:
    #                     try:
    #                         amt = float(oamt) if oamt else 0.0
    #                     except Exception:
    #                         amt = 0.0
    #                 unique_obligations[ob_id] = amt

    #         total_obligation = sum(unique_obligations.values())
    #         unpaid = total_obligation - total_disbursement

    #         self.total_obligation_lbl.config(text=f"🧾Total Obligations: {self.format_currency(total_obligation)}")
    #         self.total_disbursement_lbl.config(text=f"💸Total Disbursements: {self.format_currency(total_disbursement)}")
    #         self.unpaid_lbl.config(text=f"❗Unpaid Obligations: {self.format_currency(unpaid)}")

    #     except Exception as e:
    #         messagebox.showerror("Load Error", f"❌ {e}")
    
    
    def load_data(self, reset_page=False):
        try:
            cursor = self.connection.cursor()
            #page_size = 13
            
            
            row_height = 41
            tree_height = self.tree.winfo_height()
            page_size = max(5, (tree_height // row_height) -1)

            cmc_records = """
                FROM dbo.allotments a
                INNER JOIN dbo.obligations o ON o.allotment_id = a.id
                LEFT JOIN dbo.disbursements d ON d.obligation_id = o.id
                WHERE o.centrally_managed = 'Yes'
            """

            sql_params = []

            selected_year = self.year_var.get()

            if selected_year and selected_year != "All":
                cmc_records += """
                    AND (
                        YEAR(o.date_created) = ?
                        OR YEAR(d.date_created) = ?
                    )
                """
                sql_params.extend([int(selected_year), int(selected_year)])

            division_value = (
                self.filter_vars.get("division_office").get().strip()
                if self.filter_vars.get("division_office") else ""
            )

            funding_source_value = (
                self.filter_vars.get("funding_source").get().strip()
                if self.filter_vars.get("funding_source") else ""
            )

            uacs_filter_value = (
                self.filter_vars.get("uacs_combined").get().strip()
                if self.filter_vars.get("uacs_combined") else ""
            )

            if division_value:
                cmc_records += " AND a.division_office = ?"
                sql_params.append(division_value)

            if funding_source_value:
                cmc_records += " AND a.funding_source = ?"
                sql_params.append(funding_source_value)

            if uacs_filter_value:
                uacs_code_value = uacs_filter_value.split(" - ")[0].strip()
                cmc_records += " AND a.uacs_code = ?"
                sql_params.append(uacs_code_value)


            selected_search_field = self.selected_field.get()
            sql_search_column = self.field_mapping.get(selected_search_field)
            search_text_value = self.filter_value.get().strip().lower()

            if sql_search_column and search_text_value:
                cmc_records += f"""
                    AND LOWER(CAST({sql_search_column} AS NVARCHAR(MAX)))
                    LIKE ?
                """
                sql_params.append(f"%{search_text_value}%")

            count_query = f"SELECT COUNT(*) {cmc_records}"
            if not self._cmc_nav_only:
                cursor.execute(count_query, sql_params)
                total_record_count = cursor.fetchone()[0]
                self.last_cmc_total_records = total_record_count
            else:
                total_record_count = self.last_cmc_total_records


            total_page_count = max(1, (total_record_count + page_size - 1) // page_size)

            self.cmc_current_page = max(0, min(self.cmc_current_page, total_page_count - 1))

            row_offset = self.cmc_current_page * page_size


            totals_sql = f"""SELECT o.id, o.amount, d.amount {cmc_records} """
            if not self._cmc_nav_only:
                cursor.execute(totals_sql, sql_params)
                financial_rows = cursor.fetchall()
                self._cmc_last_totals_rows = financial_rows
            else:
                financial_rows = getattr(self, "_cmc_last_totals_rows", [])


            distinct_obligation_amounts = {}
            total_disbursement_amount = 0.0

            for obligation_id, obligation_amount, disbursement_amount in financial_rows:

                try:
                    total_disbursement_amount += float(disbursement_amount or 0)
                except:
                    pass

                if obligation_id not in distinct_obligation_amounts:
                    try:
                        distinct_obligation_amounts[obligation_id] = float(obligation_amount or 0)
                    except:
                        distinct_obligation_amounts[obligation_id] = 0.0

            total_obligation_amount = sum(distinct_obligation_amounts.values())
            unpaid_amount = total_obligation_amount - total_disbursement_amount


            data_sql = f"""
                SELECT {self.safe_sql_columns()}
                {cmc_records}
                ORDER BY
                    a.division_office ASC,
                    o.date_created ASC,
                    o.id ASC
                OFFSET ? ROWS
                FETCH NEXT {page_size} ROWS ONLY
            """

            cursor.execute(data_sql, sql_params + [row_offset])
            data_rows = cursor.fetchall()


            start_row_number = row_offset + 1
            end_row_number = min(row_offset + page_size, total_record_count)

            self.cmc_page_info_var.set(f"Page {self.cmc_current_page + 1} of {total_page_count}")

            if total_record_count == 0:
                self.cmc_record_info_var.set("Showing 0–0 of 0")
            else:
                self.cmc_record_info_var.set(f"Showing {start_row_number}–{end_row_number} of {total_record_count}")


            self.tree.delete(*self.tree.get_children())
            self.row_data_map.clear()


            for row in data_rows:

                normalized_row = ["" if value is None else value for value in row]
                row_dictionary = dict(zip(self.columns, normalized_row))

                # format money fields
                for money_field in ("obligation_amount", "disbursement_amount"):
                    value = row_dictionary.get(money_field)

                    if value not in [None, ""]:
                        try:
                            row_dictionary[money_field] = f"₱{float(value):,.2f}"
                        except:
                            row_dictionary[money_field] = ""
                    else:
                        row_dictionary[money_field] = ""

                # format dates
                for date_field in ("obligation_date_created", "disbursement_date_created"):
                    value = row_dictionary.get(date_field)

                    if isinstance(value, (datetime, date)):
                        row_dictionary[date_field] = value.strftime("%Y-%m-%d")
                    elif value is None:
                        row_dictionary[date_field] = ""
                    else:
                        row_dictionary[date_field] = str(value)

                # final cleanup
                for key in row_dictionary:
                    if row_dictionary[key] is None:
                        row_dictionary[key] = ""

                display_row_values = [
                    row_dictionary[column]
                    for column in self.visible_columns
                ]

                tree_item_id = self.tree.insert("", "end", values=display_row_values, tags=("evenrow",) if len(self.tree.get_children()) % 2 == 0 else ("oddrow",))
                self.row_data_map[tree_item_id] = row_dictionary


            if self.dark_mode:
                self.tree.tag_configure("evenrow", background="#4c7fb0")
                self.tree.tag_configure("oddrow", background="#5a8fc0")
            else:
                self.tree.tag_configure("evenrow", background="#d0e4f5")
                self.tree.tag_configure("oddrow", background="#e3f0fb")

            self.total_obligation_lbl.config(text=f"Total Obligations: {self.format_currency(total_obligation_amount)}")

            self.total_disbursement_lbl.config(text=f"Total Disbursements: {self.format_currency(total_disbursement_amount)}")

            self.unpaid_lbl.config(text=f"Unpaid Obligations: {self.format_currency(unpaid_amount)}")

        except Exception as error:
            messagebox.showerror("Load Error", f"❌ {error}")
    
    
    def cmc_prev_page(self):
        if self.cmc_current_page > 0:
            self.cmc_current_page -= 1
            self.load_data()


    def cmc_next_page(self):
        self.cmc_current_page += 1
        self.load_data()
        


    def format_currency(self, value):
        try:
            return f"₱{float(value):,.2f}"
        except Exception:
            return "₱0.00"
        
    def build_cmc_filtered_query_parts(self):
        cmc_records = """
            FROM dbo.allotments a
            INNER JOIN dbo.obligations o ON o.allotment_id = a.id
            LEFT JOIN dbo.disbursements d ON d.obligation_id = o.id
            WHERE o.centrally_managed = 'Yes'
        """

        sql_params = []

        selected_year = self.year_var.get()

        if selected_year and selected_year != "All":
            cmc_records += """
                AND (
                    YEAR(o.date_created) = ?
                    OR YEAR(d.date_created) = ?
                )
            """
            sql_params.extend([int(selected_year), int(selected_year)])

        division_value = (
            self.filter_vars.get("division_office").get().strip()
            if self.filter_vars.get("division_office") else ""
        )

        funding_source_value = (
            self.filter_vars.get("funding_source").get().strip()
            if self.filter_vars.get("funding_source") else ""
        )

        uacs_filter_value = (
            self.filter_vars.get("uacs_combined").get().strip()
            if self.filter_vars.get("uacs_combined") else ""
        )

        if division_value:
            cmc_records += " AND a.division_office = ?"
            sql_params.append(division_value)

        if funding_source_value:
            cmc_records += " AND a.funding_source = ?"
            sql_params.append(funding_source_value)

        if uacs_filter_value:
            uacs_code_value = uacs_filter_value.split(" - ")[0].strip()
            cmc_records += " AND a.uacs_code = ?"
            sql_params.append(uacs_code_value)

        selected_search_field = self.selected_field.get()
        sql_search_column = self.field_mapping.get(selected_search_field)
        search_text_value = self.filter_value.get().strip().lower()

        if sql_search_column and search_text_value:
            cmc_records += f"""
                AND LOWER(CAST({sql_search_column} AS NVARCHAR(MAX)))
                LIKE ?
            """
            sql_params.append(f"%{search_text_value}%")

        return cmc_records, sql_params

    def fetch_all_filtered_rows(self):
        cmc_records, sql_params = self.build_cmc_filtered_query_parts()

        export_sql = f"""
            SELECT {self.safe_sql_columns()}
            {cmc_records}
            ORDER BY
                a.division_office ASC,
                o.date_created ASC,
                o.id ASC
        """

        cursor = self.connection.cursor()
        cursor.execute(export_sql, sql_params)
        data_rows = cursor.fetchall()

        all_row_dictionaries = []

        for row in data_rows:
            normalized_row = ["" if value is None else value for value in row]
            row_dictionary = dict(zip(self.columns, normalized_row))
            for money_field in ("obligation_amount", "disbursement_amount"):
                value = row_dictionary.get(money_field)

                if value not in [None, ""]:
                    try:
                        row_dictionary[money_field] = f"₱{float(value):,.2f}"
                    except:
                        row_dictionary[money_field] = ""
                else:
                    row_dictionary[money_field] = ""

            # format dates (same as load_data)
            for date_field in ("obligation_date_created", "disbursement_date_created"):
                value = row_dictionary.get(date_field)

                if isinstance(value, (datetime, date)):
                    row_dictionary[date_field] = value.strftime("%Y-%m-%d")
                elif value is None:
                    row_dictionary[date_field] = ""
                else:
                    row_dictionary[date_field] = str(value)

            all_row_dictionaries.append(row_dictionary)

        return all_row_dictionaries

    def export_csv(self):
        file = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="Centrally Managed Claims Report.csv", filetypes=[("CSV Files", "*.csv")])
        if file:
            try:
                df = pd.DataFrame(self.fetch_all_filtered_rows(), columns=self.columns)
                df[self.visible_columns].to_csv(file, index=False)
                messagebox.showinfo("✅ Exported", "CSV file saved.")
            except Exception as error:
                messagebox.showerror("Export Error", f"❌ {error}")

    def export_excel(self):
        file = filedialog.asksaveasfilename(defaultextension=".xlsx", initialfile="Centrally Managed Claims Report.xlsx", filetypes=[("Excel Files", "*.xlsx")])
        if file:
            try:
                df = pd.DataFrame(self.fetch_all_filtered_rows(), columns=self.columns)
                df[self.visible_columns].to_excel(file, index=False)
                messagebox.showinfo("✅ Exported", "Excel file saved.")
            except Exception as error:
                messagebox.showerror("Export Error", f"❌ {error}")

    def on_row_double_click(self, event):
        selected = self.tree.focus()
        if not selected or selected not in self.row_data_map:
            return

        row_data = self.row_data_map[selected]

        popup_bg = "#2e2e2e" if self.dark_mode else "#ffffff"
        entry_bg = "#1c1c1c" if self.dark_mode else "#ffffff"
        entry_fg = "white" if self.dark_mode else "#000000"
        label_fg = "white" if self.dark_mode else "#000000"

        card_bg = "#3a3a3a" if self.dark_mode else "#f5f7fa"
        muted_fg = "#aaaaaa" if self.dark_mode else "#5f6b7a"
        accent = "#B5D4F4" if self.dark_mode else "#000066"
        unpaid_amber = ("#FAEEDA", "#633806")
        unpaid_green = ("#EAF3DE", "#27500A")

        # --- Popup window ---
        popup = tk.Toplevel(self)
        popup.title("View Record")
        w, h = 900, 680
        top = self.winfo_toplevel()
        px = top.winfo_rootx() + (top.winfo_width() - w) // 2
        py = top.winfo_rooty() + (top.winfo_height() - h) // 2
        popup.geometry(f"{w}x{h}+{max(0, px)}+{max(0, py)}")
        popup.minsize(760, 520)
        popup.transient(top)
        popup.configure(bg=popup_bg)

        # --- Header ---
        header = tk.Frame(popup, bg="#000066")
        header.pack(fill="x")
        title_box = tk.Frame(header, bg="#000066")
        title_box.pack(side="left", padx=16, pady=10)
        tk.Label(title_box, text="View Record", bg="#000066", fg="white",
                 font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(title_box,
                 text=f"ORS/BURS: {row_data.get('ors_burs_no') or '—'}   |   DV: {row_data.get('dv_no') or '—'}",
                 bg="#000066", fg="#B5D4F4", font=("Segoe UI", 9)).pack(anchor="w")
        tk.Label(header, text=f" {getattr(session, 'user_role', '')} ", bg="#E6F1FB", fg="#0C447C",
                 font=("Segoe UI", 9, "bold")).pack(side="right", padx=16)

        # --- Scrollable body ---
        canvas = tk.Canvas(popup, bg=popup_bg, highlightthickness=0)
        scroll_y = tk.Scrollbar(popup, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=popup_bg)
        win_id = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))
        canvas.configure(yscrollcommand=scroll_y.set)

        canvas.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        def _on_wheel(e):
            try:
                canvas.yview_scroll(int(-e.delta / 120), "units")
            except tk.TclError:
                pass

        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_wheel))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
        popup.bind("<Destroy>", lambda e: canvas.unbind_all("<MouseWheel>") if e.widget is popup else None)

        scroll_frame.grid_columnconfigure((0, 1), weight=1, uniform="cols")

        # --- Summary stat cards (only if the amount columns exist in this row) ---
        def safe_amount(s):
            try:
                return float(str(s).replace("₱", "").replace(",", "").strip())
            except ValueError:
                return 0.0

        next_row = 0
        if "obligation_amount" in row_data and "disbursement_amount" in row_data:
            summary = tk.Frame(scroll_frame, bg=popup_bg)
            summary.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(14, 8))
            summary.grid_columnconfigure((0, 1, 2), weight=1, uniform="sum")

            ob = safe_amount(row_data.get("obligation_amount"))
            dis = safe_amount(row_data.get("disbursement_amount"))
            unpaid = ob - dis
            if unpaid > 0:
                unpaid_bg, unpaid_fg = unpaid_amber
            else:
                unpaid_bg, unpaid_fg = unpaid_green

            stat_items = [
                ("Obligation", ob, card_bg, muted_fg, label_fg),
                ("Disbursed", dis, card_bg, muted_fg, label_fg),
                ("Unpaid", unpaid, unpaid_bg, unpaid_fg, unpaid_fg),
            ]
            for column, (stat_title, stat_value, stat_bg, title_fg, value_fg) in enumerate(stat_items):
                f = tk.Frame(summary, bg=stat_bg, highlightthickness=0)
                f.grid(row=0, column=column, sticky="ew",
                       padx=(0 if column == 0 else 6, 0 if column == 2 else 6))
                tk.Label(f, text=stat_title, bg=stat_bg, fg=title_fg,
                         font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(8, 0))
                tk.Label(f, text=f"₱{stat_value:,.2f}", bg=stat_bg, fg=value_fg,
                         font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=12, pady=(0, 8))
            next_row = 1

        # --- Details card ---
        card = tk.Frame(scroll_frame, bg=card_bg, highlightthickness=0)
        card.grid(row=next_row, column=0, columnspan=2, sticky="nsew", padx=14, pady=(0, 10))
        card.grid_columnconfigure((0, 1), weight=1, uniform="fields")
        tk.Label(card, text="📄 Record Details", bg=card_bg, fg=accent,
                 font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=2,
                                                      sticky="w", padx=12, pady=(10, 4))

        # Show all visible columns as readonly fields
        entries = {}
        field_row = 1
        field_col = 0
        for col in self.visible_columns:
            val = row_data.get(col, "")
            val_str = "" if val is None else str(val)

            is_multiline = len(val_str) > 40 or "particular" in col or "remarks" in col
            is_date = "date" in col and "created" in col
            span = 2 if (is_multiline or is_date) else 1

            if span == 2 and field_col != 0:
                field_row += 2
                field_col = 0

            tk.Label(card, text=col.replace("_", " ").title(), anchor="w",
                     bg=card_bg, fg=muted_fg, font=("Segoe UI", 9, "bold")
                     ).grid(row=field_row, column=field_col, columnspan=span, sticky="w", padx=12, pady=(4, 0))

            if is_multiline:
                widget = tk.Text(card, height=3, width=10, bg=entry_bg, fg=entry_fg, font=("Segoe UI", 10),
                                 insertbackground=entry_fg, wrap="word", relief="flat", bd=0, padx=6, pady=4,
                                 highlightthickness=1, highlightbackground=entry_bg, highlightcolor="#1abc9c")
                widget.insert("1.0", val_str)
                widget.config(state="disabled")
            elif is_date:
                widget = DateEntry(card, width=12, background="darkblue", foreground="white", borderwidth=0,
                                   year=datetime.now().year, state="readonly")
                try:
                    widget.set_date(datetime.strptime(val_str, "%Y-%m-%d"))
                except Exception:
                    try:
                        widget.set_date(datetime.today())
                    except Exception:
                        pass
                widget.config(state="readonly")
            else:
                widget = tk.Entry(card, width=10, font=("Segoe UI", 10), bg=entry_bg, fg=entry_fg,
                                  readonlybackground=entry_bg, insertbackground=entry_fg,
                                  relief="flat", bd=0,
                                  highlightthickness=1, highlightbackground=entry_bg, highlightcolor="#1abc9c")
                widget.insert(0, val_str)
                widget.config(state="readonly")

            widget.grid(row=field_row + 1, column=field_col, columnspan=span, sticky="ew",
                        padx=12, pady=(0, 6), ipady=3)
            entries[col] = widget

            if span == 2 or field_col == 1:
                field_row += 2
                field_col = 0
            else:
                field_col = 1

        tk.Frame(card, bg=card_bg, height=6).grid(row=field_row + 1, column=0)

if __name__ == "__main__":
    try:
        if not hasattr(session, "user_role"):
            session.user_role = "Administrator"
        if not hasattr(session, "user_office"):
            session.user_office = ""
    except Exception:
        import types
        session = types.SimpleNamespace(user_role="Administrator", user_office="")

    root = tk.Tk()
    root.title("Centrally Managed Obligations Viewer")
    root.geometry("1300x700")

    try:
        conn = get_connection()
    except Exception as e:
        messagebox.showerror("Connection Error", f"❌ Failed to connect:\n{e}")
        root.destroy()
        raise SystemExit(1)

    viewer = CentrallyManagedForm(root, connection=conn, dark_mode=False)
    viewer.pack(fill="both", expand=True)
    root.mainloop()
