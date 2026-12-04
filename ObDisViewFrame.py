import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry
import pyodbc
import configparser
import os
import session
import pandas as pd
from datetime import date
from tkinter import ttk
from tkcalendar import DateEntry
from datetime import datetime
import socket

import configparser
import os
import pyodbc
import customtkinter as ctk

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


#CLAIM STATUS TABLE PAGE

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

class OBDisViewFrame(tk.Frame):
    def __init__(self, parent, connection=None, dark_mode=False):
        super().__init__(parent)
        self.connection = connection or get_connection()
        self.dark_mode = dark_mode

        self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
        self.fg = "white" if dark_mode else "black"
        self.entry_bg = "#34495e" if self.dark_mode else "white"
        self.entry_fg = "#ecf0f1" if self.dark_mode else "black"
        self.config(bg=self.bg)


        self.columns = [
            "allotment_id", "division_office", "funding_source", "project_description",
            "uacs_code", "uacs_description", "obligation_date_created",
            "en_no", "ors_burs_no", "payee", "obligation_particulars",
            "obligation_amount", "obligation_id",
            "disbursement_date_created", "dv_no", "disbursement_particulars",
            "disbursement_amount", "disbursement_id"
        ]
        self.visible_columns = [col for col in self.columns if not col.endswith("_id")]
        self.row_data_map = {}
        self.filter_vars = {}
        
        self.cs_current_page = 0
        self._cs_nav_only = False
        self._cs_page_cache = {}
        
        self.tooltip_columns = {"payee", "obligation_particulars", "disbursement_particulars"}
        self.tooltip_delay = 10
        self._tip_window = None
        self._tip_label = None
        self._tip_visible = False
        self._tip_after = None
        self._tip_target = None

        self.setup_ui()
        #self.update_idletasks() 
        self.after(30, self.load_data)

    def safe_sql_columns(self):
        return ", ".join(f"[{col.strip()}]" for col in self.columns)

    def setup_ui(self):
        today = date.today()
        year_start = today.replace(month=1, day=1)

        # --- Filter Frame: Container for both sections ---
        filter_frame = tk.Frame(self, bg=self["bg"], bd=1, relief="solid")
        filter_frame.pack(fill="x", padx=10, pady=(6, 2))
        
        
        # --- Top Filter Frame: Date + ComboBox filters (labels on top) ---
        top_filter_frame = tk.Frame(filter_frame, bg=self["bg"])
        top_filter_frame.pack(fill="x", pady=(2, 8))

        date_label_fg = "white" if self.dark_mode else "black"
        label_font = ("Segoe UI", 8, "bold")
        entry_width = 20

        # Date values
        year_start = datetime.now().replace(month=1, day=1)
        today = datetime.now()
        
        self.FILTER_FONT = ("Calibri", 11)
        self.FILTER_LABEL_FONT = ("Calibri", 11, "bold")
        self.FILTER_ACCENT = "#185FA5"

        filter_style = ttk.Style()
        filter_style.theme_use("default")

        filter_style.configure(
            "cs_design.TCombobox",
            fieldbackground="white",
            background="white",
            foreground="#222222",
            borderwidth=1,
            relief="flat",
            arrowsize=14,
            padding=4,
        )
        filter_style.map(
            "cs_design.TCombobox",
            fieldbackground=[("readonly", "white")],
            bordercolor=[("focus", self.FILTER_ACCENT), ("!focus", "#cccccc")],
        )
        

        # --- Year Filter
        tk.Label(top_filter_frame, text="Year", bg=self["bg"], fg=date_label_fg,
                 font=self.FILTER_LABEL_FONT).grid(row=0, column=0, padx=(4,2), sticky="w")

        self.year_var = tk.StringVar()
        self.year_combo = ttk.Combobox(top_filter_frame, textvariable=self.year_var, width=7, state="readonly",style="cs_design.TCombobox")
        self.year_combo.grid(row=0, column=1, padx=(0,12), sticky="w")
        self.year_combo.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        
    
        def get_available_years():
            try:
                cursor = self.connection.cursor()
                cursor.execute("""
                    SELECT DISTINCT YEAR(obligation_date_created) AS year FROM combined_ob_dis_view
                    UNION
                    SELECT DISTINCT YEAR(disbursement_date_created) AS year FROM combined_ob_dis_view
                    ORDER BY year DESC
                """)
                return [str(row[0]) for row in cursor.fetchall() if row[0]]
            except Exception as e:
                print(f"Error fetching years: {e}")
                return []

        # Set Year ComboBox values
        years = get_available_years()
        self.year_combo["values"] = ["All"] + years  # "All" at the top
        current_year = str(date.today().year)
        self.year_var.set(current_year if current_year in years else "All")



        # Combobox filters
        combo_fields = ["division_office", "funding_source", "uacs_combined"]

        def get_unique_values(column):
            """Generic fetch for single-column distinct values."""
            try:
                cursor = self.connection.cursor()
                query = f"SELECT DISTINCT [{column}] FROM combined_ob_dis_view ORDER BY [{column}]"
                cursor.execute(query)
                return [row[0] for row in cursor.fetchall() if row[0]]
            except Exception as e:
                print(f"Error fetching values for {column}: {e}")
                return []

        def get_unique_uacs_values():
            """Special fetch for combined UACS Code + Description."""
            try:
                cursor = self.connection.cursor()
                cursor.execute("""
                    SELECT DISTINCT uacs_code, uacs_description
                    FROM combined_ob_dis_view
                    WHERE uacs_code IS NOT NULL AND uacs_description IS NOT NULL
                    ORDER BY uacs_code
                """)
                return [f"{row[0]} - {row[1]}" for row in cursor.fetchall()]
            except Exception as e:
                print(f"Error fetching UACS values: {e}")
                return []

        #dropdown widths
        field_widths = {
            "division_office": 30,
            "funding_source": 30,
            "uacs_combined": 27
        }

        self.filter_vars = {}
        col = 2
        auto_filter_triggered = False

        for field in combo_fields:
            label_text = field.replace("_", " ").title()
            if field == "uacs_combined":
                label_text = "UACS"

            tk.Label(top_filter_frame, text=label_text, bg=self["bg"], fg=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=col, padx=(4, 2), sticky="w")

            var = tk.StringVar()
            combo_width = field_widths.get(field, 20)

            combo = ttk.Combobox(top_filter_frame, textvariable=var, width=combo_width, state="readonly", style="cs_design.TCombobox")

            # style_name = f"{field}.TCombobox"
            # style = ttk.Style()
            # style.configure(
            #     style_name,
            #     fieldbackground="#FFFFFF",        
            #     background="#00F0A4",             # arrow button
            #     foreground="#000000",             # text
            #     selectbackground="#178C67",       # greenhighlight selected options
            #     selectforeground="#FFFFFF",       # selected text
            #     arrowcolor="#FFFFFF",             # arrow
            #     relief="solid",
            #     borderwidth=1,
            #     bordercolor="#185FA5",            
            # )
            # combo.configure(style=style_name)
            # ---

            if field == "division_office" and session.user_role == "Client User":
                values = [session.user_office]
                var.set(session.user_office)
                auto_filter_triggered = True
            elif field == "uacs_combined":
                values = get_unique_uacs_values()
                values.insert(0, "")
                var.set("")
            else:
                values = get_unique_values(field)
                values.insert(0, "")
                var.set("")

            combo["values"] = values
            combo.bind("<<ComboboxSelected>>", lambda e: self.load_data())
            combo.grid(row=0, column=col + 1, padx=(0, 12), pady=(2, 4), sticky="w")

            self.filter_vars[field] = var
            col += 2

        export_btn = tk.Menubutton(
            top_filter_frame, text="⬇️ Export",
            bg="#16B316", fg="white",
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
            bg="#16B316", fg="white", activebackground="#16B316", activeforeground="black", font=("Segoe UI", 9, "bold"), relief="solid", bd=1, width=15
        )
        refresh_btn.grid(row=0, column=col + 1, padx=(2, 8), sticky="w")

        bottom_filter_frame = tk.Frame(filter_frame, bg=self["bg"])
        bottom_filter_frame.pack(fill="x", pady=(0, 5))

        # Filterable fields
        fields = {
            "Payee": "payee",
            "Obligation Particulars": "obligation_particulars",
            "Disbursement Particulars": "disbursement_particulars",
            "Project Description": "project_description",
            "DV No": "dv_no",
            "EN No": "en_no",
            "ORS/BURS No": "ors_burs_no",
        }
        
        

        # Combobox to choose field
        tk.Label(bottom_filter_frame, text="Filter by:", bg=self["bg"], fg=date_label_fg, font=self.FILTER_LABEL_FONT).pack(side="left", padx=(0, 5))
        self.selected_field = tk.StringVar()
        field_cb = ttk.Combobox(bottom_filter_frame, textvariable=self.selected_field, values=list(fields.keys()), state="readonly", width=20, style="cs_design.TCombobox")
        field_cb.pack(side="left", padx=(0, 10))
        field_cb.set("Payee") 

        def on_field_change(event):
            self.filter_value.set("")  # Clear the text box
            self.load_data()           # Refresh results

        field_cb.bind("<<ComboboxSelected>>", on_field_change)

        # Entry for filter value
        self.filter_value = tk.StringVar()
        entry = tk.Entry(bottom_filter_frame, textvariable=self.filter_value, width=50)
        entry.pack(side="left")

        # Debounced filter
        self.filter_delay = None
        def on_filter_key(event):
            if self.filter_delay:
                entry.after_cancel(self.filter_delay)
            self.filter_delay = entry.after(500, self.load_data)  

        entry.bind("<KeyRelease>", on_filter_key)

        # Store mapping
        self.field_mapping = fields

                
        # --- Treeview Container (with both scrollbars) ---
        tree_frame = tk.Frame(self, bg=self["bg"])
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(5, 0))  # no bottom padding

        # --- Scrollbars ---
        y_scroll = ttk.Scrollbar(tree_frame, orient="vertical")
        x_scroll = ttk.Scrollbar(tree_frame, orient="horizontal")

        # --- Treeview ---
        self.tree = ttk.Treeview(
            tree_frame,
            columns=self.visible_columns,
            show="headings",
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set,
            style="claim.Treeview"
        )
        y_scroll.config(command=self.tree.yview)
        x_scroll.config(command=self.tree.xview)

        # --- Pack in grid (better than pack for layout control) ---
        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        # --- Make grid expandable ---
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # --- Treeview Columns Setup ---
        for col in self.visible_columns:
            self.tree.heading(col, text=col.replace("_", " ").title(), anchor="center")
            self.tree.column(col, width=150, anchor="center")

        self.tree.bind("<Double-1>", self.on_row_double_click)
        
        self.tree.bind("<Configure>", self._on_tree_resize)
        self.tree.bind("<Motion>", self._on_tree_motion)
        self.tree.bind("<Leave>", lambda e: self._hide_tooltip())
        self.tree.bind("<ButtonPress>", lambda e: self._hide_tooltip())
        self.tree.bind("<MouseWheel>", lambda e: self._hide_tooltip())

        # --- Treeview Style ---
        style = ttk.Style()
        # style.configure("Treeview", rowheight=24)
        # style.map("Treeview", background=[("selected", "#1abc9c")])
        # style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        
        #new add
        style.configure("claim.Treeview", rowheight=42, font=("Calibri", 14), foreground="#000000")
        style.map("claim.Treeview", background=[("selected", "#1abc9c")])
        style.configure("claim.Treeview.Heading", font=("Segoe UI", 13, "bold"), background="#000066", foreground="white", padding=(0,5))
        
        
        # --- Footer Frame for Totals ---
        self.footer_frame = tk.Frame(self, bg=self["bg"])
        # self.footer_frame.pack(fill="x", side="bottom", pady=6, anchor="e")
        self.footer_frame.pack(fill="x", pady=6)

        self.unpaid_lbl = tk.Label(
            self.footer_frame, text="Unpaid Obligations: ₱0.00",
            bg=self["bg"], fg=self.fg, font=("Calibri", 13, "bold"))
        self.unpaid_lbl.pack(side="right", padx=15)

        self.total_disbursement_lbl = tk.Label(
            self.footer_frame, text="Total Disbursements: ₱0.00",
            bg=self["bg"], fg=self.fg, font=("Calibri", 13, "bold"))
        self.total_disbursement_lbl.pack(side="right", padx=15)

        self.total_obligation_lbl = tk.Label(
            self.footer_frame, text="Total Obligations: ₱0.00",
            bg=self["bg"], fg=self.fg, font=("Calibri", 13, "bold"))
        self.total_obligation_lbl.pack(side="right", padx=15)
        
        
        cs_pagination_frame = tk.Frame(self)
        cs_pagination_frame.pack(fill="x", padx=10)
        
        cs_pagination_frame.grid_columnconfigure(0, weight=1)
        
        self.cs_record_info = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(cs_pagination_frame, textvariable=self.cs_record_info, font=("Calibri", 13, "bold"), bg=self.bg, fg=self.fg).grid(row=0, column=0, sticky="w")
        
        #COntrols 
        right_frame = tk.Frame(cs_pagination_frame, bg=self.bg)
        right_frame.grid(row=0, column=1, sticky='e', pady=(0,10))
        
        self.cs_page_info = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.cs_page_info, font=("Calibri", 13, "bold" ) , bg=self.bg, fg=self.fg).pack(side="left", padx=3)
        
        cs_prev_btn = tk.Button(right_frame, text="◀ Previous", command=self.cs_prev_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        cs_prev_btn.pack(side="left", padx=3)
        cs_next_btn = tk.Button(right_frame, text="Next ▶", command=self.cs_next_page, bg="#4A90E2", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        cs_next_btn.pack(side="left", padx=3)
        



    # def load_data(self):
    #     try:
    #         cursor = self.connection.cursor()
    #         query = f"SELECT {self.safe_sql_columns()} FROM combined_ob_dis_view"
    #         cursor.execute(query)
    #         rows = cursor.fetchall()

    #         self.tree.delete(*self.tree.get_children())
    #         self.row_data_map.clear()

    #         for row in rows:
    #             row_dict = dict(zip(self.columns, ["" if v is None else str(v) for v in row]))

    #             # === Obligation and Disbursement Date Filters ===
    #             selected_year = self.year_var.get()
    #             if selected_year and selected_year != "All":
    #                 year = int(selected_year)
    #                 ob_date = row_dict["obligation_date_created"]
    #                 disb_date = row_dict["disbursement_date_created"]

    #                 ob_year = int(ob_date[:4]) if ob_date else None
    #                 disb_year = int(disb_date[:4]) if disb_date else None

    #                 if ob_year != year and disb_year != year:
    #                     continue

    #             # === ComboBox Filters ===
    #             skip = False
    #             for field, var in self.filter_vars.items():
    #                 selected_value = var.get().strip()
    #                 if not selected_value:
    #                     continue

    #                 if field == "uacs_combined":
    #                     combined_val = f"{row_dict['uacs_code']} - {row_dict['uacs_description']}"
    #                     if combined_val != selected_value:
    #                         skip = True
    #                         break
    #                 else:
    #                     if row_dict.get(field, "").strip() != selected_value:
    #                         skip = True
    #                         break
    #             if skip:
    #                 continue

    #             # === Keyword Field Filter ===
    #             selected_label = self.selected_field.get()
    #             selected_column = self.field_mapping.get(selected_label)
    #             filter_value = self.filter_value.get().strip().lower()

    #             if selected_column and filter_value:
    #                 cell_value = row_dict[selected_column].lower()
    #                 if filter_value not in cell_value:
    #                     continue

    #             # === Format amounts ===
    #             if row_dict.get("obligation_amount"):
    #                 row_dict["obligation_amount"] = self.format_currency(row_dict["obligation_amount"])
    #             if row_dict.get("disbursement_amount"):
    #                 row_dict["disbursement_amount"] = self.format_currency(row_dict["disbursement_amount"])

    #             # === Insert row ===
    #             values = [row_dict[col] for col in self.visible_columns]
    #             item_id = self.tree.insert("", "end", values=values,
    #                                        tags=('evenrow',) if len(self.tree.get_children()) % 2 == 0 else ('oddrow',))
    #             self.row_data_map[item_id] = row_dict

    #         # === Zebra Striping ===
    #         if self.dark_mode:
    #             self.tree.tag_configure('evenrow', background='#4c7fb0')  # lighter blue
    #             self.tree.tag_configure('oddrow', background='#5a8fc0')   # another light blue
    #         else:
    #             self.tree.tag_configure('evenrow', background='#d0e4f5')  # very light blue
    #             self.tree.tag_configure('oddrow', background='#e3f0fb')   # slightly different light blue

    #     except Exception as e:
    #         messagebox.showerror("Load Error", f"❌ {e}")

    #     # === Totals Calculation ===
    #     unique_obligations = {}
    #     total_disbursement = 0.0

    #     for item_id in self.tree.get_children():
    #         row = self.row_data_map[item_id]
    #         ob_id = row["obligation_id"]

    #         disb_amt = float(row["disbursement_amount"].replace("₱", "").replace(",", "")) \
    #             if row["disbursement_amount"] else 0.0
    #         total_disbursement += disb_amt

    #         if ob_id and ob_id not in unique_obligations:
    #             amt = float(row["obligation_amount"].replace("₱", "").replace(",", "")) \
    #                 if row["obligation_amount"] else 0.0
    #             unique_obligations[ob_id] = amt

    #     total_obligation = sum(unique_obligations.values())
    #     unpaid = total_obligation - total_disbursement

    #     self.total_obligation_lbl.config(text=f"Total Obligations: {self.format_currency(total_obligation)}")
    #     self.total_disbursement_lbl.config(text=f"Total Disbursements: {self.format_currency(total_disbursement)}")
    #     self.unpaid_lbl.config(text=f"Unpaid Obligations: {self.format_currency(unpaid)}")
    
    
    def load_data(self):
        try:
            cursor = self.connection.cursor()
            # page_size = 13
            
            
            #----dynamic sizing 
            row_height = 44
            tree_height = self.tree.winfo_height()
            page_size = max(5, (tree_height // row_height))
            if not self._cs_nav_only:
                self._cs_page_cache.clear()
        

            filters = []
            filter_params = []

            # ── YEAR FILTER ───────────────────────────────────────────────
            selected_year = self.year_var.get()
            if selected_year and selected_year != "All":
                filters.append("""
                    (
                        YEAR(obligation_date_created) = ?
                        OR YEAR(disbursement_date_created) = ?
                    )
                """)
                filter_params.extend([selected_year, selected_year])

            # ── DROPDOWN FILTERS ─────────────────────────────────────────
            for field_name, variable in self.filter_vars.items():
                value = variable.get().strip()
                if not value:
                    continue

                if field_name == "uacs_combined":
                    filters.append("(uacs_code + ' - ' + uacs_description) = ?")
                else:
                    filters.append(f"{field_name} = ?")

                filter_params.append(value)

            # ── SEARCH FILTER ─────────────────────────────────────────────
            search_column_label = self.selected_field.get()
            search_column = self.field_mapping.get(search_column_label)
            search_text = self.filter_value.get().strip()

            if search_column and search_text:
                filters.append(f"{search_column} LIKE ?")
                filter_params.append(f"%{search_text}%")

            where_clause_sql = ""
            if filters:
                where_clause_sql = " WHERE " + " AND ".join(filters)
                
            


            summary_query = f"""
                SELECT
                    COUNT(*) AS total_records,
                    ISNULL(SUM(disbursement_amount), 0) AS total_disbursement,
                    ISNULL((
                        SELECT SUM(obligation_amount)
                        FROM (
                            SELECT DISTINCT obligation_id, obligation_amount
                            FROM combined_ob_dis_view
                            {where_clause_sql}
                        ) AS unique_obligations
                    ), 0) AS total_obligation
                FROM combined_ob_dis_view
                {where_clause_sql}
            """

            #filter params
            # cursor.execute(summary_query, filter_params + filter_params)
            # summary_result = cursor.fetchone()
            
            if not self._cs_nav_only:
                cursor.execute(summary_query, filter_params + filter_params)
                summary_result = cursor.fetchone()
                self._cs_last_summary_result = summary_result
            else:
                summary_result = self._cs_last_summary_result

            total_records = summary_result[0] or 0
            total_disbursement = summary_result[1] or 0
            total_obligation = summary_result[2] or 0

            #pagination calculation
            total_pages = max(1, (total_records + page_size - 1) // page_size)
            self.cs_current_page = min(max(self.cs_current_page, 0), total_pages - 1)
            offset = self.cs_current_page * page_size

            #page results (with cache)
            cache_key = (self.cs_current_page, page_size)
            rows = self._cs_page_cache.get(cache_key)

            if rows is None:
                data_query = f"""
                    SELECT {self.safe_sql_columns()}
                    FROM combined_ob_dis_view
                    {where_clause_sql}
                    ORDER BY obligation_id ASC, disbursement_id ASC
                    OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
                """
                cursor.execute(data_query, filter_params + [offset, page_size])
                rows = cursor.fetchall()
                self._cs_page_cache[cache_key] = rows

            # clear table
            self._hide_tooltip()
            self.tree.delete(*self.tree.get_children())
            self.row_data_map.clear()

            # style config for row
            if self.dark_mode:
                even_row_color = "#4c7fb0"
                odd_row_color  = "#5a8fc0"
            else:
                even_row_color = "#d0e4f5"
                odd_row_color  = "#e3f0fb"

            self.tree.tag_configure("evenrow", background=even_row_color)
            self.tree.tag_configure("oddrow",  background=odd_row_color)

            #table data
            for index, row in enumerate(rows):
                row_data = {
                    column: ("" if value is None else str(value))
                    for column, value in zip(self.columns, row)
                }

                if row_data.get("obligation_amount"):
                    row_data["obligation_amount"] = self.format_currency(
                        row_data["obligation_amount"]
                    )

                if row_data.get("disbursement_amount"):
                    row_data["disbursement_amount"] = self.format_currency(
                        row_data["disbursement_amount"]
                    )

                display_values = [row_data[col] for col in self.visible_columns]
                row_tag = "evenrow" if index % 2 == 0 else "oddrow"

                item_id = self.tree.insert("", "end", values=display_values, tags=(row_tag,))
                self.row_data_map[item_id] = row_data

            unpaid_total = total_obligation - total_disbursement

            self.total_obligation_lbl.config(text=f"Total Obligations: {self.format_currency(total_obligation)}")
            self.total_disbursement_lbl.config(text=f"Total Disbursements: {self.format_currency(total_disbursement)}")
            self.unpaid_lbl.config(text=f"Unpaid Obligations: {self.format_currency(unpaid_total)}")

            start_record = offset + 1 if total_records else 0
            end_record   = min(offset + page_size, total_records)

            self.cs_record_info.set(f"Showing {start_record}-{end_record} of {total_records}")
            self.cs_page_info.set(f"Page {self.cs_current_page + 1} of {total_pages}")

        except Exception as error:
            messagebox.showerror("Load Error", f"❌ {error}")
    
    def cs_prev_page(self):
        if self.cs_current_page > 0:
            self.cs_current_page -= 1
            self._cs_nav_only = True
            self.load_data()
            self._cs_nav_only = False

    def cs_next_page(self):
        self.cs_current_page += 1
        self._cs_nav_only = True
        self.load_data()
        self._cs_nav_only = False
        
            
    #-- for dynamic resizing        
    def _on_tree_resize(self, event):
        new_height = event.height
        if not hasattr(self, '_last_tree_height') or abs(new_height - self._last_tree_height) > 30:
            self._last_tree_height = new_height
            self.cs_current_page = 0
            self.load_data()
    
    def _on_tree_motion(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region != "cell":
            self._hide_tooltip()
            return

        item_id = self.tree.identify_row(event.y)
        col_id = self.tree.identify_column(event.x)

        try:
            col_name = self.visible_columns[int(col_id.replace("#", "")) - 1]
        except (ValueError, IndexError):
            self._hide_tooltip()
            return

        if not item_id or col_name not in self.tooltip_columns:
            self._hide_tooltip()
            return

        target = (item_id, col_name)
        if target == self._tip_target:
            if self._tip_visible:
                self._position_tooltip(event.x_root, event.y_root)
            return

        self._hide_tooltip()
        self._tip_target = target

        text = self.row_data_map.get(item_id, {}).get(col_name, "")
        if not text or not text.strip():
            return

        self._tip_after = self.after(
            self.tooltip_delay, lambda t=text: self._show_tooltip(t)
        )

    def _build_tooltip(self):
        """Gawin nang isang beses lang, then reuse."""
        tip = tk.Toplevel(self)
        tip.wm_overrideredirect(True)
        tip.attributes("-topmost", True)
        tip.withdraw()

        bg = "#1c1c1c" if self.dark_mode else "#ffffe0"
        fg = "white" if self.dark_mode else "black"

        self._tip_label = tk.Label(
            tip, justify="left", wraplength=420,
            bg=bg, fg=fg, relief="solid", borderwidth=1,
            font=("Calibri", 12), padx=8, pady=5
        )
        self._tip_label.pack()
        self._tip_window = tip

    def _show_tooltip(self, text):
        self._tip_after = None
        if self._tip_window is None:
            self._build_tooltip()

        self._tip_label.config(text=text)
        self._position_tooltip(self.winfo_pointerx(), self.winfo_pointery())
        self._tip_window.deiconify()
        self._tip_visible = True

    def _position_tooltip(self, x_root, y_root):
        tip = self._tip_window
        tip.update_idletasks()

        tip_w = tip.winfo_reqwidth()
        tip_h = tip.winfo_reqheight()
        screen_w = tip.winfo_screenwidth()
        screen_h = tip.winfo_screenheight()
        offset = 15

        x = x_root + offset
        y = y_root + 20

        if x + tip_w > screen_w:
            x = x_root - tip_w - offset

        if y + tip_h > screen_h:
            y = y_root - tip_h - offset

        x = max(0, x)
        y = max(0, y)

        tip.geometry(f"+{x}+{y}")

    def _hide_tooltip(self):
        if self._tip_after:
            self.after_cancel(self._tip_after)
            self._tip_after = None
        if self._tip_window and self._tip_visible:
            self._tip_window.withdraw()
        self._tip_visible = False
        self._tip_target = None
    
    
    
    def format_currency(self, value):
        try:
            return f"₱{float(value):,.2f}"
        except (TypeError, ValueError):
            return "₱0.00"
        
    def get_filtered_filters(self):
        filters = []
        filter_params = []

        selected_year = self.year_var.get()
        if selected_year and selected_year != "All":
            filters.append("""
                (
                    YEAR(obligation_date_created) = ?
                    OR YEAR(disbursement_date_created) = ?
                )
            """)
            filter_params.extend([selected_year, selected_year])

        # ── DROPDOWN FILTERS ─────────────────────────────────────────
        for field_name, variable in self.filter_vars.items():
            value = variable.get().strip()
            if not value:
                continue

            if field_name == "uacs_combined":
                filters.append("(uacs_code + ' - ' + uacs_description) = ?")
            else:
                filters.append(f"{field_name} = ?")

            filter_params.append(value)
            
        search_column_label = self.selected_field.get()
        search_column = self.field_mapping.get(search_column_label)
        search_text = self.filter_value.get().strip()

        if search_column and search_text:
            filters.append(f"{search_column} LIKE ?")
            filter_params.append(f"%{search_text}%")

        where_clause_sql = ""
        if filters:
            where_clause_sql = " WHERE " + " AND ".join(filters)

        return where_clause_sql, filter_params

    def fetch_all_filtered_rows(self):
        where_clause_sql, filter_params = self.get_filtered_filters()

        export_query = f"""
            SELECT {self.safe_sql_columns()}
            FROM combined_ob_dis_view
            {where_clause_sql}
            ORDER BY obligation_id ASC, disbursement_id ASC
        """

        cursor = self.connection.cursor()
        cursor.execute(export_query, filter_params)
        rows = cursor.fetchall()

        all_rows = []
        for row in rows:
            row_data = {
                column: ("" if value is None else str(value))
                for column, value in zip(self.columns, row)
            }

            if row_data.get("obligation_amount"):
                row_data["obligation_amount"] = self.format_currency(row_data["obligation_amount"])

            if row_data.get("disbursement_amount"):
                row_data["disbursement_amount"] = self.format_currency(row_data["disbursement_amount"])

            all_rows.append(row_data)

        return all_rows        


    def export_csv(self):
        file = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="Claim Status Report.csv", filetypes=[("CSV Files", "*.csv")])
        if file:
            try:
                df = pd.DataFrame(self.fetch_all_filtered_rows(), columns=self.columns)
                df[self.visible_columns].to_csv(file, index=False)
                messagebox.showinfo("✅ Exported", "CSV file saved.")
            except Exception as error:
                messagebox.showerror("Export Error", f"❌ {error}")

    def export_excel(self):
        file = filedialog.asksaveasfilename(defaultextension=".xlsx", initialfile="Claim Status Report.xlsx", filetypes=[("Excel Files", "*.xlsx")])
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

        self._hide_tooltip()

        row_data = self.row_data_map[selected]
        disallowed_roles = {"Budget Staff", "Disbursement Staff", "Client User"}
        can_edit = session.user_role not in disallowed_roles

        # --- Color Configs ---
        if self.dark_mode:
            popup_bg, card_bg = "#2e2e2e", "#383838"
            entry_bg, entry_fg = "#1c1c1c", "white"
            label_fg, muted_fg = "white", "#b0b0b0"
            border, locked_bg = "#4a4a4a", "#262626"
            unpaid_amber = ("#633806", "#FAC775")   # (bg, fg)
            unpaid_green = ("#27500A", "#C0DD97")
            ob_accent, dis_accent = "#85B7EB", "#97C459"
        else:
            popup_bg, card_bg = "#f3f4f6", "#ffffff"
            entry_bg, entry_fg = "#edf0f4", "#000000"
            label_fg, muted_fg = "#000000", "#666666"
            border, locked_bg = "#d0d4da", "#e2e6ea"
            unpaid_amber = ("#FAEEDA", "#633806")
            unpaid_green = ("#EAF3DE", "#27500A")
            ob_accent, dis_accent = "#185FA5", "#3B6D11"

        # --- Popup window ---
        popup = tk.Toplevel(self)
        popup.title("Edit Record" if can_edit else "View Record")
        popup.configure(bg=popup_bg)
        w, h = 900, 680
        top = self.winfo_toplevel()
        px = top.winfo_rootx() + (top.winfo_width() - w) // 2
        py = top.winfo_rooty() + (top.winfo_height() - h) // 2
        popup.geometry(f"{w}x{h}+{max(0, px)}+{max(0, py)}")
        popup.minsize(760, 520)
        popup.transient(top)

        # --- Header ---
        header = tk.Frame(popup, bg="#000066")
        header.pack(fill="x")
        title_box = tk.Frame(header, bg="#000066")
        title_box.pack(side="left", padx=16, pady=10)
        tk.Label(title_box, text="Edit Record" if can_edit else "View Record",
                 bg="#000066", fg="white", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(title_box,
                 text=f"ORS/BURS: {row_data.get('ors_burs_no') or '—'}   |   DV: {row_data.get('dv_no') or '—'}",
                 bg="#000066", fg="#B5D4F4", font=("Segoe UI", 9)).pack(anchor="w")
        tk.Label(header, text=f" {session.user_role} ", bg="#E6F1FB", fg="#0C447C",
                 font=("Segoe UI", 9, "bold")).pack(side="right", padx=16)

        footer = tk.Frame(popup, bg=popup_bg, highlightthickness=0)
        footer.pack(side="bottom", fill="x")
        
        canvas = tk.Canvas(popup, bg=popup_bg, highlightthickness=0)
        scroll_y = tk.Scrollbar(popup, orient="vertical", command=canvas.yview)
        body = tk.Frame(canvas, bg=popup_bg)
        win_id = canvas.create_window((0, 0), window=body, anchor="nw")

        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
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

        body.grid_columnconfigure((0, 1), weight=1, uniform="cols")

        entries = {}
        amount_vars = {}

        def parse_amount(s):
            return float(str(s).replace("₱", "").replace(",", "").strip())

        def safe_amount(s):
            try:
                return parse_amount(s)
            except ValueError:
                return 0.0
            
        summary = tk.Frame(body, bg=popup_bg)
        summary.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(14, 8))
        summary.grid_columnconfigure((0, 1, 2), weight=1, uniform="sum")

        def make_stat(column, title):
            f = tk.Frame(summary, bg=card_bg, highlightthickness=0)
            f.grid(row=0, column=column, sticky="ew",
                   padx=(0 if column == 0 else 6, 0 if column == 2 else 6))
            t = tk.Label(f, text=title, bg=card_bg, fg=muted_fg, font=("Segoe UI", 9))
            t.pack(anchor="w", padx=12, pady=(8, 0))
            v = tk.Label(f, text="₱0.00", bg=card_bg, fg=label_fg, font=("Segoe UI", 15, "bold"))
            v.pack(anchor="w", padx=12, pady=(0, 8))
            return f, t, v

        _, _, ob_stat = make_stat(0, "Obligation")
        _, _, dis_stat = make_stat(1, "Disbursed")
        unpaid_frame, unpaid_title, unpaid_stat = make_stat(2, "Unpaid")

        def refresh_summary(*_):
            ob = safe_amount(amount_vars["obligation_amount"].get()) if "obligation_amount" in amount_vars else 0.0
            dis = safe_amount(amount_vars["disbursement_amount"].get()) if "disbursement_amount" in amount_vars else 0.0
            unpaid = ob - dis
            ob_stat.config(text=self.format_currency(ob))
            dis_stat.config(text=self.format_currency(dis))
            unpaid_stat.config(text=self.format_currency(unpaid))
            bg, fg = unpaid_amber if unpaid > 0 else unpaid_green
            unpaid_frame.config(bg=bg)
            for lbl in (unpaid_title, unpaid_stat):
                lbl.config(bg=bg, fg=fg)

        def make_card(title, accent, grid_row, grid_col, colspan=1):
            card = tk.Frame(body, bg=card_bg, highlightthickness=0)
            card.grid(row=grid_row, column=grid_col, columnspan=colspan, sticky="nsew",
                      padx=(14 if grid_col == 0 else 7, 14 if (grid_col + colspan) == 2 else 7),
                      pady=(0, 10))
            card.grid_columnconfigure((0, 1), weight=1, uniform=f"c{grid_row}{grid_col}")
            tk.Label(card, text=title, bg=card_bg, fg=accent,
                     font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=2,
                                                          sticky="w", padx=12, pady=(10, 4))
            return card, {"row": 1, "col": 0}

        def add_field(card, state, col, span=1, locked=False):
            if span == 2 and state["col"] != 0:
                state["row"] += 2
                state["col"] = 0
            r, c = state["row"], state["col"]

            tk.Label(card, text=col.replace("_", " ").title(), anchor="w",
                     bg=card_bg, fg=muted_fg, font=("Segoe UI", 9, "bold")
                     ).grid(row=r, column=c, columnspan=span, sticky="w", padx=12, pady=(4, 0))

            val_str = str(row_data[col])
            is_multiline = len(val_str) > 40 or "particular" in col or "remarks" in col
            readonly = True
            field_bg = locked_bg if locked else entry_bg

            if is_multiline:
                entry = tk.Text(
                    card, height=2 if locked else 3, width=10,
                    bg=field_bg, fg=entry_fg, font=("Segoe UI", 10),
                    insertbackground=entry_fg, wrap="word", relief="flat", bd=0,
                    padx=6, pady=4,
                    highlightthickness=1, highlightbackground=field_bg, highlightcolor="#1abc9c"
                )
                entry.insert("1.0", val_str)
                if readonly:
                    entry.config(state="disabled")

            elif "date" in col and "created" in col:
                entry = DateEntry(
                    card, width=12,
                    background="darkblue", foreground="white", borderwidth=0,
                    year=datetime.now().year,
                    state="readonly" if readonly else "normal"
                )
                try:
                    entry.set_date(datetime.strptime(val_str, "%Y-%m-%d"))
                except Exception:
                    entry.set_date(datetime.today())

            else:
                is_amount = col in ("obligation_amount", "disbursement_amount")
                var = tk.StringVar(value=val_str)
                entry = tk.Entry(
                    card, textvariable=var, width=10,
                    font=("Segoe UI", 10), bg=field_bg, fg=entry_fg,
                    readonlybackground=field_bg, insertbackground=entry_fg,
                    justify="right" if is_amount else "left",
                    relief="flat", bd=0,
                    highlightthickness=1, highlightbackground=field_bg, highlightcolor="#1abc9c"
                )
                if is_amount:
                    amount_vars[col] = var
                    var.trace_add("write", refresh_summary)
                entry.config(state="readonly" if readonly else "normal")

            entry.grid(row=r + 1, column=c, columnspan=span, sticky="ew",
                       padx=12, pady=(0, 6), ipady=3)
            entries[col] = entry

            if span == 2 or c == 1:
                state["row"] += 2
                state["col"] = 0
            else:
                state["col"] = 1

        card, st = make_card("🔒 Allotment details (read-only)", muted_fg, 1, 0, colspan=2)
        add_field(card, st, "division_office", 1, locked=True)
        add_field(card, st, "funding_source", 1, locked=True)
        add_field(card, st, "project_description", 2, locked=True)
        add_field(card, st, "uacs_code", 1, locked=True)
        add_field(card, st, "uacs_description", 1, locked=True)
        tk.Frame(card, bg=card_bg, height=6).grid(row=st["row"] + 2, column=0)
        card, st = make_card("📄 Obligation", ob_accent, 2, 0)
        add_field(card, st, "obligation_date_created", 2)
        add_field(card, st, "en_no", 1)
        add_field(card, st, "ors_burs_no", 1)
        add_field(card, st, "payee", 2)
        add_field(card, st, "obligation_particulars", 2)
        add_field(card, st, "obligation_amount", 2)
        tk.Frame(card, bg=card_bg, height=6).grid(row=st["row"] + 2, column=0)
        card, st = make_card("💵 Disbursement", dis_accent, 2, 1)
        add_field(card, st, "disbursement_date_created", 2)
        add_field(card, st, "dv_no", 2)
        add_field(card, st, "disbursement_particulars", 2)
        add_field(card, st, "disbursement_amount", 2)
        tk.Frame(card, bg=card_bg, height=6).grid(row=st["row"] + 2, column=0)

        refresh_summary()

        # def save_changes():
        #     try:
        #         updates = {}
        #         for col in self.visible_columns:
        #             widget = entries[col]
        #             if isinstance(widget, tk.Text):
        #                 updates[col] = widget.get("1.0", "end-1c").strip()
        #             else:
        #                 updates[col] = widget.get().strip()

        #         updates["obligation_id"] = row_data["obligation_id"]
        #         updates["disbursement_id"] = row_data["disbursement_id"]

        #         try:
        #             updates["obligation_amount"] = parse_amount(updates["obligation_amount"])
        #         except ValueError:
        #             messagebox.showerror("Invalid Input", "❌ Obligation amount must be a number.")
        #             return

        #         try:
        #             updates["disbursement_amount"] = parse_amount(updates["disbursement_amount"])
        #         except ValueError:
        #             messagebox.showerror("Invalid Input", "❌ Disbursement amount must be a number.")
        #             return

        #         cursor = self.connection.cursor()

        #         cursor.execute("""
        #             UPDATE disbursements SET
        #                 dv_no = ?, particulars = ?, amount = ?
        #             WHERE id = ?
        #         """, (
        #             updates["dv_no"],
        #             updates["disbursement_particulars"],
        #             updates["disbursement_amount"],
        #             updates["disbursement_id"]
        #         ))

        #         cursor.execute("""
        #             UPDATE obligations SET
        #                 en_no = ?, ors_burs_no = ?, payee = ?, particulars = ?, amount = ?
        #             WHERE id = ?
        #         """, (
        #             updates["en_no"],
        #             updates["ors_burs_no"],
        #             updates["payee"],
        #             updates["obligation_particulars"],
        #             updates["obligation_amount"],
        #             updates["obligation_id"]
        #         ))

        #         self.connection.commit()
        #         popup.destroy()
        #         self.load_data()
        #         messagebox.showinfo("✅ Success", "Record updated.")
        #     except Exception as e:
        #         messagebox.showerror("Update Error", f"❌ Failed to update:\n{e}")

        # --- Delete Button logic ---
        # def delete_record():
        #     confirm = messagebox.askyesno("⚠️ Confirm Delete", "Are you sure you want to delete this record?")
        #     if not confirm:
        #         return
        #     try:
        #         cursor = self.connection.cursor()
        #         cursor.execute("DELETE FROM disbursements WHERE id = ?", (row_data["disbursement_id"],))
        #         cursor.execute("DELETE FROM obligations WHERE id = ?", (row_data["obligation_id"],))

        #         self.connection.commit()
        #         popup.destroy()
        #         self.load_data()
        #         messagebox.showinfo("✅ Deleted", "Record successfully deleted.")
        #     except Exception as e:
        #         messagebox.showerror("Delete Error", f"❌ Failed to delete:\n{e}")


        btn_row = tk.Frame(footer, bg=popup_bg)
        btn_row.pack(fill="x", padx=14, pady=10)
        btn_font = ("Segoe UI", 10, "bold")

        if can_edit:
            #tk.Button(btn_row, text="🗑 Delete Record", command=delete_record, bg="#e74c3c", fg="white", font=btn_font, padx=12, pady=4).pack(side="left")
            #tk.Button(btn_row, text="💾 Save Changes", command=save_changes, bg="#1abc9c", fg="white", font=btn_font, padx=12, pady=4).pack(side="right")
            tk.Button(btn_row, text="Cancel", command=popup.destroy, bg="#7f8c8d", fg="white", font=btn_font, padx=12, pady=4).pack(side="right", padx=8)
        else:
            tk.Button(btn_row, text="Close", command=popup.destroy, bg="#7f8c8d", fg="white", font=btn_font, padx=14, pady=4).pack(side="right")


if __name__ == "__main__":
    session.user_role = "Administrator"

    root = tk.Tk()
    root.title("Test - Obligations & Disbursements View")
    root.geometry("1300x700")

    try:
        conn = get_connection()
    except Exception as e:
        messagebox.showerror("Connection Error", f"❌ Failed to connect:\n{e}")
        root.destroy()
        exit()

    viewer = OBDisViewFrame(root, connection=conn, dark_mode=True)
    viewer.pack(fill="both", expand=True)
    root.mainloop()


