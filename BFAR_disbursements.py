import tkinter as tk
from tkinter import ttk
import pandas as pd
import pyodbc
import configparser, os, socket, warnings
import tkcalendar  # pip install tkcalendar
import customtkinter as ctk

import configparser
import os
import pyodbc



warnings.filterwarnings(
    "ignore",
    category=UserWarning,
    message="pandas only supports SQLAlchemy connectable"
)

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


# ================= DB CONNECTION =================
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
        "Network=DBMSSOCN;Encrypt=no;TrustServerCertificate=yes;Connection Timeout=3;"
    )
    return pyodbc.connect(conn_str)


# ================= FETCH DATA =================
def fetch_fund_status_with_disbursements():
    conn = get_connection()
    query = """
        SELECT 
            a.division_office,
            a.funding_source,
            a.uacs_code,
            a.uacs_description,
            m.MFO_PAP,
            o.id AS obligation_id,          -- <--- add this
            o.date_created AS obligation_date,
            o.en_no,
            o.ors_burs_no,
            o.payee,
            o.particulars AS obligation_particulars,
            o.amount AS obligation_amount,
            d.id AS disbursement_id,        -- <--- add this
            d.date_created AS disbursement_date,
            d.dv_no,
            d.particulars AS disbursement_particulars,
            d.amount AS disbursement_amount
        FROM allotments a
        INNER JOIN obligations o ON a.id = o.allotment_id
        LEFT JOIN obligation_mfo m ON o.id = m.obligation_id
        LEFT JOIN disbursements d ON o.id = d.obligation_id
        ORDER BY a.division_office, o.date_created, d.date_created;
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df


#Pagination
def fetch_fund_status_with_disbursements_by_ids_paginated(id_list, offset, page_size):
    if not id_list:
        return pd.DataFrame()

    page_ids = id_list[offset:offset + page_size]
    if not page_ids:
        return pd.DataFrame()

    conn = get_connection()
    placeholders = ", ".join("?" for _ in page_ids)

    query = f"""
        SELECT 
            a.division_office,
            a.funding_source,
            a.uacs_code,
            a.uacs_description,
            m.MFO_PAP,
            o.id AS obligation_id,
            o.date_created AS obligation_date,
            o.en_no,
            o.ors_burs_no,
            o.payee,
            o.particulars AS obligation_particulars,
            o.amount AS obligation_amount,
            d.id AS disbursement_id,
            d.date_created AS disbursement_date,
            d.dv_no,
            d.particulars AS disbursement_particulars,
            d.amount AS disbursement_amount
        FROM allotments a
        INNER JOIN obligations o ON a.id = o.allotment_id
        LEFT JOIN obligation_mfo m ON o.id = m.obligation_id
        LEFT JOIN disbursements d ON o.id = d.obligation_id
        WHERE o.id IN ({placeholders})
        ORDER BY a.division_office, o.date_created, d.date_created
    """

    df = pd.read_sql(query, conn, params=page_ids)
    conn.close()
    return df



# ================= MAIN CLASS =================
class BFAR_disbursements(tk.Frame):
    def __init__(self, parent=None, connection=None):
        super().__init__(parent, bg="white")
        self.parent = parent
        self.connection = connection
        
        #Pagination
        # self._filtered_ids = []
        
        self._filtered_df = pd.DataFrame()
        self._current_page = 0
        
        
        self.build_ui()

    def build_ui(self):
        self.df = fetch_fund_status_with_disbursements()

        # --- Exclude ID columns from display ---
        self.display_cols = [col for col in self.df.columns if col not in ("obligation_id", "disbursement_id")]
        
        
        bfar_header = {
            "division_offce": "Division Office",
            "funding_source": "Funding Source",
            "uacs_code": "UACS",
            "uacs_description": "UACS Description",
            "MFO_PAP" : "MFO/PAP",
            "obligation_date": "Obligation Date",
            "en_no": "Earmark No",
            "ors_burs_no": "ORS/BURS No",
            "payee": "Payee",
            "obligation_particulars": "Obligation Particulars",
            "obligation_amount": "Obligation Amount",
            "disbursement_date": "Disbursement Date",
            "dv_no": "DV No",
            "disbursement_particulars": "Disbursement Particulars",
            "disbursement_amount": "Disbursement Amount"
        }

        # ---------- Filter Bar ----------
        filter_frame = tk.Frame(self)
        filter_frame.pack(fill=tk.X, padx=5, pady=5)

        self.filter_vars = {}
        for i, col in enumerate(self.display_cols):
            label_text = bfar_header.get(col, col.replace("_", " ").title())
            tk.Label(filter_frame, text=label_text, width=15, anchor="w").grid(row=0, column=i)
            var = tk.StringVar()
            entry = tk.Entry(filter_frame, textvariable=var, width=17)
            entry.grid(row=1, column=i)
            self.filter_vars[col] = var

        # ---------- Treeview ----------
        #self.display_cols = list(self.df.columns)
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        vsb = tk.Scrollbar(tree_frame, orient="vertical")
        hsb = tk.Scrollbar(tree_frame, orient="horizontal")
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")


        self.tree = ttk.Treeview(
            tree_frame,
            columns=self.display_cols,
            show="headings",
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set
        )
        self.tree.pack(fill=tk.BOTH, expand=True)
        vsb.config(command=self.tree.yview)
        hsb.config(command=self.tree.xview)


        for col in self.display_cols:
            self.tree.heading(col, text=bfar_header.get(col, col.replace("_", " ").title()))
            self.tree.column(col, width=150, anchor="w")

        # ---------- Totals Footer ----------
        self.total_label = tk.Label(self, text="", font=("Arial", 12, "bold"), anchor="w")
        self.total_label.pack(fill=tk.X, padx=5, pady=5)

        # Insert rows
        #self.insert_rows(self.df)

        # Bind filters
        for var in self.filter_vars.values():
            var.trace_add("write", self.apply_filters)

        # Bind edit popup
        self.tree.bind("<Double-1>", self.on_double_click)
        
        #pagination
        self.tree.bind("<Configure>", self._on_tree_resize)
        
        
        bfar_disbursement = tk.Frame(self)
        bfar_disbursement.pack(fill="x", padx=10, pady=(0,10))
        
        bfar_disbursement.grid_columnconfigure(0, weight=1)
        
        self.bfar_disbursement_record = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(bfar_disbursement, textvariable=self.bfar_disbursement_record, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        
        right_frame = tk.Frame(bfar_disbursement)
        right_frame.grid(row=0, column=1, sticky="e")
        
        self.bfar_disbursement_page = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.bfar_disbursement_page, font=("Segoe UI", 10, "bold")).pack(side="left", padx=3)
        
        self.bfar_disbursement_prev = tk.Button(right_frame, text="◀ Previous", command=self.bfar_disbursement_prev_page, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.bfar_disbursement_prev.pack(side="left", padx=3)
        self.bfar_disbursement_next = tk.Button(right_frame, text="Next ▶", command=self.bfar_disbursement_next_page, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.bfar_disbursement_next.pack(side="left", padx=3)
        
        self.apply_filters()

    def bfar_disbursement_prev_page(self):
        self._current_page -= 1
        self._render_current_page()
    
    def bfar_disbursement_next_page(self):
        self._current_page += 1
        self._render_current_page()
        
        
    #Pagination
    def _on_tree_resize(self, event=None):
        new_height = event.height if event else self.tree.winfo_height()
        if not hasattr(self, '_last_tree_height') or abs(new_height - self._last_tree_height) > 30:
            self._last_tree_height = new_height
            self._current_page = 0
            self._render_current_page()

    def _render_current_page(self):
        
        row_height = 27
        tree_height = self.tree.winfo_height()
        page_size = max(5, tree_height // row_height)

        self.tree.delete(*self.tree.get_children())
        self.row_data_map = {}
        
        # total = len(self._filtered_ids)
        
        total = len(self._filtered_df)
        
        total_pages = max(1, (total + page_size - 1) // page_size)
        if self._current_page >= total_pages:
            self._current_page = max(0, total_pages - 1)

        offset = self._current_page * page_size
        #new
        page_df = self._filtered_df.iloc[offset:offset + page_size].copy()

        #page_df = fetch_fund_status_with_disbursements_by_ids_paginated(self._filtered_ids, offset, page_size)

        if not page_df.empty:
            page_df["obligation_amount"] = page_df["obligation_amount"].fillna(0)
            page_df["disbursement_amount"] = page_df["disbursement_amount"].fillna(0)
            for _, row in page_df.iterrows():
                row_dict = row.to_dict()
                for k, v in row_dict.items():
                    if pd.isna(v):
                        row_dict[k] = ""
                    if k in ("obligation_amount", "disbursement_amount") and v != "":
                        row_dict[k] = "{:,.2f}".format(float(v))
                item_id = self.tree.insert("", tk.END, values=[row_dict[col] for col in self.display_cols])
                self.row_data_map[item_id] = row_dict

        end = min(offset + page_size, total)
        start_display = offset + 1 if total > 0 else 0
        self.bfar_disbursement_record.set(f"Showing {start_display}-{end} of {total}")
        self.bfar_disbursement_page.set(f"Page {self._current_page + 1} of {total_pages}")

        self.bfar_disbursement_prev.config(state="normal" if self._current_page > 0 else "disabled")
        self.bfar_disbursement_next.config(state="normal" if self._current_page < total_pages - 1 else "disabled")




    # ---------- Insert rows and calculate totals ----------
    def insert_rows(self, df):
        self.tree.delete(*self.tree.get_children())
        self.row_data_map = {}

        # Replace NaN with 0 for amounts to avoid NaN totals
        df["obligation_amount"] = df["obligation_amount"].fillna(0)
        df["disbursement_amount"] = df["disbursement_amount"].fillna(0)

        for _, row in df.iterrows():
            row_dict = row.to_dict()
            for k, v in row_dict.items():
                if pd.isna(v):
                    row_dict[k] = ""
                # Format amounts with commas
                if k in ("obligation_amount", "disbursement_amount") and v != "":
                    row_dict[k] = "{:,.2f}".format(float(v))
            # Insert only display columns
            item_id = self.tree.insert("", tk.END, values=[row_dict[col] for col in self.display_cols])
            self.row_data_map[item_id] = row_dict

        # --- Totals ---
        unique_obligations = {}
        total_disbursement = 0.0

        for item_id in self.tree.get_children():
            row = self.row_data_map[item_id]

            ob_id = row.get("obligation_id")
            # Parse back formatted amounts to float
            obl_amt = float(str(row.get("obligation_amount") or "0").replace(",", ""))
            disb_amt = float(str(row.get("disbursement_amount") or "0").replace(",", ""))

            total_disbursement += disb_amt

            if ob_id not in unique_obligations:
                unique_obligations[ob_id] = obl_amt

        total_obligation = sum(unique_obligations.values())

        self.total_label.config(
            text=f"Total Obligations: {total_obligation:,.2f}    |    Total Disbursements: {total_disbursement:,.2f}"
        )

    # ---------- Apply filters ----------
    # def apply_filters(self, *args):
    #     filtered_df = self.df.copy()
    #     for col, var in self.filter_vars.items():
    #         val = var.get().strip()
    #         if val:
    #             filtered_df = filtered_df[
    #                 filtered_df[col].astype(str).str.contains(val, case=False, na=False)
    #             ]
    #     self.insert_rows(filtered_df)
    
    
    #Pagination
    def apply_filters(self, *args):
        filtered_df = self.df.copy()
        for col, var in self.filter_vars.items():
            val = var.get().strip()
            if val:
                filtered_df = filtered_df[
                    filtered_df[col].astype(str).str.contains(val, case=False, na=False)
                ]
                
        filtered_df["obligation_amount"] = filtered_df["obligation_amount"].fillna(0)
        filtered_df["disbursement_amount"] = filtered_df["disbursement_amount"].fillna(0)

        unique_obligations = {}
        total_disbursement = 0.0
        for _, row in filtered_df.iterrows():
            ob_id = row.get("obligation_id")
            obl_amt = float(row.get("obligation_amount") or 0)
            disb_amt = float(row.get("disbursement_amount") or 0)
            total_disbursement += disb_amt
            if ob_id not in unique_obligations:
                unique_obligations[ob_id] = obl_amt
        total_obligation = sum(unique_obligations.values())

        self.total_label.config(
            text=f"Total Obligations: {total_obligation:,.2f}    |    Total Disbursements: {total_disbursement:,.2f}"
        )

        # self._filtered_ids = list(dict.fromkeys(filtered_df["obligation_id"].tolist()))
        self._filtered_df = filtered_df.reset_index(drop=True)
        self._current_page = 0
        self._render_current_page()
        


    # ---------- Double-click edit ----------
    def on_double_click(self, event):
        item_id = self.tree.identify_row(event.y)
        if item_id:
            self.open_edit_popup(item_id)

    def open_edit_popup(self, item_id):
        values = list(self.tree.item(item_id, "values"))

        popup = ctk.CTkToplevel(self)
        popup.withdraw()
        popup.title("Edit Record")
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

        # ---------- Header ----------
        header = ctk.CTkFrame(popup, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(
            title_box, text="Obligation & Disbursement Record",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(title_box, text="Review the details of this record below", font=ctk.CTkFont(family="Segoe UI", size=12), text_color="#D6E6F5", anchor="w",).pack(fill="x")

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
        columns_row.grid_columnconfigure(0, weight=1, uniform="cols")
        columns_row.grid_columnconfigure(1, weight=1, uniform="cols")
        columns_row.grid_columnconfigure(2, weight=1, uniform="cols")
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

        def make_field_wrapper(card, label_text):
            wrapper = ctk.CTkFrame(card, fg_color="transparent")
            wrapper.pack(fill="x", padx=18, pady=6)
            ctk.CTkLabel(wrapper, text=label_text, font=font_field,
                         text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
            return wrapper

        def forward_scroll(event):
            content_frame._parent_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"

        allotment_card = make_card(columns_row, "Allotment Details", 0, (0, 6))
        obligation_card = make_card(columns_row, "Obligation Details", 1, (6, 6))
        disbursement_card = make_card(columns_row, "Disbursement Details", 2, (6, 0))

        entries = {}

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT office_name FROM offices ORDER BY office_name")
        division_options = [row[0] for row in cursor.fetchall()]
        cursor.execute("SELECT source FROM funding_sources ORDER BY source")
        funding_options = [row[0] for row in cursor.fetchall()]
        cursor.execute("SELECT code, description FROM uacs ORDER BY code")
        uacs_options = cursor.fetchall()
        cursor.execute("SELECT PAP_MFO FROM PAP_MFO ORDER BY PAP_MFO")
        mfo_options = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        code_to_desc = {c[0]: c[1] for c in uacs_options}
        desc_to_code = {c[1]: c[0] for c in uacs_options}

        field_labels = {
            "division_office": "Division Office",
            "funding_source": "Funding Source",
            "uacs_code": "UACS Code",
            "uacs_description": "UACS Description",
            "MFO_PAP": "MFO/PAP",
            "obligation_date": "Obligation Date",
            "en_no": "Earmark No.",
            "ors_burs_no": "ORS/BURS No",
            "payee": "Payee",
            "obligation_particulars": "Obligation Particulars",
            "obligation_amount": "Obligation Amount",
            "disbursement_date": "Disbursement Date",
            "dv_no": "DV No",
            "disbursement_particulars": "Disbursement Particulars",
            "disbursement_amount": "Disbursement Amount",
        }
        allotment_columns = ["division_office", "funding_source", "uacs_code", "uacs_description", "MFO_PAP"]
        obligation_columns = ["obligation_date", "en_no", "ors_burs_no", "payee", "obligation_particulars", "obligation_amount"]
        disbursement_columns = ["disbursement_date", "dv_no", "disbursement_particulars", "disbursement_amount"]

        # Safety net: any column not listed above still gets a widget (save_changes needs entries[col] for every column)
        for col in self.display_cols:
            if col not in allotment_columns and col not in obligation_columns and col not in disbursement_columns:
                disbursement_columns.append(col)

        def create_widget(parent, col_name, value):
            if col_name == "division_office":
                var = tk.StringVar(value=value)
                cb = ttk.Combobox(parent, textvariable=var, values=division_options, state="readonly", font=font_label)
                cb.pack(fill="x", ipady=3)
                cb.bind("<MouseWheel>", forward_scroll)

            elif col_name == "funding_source":
                var = tk.StringVar(value=value)
                cb = ttk.Combobox(parent, textvariable=var, values=funding_options, state="readonly", font=font_label)
                cb.pack(fill="x", ipady=3)
                cb.bind("<MouseWheel>", forward_scroll)

            elif col_name == "uacs_code":
                var = tk.StringVar(value=value)
                cb = ttk.Combobox(parent, textvariable=var, values=list(code_to_desc.keys()), state="readonly", font=font_label)
                cb.pack(fill="x", ipady=3)
                cb.bind("<MouseWheel>", forward_scroll)
                # Auto-update description when code changes
                def on_code_change(event):
                    desc_var = entries.get("uacs_description")
                    if desc_var:
                        desc_var.set(code_to_desc.get(var.get(), ""))
                cb.bind("<<ComboboxSelected>>", on_code_change)

            elif col_name == "uacs_description":
                var = tk.StringVar(value=value)
                cb = ttk.Combobox(parent, textvariable=var, values=list(desc_to_code.keys()), state="readonly", font=font_label)
                cb.pack(fill="x", ipady=3)
                cb.bind("<MouseWheel>", forward_scroll)
                # Auto-update code when description changes
                def on_desc_change(event):
                    code_var = entries.get("uacs_code")
                    if code_var:
                        code_var.set(desc_to_code.get(var.get(), ""))
                cb.bind("<<ComboboxSelected>>", on_desc_change)

            elif col_name == "MFO_PAP":
                var = tk.StringVar(value=value)
                cb = ttk.Combobox(parent, textvariable=var, values=mfo_options, state="readonly", font=font_label)
                cb.pack(fill="x", ipady=3)
                cb.bind("<MouseWheel>", forward_scroll)

            elif "date" in col_name.lower():
                var = tk.StringVar(value=value)
                cal = tkcalendar.DateEntry(
                    parent,
                    textvariable=var,
                    date_pattern="yyyy-mm-dd",
                    font=font_label,
                    background="#185FA5",
                    foreground="white",
                    borderwidth=2
                )
                cal.pack(fill="x", ipady=3)

            else:
                if len(str(value)) > 40:
                    text = tk.Text(parent, height=4, wrap="word", font=("Segoe UI", 12), bd=1, relief="solid")
                    text.insert("1.0", value)
                    text.pack(fill="x")
                    return text
                else:
                    var = tk.StringVar(value=value)
                    entry = ctk.CTkEntry(parent, textvariable=var, height=34, font=font_value)
                    entry.pack(fill="x")
            return var

        # Create popup labels & widgets
        for col in allotment_columns:
            if col in self.display_cols:
                column_value = values[self.display_cols.index(col)]
                field_wrapper = make_field_wrapper(allotment_card, field_labels.get(col, col))
                entries[col] = create_widget(field_wrapper, col, column_value)
        ctk.CTkFrame(allotment_card, height=8, fg_color="transparent").pack()

        for col in obligation_columns:
            if col in self.display_cols:
                column_value = values[self.display_cols.index(col)]
                field_wrapper = make_field_wrapper(obligation_card, field_labels.get(col, col))
                entries[col] = create_widget(field_wrapper, col, column_value)
        ctk.CTkFrame(obligation_card, height=8, fg_color="transparent").pack()

        for col in disbursement_columns:
            if col in self.display_cols:
                column_value = values[self.display_cols.index(col)]
                field_wrapper = make_field_wrapper(disbursement_card, field_labels.get(col, col))
                entries[col] = create_widget(field_wrapper, col, column_value)
        ctk.CTkFrame(disbursement_card, height=8, fg_color="transparent").pack()

        def save_changes():
            new_values = []
            for col in self.display_cols:
                val = entries[col]
                if isinstance(val, tk.Text):
                    new_values.append(val.get("1.0", "end").strip())
                else:
                    new_values.append(val.get())
            self.tree.item(item_id, values=new_values)
            popup.destroy()

        # Buttons (side="right": first packed = rightmost)
        ctk.CTkButton(
            button_frame, text="Close", command=popup.destroy,
            fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
        ).pack(side="right", padx=(10, 0))

        # Save was commented out in the original, so it stays off. Uncomment to enable:
        # ctk.CTkButton(
        #     button_frame, text="Save", command=save_changes,
        #     fg_color="#1D9E75", hover_color="#17805e",
        #     width=110, height=36, corner_radius=8,
        #     font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        # ).pack(side="right")

        popup_width = 1200
        popup.update_idletasks()

        window_scale = popup._get_window_scaling()

        body_padding_px = 60
        needed_height_px = header.winfo_reqheight() + columns_row.winfo_reqheight() + footer.winfo_reqheight() + body_padding_px
        max_height_px = popup.winfo_screenheight() - 120
        if needed_height_px > max_height_px:
            popup_height_px = max_height_px
        else:
            popup_height_px = needed_height_px

        popup_height = int(popup_height_px / window_scale)

        popup_width_px = int(popup_width * window_scale)
        center_x = (popup.winfo_screenwidth() // 2) - (popup_width_px // 2)
        center_y = max(0, ((popup.winfo_screenheight() - popup_height_px) // 2) - 30)
        
        popup.geometry(f"{popup_width}x{popup_height}+{center_x}+{center_y}")
        popup.deiconify()
        popup.lift()
        popup.focus_force()
        popup.after(50, popup.grab_set)

##        tk.Button(btn_frame, text="💾 Save", bg="#4caf50", fg="white",
##                  font=("Arial", 11, "bold"), padx=10, pady=5,
##                  command=save_changes).grid(row=0, column=0, padx=10, sticky="ew")
##
##        tk.Button(btn_frame, text="❌ Cancel", bg="#f44336", fg="white",
##                  font=("Arial", 11, "bold"), padx=10, pady=5,
##                  command=popup.destroy).grid(row=0, column=1, padx=10, sticky="ew")


# ================= Run standalone =================
if __name__ == "__main__":
    root = tk.Tk()
    root.title("📊 Disbursements View")
    root.geometry("1200x600")

    app = BFAR_disbursements(root)
    app.pack(fill="both", expand=True)

    root.mainloop()
