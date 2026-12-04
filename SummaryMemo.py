# ─── Standard Library ─────────────────────────────────────────────────────────
import os
import re
import sys
import time
import unicodedata
import configparser
from datetime import datetime
from collections import defaultdict

# ─── Tkinter and GUI ──────────────────────────────────────────────────────────
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.simpledialog import askstring
from tkcalendar import DateEntry

# ─── Third-Party Libraries ────────────────────────────────────────────────────
import pandas as pd
import pyodbc

# ─── Custom Modules ───────────────────────────────────────────────────────────
import session
from word_exporter import export_memos_to_word
from UtilizationSummaryExportForm import UtilizationSummaryExportForm

# ─── ReportLab (PDF Generation) ───────────────────────────────────────────────
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import A4
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    BaseDocTemplate,
    PageTemplate,
    Frame,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    Image,
    PageBreak,
    NextPageTemplate,
)
from CTkMessagebox import CTkMessagebox


def clean_text(value):
    """
    Sanitize string for PDF output:
    - Remove non-breaking spaces, zero-width spaces, control characters
    - Normalize Unicode formatting
    - Strip leading/trailing whitespace
    """
    if not isinstance(value, str):
        value = str(value)

    replacements = {
        '\u00A0': ' ',  # non-breaking space
        '\u200B': '',   # zero-width space
        '\uFEFF': '',   # byte-order mark
    }

    for bad, good in replacements.items():
        value = value.replace(bad, good)

    value = ''.join(c for c in value if unicodedata.category(c)[0] != "C")

    return value.strip()

def clean_office_name(raw_name):
    name = clean_text(raw_name).strip()
    if "-" in name:
        name = name.split("-", 1)[1]  # Keep only the part after the dash
    name = name.replace("_", " ").strip().upper()
    return name

def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "_", name)

def apply_footer_templates(doc, footer_func):
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='normal')
    doc.addPageTemplates([
        PageTemplate(id='WithFooter', frames=frame, onPage=footer_func),
        PageTemplate(id='NoFooter', frames=frame, onPage=lambda c, d: None),
    ])

def draw_footer(canvas_obj, doc_obj, division_name, cc_lines):
    canvas_obj.saveState()

    y = 1.00 * inch
    x = doc_obj.leftMargin + 5 # Use same margin as the document
    
    cleaned = clean_text(division_name)
    if " - " in cleaned:
        abbrev = cleaned.split(" - ")[0].strip()
    else:
        abbrev = cleaned

    # Enclosure text
    enclosure = f"Encl: Status of Fund of {clean_text(abbrev)}, Annex 'A'"
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.drawString(x, y, enclosure)

    # Draw each CC line beneath the enclosure
    if cc_lines:
        y -= 12
        canvas_obj.drawString(x, y, f"CC: {clean_text(cc_lines[0])}")
        for line in cc_lines[1:]:
            y -= 12
            canvas_obj.drawString(x, y, clean_text(line))

    canvas_obj.restoreState()

    
