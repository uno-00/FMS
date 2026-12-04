import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import pyodbc
import configparser, os, socket, warnings
from datetime import date
from tkcalendar import DateEntry
import configparser
import os
import pyodbc
from reportlab.pdfgen import canvas as _canvas
from reportlab.lib.pagesizes import landscape as _landscape, A3 as _A3
from reportlab.lib.units import cm as _cm


# Silence pandas SQLAlchemy warning (pyodbc works fine)
warnings.filterwarnings(
    "ignore",
    category=UserWarning,
    message="pandas only supports SQLAlchemy connectable"
)

# ---------------- DB connection ----------------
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


#page number
class NumberedCanvas(_canvas.Canvas):
    def __init__(self, *args, **kwargs):
        _canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []
    
    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()
    
    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_page_number(total_pages)
            _canvas.Canvas.showPage(self)
        _canvas.Canvas.save(self)
        
    def _draw_page_number(self, total_pages):
        page_width, page_height = _landscape(_A3)
        self.setFont("Helvetica", 8)
        self.drawRightString(
            page_width  - 1 * _cm,
            0.5 * _cm, 
            f"Page {self._pageNumber} of {total_pages}"
        )


# ---------------- helper ----------------
def categorize_uacs(uacs_code):
    s = str(uacs_code) if pd.notna(uacs_code) else ""
    if s.startswith("501"):
        return "PS"
    if s.startswith("502"):
        return "MOOE"
    if s.startswith("506"):
        return "CO"
    return "Other"


