import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import pyodbc
import configparser, os, socket, warnings
from datetime import date, datetime
from tkcalendar import DateEntry
import configparser
import os
import pyodbc
from reportlab.platypus import Spacer
from reportlab.pdfgen import canvas as _canvas
from reportlab.lib.pagesizes import landscape as _landscape, A3 as _A3
from reportlab.lib.units import cm as _cm


# Silence pandas SQLAlchemy warning (pyodbc works fine)
warnings.filterwarnings(
    "ignore",
    category=UserWarning,
    message="pandas only supports SQLAlchemy connectable"
)

pd.set_option('future.no_silent_downcasting', True)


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
            page_width - 1 *  _cm,
            0.5 * _cm,
            f"Page {self._pageNumber} of {total_pages}"
        )
        

# ---------------- Helper ----------------
def allotment_class_from_uacs(uacs_code: str) -> str:
    s = str(uacs_code) if pd.notna(uacs_code) else ""
    if s.startswith("501"):
        return "PS"
    if s.startswith("502"):
        return "MOOE"
    if s.startswith("506"):
        return "CO"
    return "Other"

# ---------------- The Frame ----------------
class AllotmentBalanceForm(tk.Frame):
    """
    Displays balances per UACS (rows) vs PAP/MFO (columns):
    Balance = SUM(Allotments) - SUM(Obligations)

    Filters:
      - Year (defaults to current year)
      - Funding Source
      - Allotment Class (derived from UACS: 501=PS, 502=MOOE, 506=CO)
      - Search (Funding Source / PAP_MFO / UACS / Description)

    Shows subtotal rows per Allotment Class and a Grand Total row.
    """

    def __init__(self, parent, connection=None, dark_mode=False, bg=None, fg=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.connection = connection
        self.dark_mode = dark_mode

        self.bg = bg or ("#2c3e50" if dark_mode else "#f0f0f0")
        self.fg = fg or ("white" if dark_mode else "black")
        self.config(bg=self.bg)

        # DB connection (kept open for the session)
        try:
            self.conn = get_connection()
        except Exception as e:
            messagebox.showerror("DB Connection Error", str(e))
            raise

        self._suppress_events = False
        self.base_df = pd.DataFrame()      # merged long-form balances
        self.displayed_df = pd.DataFrame() # pivoted for display

        self._create_style()
        self._create_widgets()

        # initial load
        self.refresh_data()

    def _create_style(self):
        style = ttk.Style(self)
        style.configure("Treeview.Heading", font=("TkDefaultFont", 10, "bold"))
        style.configure("Treeview", rowheight=22)

    def _create_widgets(self):
        # --- Top filter row: From / To ---
        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=(6, 0))

        ttk.Label(top, text="From:").pack(side="left", padx=(0, 6))
        self.from_date = DateEntry(top, width=12)
        self.from_date.pack(side="left", padx=(0, 10))
        # Default = Jan 1 of current year
        self.from_date.set_date(date(date.today().year, 1, 1))

        ttk.Label(top, text="To:").pack(side="left", padx=(0, 6))
        self.to_date = DateEntry(top, width=12)
        self.to_date.pack(side="left", padx=(0, 10))
        # Default = today
        self.to_date.set_date(date.today())

        # Button to apply filter
        ttk.Button(top, text="Apply", command=self.refresh_data).pack(side="left", padx=10)

        # --- Second filter row: Funding, Class, Search, Export ---
        filt = ttk.Frame(self)
        filt.pack(fill="x", padx=6, pady=6)

        ttk.Label(filt, text="Funding Source:").pack(side="left", padx=(0, 6))
        self.funding_var = tk.StringVar(value="All")
        self.funding_cb = ttk.Combobox(filt, textvariable=self.funding_var, state="readonly", width=25)
        self.funding_cb.pack(side="left", padx=(0, 12))
        self.funding_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        ttk.Label(filt, text="Allotment Class:").pack(side="left", padx=(0, 6))
        self.class_var = tk.StringVar(value="All")
        self.class_cb = ttk.Combobox(
            filt,
            textvariable=self.class_var,
            state="readonly",
            values=["All", "PS", "MOOE", "CO"],
            width=8,
        )
        self.class_cb.pack(side="left", padx=(0, 12))
        self.class_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        ttk.Label(filt, text="Search:").pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filt, textvariable=self.search_var, width=25)
        search_entry.pack(side="left", padx=(0, 12))
        self.search_var.trace("w", lambda *a: self.apply_filters())

        # Export dropdown
        self.export_btn = ttk.Menubutton(filt, text="Export", direction="below")
        menu = tk.Menu(self.export_btn, tearoff=False)
        menu.add_command(label="Export to Excel", command=self._export_to_excel)
        menu.add_command(label="Export to PDF", command=self._export_to_pdf)
        self.export_btn["menu"] = menu
        self.export_btn.pack(side="left")

        # --- Treeview ---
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

        # Treeview row colors
        if self.dark_mode:
            odd_bg = "#34495e"
            even_bg = "#2c3e50"
            subtotal_bg = "#3d5c3d"
            grandtotal_bg = "#5c3d2e"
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
    def _get_available_years(self):
        try:
            query = """
                SELECT DISTINCT YEAR([Date]) AS Year FROM BudgetAllotments
                UNION
                SELECT DISTINCT YEAR(o.date_created) FROM obligations o
                ORDER BY Year DESC
            """
            df = pd.read_sql(query, self.conn)
            years = [str(int(y)) for y in df["Year"] if pd.notna(y)]
            return ["All"] + years  # prepend "All"
        except Exception as e:
            messagebox.showerror("Error", f"Failed to fetch available years:\n{e}")
            return ["All"]

    def _on_year_change(self):
        self.refresh_data()

    def refresh_data(self):
        """Load allotments and obligations between From and To dates, compute balances, and apply filters."""
        from_date = self.from_date.get_date()
        to_date = self.to_date.get_date()

        try:
            # --- Query 1: Allotments ---
            allot_query = """
                SELECT 
                    [Funding Source] AS FundingSource,
                    [PAP/MFO] AS PAP_MFO,
                    [UACS Code] AS UACSCode,
                    [UACS Description] AS UACSDescription,
                    SUM([Amount]) AS AllotmentAmount
                FROM BudgetAllotments
                WHERE [Date] BETWEEN ? AND ?
                GROUP BY [Funding Source], [PAP/MFO], [UACS Code], [UACS Description]
            """
            allot_df = pd.read_sql(allot_query, self.conn, params=[from_date, to_date])

            # --- Query 2: Obligations ---
            oblig_query = """
                SELECT 
                    a.funding_source AS FundingSource,
                    m.MFO_PAP AS PAP_MFO,
                    a.uacs_code AS UACSCode,
                    a.uacs_description AS UACSDescription,
                    SUM(o.amount) AS ObligationAmount
                FROM allotments a
                INNER JOIN obligations o ON a.id = o.allotment_id
                LEFT JOIN obligation_mfo m ON o.id = m.obligation_id
                WHERE o.date_created BETWEEN ? AND ?
                GROUP BY a.funding_source, m.MFO_PAP, a.uacs_code, a.uacs_description
            """
            oblig_df = pd.read_sql(oblig_query, self.conn, params=[from_date, to_date])

            # --- Merge and compute balance ---
            merged = pd.merge(
                allot_df,
                oblig_df,
                on=["FundingSource", "PAP_MFO", "UACSCode", "UACSDescription"],
                how="outer",
            ).fillna(0)
            merged = merged.infer_objects(copy=False)
            merged["Balance"] = merged.get("AllotmentAmount", 0) - merged.get("ObligationAmount", 0)
            merged["Category"] = merged["UACSCode"].apply(allotment_class_from_uacs)

            # Keep only relevant columns
            self.base_df = merged[[
                "FundingSource", "Category", "UACSCode", "UACSDescription", "PAP_MFO", "Balance"
            ]]

        except Exception as e:
            messagebox.showerror("Database error", f"Failed to load balances:\n{e}")
            self.base_df = pd.DataFrame()
            self.displayed_df = pd.DataFrame()
            self._clear_tree()
            return

        # Populate funding source combobox without triggering filter
        self._suppress_events = True
        try:
            fs_values = ["All"] + sorted(self.base_df["FundingSource"].dropna().unique().tolist())
            self.funding_cb["values"] = fs_values
            if self.funding_var.get() not in fs_values:
                self.funding_cb.current(0)
        finally:
            self._suppress_events = False

        # Apply filters and rebuild display
        self.apply_filters()
    
    def apply_filters(self):
        if getattr(self, "_suppress_events", False):
            return

        df = self.base_df.copy()
        if df.empty:
            self.displayed_df = pd.DataFrame()
            self._clear_tree()
            return

        # Funding Source filter
        fs = self.funding_var.get()
        if fs and fs != "All":
            df = df[df["FundingSource"] == fs]

        # Allotment Class filter
        cls = self.class_var.get()
        if cls in ["PS", "MOOE", "CO"]:
            df = df[df["Category"] == cls]

        # Search filter
        search_text = self.search_var.get().strip().lower()
        if search_text:
            df = df[
                df["FundingSource"].str.lower().str.contains(search_text, na=False)
                | df["PAP_MFO"].str.lower().str.contains(search_text, na=False)
                | df["UACSCode"].str.lower().str.contains(search_text, na=False)
                | df["UACSDescription"].str.lower().str.contains(search_text, na=False)
            ]

        if df.empty:
            self.displayed_df = pd.DataFrame()
            self._clear_tree()
            return

        # Pivot to columns = PAP/MFO, rows = Category + UACS
        pivot = pd.pivot_table(
            df,
            values="Balance",
            index=["Category", "UACSCode", "UACSDescription"],
            columns="PAP_MFO",
            aggfunc="sum",
            fill_value=0,
        ).reset_index()

        # Remove zero-sum columns to reduce clutter
        index_cols = ["Category", "UACSCode", "UACSDescription"]
        numeric_cols = [c for c in pivot.columns if c not in index_cols]
        if numeric_cols:
            non_zero_cols = [c for c in numeric_cols if pivot[c].sum() != 0]
            pivot = pivot[index_cols + non_zero_cols]
        else:
            pivot = pivot[index_cols]

        # Row total
        numeric_cols = [c for c in pivot.columns if c not in index_cols]
        if numeric_cols:
            pivot["Row Total"] = pivot[numeric_cols].sum(axis=1)

        self.displayed_df = pivot
        self._populate_tree_from_display_df()

    # ----------------- Tree population -----------------
    def _clear_tree(self):
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = []

    def _populate_tree_from_display_df(self):
        self._clear_tree()
        df = self.displayed_df
        if df.empty:
            return

        cols = list(df.columns)
        self.tree["columns"] = cols

        # Configure columns
        for col in cols:
            if col in ("UACSCode", "UACSDescription"):
                anchor = "w"
                width = 160 if col == "UACSCode" else 300
            elif col == "Category":
                anchor = "center"
                width = 100
            else:
                anchor = "e"
                width = 120
            self.tree.heading(col, text=col, anchor=anchor)
            self.tree.column(col, anchor=anchor, width=width, stretch=False)

        category_order = ["PS", "MOOE", "CO", "Other"]
        numeric_cols = [c for c in cols if c not in ["Category", "UACSCode", "UACSDescription"]]

        grand_totals = None
        data_row_counter = 0

        for cat in category_order:
            group = df[df["Category"] == cat]
            if group.empty:
                continue

            # Data rows
            for _, row in group.iterrows():
                vals = []
                for c in cols:
                    v = row[c]
                    if c in numeric_cols:
                        try:
                            v = f"{float(v):,.2f}"
                        except Exception:
                            v = ""
                    vals.append(v)
                tag = "evenrow" if (data_row_counter % 2 == 0) else "oddrow"
                self.tree.insert("", "end", values=vals, tags=(tag,))
                data_row_counter += 1

            # Subtotal row per category
            if numeric_cols:
                subtotal_series = group[numeric_cols].sum(numeric_only=True)
                subtotal_values = []
                for c in cols:
                    if c == "UACSDescription":
                        subtotal_values.append(f"Subtotal ({cat})")
                    elif c in numeric_cols:
                        subtotal_values.append(f"{subtotal_series.get(c, 0.0):,.2f}")
                    else:
                        subtotal_values.append("")
                self.tree.insert("", "end", values=subtotal_values, tags=("subtotal",))

            # Accumulate grand total
            if grand_totals is None:
                grand_totals = subtotal_series if numeric_cols else pd.Series(dtype=float)
            else:
                grand_totals = grand_totals.add(subtotal_series, fill_value=0)

        # Grand total row
        if grand_totals is not None and len(grand_totals) > 0:
            grand_values = []
            for c in cols:
                if c == "UACSDescription":
                    grand_values.append("GRAND TOTAL")
                elif c in numeric_cols:
                    grand_values.append(f"{grand_totals.get(c, 0.0):,.2f}")
                else:
                    grand_values.append("")
            self.tree.insert("", "end", values=grand_values, tags=("grandtotal",))

    # ----------------- Export -----------------
    def _export_to_excel(self):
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
        from reportlab.lib.pagesizes import A3, landscape
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm

        cols = self.tree["columns"]
        if not cols:
            messagebox.showinfo("Export", "Nothing to export.")
            return
        
        allotment_balances_header = {
            "UACSCode": "Uacs Code",
            "UACSDescription": "Uacs Description",
            "200027000 Exhibitions" : "200027000",
            "200035000 USAF": "200035000",
            "200036000 Caysasay Church": "200036000",
            "200037000 Kabayan Phase II": "200037000",
            "200038000 NM Complex Completion": "200038000",
            "200041000 Development Kalibo Akla Phase I": "200041000",
            "200042000 Dev't of NMP Koronadal & Lake Sebu Phase I": "200042000",
            "200043000 Boljoon Complex Phase I": "200043000",
            "200044000 Dev't Paoy Ilocos Norte": "200044000",
            "200049000 NMP General Aniceto Lacson Ancestra Talisay City, Negros occidental (Phase 2)": "200049000",
            "200052000 Development of NMP Kalibo, Aklan (Phase 2)": "200052000",
            "200054000 Development of NMP Koronadal and Lake Sebu, South": "200054000",
            "200062000 Exhibitions and Fit-out Northen Luzon National Museums": "200062000",
        }

        #rows = [cols]
        rows = [[allotment_balances_header.get(col, col) for col in cols]]
        for iid in self.tree.get_children():
            row = list(self.tree.item(iid, "values"))

            # Allow wrapping for description column in PDF
            try:
                desc_index = cols.index("UACSDescription")
                styles = getSampleStyleSheet()
                styleN = ParagraphStyle(
                    "Normal",
                    parent=styles["Normal"],
                    wordWrap="CJK",
                    fontSize=9,
                    leading=11,
                )
                row[desc_index] = Paragraph(str(row[desc_index]), styleN)
            except ValueError:
                pass

            rows.append(row)

        file = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")])
        if not file:
            return

        page_width, page_height = landscape(A3)
        usable_width = page_width - (2 * cm)
        
        allotment_balances_column = {
            "Category": 3.50 * cm,
            "UACSCode": 5.10 * cm, 
            "UACSDescription": 14 * cm,
            "0": 4.15 * cm, 
            "": 4.15 * cm,
            "100010000": 5.30 * cm,
            "100020000": 5.00 * cm,
            "200010000": 5.00 * cm,
            "200027000 Exhibitions":5.10 * cm,
            "200035000 USAF": 5.00 * cm,
            "200036000 Caysasay Church": 5.00 * cm,
            "200037000 Kabayan Phase II": 5.00 * cm,
            "200038000 NM Complex Completion": 5.00 * cm,
            "200041000 Development Kalibo Akla Phase I": 5.00 * cm,         
            "200042000 Dev't of NMP Koronadal & Lake Sebu Phase I": 5.00 * cm,
            "200043000 Boljoon Complex Phase I": 5.00 * cm,
            "200044000 Dev't Paoy Ilocos Norte": 5.00 * cm,
            "200049000 NMP General Aniceto Lacson Ancestra Talisay City, Negros occidental (Phase 2)": 5.20 * cm,
            "200052000 Development of NMP Kalibo, Aklan (Phase 2)": 5.20 * cm,
            "200054000 Development of NMP Koronadal and Lake Sebu, South": 5.20 * cm, 
            "200062000 Exhibitions and Fit-out Northen Luzon National Museums": 5.20 * cm,
            "301010000": 6.00 * cm, 
            "302010000": 6.00 * cm,
            "Row Total": 6.00 * cm,
        }
        
        # base_widths = []
        # for col in cols:
        #     if col == "UACSDescription":
        #         base_widths.append(usable_width * 0.3)
        #     else:
        #         base_widths.append(usable_width * 0.7 / (len(cols) - 1 if len(cols) - 1 else 1))
        
        
        raw_widths = [allotment_balances_column.get(col.strip(), 3.30 * cm) for col in cols]
        total_raw = sum(raw_widths)
        scale_factor = usable_width / total_raw if total_raw > usable_width else 1.0
        base_widths = [w * scale_factor for w in raw_widths]
        font_size = max(6, int(9 * scale_factor))
        header_font = 5

        

        #table_width = sum(base_widths)
        #scale_factor = usable_width / table_width if table_width > usable_width else 1.0
        # font_size = max(6, int(9 * scale_factor))
        # header_font = 3
        
        styles = getSampleStyleSheet()
        header_style = ParagraphStyle("HeaderBold", parent=styles["Normal"],
                                      fontName="Helvetica-Bold", fontSize=header_font, alignment=0, wordWrap="CJK")
        rows[0] = [Paragraph(str(cell), header_style) for cell in rows[0]]
        
        table = Table(rows, colWidths=base_widths)


        style = TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            #("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            #("ALIGN", (0, 0), (2, -1), "CENTER"),  # Category + UACSCode columns
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTSIZE", (0, 0), (-1, -1), font_size),
            ("LEADING", (0, 0), (-1, -1), font_size + 2),
        ])
        table.setStyle(style)
        
        allotment_balances_legend = getSampleStyleSheet()
        allotment_balances_legend_style = ParagraphStyle("Legend", parent=allotment_balances_legend["Normal"], fontSize=7, leading=10)
        alltoment_balances_legend_items = [
            ("200027000", "Exhibitions"),
            ("200035000", "USAF"),
            ("200036000", "Caysasay Church"),
            ("200037000", "Kabayan Phase II"),
            ("200038000", "NM Complex Completion"),
            ("200041000", "Development Kalibo Aklan Phase I"),
            ("200042000", "Development of NMP Koronadal & Lake Sebu Phase I"),
            ("200043000", "Boljoon Complex Phase I"),
            ("200044000", "Development Paoy Ilocos Norte"),
            ("200049000", "NMP General Aniceto Lacson Ancestra Talisay City, Negros Occidental (Phase 2)"),
            ("200052000", "Development of NMP Kalibo, Aklan (Phase 2)"),
            ("200054000", "Development of NMP Koronadal and Lake Sebu, South"),
            ("200062000", "Exhibitions and Fit-out Northen Luzon National Museums")
        ]
        
        legend_data = [[Paragraph("<b>Legend </b>", allotment_balances_legend_style)]] + [[Paragraph(f"{code} - {desc}", allotment_balances_legend_style)]
        for code, desc in alltoment_balances_legend_items
        ]

        legend_table = Table(legend_data, colWidths=[usable_width])
        legend_table.setStyle(TableStyle([
            ("LEFTPADDING", (0,0), (-1, -1), 2),
            ("BOTTOMPADDING", (0,0), (-1, -1), 1),
            ("TOPPADDING", (0,0), (-1, -1), 5),
        ]))    

        doc = SimpleDocTemplate(
            file,
            pagesize=landscape(A3),
            leftMargin=1 * cm,
            rightMargin=1 * cm,
            topMargin=1 * cm,
            bottomMargin=1 * cm,
        )

        try:
            doc.build([table, Spacer(1, 0.3*cm), legend_table], canvasmaker=NumberedCanvas)
            messagebox.showinfo("Export", f"Exported to PDF:\n{file}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export:\n{e}")


# ----------------- Standalone launcher -----------------   
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Allotment Balance")
    root.geometry("1200x700")
    app = AllotmentBalanceForm(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