class SummaryMemo(tk.Frame):
    def __init__(self, parent, connection=None, dark_mode=False):
        super().__init__(parent)
        self.connection = connection or SummaryMemo.get_connection()
        self.dark_mode = dark_mode

        self.bg = "#2c3e50" if dark_mode else "#ffffff"
        self.fg = "white" if dark_mode else "black"
        self.config(bg=self.bg)

        self.year_var = tk.StringVar()
        self.sender1_var = tk.StringVar()
        self.sender2_var = tk.StringVar()
        self.division_var = tk.StringVar()
        self.funding_var = tk.StringVar()
        self.uacs_var = tk.StringVar()
        self.select_all_var = tk.BooleanVar()

        self.row_vars = []
        self.row_data = []

        self.setup_ui()
        self.load_filters()

    @staticmethod
    def get_connection(retries=3, delay=2):
        """Get SQL Server connection from config.ini with retry logic."""
        config = configparser.ConfigParser()
        if not os.path.exists("config.ini"):
            raise FileNotFoundError("Missing config.ini file")

        config.read("config.ini")

        server = config["database"]["server"]
        database = config["database"]["database"]
        uid = config["database"]["uid"]
        pwd = config["database"]["pwd"]

        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"UID={uid};"
            f"PWD={pwd};"
            # "Trusted_Connection=yes;"
            # "Network=DBMSSOCN;"
            # "Encrypt=no;"
            # "TrustServerCertificate=yes;"
            "Connection Timeout=3;"
        )

        for attempt in range(retries):
            try:
                return pyodbc.connect(conn_str)
            except pyodbc.OperationalError as e:
                print(f"Attempt {attempt + 1} failed: {e}")
                if attempt < retries - 1:
                    time.sleep(delay)
                else:
                    raise

    def setup_ui(self):
        # Apply dark mode styling for ttk widgets
        style = ttk.Style()
        if self.dark_mode:
            #style.theme_use("clam")
            style.configure("TLabel", background=self.bg, foreground=self.fg)
            style.configure("TCombobox", fieldbackground=self.bg, background=self.bg, foreground=self.fg)
            style.configure("TButton", background=self.bg, foreground=self.fg)

        # === Filter Section ===
        filter_frame = tk.LabelFrame(self, text="Filter Options", bg=self.bg, fg=self.fg, padx=15, pady=15, font=("Segoe UI", 11, "bold"))
        filter_frame.pack(fill="x", padx=20, pady=15)

        label_opts = dict(background=self.bg, foreground=self.fg, font=("Segoe UI", 10, "bold"))
        pad_opts = dict(padx=10, pady=(0, 10), sticky="ew")

        # Configure uniform spacing across columns
        for col in range(8):
            filter_frame.grid_columnconfigure(col, weight=1)

        # === Row 0: Labels ===
        ttk.Label(filter_frame, text="Year", **label_opts).grid(row=0, column=0, **pad_opts)
        ttk.Label(filter_frame, text="As of Date", **label_opts).grid(row=0, column=1, **pad_opts)
        ttk.Label(filter_frame, text="Signatory 1 (Section Head)", **label_opts).grid(row=0, column=2, **pad_opts)
        ttk.Label(filter_frame, text="Signatory 2 (Division Head)", **label_opts).grid(row=0, column=3, **pad_opts)
        ttk.Label(filter_frame, text="Division", **label_opts).grid(row=0, column=4, **pad_opts)
        ttk.Label(filter_frame, text="Funding Source", **label_opts).grid(row=0, column=5, **pad_opts)
        ttk.Label(filter_frame, text="UACS Code", **label_opts).grid(row=0, column=6, **pad_opts)

        # === Row 1: Inputs ===
        self.year_cb = ttk.Combobox(filter_frame, textvariable=self.year_var, width=12, state="readonly")
        self.year_cb.grid(row=1, column=0, **pad_opts)

        self.as_of_date = tk.StringVar()
        self.as_of_entry = DateEntry(filter_frame, textvariable=self.as_of_date, width=14,
                                     background='darkblue', foreground='white',
                                     borderwidth=2, date_pattern="yyyy-mm-dd")
        self.as_of_entry.grid(row=1, column=1, **pad_opts)

        self.sender1_cb = ttk.Combobox(filter_frame, textvariable=self.sender1_var, width=22, state="readonly")
        self.sender1_cb.grid(row=1, column=2, **pad_opts)

        self.sender2_cb = ttk.Combobox(filter_frame, textvariable=self.sender2_var, width=22, state="readonly")
        self.sender2_cb.grid(row=1, column=3, **pad_opts)

        self.division_cb = ttk.Combobox(filter_frame, textvariable=self.division_var, width=20, state="readonly")
        self.division_cb.grid(row=1, column=4, **pad_opts)

        self.funding_cb = ttk.Combobox(filter_frame, textvariable=self.funding_var, width=20, state="readonly")
        self.funding_cb.grid(row=1, column=5, **pad_opts)

        self.uacs_cb = ttk.Combobox(filter_frame, textvariable=self.uacs_var, width=15, state="readonly")
        self.uacs_cb.grid(row=1, column=6, **pad_opts)

        ttk.Separator(filter_frame, orient='horizontal').grid(row=3, column=0, columnspan=8, sticky="ew", pady=(15, 5))

        button_frame = tk.Frame(filter_frame, bg=self.bg)
        button_frame.grid(row=4, column=0, columnspan=8, sticky="e", pady=5)

        self.generate_btn = ttk.Button(button_frame, text="Generate Summary", command=self.generate_summary)
        self.generate_btn.pack(side="left", padx=5)


        export_summary_btn = ttk.Button(button_frame, text="Export Summary Report", command=self.open_utilization_export)
        export_summary_btn.pack(side="left", padx=5)

        export_btn = ttk.Button(button_frame, text="Create Memo", command=self.export_selected_memos)
        export_btn.pack(side="left", padx=5)
        
        export_bur_btn = ttk.Button(button_frame, text="Export Budget Utilization Rate", command=self.export_bur)
        export_bur_btn.pack(side="left", padx=5)
        
        self.export_format_var = tk.StringVar(value="PDF")
        format_options = ttk.Combobox(button_frame, textvariable=self.export_format_var, values=["PDF", "Word"], state="readonly", width=6)
        format_options.pack(side="left", padx=5)

        # Expand canvas frame
        self.canvas = tk.Canvas(self, bg=self.bg)
        self.scroll_y = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.frame = tk.Frame(self.canvas, bg=self.bg)

        self.canvas.create_window((0, 0), window=self.frame, anchor='nw')
        self.canvas.configure(yscrollcommand=self.scroll_y.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll_y.pack(side="right", fill="y")

        self.frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

    def load_filters(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT DISTINCT YEAR(date_created) FROM allotments ORDER BY YEAR(date_created)")
        years = [str(row[0]) for row in cursor.fetchall()]
        self.year_cb["values"] = years
        if years:
            self.year_var.set(years[-1])

        cursor.execute("SELECT DISTINCT office_name FROM dbo.offices ORDER BY office_name")
        offices = [row[0] for row in cursor.fetchall()]
        self.sender1_cb["values"] = offices
        self.sender2_cb["values"] = offices

        cursor.execute("SELECT DISTINCT division_office FROM allotments ORDER BY division_office")
        divs = ["All"] + [row[0] for row in cursor.fetchall()]
        self.division_cb["values"] = divs
        self.division_var.set("All")

        cursor.execute("SELECT DISTINCT funding_source FROM allotments ORDER BY funding_source")
        funds = ["All"] + [row[0] for row in cursor.fetchall()]
        self.funding_cb["values"] = funds
        self.funding_var.set("All")

        cursor.execute("SELECT DISTINCT LEFT(uacs_code, 3) FROM allotments ORDER BY LEFT(uacs_code, 3)")
        uacs_codes = ["All"] + [row[0] for row in cursor.fetchall()]
        self.uacs_cb["values"] = uacs_codes
        self.uacs_var.set("All")

    def toggle_select_all(self):
        for var in self.row_vars:
            var.set(self.select_all_var.get())


    def open_utilization_export(self):
        selected_rows = self.get_selected_summary_rows()
        if not selected_rows:
            messagebox.showwarning("No Selection", "Please select rows to include in the summary.")
            return

        # Use the correct DateEntry widget name
        as_of = self.as_of_entry.get_date().strftime("%B %d, %Y")
        UtilizationSummaryExportForm(self, selected_rows, as_of_date=as_of)


    def get_selected_summary_rows(self):
        selected = []
        for var, values in self.row_data:
            if var.get():
                selected.append(values)
        return selected


    def generate_summary(self):
        for widget in self.frame.winfo_children():
            widget.destroy()
        self.row_vars.clear()
        self.row_data.clear()

        year = self.year_var.get()
        as_of_str = self.as_of_date.get()
        try:
            as_of_date = datetime.strptime(as_of_str, "%Y-%m-%d").date()
        except Exception:
            messagebox.showerror("Invalid Date", "The 'As of Date' is not valid.")
            return

        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT id, division_office, funding_source, uacs_code, allotment_amount, date_created
            FROM allotments
            WHERE YEAR(date_created) = ?
              AND (? = 'All' OR division_office = ?)
              AND (? = 'All' OR funding_source = ?)
              AND (? = 'All' OR LEFT(uacs_code, 3) = ?)
        """, (year,
              self.division_var.get(), self.division_var.get(),
              self.funding_var.get(), self.funding_var.get(),
              self.uacs_var.get(), self.uacs_var.get()))
        allotments = cursor.fetchall()

        if not allotments:
            messagebox.showinfo("No Data", f"No data found for year {year} as of {as_of_str}")
            return

        cursor.execute("""
            SELECT o.allotment_id, o.amount, o.date_created
            FROM obligations o
            JOIN allotments a ON o.allotment_id = a.id
            WHERE YEAR(a.date_created) = ?
              AND o.date_created <= ?
        """, (year, as_of_str))
        obligations = cursor.fetchall()

        cursor.execute("""
            SELECT o.allotment_id, d.amount, d.date_created
            FROM disbursements d
            JOIN obligations o ON d.obligation_id = o.id
            JOIN allotments a ON o.allotment_id = a.id
            WHERE YEAR(a.date_created) = ?
              AND d.date_created <= ?
        """, (year, as_of_str))
        disbursements = cursor.fetchall()

        grouped = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: {
            "allot": 0.0,
            "obl": [0.0] * 4,
            "disb": [0.0] * 4
        })))

        obligations_by_allot = defaultdict(list)
        for allot_id, amt, dt in obligations:
            obligations_by_allot[allot_id].append((amt, dt))

        disbursements_by_allot = defaultdict(list)
        for allot_id, amt, dt in disbursements:
            disbursements_by_allot[allot_id].append((amt, dt))

        for allot_id, div, fund, uacs, a_amt, a_date in allotments:
            prefix_raw = str(uacs).strip()[:3]
            prefix = {"502": "MOOE", "506": "CO"}.get(prefix_raw)
            if not prefix:
                continue

            group = grouped[div][fund][prefix]
            group["allot"] += float(a_amt or 0)

            for amt, dt in obligations_by_allot.get(allot_id, []):
                dt = dt.date() if isinstance(dt, datetime) else dt
                if dt and dt <= as_of_date:
                    q = (dt.month - 1) // 3
                    group["obl"][q] += float(amt or 0)

            for amt, dt in disbursements_by_allot.get(allot_id, []):
                dt = dt.date() if isinstance(dt, datetime) else dt
                if dt and dt <= as_of_date:
                    q = (dt.month - 1) // 3
                    group["disb"][q] += float(amt or 0)

        headings = [
            "✓", "Division", "Funding", "UACS", "Allotment",
            "Q1 Obl", "Q2 Obl", "Q3 Obl", "Q4 Obl", "Total Obl", "Obl Rate",
            "Q1 Disb", "Q2 Disb", "Q3 Disb", "Q4 Disb", "Total Disb", "Disb Rate",
            "Unused", "Unpaid"
        ]

        select_all_cb = tk.Checkbutton(
            self.frame, variable=self.select_all_var, bg=self.bg,
            command=self.toggle_select_all
        )
        select_all_cb.grid(row=0, column=0, sticky="nsew")

        for i, h in enumerate(headings[1:], 1):
            tk.Label(self.frame, text=h, bg=self.bg, fg=self.fg,
                     font=("Segoe UI", 9, "bold"), borderwidth=1,
                     relief="solid").grid(row=0, column=i, sticky="nsew")

        row_num = 1
        for div, funds in grouped.items():
            for fund, uacs_map in funds.items():
                for uacs, data in uacs_map.items():
                    var = tk.BooleanVar()
                    self.row_vars.append(var)

                    obl_total = sum(data["obl"])
                    disb_total = sum(data["disb"])
                    obl_rate = (obl_total / data["allot"] * 100) if data["allot"] else 0
                    disb_rate = (disb_total / obl_total * 100) if obl_total else 0
                    unused = data["allot"] - obl_total
                    unpaid = obl_total - disb_total

                    values = [
                        div, fund, uacs, data["allot"]
                    ] + data["obl"] + [obl_total, obl_rate] + data["disb"] + [disb_total, disb_rate, unused, unpaid]
                    self.row_data.append((var, values))

                    tk.Checkbutton(self.frame, variable=var, bg=self.bg).grid(row=row_num, column=0, sticky="nsew")
                    for c, v in enumerate(values, 1):
                        tk.Label(self.frame,
                                 text=f"{v:,.2f}" if isinstance(v, float) else v,
                                 bg=self.bg, fg=self.fg,
                                 font=("Segoe UI", 9),
                                 borderwidth=1, relief="solid").grid(row=row_num, column=c, sticky="nsew")
                    row_num += 1

        for i in range(len(headings)):
            self.frame.grid_columnconfigure(i, weight=1)
            
    def export_bur(self):
            sender1 = self.sender1_var.get()
            sender2 = self.sender2_var.get()
            year = self.year_var.get()
            as_of_str = self.as_of_date.get()

            if not sender1 or not sender2:
                messagebox.showwarning("Missing Info", "Please select both Signatory 1 and Signatory 2.")
                return

            selected_rows = self.get_selected_summary_rows()
            if not selected_rows:
                messagebox.showwarning("No Selection", "Please select rows to include in the Budget Utilization Rate.")
                return

            try:
                as_of_display = datetime.strptime(as_of_str, "%Y-%m-%d").strftime("%B %d, %Y")
            except Exception:
                messagebox.showerror("Invalid Date", "The 'As of Date' is not valid.")
                return

            today = datetime.today().strftime("%B %d, %Y")

            cc_text = askstring("CC", "Enter CC line:", initialvalue="NONE\nFSD/FORTES/CLJ")
            if not cc_text:
                cc_text = "NONE\nFSD/FORTES/CLJ"

            export_folder = filedialog.askdirectory(title="Select Export Folder")
            if not export_folder:
                return

            cursor = self.connection.cursor()

            def get_office_info(name):
                cursor.execute("SELECT office_head, head_designation, office_name FROM dbo.offices WHERE office_name = ?", (name,))
                return cursor.fetchone() or ("Unknown", "Unknown", name)

            s1_head, s1_pos, s1_office = get_office_info(sender1)
            s2_head, s2_pos, s2_office = get_office_info(sender2)

            class_label_map = {
                "PS": "501 PS",
                "MOOE": "MOOE",
                "CO": "CO",
            }

            division_groups = defaultdict(list)
            for values in selected_rows:
                division_groups[values[0]].append(values)  # values[0] = division

            def format_money(x):
                return clean_text(f"{x:,.2f}")

            def interpret_fund_label(f):
                if "General Fund (01)" in f and "101101" in f:
                    return "Current Year"
                elif "General Fund (01)" in f and "102101" in f:
                    return "Continuing Appropriation"
                return f

            if self.export_format_var.get() == "Word":
                from word_exporter import export_bur_to_word
                export_bur_to_word(
                    division_groups=division_groups,
                    export_folder=export_folder,
                    sender1_info=(s1_head, s1_pos, s1_office),
                    sender2_info=(s2_head, s2_pos, s2_office),
                    year=year,
                    as_of_str=as_of_str,
                    class_label_map=class_label_map,
                    get_office_info=get_office_info,
                    sanitize_filename=sanitize_filename
                )
                messagebox.showinfo("Export Complete", "Budget Utilization Rate memos have been exported to Word successfully.")
                return

            for division, entries in division_groups.items():
                div_head, div_pos, div_name = get_office_info(division)
                cc_lines = cc_text.strip().splitlines()
                footer_func = lambda c, d: draw_footer(c, d, division, cc_lines)

                division_after_dash = division.split("-", 1)[-1].strip() if "-" in division else division
                short_division = division.strip().split()[0]

                pdf_file = os.path.join(export_folder, f"BUR_{sanitize_filename(short_division)} as of {as_of_display}.pdf")

                doc = SimpleDocTemplate(pdf_file, pagesize=(8.5 * inch, 13 * inch), leftMargin=0.85 * inch, rightMargin=0.75 * inch, topMargin=0.35 * inch, bottomMargin=1.1 * inch)

                styles = getSampleStyleSheet()

                justified = ParagraphStyle(
                    name='BURJustified', parent=styles['Normal'], alignment=TA_JUSTIFY,
                    fontSize=11, leading=11, spaceBefore=0, spaceAfter=0
                )
                left_style = ParagraphStyle(
                    name='BURLeftAligned', parent=styles['Normal'], alignment=TA_LEFT,
                    fontSize=11, leading=11, spaceBefore=0, spaceAfter=0
                )
                header_wrap_style = ParagraphStyle(
                    name='BURHeaderWrap', parent=styles['Normal'], fontSize=9,
                    alignment=TA_CENTER, fontName='Helvetica', leading=11
                )
                no_spacing_style = ParagraphStyle(
                    name='BURNoSpacing', fontSize=11, leading=11,
                    spaceBefore=0, spaceAfter=0, leftIndent=0, rightIndent=0, firstLineIndent=0
                )

                elements = []

                def resource_path(relative_path):
                    if hasattr(sys, '_MEIPASS'):
                        return os.path.join(sys._MEIPASS, relative_path)
                    return os.path.join(os.path.abspath("."), relative_path)

                logo_path = resource_path("NMP Logo.png")
                if os.path.exists(logo_path):
                    logo = Image(logo_path, width=1.18 * inch, height=1.18 * inch)
                    logo.hAlign = 'CENTER'
                    elements.append(logo)
                    elements.append(Spacer(1, 12))

                office_cleaned = clean_office_name(s2_office)
                elements.append(Paragraph(f'<para align="center"><b>{office_cleaned}</b></para>', styles["Normal"]))
                elements.append(Spacer(1, 12))
                elements.append(Paragraph("<b>MEMORANDUM</b>", left_style))
                elements.append(Spacer(1, 12))

                header_data = [
                    [Paragraph("<b>FOR     :</b>", no_spacing_style), Paragraph(f"<b>{clean_text(div_head)}</b>", no_spacing_style)],
                    ["", Paragraph(clean_text(div_pos), no_spacing_style)],
                    ["", Paragraph(clean_text(division_after_dash), no_spacing_style)],
                    ["", Spacer(1, 6)],
                    [Paragraph("<b>FROM    :</b>", no_spacing_style), Paragraph(f"<b>{clean_text(s1_head)}</b>", no_spacing_style)],
                    ["", Paragraph(clean_text(s1_pos), no_spacing_style)],
                    ["", Spacer(1, 6)],
                    ["", Paragraph(f"<b>{clean_text(s2_head)}</b>", no_spacing_style)],
                    ["", Paragraph(clean_text(s2_pos), no_spacing_style)],
                    ["", Spacer(1, 6)],
                    [Paragraph("<b>DATE     :</b>", no_spacing_style), Paragraph(f"<b>{today}</b>", no_spacing_style)],
                    ["", Spacer(1, 6)],
                    [Paragraph("<b>SUBJECT     :</b>", no_spacing_style), Paragraph(f"<b>Budget Utilization Rate FY {year} – {clean_text(division_after_dash)}</b>", no_spacing_style)],
                ]

                header_table = Table(header_data, colWidths=[60, 408], hAlign='LEFT')
                header_table.setStyle(TableStyle([
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                    ('TOPPADDING', (0, 0), (-1, -1), 2),
                    ('LEFTPADDING', (0, 0), (-1, -1), 0),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ]))

                elements.append(header_table)
                elements.append(Spacer(1, 4))
                elements.append(HRFlowable(width="100%", thickness=1, color=colors.black, spaceBefore=0, spaceAfter=6))

                elements.append(Paragraph(
                    f"We respectfully submit the summary reflecting the budget utilization of your good office as of {as_of_display}.",
                    justified))
                elements.append(Spacer(1, 12))

                elements.append(Paragraph(
                    "Presented below is your Budget Utilization Rate (BUR), including remaining balances.",
                    justified))
                elements.append(Spacer(1, 12))

                fund_groups = defaultdict(list)
                for data in entries:
                    fund_groups[data[1]].append(data)

                for fund, data_list in fund_groups.items():
                    fund_label = interpret_fund_label(fund)
                    elements.append(Paragraph(f"<b>Funding Source: {fund} ({fund_label})</b>", styles["Normal"]))
                    elements.append(Spacer(1, 6))

                    table_data = [[
                        Paragraph("Allotment Class", header_wrap_style),
                        Paragraph("Allotment", header_wrap_style),
                        Paragraph("Obligation", header_wrap_style),
                        Paragraph("Obligation Rate", header_wrap_style),
                        Paragraph("Unused Allotment", header_wrap_style),
                    ]]

                    sorted_data = sorted(data_list, key=lambda x: ("CO" if x[2] == "CO" else "MOOE"))

                    for data in sorted_data:
                        uacs = data[2]
                        allot, q1, q2, q3, q4, total_obl, obl_rate, d1, d2, d3, d4, total_disb, disb_rate, unused, unpaid = data[3:]
                        table_data.append([
                            f"({class_label_map.get(uacs, uacs)})",
                            format_money(allot),
                            format_money(total_obl),
                            f"{obl_rate:.2f}%",
                            format_money(unused),
                        ])

                    table = Table(table_data, hAlign='LEFT', colWidths=[100, 90, 90, 80, 100])
                    table.setStyle(TableStyle([ 
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#FFFFFF")),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica'),
                        ('FONTSIZE', (0, 0), (-1, 0), 7),
                        ('FONTSIZE', (0, 1), (-1, -1), 8),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                        ('TOPPADDING', (0, 0), (-1, -1), 1),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
                        ('LEFTPADDING', (0, 0), (-1, -1), 1),
                        ('RIGHTPADDING', (0, 0), (-1, -1), 1),
                    ]))
                    elements.append(table)
                    elements.append(Spacer(1, 12))

                elements.append(Paragraph("For your reference and information.<br/><br/>Thank you.", justified))
                elements.append(Spacer(1, 48))
                elements.append(Paragraph(f"<b>{s1_head}</b>", styles["Normal"]))
                elements.append(Paragraph(s1_pos, styles["Normal"]))
                elements.append(Paragraph(s1_office, styles["Normal"]))
                elements.append(Spacer(1, 36))
                elements.append(Paragraph(f"<b>{s2_head}</b>", styles["Normal"]))
                elements.append(Paragraph(s2_pos, styles["Normal"]))
                elements.append(Spacer(1, 24))

                #doc.build(elements, onFirstPage=footer_func, onLaterPages=footer_func)
                apply_footer_templates(doc, footer_func)
                doc.build(elements)

            CTkMessagebox(title="Export Complete", message="Budget Utilization Rate memos have been exported successfully.", icon="check", option_1="OK")
        
    def export_selected_memos(self):
        sender1 = self.sender1_var.get()
        sender2 = self.sender2_var.get()
        year = self.year_var.get()
        as_of_str = self.as_of_entry.get_date().strftime("%Y-%m-%d")
        from datetime import datetime
        today = datetime.today().strftime("%B %d, %Y")

        no_spacing_style = ...  # Your existing style setup
        today = datetime.today().strftime("%B %d, %Y")

        if not sender1 or not sender2:
            messagebox.showwarning("Missing Info", "Please select both Signatory 1 and Signatory 2.")
            return

        cc_text = askstring("CC", "Enter CC line:", initialvalue="NONE\nFSD/FORTES/CLJ")
        if not cc_text:
            cc_text = "NONE\nFSD/FORTES/CLJ"

        export_folder = filedialog.askdirectory(title="Select Export Folder")
        if not export_folder:
            return

        cursor = self.connection.cursor()

        def get_office_info(name):
            cursor.execute("SELECT office_head, head_designation, office_name FROM dbo.offices WHERE office_name = ?", (name,))
            return cursor.fetchone() or ("Unknown", "Unknown", name)

        s1_head, s1_pos, s1_office = get_office_info(sender1)
        s2_head, s2_pos, s2_office = get_office_info(sender2)

        from collections import defaultdict
        division_groups = defaultdict(list)
        for var, data in self.row_data:
            if var.get():
                division_groups[data[0]].append(data)  # data[0] = division

        if self.export_format_var.get() == "Word":
            from word_exporter import export_memos_to_word  # make sure this file/module exists
            export_memos_to_word(
                division_groups=division_groups,
                export_folder=export_folder,
                sender1_info=(s1_head, s1_pos, s1_office),
                sender2_info=(s2_head, s2_pos, s2_office),
                year=year,
                as_of_str=as_of_str,
                get_office_info=get_office_info,
                sanitize_filename=sanitize_filename
            )
            messagebox.showinfo("Export Complete", "Memos have been exported to Word successfully.")
            return

        # Continue with PDF export as before
        for division, entries in division_groups.items():
            div_head, div_pos, div_name = get_office_info(division)
            cc_lines = cc_text.strip().splitlines()
            footer_func = lambda c, d: draw_footer(c, d, division, cc_lines)

            as_of_display = datetime.strptime(as_of_str, "%Y-%m-%d").strftime("%B %d, %Y")

            short_division = division.strip().split()[0]  # Get only the first word

            # ✅ You need this line:
            pdf_file = os.path.join(export_folder, f"Memo_{sanitize_filename(short_division)} as of {as_of_display}.pdf")
            

            doc = SimpleDocTemplate(pdf_file, pagesize=(8.5 * inch, 13 * inch), leftMargin=0.85 * inch, rightMargin=0.75 * inch, topMargin=0.35 * inch, bottomMargin=0.25 * inch)
            apply_footer_templates(doc, footer_func)
            styles = getSampleStyleSheet()

            justified = ParagraphStyle(
                name='Justified',
                parent=styles['Normal'],
                alignment=TA_JUSTIFY,
                fontSize=11,
                leading=11,
                leftIndent=0,
                rightIndent=0,
                firstLineIndent=0,
                spaceBefore=0,
                spaceAfter=0
            )

            left_style = ParagraphStyle(
                name='LeftAligned',
                parent=styles['Normal'],
                alignment=TA_LEFT,
                fontSize=11,
                leading=11,
                leftIndent=0,
                rightIndent=0,
                firstLineIndent=0,
                spaceBefore=0,
                spaceAfter=0
            )
            center_style = ParagraphStyle(
                name='Centered',
                parent=styles['Normal'],
                alignment=TA_CENTER,
                leftIndent=0,
                rightIndent=0,
                firstLineIndent=0,
                spaceBefore=0,
                spaceAfter=0
            )
            header_wrap_style = ParagraphStyle(
                name='HeaderWrap',
                parent=styles['Normal'],
                fontSize=9,
                alignment=TA_CENTER,
                fontName='Helvetica',
                leading=11,
                leftIndent=0,
                rightIndent=0,
                firstLineIndent=0,
                spaceBefore=0,
                spaceAfter=0
            )
            no_spacing_style = ParagraphStyle(
                name='NoSpacing',
                fontSize=11,                # or 11, depending on your Word style
                leading=11,                 # line height; slightly above font size
                spaceBefore=0,
                spaceAfter=0,
                leftIndent=0,
                rightIndent=0,
                firstLineIndent=0
            )            
            elements = []

            def resource_path(relative_path):
                """Get absolute path to resource (works for dev and for PyInstaller)"""
                if hasattr(sys, '_MEIPASS'):
                    return os.path.join(sys._MEIPASS, relative_path)
                return os.path.join(os.path.abspath("."), relative_path)

            # Add NMP Logo centered
            logo_path = resource_path("NMP Logo.png")
            if os.path.exists(logo_path):
                logo = Image(logo_path, width=1.18 * inch, height=1.18 * inch)
                logo.hAlign = 'CENTER'
                elements.append(logo)
                elements.append(Spacer(1, 12))
            else:
                print("⚠️ NMP Logo.png not found!")
                
            # Add office name and memorandum label
            office_cleaned = clean_office_name(s2_office)
            elements.append(Paragraph(f'<para align="center"><b>{office_cleaned}</b></para>', styles["Normal"]))
            elements.append(Spacer(1, 12))
            elements.append(Paragraph("<b>MEMORANDUM</b>", left_style))
            elements.append(Spacer(1, 12))

            division_after_dash = division.split("-", 1)[-1].strip() if "-" in division else division

            header_data = [
                [Paragraph("<b>FOR:</b>", no_spacing_style), Paragraph(f"<b>{clean_text(div_head)}</b>", no_spacing_style)],
                ["", Paragraph(clean_text(div_pos), no_spacing_style)],
                ["", Paragraph(clean_text(division_after_dash), no_spacing_style)],
                ["", Spacer(1, 6)],
                [Paragraph("<b>FROM:</b>", no_spacing_style), Paragraph(f"<b>{clean_text(s1_head)}</b>", no_spacing_style)],
                ["", Paragraph(clean_text(s1_pos), no_spacing_style)],
                ["", Spacer(1, 6)],
                ["", Paragraph(f"<b>{clean_text(s2_head)}</b>", no_spacing_style)],
                ["", Paragraph(clean_text(s2_pos), no_spacing_style)],
                ["", Spacer(1, 6)],
                [Paragraph("<b>DATE:</b>", no_spacing_style), Paragraph(f"<b>{today}</b>", no_spacing_style)],
                ["", Spacer(1, 6)],
                [Paragraph("<b>SUBJECT:</b>", no_spacing_style), Paragraph(f"<b>Status of Fund – {clean_text(division_after_dash)}</b>", no_spacing_style)],
            ]

            # 2. Create the table
            header_table = Table(header_data, colWidths=[60, 408], hAlign='LEFT')
            header_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))

            # 3. Add to elements
            elements.append(header_table)
            elements.append(Spacer(1, 4))  # Space before the line
            elements.append(HRFlowable(width="100%", thickness=1, color=colors.black, spaceBefore=0, spaceAfter=6))

            elements.append(Paragraph(
                f"We respectfully submit the summary reflecting the budget utilization of your good office as of {as_of_display}.", 
                justified))
            elements.append(Spacer(1, 12))

            elements.append(Paragraph(
                "Presented below is your Budget Utilization Rate (BUR), including remaining balances. A graphical illustration is provided in Annex 'A' for your reference.", 
                justified))
            elements.append(Spacer(1, 12))

            fund_groups = defaultdict(list)
            for data in entries:
                fund = data[1]
                fund_groups[fund].append(data)

            def interpret_fund_label(f):
                if "General Fund (01)" in f and "101101" in f:
                    return "Current Year"
                elif "General Fund (01)" in f and "102101" in f:
                    return "Continuing Appropriation"
                return f

            def format_money(x): return clean_text(f"{x:,.2f}")

            for fund, data_list in fund_groups.items():
                fund_label = interpret_fund_label(fund)
                elements.append(Paragraph(f"<b>Funding Source: {fund} ({fund_label})</b>", styles["Normal"]))
                elements.append(Spacer(1, 6))

                table_data = [[
                    Paragraph("Type", header_wrap_style),
                    Paragraph("Allotment", header_wrap_style),
                    Paragraph("Total Obligation", header_wrap_style),
                    Paragraph("Obligation Rate", header_wrap_style),
                    Paragraph("Total Disbursement", header_wrap_style),
                    Paragraph("Disbursement Rate", header_wrap_style),
                    Paragraph("Unutilized Allotment", header_wrap_style),
                    Paragraph("Unpaid Obligation", header_wrap_style)
                ]]

                # Sort MOOE first then CO
                sorted_data = sorted(data_list, key=lambda x: ("CO" if x[2] == "CO" else "MOOE"))

                for data in sorted_data:
                    uacs = data[2]
                    allot, q1, q2, q3, q4, total_obl, obl_rate, d1, d2, d3, d4, total_disb, disb_rate, unused, unpaid = data[3:]
                    table_data.append([
                        uacs,
                        format_money(allot),
                        format_money(total_obl),
                        f"{obl_rate:.2f}%",
                        format_money(total_disb),
                        f"{disb_rate:.2f}%",
                        format_money(unused),
                        format_money(unpaid)
                    ])

                table = Table(table_data, hAlign='LEFT', colWidths=[30, 66, 66, 55, 66, 66, 66, 66])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#FFFFFF")),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, 0), 7),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),

                    ('TOPPADDING', (0, 0), (-1, -1), 1),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
                    ('LEFTPADDING', (0, 0), (-1, -1), 1),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 1),
                ]))
                elements.append(table)
                elements.append(Spacer(1, 12))

        #     elements.append(Paragraph(f"In this regard, we encourage you to closely monitor and expedite the procurement and implementation of the approved programs, activities, and projects for Fiscal Year {year}. This will help further enhance the Agency's Budget Utilization Rate (BUR).", justified))
        #     elements.append(Spacer(1, 12))
        #     elements.append(Paragraph("For your reference and information.<br/><br/>Thank you.", justified))
        #     elements.append(Spacer(1, 48))
        #     elements.append(Paragraph(f"<b>{s1_head}</b>", styles["Normal"]))
        #     elements.append(Paragraph(s1_pos, styles["Normal"]))
        #     elements.append(Paragraph(s1_office, styles["Normal"]))
        #     elements.append(Spacer(1, 36))
        #     elements.append(Paragraph(f"<b>{s2_head}</b>", styles["Normal"]))
        #     elements.append(Paragraph(s2_pos, styles["Normal"]))
        #     elements.append(Spacer(1, 24))

        #     doc.build(elements, onFirstPage=footer_func, onLaterPages=footer_func)

        # messagebox.showinfo("Export Complete", "Memos have been exported successfully.")

            elements.append(Paragraph(f"In this regard, we encourage you to closely monitor and expedite the procurement and implementation of the approved programs, activities, and projects for Fiscal Year {year}. This will help further enhance the Agency's Budget Utilization Rate (BUR).", justified))
            elements.append(Spacer(1, 12))
            elements.append(Paragraph("For your reference and information.<br/><br/>Thank you.", justified))
            elements.append(Spacer(1, 48))
            elements.append(Paragraph(f"<b>{s1_head}</b>", styles["Normal"]))
            elements.append(Paragraph(s1_pos, styles["Normal"]))
            elements.append(Paragraph(s1_office, styles["Normal"]))
            elements.append(Spacer(1, 36))
            elements.append(Paragraph(f"<b>{s2_head}</b>", styles["Normal"]))
            elements.append(Paragraph(s2_pos, styles["Normal"]))
            elements.append(Spacer(1, 24))

            #
            cursor.execute("""
                SELECT e.date_created, e.earmark_no, e.requisitionist, e.particulars, e.amount, e.remarks
                FROM dbo.earmarks e
                JOIN dbo.allotments a ON e.allotment_id = a.id
                WHERE a.division_office = ?
                  AND e.status = 'On-going'
                  AND YEAR(e.date_created) = ?
                  AND e.date_created <= ?
                ORDER BY e.earmark_no ASC
            """, (division, year, as_of_str))
            annex_earmark_rows = cursor.fetchall()
            
            elements.append(NextPageTemplate('NoFooter'))
            elements.append(PageBreak())
            elements.append(Paragraph(f"<b>Annex 'A' \u2013 Ongoing earmark list \u2013 {clean_text(division_after_dash)}</b>", styles["Normal"]))
            elements.append(Spacer(1, 12))

            if not annex_earmark_rows:
                elements.append(Paragraph("No ongoing earmarks found.", justified))
            else:
                annex_table_data = [[
                    Paragraph("Date Created", header_wrap_style),
                    Paragraph("Earmark No", header_wrap_style),
                    Paragraph("Requisitionist", header_wrap_style),
                    Paragraph("Particulars", header_wrap_style),
                    Paragraph("Amount", header_wrap_style),
                    Paragraph("Remarks", header_wrap_style),
                ]]
                annex_particulars_style = ParagraphStyle(
                    name='AnnexParticulars', parent=styles['Normal'], fontSize=8, leading=10
                )

                annex_total_amount = 0.0
                for e_date, e_no, e_req, e_particulars, e_amount, e_remarks in annex_earmark_rows:
                    e_date_str = e_date.strftime("%Y-%m-%d") if isinstance(e_date, datetime) else str(e_date)
                    try:
                        e_amount_val = float(e_amount)
                    except (TypeError, ValueError):
                        e_amount_val = 0.0
                    annex_total_amount += e_amount_val
                    annex_table_data.append([
                        clean_text(e_date_str), clean_text(e_no or ""),
                        Paragraph(clean_text(e_req or ""), annex_particulars_style),
                        Paragraph(clean_text(e_particulars or ""), annex_particulars_style),
                        format_money(e_amount_val),
                        Paragraph(clean_text(e_remarks or ""), annex_particulars_style)
                    ])

                annex_table_data.append([
                    "", "", "", "GRAND TOTAL", format_money(annex_total_amount), ""
                ])

                annex_table = Table(annex_table_data, hAlign='LEFT', colWidths=[48, 55, 90, 150, 60, 90])
                annex_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4a6fa5")),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 8),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                    ('TOPPADDING', (0, 0), (-1, -1), 2),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                    ('SPAN', (0, -1), (2, -1)),
                    ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#e8edf7")),
                    ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ]))
                elements.append(annex_table)

            #build(elements, onFirstPage=footer_func, onLaterPages=footer_func)
            doc.build(elements)

        messagebox.showinfo("Export Complete", "Memos have been exported successfully.")

if __name__ == "__main__":
    session.user_role = "Administrator"
    session.user_office = "Finance Division"

    root = tk.Tk()
    root.title("Updated Summary Memo")
    root.geometry("1400x700")

    app = SummaryMemo(root, dark_mode=True)
    app.pack(fill="both", expand=True)
    root.mainloop()
