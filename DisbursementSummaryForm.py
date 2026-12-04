import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import pyodbc
import configparser, os, socket, warnings
from datetime import date
from tkcalendar import DateEntry

from reportlab.pdfgen import canvas as _canvas
from reportlab.lib.pagesizes import landscape as _landscape, A3 as _A3
from reportlab.lib.units import cm as _cm

warnings.filterwarnings(
    "ignore",
    message="pandas only supports SQLAlchemy connectable",
    category=UserWarning,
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
        page_width, page_height = self._pagesize
        print("Drawing at:", page_width - 1 * _cm, 0.5 * _cm)
        self.setFont("Helvetica", 8)
        self.drawRightString(
            page_width - 1 * _cm,
            0.5 * _cm,
            f"Page {self._pageNumber} of {total_pages}"
        )

    
class DisbursementSummaryForm(tk.Frame):
    def __init__(self, parent, connection=None, dark_mode=False, bg=None, fg=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.connection = connection
        self.dark_mode = dark_mode

        self.bg = bg or ("#2c3e50" if dark_mode else "#f0f0f0")
        self.fg = fg or ("white" if dark_mode else "black")
        self.config(bg=self.bg)

        try:
            self.conn = get_connection()
        except Exception as e:
            messagebox.showerror("DB Connection Error", str(e))
            raise

        self._suppress_events = False
        self.base_df = pd.DataFrame()
        self.displayed_df = pd.DataFrame()
        self._search_after_id = None

        self._create_style()
        self._create_widgets()
        self.refresh_data()

    def _create_style(self):
        style = ttk.Style(self)
        style.configure("Treeview.Heading", font=("TkDefaultFont", 10, "bold"))
        style.configure("Treeview", rowheight=22)

    def _create_widgets(self):
        # --- Date filter ---
        date_frame = ttk.Frame(self)
        date_frame.pack(fill="x", padx=6, pady=(6, 0))
        
        ttk.Label(date_frame, text="Year:").pack(side="left", padx=(0,6))
        self.year_var = tk.StringVar()
        self.year_cb = ttk.Combobox(date_frame, textvariable=self.year_var, state="readonly", width=6)
        self.year_cb.pack(side="left", padx=5)
        self.year_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters()) 
        
    
        ttk.Label(date_frame, text="From:").pack(side="left", padx=(0, 6))
        self.from_date = DateEntry(date_frame, width=12)
        self.from_date.set_date(date(date.today().year, 1, 1))
        self.from_date.pack(side="left", padx=(0, 12))
        self.from_date.bind("<<DateEntrySelected>>", lambda e: self.refresh_data())
        self.from_date.bind("<FocusOut>", lambda e: self.refresh_data())

        ttk.Label(date_frame, text="To:").pack(side="left", padx=(0, 6))
        self.to_date = DateEntry(date_frame, width=12)
        self.to_date.set_date(date.today())
        self.to_date.pack(side="left", padx=(0, 12))
        self.to_date.bind("<<DateEntrySelected>>", lambda e: self.refresh_data())
        self.to_date.bind("<FocusOut>", lambda e: self.refresh_data())

        # --- Filters ---
        filter_frame = ttk.Frame(self)
        filter_frame.pack(fill="x", padx=6, pady=6)

        # Division Office
        ttk.Label(filter_frame, text="Division Office:").pack(side="left", padx=(0, 6))
        self.division_var = tk.StringVar(value="All")
        self.division_cb = ttk.Combobox(filter_frame, textvariable=self.division_var, state="readonly", width=25)
        self.division_cb.pack(side="left", padx=(0, 12))
        self.division_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        # Allotment Class
        ttk.Label(filter_frame, text="Allotment Class:").pack(side="left", padx=(0, 6))
        self.allotment_var = tk.StringVar(value="All")
        self.allotment_cb = ttk.Combobox(filter_frame, textvariable=self.allotment_var, state="readonly", width=25)
        self.allotment_cb.pack(side="left", padx=(0, 12))
        self.allotment_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        # Funding Source
        ttk.Label(filter_frame, text="Funding Source:").pack(side="left", padx=(0, 6))
        self.funding_var = tk.StringVar(value="All")
        self.funding_cb = ttk.Combobox(filter_frame, textvariable=self.funding_var, state="readonly", width=25)
        self.funding_cb.pack(side="left", padx=(0, 12))
        self.funding_cb.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        # Search
        ttk.Label(filter_frame, text="Search:").pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_frame, textvariable=self.search_var, width=25)
        search_entry.pack(side="left", padx=(0, 12))
        self.search_var.trace("w", self._on_search_change)

        # Export
        self.export_btn = ttk.Menubutton(filter_frame, text="Export", direction="below")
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

    # ----------------- Data Loading -----------------
    def refresh_data(self):
        try:
            start_date = self.from_date.get_date()
            end_date = self.to_date.get_date()
            query = """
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
                INNER JOIN disbursements d ON o.id = d.obligation_id
                WHERE d.date_created BETWEEN ? AND ?
                    AND YEAR(d.date_created) = YEAR(o.date_created)
                ORDER BY a.division_office, o.date_created, d.date_created;
            """
            df = pd.read_sql(query, self.conn, params=[start_date, end_date])
        except Exception as e:
            messagebox.showerror("Database error", f"Failed to load data:\n{e}")
            self.base_df = pd.DataFrame()
            self._clear_tree()
            return

        df = df.rename(columns={
            "division_office": "DivisionOffice",
            "funding_source": "FundingSource",
            "uacs_code": "UACS Code",
            "uacs_description": "UACS Description",
            "MFO_PAP": "MFO_PAP",
            "obligation_date": "ObligationDate",
            "en_no": "EN No",
            "ors_burs_no": "ORS/BURS No",
            "payee": "Payee",
            "obligation_particulars": "ObligationParticulars",
            "obligation_amount": "ObligationAmount",
            "disbursement_id": "DisbursementID",
            "disbursement_date": "DisbursementDate",
            "dv_no": "DV No",
            "disbursement_particulars": "DisbursementParticulars",
            "disbursement_amount": "DisbursementAmount"
        })

        df["UACS Code"] = df["UACS Code"].astype(str).str.strip()

        # Allotment class
        def classify_uacs(code):
            if not code or code == 'nan':
                return "Unknown"
            if code.startswith("501"):
                return "PS"
            elif code.startswith("502"):
                return "MOOE"
            elif code.startswith("506"):
                return "CO"
            else:
                return "Others"
        df["AllotmentClass"] = df["UACS Code"].apply(classify_uacs)
        df["ORSYear"] = df["ORS/BURS No"].astype(str).str.extract(r"-(\d{4})-")
        self.base_df = df

        # Populate filters
        self._suppress_events = True
        try:
            divisions = ["All"] + sorted(df["DivisionOffice"].dropna().unique().tolist())
            self.division_cb["values"] = divisions
            self.division_cb.current(0)

            #YEAR FILTER
            years = sorted(df["ORSYear"].dropna().unique().tolist())
            self.year_cb["values"] = years
            current_year_str = str(date.today().year)
            if current_year_str in years:
                self.year_cb.current(years.index(current_year_str))
            elif years:
                self.year_cb.current(len(years) - 1)

            classes = ["All"] + sorted(df["AllotmentClass"].dropna().unique().tolist())
            self.allotment_cb["values"] = classes
            self.allotment_cb.current(0)

            fss = ["All"] + sorted(df["FundingSource"].dropna().unique().tolist())
            self.funding_cb["values"] = fss
            self.funding_cb.current(0)
        finally:
            self._suppress_events = False

        self.apply_filters()

    # ----------------- Filtering -----------------
    def apply_filters(self):
        if getattr(self, "_suppress_events", False):
            return

        df = self.base_df.copy()

        # Division filter (kept)
        div = self.division_var.get()
        if div and div != "All":
            df = df[df["DivisionOffice"] == div]
        
        #new
        yr = self.year_var.get()
        if yr:
            df = df[df["ORSYear"] == yr]

        cls = self.allotment_var.get()
        if cls and cls != "All":
            df = df[df["AllotmentClass"] == cls]

        # Funding Source filter
        fs = self.funding_var.get()
        if fs and fs != "All":
            df = df[df["FundingSource"] == fs]

        # Text search
        search_text = self.search_var.get().strip().lower()
        if search_text:
            df = df[
                df["FundingSource"].str.lower().str.contains(search_text, na=False) |
                df["UACS Code"].str.lower().str.contains(search_text, na=False) |
                df["UACS Description"].str.lower().str.contains(search_text, na=False) |
                df["Payee"].str.lower().str.contains(search_text, na=False) |
                df["DisbursementParticulars"].str.lower().str.contains(search_text, na=False) |
                df["MFO_PAP"].str.lower().str.contains(search_text, na=False)
            ]

        if df.empty:
            self.displayed_df = pd.DataFrame()
            self._clear_tree()
            return

        # Pivot DisbursementAmount by MFO_PAP
        pivot = pd.pivot_table(
            df,
            values="DisbursementAmount",
            index=["AllotmentClass", "FundingSource", "UACS Code", "UACS Description"],
            columns="MFO_PAP",
            aggfunc="sum",
            fill_value=0
        ).reset_index()

        # Sort by AllotmentClass order (PS → MOOE → CO → Others) then UACS Code
        class_order = {"PS": 0, "MOOE": 1, "CO": 2, "Others": 3}
        pivot["ClassOrder"] = pivot["AllotmentClass"].map(class_order)
        pivot = pivot.sort_values(by=["ClassOrder", "UACS Code"])
        pivot = pivot.drop(columns=["ClassOrder"])

        self.displayed_df = pivot
        self._populate_tree_from_display_df()
    
    def _on_search_change(self, *args):
        if self._search_after_id:
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(400, self.apply_filters)

    # ----------------- Tree Population -----------------
    def _clear_tree(self):
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = []

    def _populate_tree_from_display_df(self):
        self._clear_tree()
        df = self.displayed_df
        if df.empty:
            return

        index_cols = ["AllotmentClass", "FundingSource", "UACS Code", "UACS Description"]
        numeric_cols = [c for c in df.columns if c not in index_cols]

        # Ensure numeric columns are numeric
        df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce")
        df["Row Total"] = df[numeric_cols].sum(axis=1)

        cols = index_cols + numeric_cols + ["Row Total"]
        self.tree["columns"] = cols

        # Configure tree headings
        for col in cols:
            anchor = "e" if col in numeric_cols + ["Row Total"] else "w"
            self.tree.heading(col, text=col, anchor=anchor)
            self.tree.column(col, anchor=anchor, width=120, stretch=False)

        row_counter = 0
        grand_totals = None
        class_order = {"PS": 0, "MOOE": 1, "CO": 2, "Others": 3}

        for cls in sorted(df["AllotmentClass"].unique(), key=lambda x: class_order.get(x, 99)):
            group = df[df["AllotmentClass"] == cls]
            for _, row in group.iterrows():
                values = []
                for col in cols:
                    v = row.get(col, "")
                    if col in numeric_cols + ["Row Total"]:
                        try:
                            v = f"{float(v):,.2f}"
                        except:
                            v = ""
                    values.append(v)
                tag = "evenrow" if (row_counter % 2 == 0) else "oddrow"
                self.tree.insert("", "end", values=values, tags=(tag,))
                row_counter += 1

            # Subtotal for this class
            subtotal_series = group[numeric_cols].sum()
            row_total_val = subtotal_series.sum()
            subtotal_values = []
            for col in cols:
                if col == "UACS Description":
                    subtotal_values.append(f"Subtotal ({cls})")
                elif col in numeric_cols:
                    subtotal_values.append(f"{subtotal_series.get(col,0.0):,.2f}")
                elif col == "Row Total":
                    subtotal_values.append(f"{row_total_val:,.2f}")
                else:
                    subtotal_values.append("")
            self.tree.insert("", "end", values=subtotal_values, tags=("subtotal",))

            grand_totals = subtotal_series if grand_totals is None else grand_totals.add(subtotal_series, fill_value=0)

        # Grand total row
        if grand_totals is not None:
            row_total_val = grand_totals.sum()
            grand_values = []
            for col in cols:
                if col == "UACS Description":
                    grand_values.append("GRAND TOTAL")
                elif col in numeric_cols:
                    grand_values.append(f"{grand_totals.get(col,0.0):,.2f}")
                elif col == "Row Total":
                    grand_values.append(f"{row_total_val:,.2f}")
                else:
                    grand_values.append("")
            self.tree.insert("", "end", values=grand_values, tags=("grandtotal",))
        
    # ----------------- Export -----------------
    def _export_to_excel(self):
        cols = self.tree["columns"]
        if not cols: return messagebox.showinfo("Export", "Nothing to export.")
        rows = [list(self.tree.item(iid, "values")) for iid in self.tree.get_children()]
        if not rows: return messagebox.showinfo("Export", "Nothing to export.")
        export_df = pd.DataFrame(rows, columns=cols)
        file = filedialog.asksaveasfilename(defaultextension=".xlsx", initialfile="BFAR 1 Disbursement Summary.xlsx", filetypes=[("Excel Files", "*.xlsx")])
        if not file: return
        try: export_df.to_excel(file, index=False); messagebox.showinfo("Export", f"Exported to Excel:\n{file}")
        except Exception as e: messagebox.showerror("Export Error", f"Failed to export:\n{e}")

    # def _export_to_pdf(self):
    #     from reportlab.lib.pagesizes import A3, landscape
    #     from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
    #     from reportlab.lib import colors
    #     from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    #     from reportlab.lib.units import cm

    #     cols = self.tree["columns"]
    #     if not cols: return messagebox.showinfo("Export", "Nothing to export.")

    #     rows = [cols]
    #     for iid in self.tree.get_children():
    #         row = list(self.tree.item(iid, "values"))
    #         try:
    #             desc_index = cols.index("UACS Description")
    #             styles = getSampleStyleSheet()
    #             styleN = ParagraphStyle("Normal", parent=styles["Normal"], wordWrap="CJK", fontSize=9, leading=11)
    #             row[desc_index] = Paragraph(str(row[desc_index]), styleN)
    #         except ValueError: pass
    #         rows.append(row)

    #     file = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")])
    #     if not file: return

    #     page_width, page_height = landscape(A3)
    #     usable_width = page_width - (2*cm)
    #     base_widths = [usable_width*0.3 if c=="UACS Description" else usable_width*0.7/(len(cols)-1) for c in cols]
    #     table = Table(rows, colWidths=base_widths)
    #     scale_factor = usable_width / sum(base_widths) if sum(base_widths) > usable_width else 1.0
    #     font_size = max(6, int(9*scale_factor))
    #     style = TableStyle([
    #         ("GRID", (0,0), (-1,-1), 0.5, colors.black),
    #         ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
    #         ("ALIGN", (1,1), (-1,-1), "RIGHT"),
    #         ("ALIGN", (0,0), (1,-1), "CENTER"),
    #         ("VALIGN", (0,0), (-1,-1), "TOP"),
    #         ("FONTSIZE", (0,0), (-1,-1), font_size),
    #         ("LEADING", (0,0), (-1,-1), font_size+2)
    #     ])
    #     table.setStyle(style)
    #     doc = SimpleDocTemplate(file, pagesize=landscape(A3), leftMargin=1*cm, rightMargin=1*cm,
    #                             topMargin=1*cm, bottomMargin=1*cm)
    #     try: doc.build([table]); messagebox.showinfo("Export", f"Exported to PDF:\n{file}")
    #     except Exception as e: messagebox.showerror("Export Error", f"Failed to export:\n{e}")
    
    
    def _export_to_pdf(self):
        from reportlab.lib.pagesizes import landscape
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm

        FOLIO_LANDSCAPE = landscape((612, 936))

        cols = self.tree["columns"]
        if not cols: return messagebox.showinfo("Export", "Nothing to export.")
        
        header_display = {
            "AllotmentClass": "Allotment Class",
            "FundingSource": "Funding Source",
            "200027000 Exhibitions": "200027000",
            "200035000 USAF": "200035000",
            "200037000 Kabayan Phase II": "200037000",
            "200039000 Continuation General Aniceto Lacson": "200039000"
        }

        # rows = [cols]
        rows = [[header_display.get(col, col) for col in cols]] 
        for iid in self.tree.get_children():
            row = list(self.tree.item(iid, "values"))
            try:
                desc_index = cols.index("UACS Description")
                styles = getSampleStyleSheet()
                styleN = ParagraphStyle("Normal", parent=styles["Normal"], wordWrap="CJK", fontSize=9, leading=11)
                row[desc_index] = Paragraph(str(row[desc_index]), styleN)
            except ValueError: pass
            rows.append(row)

        file = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile="BFAR 1 Disbursement Summary.pdf", filetypes=[("PDF Files", "*.pdf")])
        if not file: return

        page_width, page_height = FOLIO_LANDSCAPE
        usable_width = page_width - (2*cm)
        
        column_widths = {
            "AllotmentClass": 95  * 0.75,
            "FundingSource": 158 * 0.75,
            "UACS Code": 107 * 0.75,
            "UACS Description": 305 * 0.75,
            "100010000": 100 * 0.75,
            "100020000": 100 * 0.75,
            "200010000": 100 * 0.75,
            "200027000 Exhibitions": 100 * 0.75,
            "200035000 USAF": 100 * 0.75,
            "200037000 Kabayan Phase II": 100 * 0.75,
            "200039000 Continuation General Aniceto Lacson": 113 * 0.75,
            "301010000": 100 * 0.75,
            "302010000": 100 * 0.75,
            "Row Total": 100 * 0.75,
        }
        

        raw_widths = [column_widths.get(col, 80) for col in cols]
        total_raw = sum(raw_widths)
        scale_factor = usable_width / total_raw if total_raw > usable_width else 1.0
        base_widths = [w * scale_factor for w in raw_widths]

        font_size = max(6, int(10 * scale_factor))
        header_font = 7
        
        styles = getSampleStyleSheet()
        header_style = ParagraphStyle("HeaderBold", parent=styles["Normal"],
                                      fontName="Helvetica-Bold", fontSize=header_font, alignment=1, wordWrap="CJK")
        rows[0] = [Paragraph(str(cell), header_style) for cell in rows[0]]
        
        table = Table(rows, colWidths=base_widths)
        
        style = TableStyle([
            ("GRID", (0,0), (-1,-1), 0.5, colors.black),
            ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
            ("ALIGN", (1,1), (-1,-1), "RIGHT"),
            ("ALIGN", (0,0), (1,-1), "CENTER"),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("FONTSIZE", (0,0), (-1,-1), font_size),
            ("LEADING", (0,0), (-1,-1), font_size+2)
        ])

        table.setStyle(style)
        doc = SimpleDocTemplate(file, pagesize=FOLIO_LANDSCAPE, leftMargin=1*cm, rightMargin=1*cm,
                                topMargin=2*cm, bottomMargin=1*cm)
        
        styles = getSampleStyleSheet()
        legend_style = ParagraphStyle("Legend", parent=styles["Normal"], fontSize=7, leading=10)
        legend_items =[
            ("200027000", "Exhibitions"),
            ("200035000", "USAF"),
            ("200037000", "Kabayan Phase II"),
            ("200039000", "Continuation General Aniceto Lacson")
        ]
        legend_data = [[Paragraph("<b>Legend </b>", legend_style)]] + [[Paragraph(f"{code} - {desc}", legend_style)]
        for code, desc in legend_items
        ]
        legend_table = Table(legend_data, colWidths=[usable_width])
        legend_table.setStyle(TableStyle([
            #("LINEABOVE", (0, 0), (-1, 0), 0.5, colors.black),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ("TOPPADDING", (0, 0), (-1, -1), 1),
        ]))
        try:
            doc.build([table, Spacer(1, 0.3*cm), legend_table], canvasmaker=NumberedCanvas) 
            messagebox.showinfo("Export", f"Exported to PDF:\n{file}")
        except Exception as e: 
            messagebox.showerror("Export Error", f"Failed to export:\n{e}")



# ----------------- Standalone launcher -----------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Disbursements Summary")
    root.geometry("1200x700")
    app = DisbursementSummaryForm(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