# ---------------- The Frame ----------------
class AllotmentSummaryForm(tk.Frame):
    def __init__(self, parent, connection=None, dark_mode=False, bg=None, fg=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.connection = connection
        self.dark_mode = dark_mode

        self.bg = bg or ("#2c3e50" if dark_mode else "#f0f0f0")
        self.fg = fg or ("white" if dark_mode else "black")

        self.config(bg=self.bg)

        # Example for Treeview
        style = ttk.Style()
        style.configure("Treeview", background=self.bg, foreground=self.fg, fieldbackground=self.bg)




        # DB connection (kept open for the session)
        try:
            self.conn = get_connection()
        except Exception as e:
            messagebox.showerror("DB Connection Error", str(e))
            raise

        self._suppress_events = False
        self.base_df = pd.DataFrame()  # raw loaded dataframe (from DB for date range)
        self.displayed_df = pd.DataFrame()  # pivoted/display dataframe used for the tree

        self._create_style()
        self._create_widgets()

        # initial load
        self.refresh_data()

    def _create_style(self):
        style = ttk.Style(self)
        style.configure("Treeview.Heading", font=("TkDefaultFont", 10, "bold"))
        style.configure("Treeview", rowheight=22)

    def _create_widgets(self):
        # Top filters: Date From / To
        date_frame = ttk.Frame(self)
        date_frame.pack(fill="x", padx=6, pady=(6, 0))

        ttk.Label(date_frame, text="From:").pack(side="left", padx=(0, 6))
        self.from_date = DateEntry(date_frame, width=12)
        self.from_date.set_date(date(date.today().year, 1, 1))
        self.from_date.pack(side="left", padx=(0, 12))
        self.from_date.bind("<<DateEntrySelected>>", lambda e: self._on_date_change())
        self.from_date.bind("<FocusOut>", lambda e: self._on_date_change())

        ttk.Label(date_frame, text="To:").pack(side="left", padx=(0, 6))
        self.to_date = DateEntry(date_frame, width=12)
        self.to_date.set_date(date.today())
        self.to_date.pack(side="left", padx=(0, 12))
        self.to_date.bind("<<DateEntrySelected>>", lambda e: self._on_date_change())
        self.to_date.bind("<FocusOut>", lambda e: self._on_date_change())

        # Filters + Export in one row
        filter_frame = ttk.Frame(self)
        filter_frame.pack(fill="x", padx=6, pady=6)

        # Funding Source
        ttk.Label(filter_frame, text="Funding Source:").pack(side="left", padx=(0, 6))
        self.funding_var = tk.StringVar(value="All")
        self.funding_cb = ttk.Combobox(filter_frame, textvariable=self.funding_var, state="readonly", width=25)
        self.funding_cb.pack(side="left", padx=(0, 12))
        self.funding_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        # Allotment Class
        ttk.Label(filter_frame, text="Allotment Class:").pack(side="left", padx=(0, 6))
        self.class_var = tk.StringVar(value="All")
        self.class_cb = ttk.Combobox(
            filter_frame,
            textvariable=self.class_var,
            state="readonly",
            values=["All", "PS", "MOOE", "CO"],
            width=8
        )
        self.class_cb.pack(side="left", padx=(0, 12))
        self.class_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        # 🔍 Search filter
        ttk.Label(filter_frame, text="Search:").pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_frame, textvariable=self.search_var, width=25)
        search_entry.pack(side="left", padx=(0, 12))
        self.search_var.trace("w", lambda *a: self.apply_filters())

        # Status filter
        ttk.Label(filter_frame, text="Status:").pack(side="left", padx=(0, 6))
        self.status_var = tk.StringVar(value="All")
        self.status_cb = ttk.Combobox(
            filter_frame,
            textvariable=self.status_var,
            state="readonly",
            values=["All", "Original", "Adjustment"],
            width=12
        )
        self.status_cb.pack(side="left", padx=(0, 12))
        self.status_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        # Export dropdown
        self.export_btn = ttk.Menubutton(filter_frame, text="Export", direction="below")
        menu = tk.Menu(self.export_btn, tearoff=False)
        menu.add_command(label="Export to Excel", command=self._export_to_excel)
        menu.add_command(label="Export to PDF", command=self._export_to_pdf)
        self.export_btn["menu"] = menu
        self.export_btn.pack(side="left")

        # Treeview area (tree + scrollbars)
        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=6, pady=6)

        self.tree = ttk.Treeview(tree_frame, show="headings")
        self.tree.grid(row=0, column=0, sticky="nsew")

        self.vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.vsb.grid(row=0, column=1, sticky="ns")

        self.hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.hsb.grid(row=1, column=0, sticky="ew")

        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        self.tree.configure(xscrollcommand=self.hsb.set, yscrollcommand=self.vsb.set)

        if self.dark_mode:
            odd_bg = "#34495e"   # dark bluish gray
            even_bg = "#2c3e50"  # darker background
            subtotal_bg = "#3d5c3d"   # dark green shade
            grandtotal_bg = "#5c3d2e" # dark brown/orange shade
            fg_color = "white"
        else:
            odd_bg = "#f7f7f7"
            even_bg = "white"
            subtotal_bg = "#dfeecd"
            grandtotal_bg = "#ffd29a"
            fg_color = "black"

        self.tree.tag_configure("oddrow", background=odd_bg, foreground=fg_color)
        self.tree.tag_configure("evenrow", background=even_bg, foreground=fg_color)
        self.tree.tag_configure("subtotal", background=subtotal_bg, foreground=fg_color, font=("TkDefaultFont", 9, "bold"))
        self.tree.tag_configure("grandtotal", background=grandtotal_bg, foreground=fg_color, font=("TkDefaultFont", 10, "bold"))

    # ----------------- Data loading and filtering -----------------
    def _on_date_change(self):
        # called when date range changed: must reload from DB
        # small debounce via suppress flag not required, set directly
        self.refresh_data()

    def refresh_data(self):
        """Query DB using date range and populate base_df, funding source list, then apply filters."""
        try:
            start_date = self.from_date.get_date()
            end_date = self.to_date.get_date()
            query = """
                SELECT [Funding Source], [Allotment Class], [PAP/MFO], [UACS Code], [UACS Description], [Amount], [Date], [Status]
                FROM BudgetAllotments
                WHERE [Date] BETWEEN ? AND ?
            """
            df = pd.read_sql(query, self.conn, params=[start_date, end_date])
        except Exception as e:
            messagebox.showerror("Database error", f"Failed to load data:\n{e}")
            self.base_df = pd.DataFrame()
            self.displayed_df = pd.DataFrame()
            self._clear_tree()
            return

        # Normalize column names
        df = df.rename(columns={
            "Funding Source": "FundingSource",
            "Allotment Class": "AllotmentClass",
            "PAP/MFO": "PAP_MFO",
            "UACS Code": "UACS Code",
            "UACS Description": "UACS Description",
            "Amount": "Amount",
            "Date": "Date",
            "Status": "Status"        
        })

        # ensure text types
        df["UACS Code"] = df["UACS Code"].astype(str).fillna("")
        df["UACS Description"] = df["UACS Description"].astype(str).fillna("")
        df["PAP_MFO"] = df["PAP_MFO"].astype(str).fillna("")

        # add category for easier filtering/grouping
        df["Category"] = df["UACS Code"].apply(categorize_uacs)

        self.base_df = df

        # populate funding source combobox without triggering apply_filters event
        self._suppress_events = True
        try:
            funding_sources = ["All"] + sorted(self.base_df["FundingSource"].dropna().unique().tolist())
            self.funding_cb["values"] = funding_sources
            # keep previously selected if available
            current = self.funding_var.get()
            if current in funding_sources:
                self.funding_cb.set(current)
            else:
                self.funding_cb.current(0)
        finally:
            self._suppress_events = False

        # apply filters and refresh display
        self.apply_filters()

    def apply_filters(self):
        """Filter base_df using Funding Source, Allotment Class, Status, Search, and build pivoted displayed_df."""
        if getattr(self, "_suppress_events", False):
            return

        df = self.base_df.copy()

        # Funding Source filter
        fs = self.funding_var.get()
        if fs and fs != "All":
            df = df[df["FundingSource"] == fs]

        # Allotment Class filter
        cls = self.class_var.get()
        if cls in ["PS", "MOOE", "CO"]:
            df = df[df["Category"] == cls]

        # Status filter
        status = self.status_var.get()
        if status and status != "All":
            df = df[df["Status"] == status]

        # 🔍 Search filter
        search_text = self.search_var.get().strip().lower()
        if search_text:
            df = df[
                df["FundingSource"].str.lower().str.contains(search_text, na=False) |
                df["AllotmentClass"].str.lower().str.contains(search_text, na=False) |
                df["PAP_MFO"].str.lower().str.contains(search_text, na=False) |
                df["UACS Code"].str.lower().str.contains(search_text, na=False) |
                df["UACS Description"].str.lower().str.contains(search_text, na=False)
            ]

        if df.empty:
            self.displayed_df = pd.DataFrame()
            self._clear_tree()
            return

        # pivot to have PAP/MFO as columns, index = Category, UACS Code, UACS Description
        pivot = pd.pivot_table(
            df,
            values="Amount",
            index=["Category", "UACS Code", "UACS Description"],
            columns="PAP_MFO",
            aggfunc="sum",
            fill_value=0
        ).reset_index()

        pivot.columns = [col if not isinstance(col, tuple) else ' '.join(col).strip() for col in pivot.columns]

        index_cols = ["Category", "UACS Code", "UACS Description"]
        numeric_cols = [c for c in pivot.columns if c not in index_cols]
        if numeric_cols:
            non_zero_cols = [c for c in numeric_cols if pivot[c].sum() != 0]
            pivot = pivot[index_cols + non_zero_cols]
        else:
            pivot = pivot[index_cols]

        self.displayed_df = pivot
        self._populate_tree_from_display_df()

    # ----------------- Tree population -----------------
    def _clear_tree(self):
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = []
        # clear headings
        for col in self.tree["columns"]:
            self.tree.heading(col, text="")

    def _populate_tree_from_display_df(self):
        self._clear_tree()
        df = self.displayed_df
        if df.empty:
            return

        # --- Add Row Total column dynamically ---
        index_cols = ["Category", "UACS Code", "UACS Description"]
        numeric_cols = [c for c in df.columns if c not in index_cols]
        if numeric_cols:
            df = df.copy()
            df["Row Total"] = df[numeric_cols].sum(axis=1)

        cols = list(df.columns)
        self.tree["columns"] = cols

        # configure columns
        for col in cols:
            if col not in ["Category", "UACS Code", "UACS Description"]:
                self.tree.heading(col, text=col, anchor="e")
                self.tree.column(col, anchor="e", width=120, stretch=False)
            else:
                self.tree.heading(col, text=col, anchor="w")
                self.tree.column(col, anchor="center", width=120, stretch=False)

        # insertion: grouped by Category
        category_order = ["PS", "MOOE", "CO", "Other"]
        data_row_counter = 0
        grand_totals = None

        for cat in category_order:
            group = df[df["Category"] == cat]
            if group.empty:
                continue

            # insert data rows
            for _, row in group.iterrows():
                values = []
                for col in cols:
                    v = row[col]
                    if col not in ["Category", "UACS Code", "UACS Description"]:
                        try:
                            v = f"{float(v):,.2f}"
                        except Exception:
                            v = ""
                    values.append(v)
                tag = "evenrow" if (data_row_counter % 2 == 0) else "oddrow"
                self.tree.insert("", "end", values=values, tags=(tag,))
                data_row_counter += 1

            # subtotal row
            if numeric_cols:
                subtotal_series = group[numeric_cols].sum(numeric_only=True)
                row_total_val = subtotal_series.sum()
                subtotal_values = []
                for col in cols:
                    if col == "UACS Description":
                        subtotal_values.append(f"Subtotal ({cat})")
                    elif col in numeric_cols:
                        val = subtotal_series.get(col, 0.0)
                        subtotal_values.append(f"{val:,.2f}")
                    elif col == "Row Total":
                        subtotal_values.append(f"{row_total_val:,.2f}")
                    else:
                        subtotal_values.append("")
                self.tree.insert("", "end", values=subtotal_values, tags=("subtotal",))

            # accumulate grand total
            if grand_totals is None:
                grand_totals = subtotal_series if numeric_cols else pd.Series(dtype=float)
            else:
                grand_totals = grand_totals.add(subtotal_series, fill_value=0)

        # grand total row
        if grand_totals is not None and len(grand_totals) > 0:
            row_total_val = grand_totals.sum()   # ✅ recalc Row Total
            grand_values = []
            for col in cols:
                if col == "UACS Description":
                    grand_values.append("GRAND TOTAL")
                elif col in numeric_cols:
                    grand_values.append(f"{grand_totals.get(col, 0.0):,.2f}")
                elif col == "Row Total":
                    grand_values.append(f"{row_total_val:,.2f}")
                else:
                    grand_values.append("")
            self.tree.insert("", "end", values=grand_values, tags=("grandtotal",))

    # ----------------- Export -----------------
    def _export_to_excel(self):
        # export exactly what is visible in the Treeview (including subtotal/grandtotal rows)
        cols = self.tree["columns"]
        if not cols:
            messagebox.showinfo("Export", "Nothing to export.")
            return

        rows = []
        for iid in self.tree.get_children():
            vals = self.tree.item(iid, "values")
            rows.append(list(vals))

        if not rows:
            messagebox.showinfo("Export", "Nothing to export.")
            return

        # Build DataFrame with header
        export_df = pd.DataFrame(rows, columns=cols)

        file = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel Files", "*.xlsx")])
        if not file:
            return
        try:
            export_df.to_excel(file, index=False)
            messagebox.showinfo("Export", f"Exported to Excel:\n{file}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export:\n{e}")

    def _export_to_pdf(self):
        from reportlab.lib.pagesizes import  A3, landscape
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        
        # FOLIO_LANDSCAPE = landscape((612, 936))

        cols = self.tree["columns"]
        if not cols:
            messagebox.showinfo("Export", "Nothing to export.")
            return
        
        allotment_summary_header = {
            "200027000 Exhibitions": "200027000",
            "200035000 USAF": "200035000",
            "200036000 Caysasay Church": "200036000",
            "200037000 Kabayan Phase II": "200037000",
            "200038000 NM Complex Completion": "200038000",
            "200039000 Continuation General Aniceto Lacson": "200039000",
            "200041000 Development Kalibo Akla Phase I": "200041000",
            "200042000 Dev't of NMP Koronadal & Lake Sebu Phase I": "200042000",
            "200043000 Boljoon Complex Phase I": "200043000",
            "200044000 Dev't Paoy Ilocos Norte": "200044000",
            "200049000 NMP General Aniceto Lacson Ancestra Talisay City, Negros occidental (Phase 2)": "200049000",
            "200052000 Development of NMP Kalibo, Aklan (Phase 2)": "200052000",
            "200054000 Development of NMP Koronadal and Lake Sebu, South": "200054000",
            "200062000 Exhibitions and Fit-out Northen Luzon National Museums": "200062000"
        }

        # rows = [cols]
        rows = [[allotment_summary_header.get(col, col) for col in cols]]
        for iid in self.tree.get_children():
            row = list(self.tree.item(iid, "values"))

            # Wrap UACS Description in a Paragraph so it can word-wrap in PDF
            try:
                desc_index = cols.index("UACS Description")
                styles = getSampleStyleSheet()
                styleN = ParagraphStyle(
                    "Normal",
                    parent=styles["Normal"],
                    wordWrap="CJK",
                    fontSize=9,     # base font size (will auto-scale later)
                    leading=11,
                )
                row[desc_index] = Paragraph(str(row[desc_index]), styleN)
            except ValueError:
                pass

            rows.append(row)

        file = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")])
        if not file:
            return

        # FOLIO SIZE
        page_width, page_height = landscape(A3)
        usable_width = page_width - (2 * cm)
        
        column_width = {
            "Category": 6.40 * cm,
            "UACS Code": 7.70 * cm,
            "UACS Description": 15.30 * cm,    
            "100010000": 7.40 * cm,
            "100020000": 7.00 * cm,
            "200010000": 7.00 * cm,
            "200027000 Exhibitions": 7.10 * cm,
            "200035000 USAF": 7.00 * cm,
            "200036000 Caysasay Church": 7.30 * cm, 
            "200037000 Kabayan Phase II": 6.30 * cm,
            "200038000 NM Complex Completion": 6.70 * cm, 
            "200039000 Continuation General Aniceto Lacson": 6.70 * cm, 
            "200041000 Development Kalibo Akla Phase I": 6.70 * cm, 
            "200042000 Dev't of NMP Koronadal & Lake Sebu Phase I": 6.70 * cm,  
            "200043000 Boljoon Complex Phase I": 6.70 * cm, 
            "200044000 Dev't Paoy Ilocos Norte": 6.70 * cm, 
            "200049000 NMP General Aniceto Lacson Ancestra Talisay City, Negros occidental (Phase 2)": 6.70 * cm,
            "200052000 Development of NMP Kalibo, Aklan (Phase 2)": 6.70 * cm, 
            "200054000 Development of NMP Koronadal and Lake Sebu, South": 6.70 * cm, 
            "200062000 Exhibitions and Fit-out Northen Luzon National Museums": 6.70 * cm,
            "301010000": 7.30 * cm,
            "302010000": 7.20 * cm,
            "Row Total": 7.50 * cm
             
        }

        # Allocate more width to description, spread rest equally
        base_widths = []
        for col in cols:
            # print(col, column_width.get(col, "Missing"))
            if col == "UACS Description":
                base_widths.append(usable_width * 0.3)  # 30% for description
            else:
                base_widths.append(usable_width * 0.7 / (len(cols) - 1))



        # table_width = sum(base_widths)
        # scale_factor = usable_width / table_width if table_width > usable_width else 1.0
        raw_widths = [column_width.get(col.strip(), 80) for col in cols]
        total = sum(raw_widths)
        scale_factor = usable_width / total 
        base_widths = [w * scale_factor for w in raw_widths]
        
        
        
        font_size = max(6, int(10 * scale_factor))
        header_font = 6
        
        styles = getSampleStyleSheet()
        header_style = ParagraphStyle("HeaderBold", parent=styles["Normal"],
                                      fontName="Helvetica-Bold", fontSize=header_font, alignment=0, wordWrap="CJK")
        rows[0] = [Paragraph(str(cell), header_style) for cell in rows[0]]
        
        table = Table(rows, colWidths=base_widths)
        
        style = TableStyle([
            ("GRID", (0,0), (-1,-1), 0.5, colors.black),
            ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
            ("ALIGN", (1,1), (-1,-1), "RIGHT"),
            ("ALIGN", (0,0), (1,-1), "CENTER"),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("FONTSIZE", (0,0), (-1,-1), font_size),
            ("LEADING", (0,0), (-1,-1), font_size+2),
        ])

        table.setStyle(style)

        # style = TableStyle([
        #     ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        #     ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        #     ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        #     ("ALIGN", (0, 0), (1, -1), "CENTER"),   # Category + UACS Code
        #     ("VALIGN", (0, 0), (-1, -1), "TOP"),
        #     ("FONTSIZE", (0, 0), (-1, -1), font_size),
        #     ("LEADING", (0, 0), (-1, -1), font_size + 2),
        # ])
        # table.setStyle(style)
        
        legend = getSampleStyleSheet()
        legend_style = ParagraphStyle("Legend", parent=legend["Normal"], fontSize=7, leading=10)
        legend_items = [
            ("200027000", "Exhibitions"),
            ("200035000", "USAF"),
            ("200036000", "Caysasay Church"),
            ("200037000", "Kabayan Phase II"),
            ("200038000",  "NM Complex Completion"),
            ("200039000", "Continuation General Aniceto Lacson"),
            ("200041000", "Development Kalibo Aklan Phase I"),
            ("200042000", "Development of NMP Koronadal and Lake Sebu Phase I"),
            ("200043000", "Boljoon Complex Phase I"),
            ("200044000", "Development Paoy Ilocos Norte"),
            ("200049000", "NMP General Aniceto Lacson Ancestra Talisay City, Negros occidental (Phase 2)"),
            ("200052000", "Development of NMP Kalibo Aklan (Phase 2)"),
            ("200054000", "Development of NMP Koronadal and Lake Sebu, South"),
            ("200062000", "Exhibitions and Fit-out Northern Luzon National Museums")
            ]
        
        legend_data = [[Paragraph("<b>Legend </b>", legend_style)]] + [[Paragraph(f"{code} - {desc}", legend_style)]
        for code, desc in legend_items
        ]
        legend_table = Table(legend_data, colWidths=usable_width)
        legend_table.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
        ]))
            
        # Build PDF
        doc = SimpleDocTemplate(file, pagesize=landscape(A3), leftMargin=1*cm, rightMargin=1*cm, topMargin=1*cm, bottomMargin=1*cm)

        try:
            doc.build([table, Spacer(1, 0.3*cm), legend_table], canvasmaker=NumberedCanvas)
            messagebox.showinfo("Export", f"Exported to PDF:\n{file}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export:\n{e}")





# ----------------- Standalone launcher -----------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Allotment Summary")
    root.geometry("1200x700")
    app = AllotmentSummaryForm(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
