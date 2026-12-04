# reporting.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry
from datetime import datetime, date
from typing import Optional, List

import openpyxl
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins

from reportlab.lib.pagesizes import A3, landscape
from reportlab.platypus import Table, TableStyle, SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

import session

# ---------- helpers ----------
def format_amount(value):
    try:
        return f"{float(str(value).replace(',', '').replace('₱', '')):,.2f}"
    except Exception:
        return value

def parse_amount(value):
    try:
        return float(str(value).replace(',', '').replace('₱', ''))
    except Exception:
        return 0.0
    
ALLOTMENT_CLASS = {
    "501" : "Personnel Services",
    "502" : "Maintenance and Other Operating Expenses",
    "506" : "Capital Outlay"
}

class ReportDialog:
    def __init__(self, master, conn):
        self.master = master
        self.conn = conn

        # Safely get values from session
        self.user_role = getattr(session, "user_role", "User")
        self.user_office = getattr(session, "user_office", "N/A")

        self.format_type: Optional[str] = None  # "Excel" | "PDF"
        self.dialog_fmt = None
        self.dialog_filter = None

        # filled by step 2
        self.filter_date_from: Optional[date] = None
        self.filter_date_to: Optional[date] = None
        self.filter_division: Optional[str] = None
        self.filter_fsource: Optional[str] = None

    # ------------------------ PUBLIC ------------------------
    def show(self):
        self._show_format_dialog()

    # ------------------------ STEP 1 ------------------------
    def _show_format_dialog(self):
        self.dialog_fmt = tk.Toplevel(self.master)
        self.dialog_fmt.title("Generate Report")
        self._center_window(self.dialog_fmt, 360, 220)
        self.dialog_fmt.configure(bg="#ecf0f1")

        frame = ttk.Frame(self.dialog_fmt, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Generate Fund Report", font=("Segoe UI", 12, "bold")).pack(pady=(0, 10))
        ttk.Label(frame, text="Choose report format:", font=("Segoe UI", 10)).pack(pady=(0, 10))

        options = ["Excel (.xlsx)", "PDF (.pdf)"]
        report_format = tk.StringVar(value=options[0])

        option_menu = ttk.OptionMenu(frame, report_format, options[0], *options)
        option_menu.config(width=20)
        option_menu.pack(pady=(0, 10))

        style = ttk.Style(self.dialog_fmt)
        style.configure("Green.TButton", foreground="white", background="#27ae60")
        style.map("Green.TButton", background=[("active", "#2ecc71")])
        style.configure("Red.TButton", foreground="white", background="#c0392b")
        style.map("Red.TButton", background=[("active", "#e74c3c")])

        button_frame = ttk.Frame(frame)
        button_frame.pack(pady=10)

        ttk.Button(
            button_frame, text="Next ▶", style="Green.TButton",
            command=lambda: self._proceed_to_filters(report_format.get().split()[0])  # "Excel" or "PDF"
        ).pack(side="left", padx=10)

        ttk.Button(
            button_frame, text="Cancel", style="Red.TButton",
            command=self.dialog_fmt.destroy
        ).pack(side="left", padx=10)

    def _proceed_to_filters(self, fmt: str):
        self.format_type = fmt
        self.dialog_fmt.destroy()
        self._show_filter_dialog()

    # ------------------------ STEP 2 ------------------------
    def _show_filter_dialog(self):
        # Defaults
        today = datetime.today().date()
        first_of_year = today.replace(month=1, day=1)

        # Distinct values for dropdowns
        divisions = self._get_distinct("division_office")
        funding_sources = self._get_distinct("funding_source")

        # Add "All" on top
        divisions = ["All"] + divisions
        funding_sources = ["All"] + funding_sources

        self.dialog_filter = tk.Toplevel(self.master)
        self.dialog_filter.title("📊 Report Filters")
        self._center_window(self.dialog_filter, 370, 270)

        frame = ttk.Frame(self.dialog_filter, padding=20)
        frame.pack(fill="both", expand=True)

        # Title
        ttk.Label(
            frame,
            text="📊 Report Filters",
            font=("Segoe UI", 13, "bold"),
            foreground="#2C3E50"
        ).grid(row=0, column=0, columnspan=2, pady=(0, 12))

        # Date covered
        ttk.Label(frame, text="📅 From:").grid(row=1, column=0, sticky="e", padx=(0, 6))
        de_from = DateEntry(frame, width=32)
        de_from.set_date(first_of_year)
        de_from.grid(row=1, column=1, sticky="w", pady=3)

        ttk.Label(frame, text="📅 To:").grid(row=2, column=0, sticky="e", padx=(0, 6))
        de_to = DateEntry(frame, width=32)
        de_to.set_date(today)
        de_to.grid(row=2, column=1, sticky="w", pady=(2, 10))

        # Division
        ttk.Label(frame, text="🏢 Division:").grid(row=3, column=0, sticky="e", padx=(0, 6))
        div_var = tk.StringVar()
        division_cb = ttk.Combobox(frame, textvariable=div_var, state="readonly", width=32)

        if self.user_role == "Client User":
            div_var.set(self.user_office)
            division_cb["values"] = [self.user_office]
            division_cb.current(0)
            division_cb.state(["disabled"])
        else:
            division_cb["values"] = divisions
            division_cb.current(0)
        division_cb.grid(row=3, column=1, sticky="w", pady=3)

        # Funding source
        ttk.Label(frame, text="💰 Funding Source:").grid(row=4, column=0, sticky="e", padx=(0, 6))
        fs_var = tk.StringVar()
        fs_cb = ttk.Combobox(frame, textvariable=fs_var, state="readonly", width=32)
        fs_cb["values"] = funding_sources
        fs_cb.current(0)
        fs_cb.grid(row=4, column=1, sticky="w", pady=(2, 12))
        
        ttk.Label(frame, text="Allotment Class: ").grid(row=5, column=0, sticky="e", padx=(0,6))
        allotment_class_var = tk.StringVar()
        allotment_class_cb = ttk.Combobox(frame, textvariable=allotment_class_var, state="readonly", width=32)
        allotment_class_options = ["All"] + [
            f"{code} - {label}" for code, label in ALLOTMENT_CLASS.items()
        ]
        allotment_class_cb["values"] = allotment_class_options
        allotment_class_cb.current(0)
        allotment_class_cb.grid(row=5, column=1, sticky="w", pady=(2, 12))
        
        ttk.Label(frame, text="UACS Code").grid(row=6, column=0, sticky="e", padx=(0,6))
        uacs_code_var = tk.StringVar()
        uacs_code_cb = ttk.Combobox(frame, textvariable=uacs_code_var, state="readonly", width=32)

        uacs_rows = self._get_distinct_uacs()
        uacs_code_options_map = {"All": None}
        uacs_code_options = ["All"]
        for code, desc in uacs_rows:
            label = f"{code} - {desc}" if desc else code
            uacs_code_options_map[label] = code
            uacs_code_options.append(label)

        uacs_code_cb["values"] = uacs_code_options
        uacs_code_cb.current(0)
        uacs_code_cb.grid(row=6, column=1, sticky="w", pady=(2,12))
        
        
        # Buttons Frame
        button_frame = tk.Frame(frame, bg="#F8F9FA")
        button_frame.grid(row=8, column=0, columnspan=2, pady=12)

        # Styled Buttons
        style = ttk.Style()
        style.configure("Generate.TButton", foreground="white", background="#27AE60", font=("Segoe UI", 10, "bold"))
        style.map("Generate.TButton", background=[('active', '#2ECC71')])

        style.configure("Cancel.TButton", foreground="white", background="#C0392B", font=("Segoe UI", 10, "bold"))
        style.map("Cancel.TButton", background=[('active', '#E74C3C')])

        ttk.Button(
            button_frame,
            text="✔ Generate Report",
            style="Generate.TButton",
            command=lambda: self._generate_with_filters(
                de_from.get_date(), de_to.get_date(),
                div_var.get(), fs_var.get(), allotment_class_var.get(),
                uacs_code_options_map.get(uacs_code_var.get())
            )
        ).pack(side="left", padx=10)

        ttk.Button(
            button_frame,
            text="✖ Cancel",
            style="Cancel.TButton",
            command=self.dialog_filter.destroy
        ).pack(side="left", padx=10)

    def _generate_with_filters(self, dfrom, dto, division, fsource, aclass="All", uacs_code = None):
        self.filter_date_from = dfrom
        self.filter_date_to = dto
        self.filter_division = None if division == "All" else division
        self.filter_fsource = None if fsource == "All" else fsource
        self.filter_allotment_class = None if aclass == "All" else aclass.split(" - ")[0]
        self.filter_uacs_code = uacs_code

        save_path = self._ask_save_path(self.format_type)
        if not save_path:
            return

        try:
            data, date_from, date_to = self.gather_report_data(
                self.filter_date_from,
                self.filter_date_to,
                self.filter_division,
                self.filter_fsource,
                self.filter_allotment_class,
                self.filter_uacs_code
            )

            if self.format_type == "Excel":
                self.create_excel_report(data, date_from, date_to, save_path)
            else:
                self.create_pdf_report(data, date_from, date_to, save_path)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate report:\n{e}", parent=self.dialog_filter)
            return

        self.dialog_filter.destroy()

    def _get_distinct_uacs(self) -> List[tuple]:
        cursor = self.conn.cursor()
        cursor.execute("""
                       SELECT DISTINCT uacs_code, uacs_description 
                       FROM allotments
                       WHERE uacs_code IS NOT NULL AND uacs_code <> ''
                       """)
        rows = cursor.fetchall()
        cursor.close()
        return sorted(rows, key=lambda r: r[0])
    
    #
    def _get_distinct(self, column: str) -> List[str]:
        cursor = self.conn.cursor()
        cursor.execute(f"SELECT DISTINCT {column} FROM allotments WHERE {column} IS NOT NULL AND {column} <> ''")
        vals = [row[0] for row in cursor.fetchall()]
        cursor.close()
        return sorted(vals)

    def _ask_save_path(self, fmt: str) -> Optional[str]:
        filetypes = [("Excel Files", "*.xlsx")] if fmt == "Excel" else [("PDF Files", "*.pdf")]
        ext = ".xlsx" if fmt == "Excel" else ".pdf"
        return filedialog.asksaveasfilename(defaultextension=ext, initialfile="Allotment Obligations Disbursement Summary",filetypes=filetypes, parent=self.dialog_filter)

    def gather_report_data(self, date_from, date_to, division: Optional[str], funding_source: Optional[str], allotment_class: Optional[str] = None, uacs_code: Optional[str] = None):
        cursor = self.conn.cursor()

        #allotments
        query = """
            SELECT id, date_created, division_office, funding_source,
                   project_description, uacs_code, uacs_description, allotment_amount, remarks
            FROM allotments
            WHERE date_created BETWEEN ? AND ?
        """
        params: List = [date_from, date_to]

        if division:
            query += " AND division_office = ?"
            params.append(division)
        if funding_source:
            query += " AND funding_source = ?"
            params.append(funding_source)
        if allotment_class:
            query += " AND uacs_code LIKE ?"
            params.append(f"{allotment_class}%")
        if uacs_code:
            query += " AND uacs_code = ?"
            params.append(uacs_code)    
        

        cursor.execute(query, params)
        allotments = []
        for row in cursor.fetchall():
            id_, date_val, division_office, funding_source, proj, code, desc, amt, rem = row
            data = {
                "Date Created": date_val.strftime('%Y-%m-%d') if date_val else "",
                "Division": division_office,
                "Funding Source": funding_source,
                "Project Description": proj,
                "UACS Code": code,
                "UACS Description": desc,
                "Amount": amt,
                "Remarks": rem or "",
                "id": id_,
                "obligations": []
            }
            allotments.append(data)

        # --- Get Obligations & Disbursements ---
        for allotment in allotments:
            cursor.execute("""
                SELECT id, allotment_id, date_created, en_no, ors_burs_no, payee, particulars, amount, remarks
                FROM obligations
                WHERE allotment_id = ? AND date_created BETWEEN ? AND ?
            """, (allotment["id"], date_from, date_to))
            obligations = []
            for ob_row in cursor.fetchall():
                ob = {
                    "id": ob_row[0],
                    "Date Created": ob_row[2],
                    "EN No": ob_row[3],
                    "ORS/BURS No": ob_row[4],
                    "Payee": ob_row[5],
                    "Particulars": ob_row[6],
                    "Amount": ob_row[7],
                    "Remarks": ob_row[8],
                    "disbursements": []
                }

                # --- Filter disbursements ---
                cursor.execute("""
                    SELECT id, obligation_id, date_created, dv_no, particulars, amount, remarks
                    FROM disbursements
                    WHERE obligation_id = ? AND date_created BETWEEN ? AND ?
                """, (ob["id"], date_from, date_to))
                for dis_row in cursor.fetchall():
                    ob["disbursements"].append({
                        "Date Created": dis_row[2],
                        "DV No": dis_row[3],
                        "Particulars": dis_row[4],
                        "Amount": dis_row[5],
                        "Remarks": dis_row[6]
                    })
                obligations.append(ob)

            allotment["obligations"] = obligations

        cursor.close()
        return allotments, date_from, date_to

    # ------------------------ WRITERS (unchanged logic) ------------------------
    def create_excel_report(self, data, date_from, date_to, save_path):
        # (your Excel code here – pasted exactly as you sent, unchanged)
        # -------------- SNIPPET START --------------
        divisions = {item['Division'] for item in data if item.get('Division')}
        if len(divisions) == 1:
            header_division = divisions.pop()
        else:
            header_division = "NATIONAL MUSEUM OF THE PHILIPPINES"

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Status of Fund"

        ws.page_setup.paperSize = ws.PAPERSIZE_A3
        ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
        ws.page_margins = PageMargins(left=0.5, right=0.5, top=0.75, bottom=0.75)

        row_num = 1
        ws.merge_cells(start_row=row_num, start_column=1, end_row=row_num, end_column=13)
        ws.cell(row=row_num, column=1, value="Status of Fund").font = Font(size=18, bold=True)
        ws.cell(row=row_num, column=1).alignment = Alignment(horizontal="center")
        row_num += 1

        ws.merge_cells(start_row=row_num, start_column=1, end_row=row_num, end_column=13)
        ws.cell(row=row_num, column=1, value=header_division).font = Font(size=14, bold=True)
        ws.cell(row=row_num, column=1).alignment = Alignment(horizontal="center")
        row_num += 1

        ws.merge_cells(start_row=row_num, start_column=1, end_row=row_num, end_column=13)
        ws.cell(row=row_num, column=1, 
                value=f"For the period covering {date_from.strftime('%B %d, %Y')} to {date_to.strftime('%B %d, %Y')}")
        ws.cell(row=row_num, column=1).alignment = Alignment(horizontal="center")
        ws.cell(row=row_num, column=1).font = Font(size=12, italic=True)
        row_num += 2
    
        funding_sources = {}
        for a in data:
            fs = a["Funding Source"]
            if fs not in funding_sources:
                funding_sources[fs] = []
            funding_sources[fs].append(a)

        grand_allotment = 0
        grand_obligation = 0
        grand_disbursement = 0

        for fs, allotments in funding_sources.items():
            ws.cell(row=row_num, column=1, value=f"Funding Source: {fs}").font = Font(bold=True, size=13)
            row_num += 1
            projects = {}
            for a in allotments:
                proj = a["Project Description"]
                if proj not in projects:
                    projects[proj] = []
                projects[proj].append(a)
            for proj, alts in projects.items():
                ws.cell(row=row_num, column=1, value=f"{proj}").font = Font(italic=True, bold=True)
                row_num += 1
                uacs_groups = {}
                for a in alts:
                    uacs = f"{a['UACS Code']} {a['UACS Description']}"
                    if uacs not in uacs_groups:
                        uacs_groups[uacs] = []
                    uacs_groups[uacs].append(a)
                for uacs, uacs_alts in uacs_groups.items():
                    for alt in uacs_alts:
                        ws.cell(row=row_num, column=1, value=alt['UACS Code'])
                        ws.cell(row=row_num, column=2, value=alt['UACS Description'])
                        ws.cell(row=row_num, column=3, value=format_amount(alt['Amount']))
                        ws.cell(row=row_num, column=3).number_format = '#,##0.00'
                        ws.cell(row=row_num, column=3).font = Font(bold=True)
                        ws.cell(row=row_num, column=4, value="")
                        headers = [
                            "Obligation Date", "EN No.", "ORS/BURS No.", "Payee",
                            "Obligation Particulars", "Obligation Amount", "Allotment Balance",
                            "DV No.", "Disbursement Particulars", "Disbursement Amount"
                        ]
                        for i, h in enumerate(headers, 4):
                            ws.cell(row=row_num, column=i, value=h).font = Font(bold=True)
                            ws.cell(row=row_num, column=i).alignment = Alignment(horizontal="center")
                        row_num += 1
                        subtotal_obligation = 0
                        subtotal_disbursement = 0
                        for ob in alt.get("obligations", []):
                            ws.cell(row=row_num, column=4, value=ob['Date Created'].strftime('%B %d, %Y') if ob['Date Created'] else "")
                            ws.cell(row=row_num, column=5, value=ob['EN No'])
                            ws.cell(row=row_num, column=6, value=ob['ORS/BURS No'])
                            ws.cell(row=row_num, column=7, value=ob['Payee'])
                            ws.cell(row=row_num, column=8, value=ob['Particulars'])
                            ws.cell(row=row_num, column=9, value=format_amount(ob['Amount']))
                            ws.cell(row=row_num, column=9).number_format = '#,##0.00'
                            subtotal_obligation += parse_amount(ob['Amount'])
                            ws.cell(row=row_num, column=10, value=format_amount(parse_amount(alt['Amount']) - subtotal_obligation))
                            for d in ob.get("disbursements", []):
                                ws.cell(row=row_num, column=11, value=d['DV No'])
                                ws.cell(row=row_num, column=12, value=d['Particulars'])
                                ws.cell(row=row_num, column=13, value=format_amount(d['Amount']))
                                ws.cell(row=row_num, column=13).number_format = '#,##0.00'
                                subtotal_disbursement += parse_amount(d['Amount'])
                                row_num += 1
                            if not ob.get("disbursements"):
                                row_num += 1
                        ws.cell(row=row_num, column=8, value="SUBTOTAL:").font = Font(bold=True)
                        ws.cell(row=row_num, column=9, value=format_amount(subtotal_obligation)).font = Font(bold=True)
                        ws.cell(row=row_num, column=10, value=format_amount(parse_amount(alt['Amount']) - subtotal_obligation)).font = Font(bold=True)
                        ws.cell(row=row_num, column=13, value=format_amount(subtotal_disbursement)).font = Font(bold=True)
                        row_num += 2
                        grand_allotment += parse_amount(alt['Amount'])
                        grand_obligation += subtotal_obligation
                        grand_disbursement += subtotal_disbursement
        ws.cell(row=row_num, column=8, value="TOTAL:").font = Font(bold=True)
        ws.cell(row=row_num, column=9, value=format_amount(grand_obligation)).font = Font(bold=True)
        ws.cell(row=row_num, column=10, value=format_amount(grand_allotment - grand_obligation)).font = Font(bold=True)
        ws.cell(row=row_num, column=13, value=format_amount(grand_disbursement)).font = Font(bold=True)
        for col in range(1, 14):
            ws.column_dimensions[get_column_letter(col)].width = 18
        wb.save(save_path)
        messagebox.showinfo("Report", f"Excel report saved to {save_path}")

    # ---------------- PDF Report ----------------
    def create_pdf_report(self, data, date_from, date_to, save_path):
        doc = SimpleDocTemplate(
            save_path,
            pagesize=landscape(A3),
            rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=18
        )
        elements = []
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name='Small', fontSize=8, leading=10))
        styles.add(ParagraphStyle(name='Bold', fontSize=9, leading=11, spaceBefore=6, spaceAfter=4))
        styles.add(ParagraphStyle(name='CenteredTitle', parent=styles['Title'], alignment=1))
        styles.add(ParagraphStyle(name='CenteredItalic', parent=styles['Italic'], alignment=1))
        styles.add(ParagraphStyle(
            name='CenteredItalicLarge',
            parent=styles['CenteredItalic'],
            fontSize=12,
            leading=14,
            spaceAfter=6
        ))
        styles.add(ParagraphStyle(
            name='SmallBoldCenter',
            parent=styles['Small'],
            fontName='Helvetica-Bold',
            alignment=1
        ))

        divisions = {item['Division'] for item in data if item.get('Division')}
        if len(divisions) == 1:
            header_division = divisions.pop()
        else:
            header_division = "NATIONAL MUSEUM OF THE PHILIPPINES"

        elements.append(Paragraph("<b>Status of Fund</b>", styles["CenteredTitle"]))
        elements.append(Paragraph(header_division, styles["CenteredTitle"]))
        elements.append(Paragraph(
            f"For the period covering {date_from.strftime('%B %d, %Y')} to {date_to.strftime('%B %d, %Y')}",
            styles["CenteredItalicLarge"]
        ))
        elements.append(Spacer(1, 12))

        # Group data by Division
        divisions_map = {}
        for item in data:
            division = item.get("Division", "NATIONAL MUSEUM OF THE PHILIPPINES")
            divisions_map.setdefault(division, []).append(item)

        grand_allotment = 0
        grand_obligation = 0
        grand_disbursement = 0

        for division, division_data in divisions_map.items():
            elements.append(Paragraph(f"<b>Division: {division}</b>", styles["Heading2"]))

            # Group by Funding Source
            funding_sources = {}
            for a in division_data:
                fs = a["Funding Source"]
                funding_sources.setdefault(fs, []).append(a)

            for fs, allotments in funding_sources.items():
                elements.append(Paragraph(f"<b>Funding Source: {fs}</b>", styles["Heading3"]))

                # Group by Project
                projects = {}
                for a in allotments:
                    proj = a["Project Description"]
                    projects.setdefault(proj, []).append(a)

                for proj, alts in projects.items():
                    elements.append(Paragraph(f"<i>{proj}</i>", styles["Heading4"]))

                    # Group by UACS
                    uacs_groups = {}
                    for a in alts:
                        uacs = f"{a['UACS Code']} {a['UACS Description']}"
                        uacs_groups.setdefault(uacs, []).append(a)

                    for _, uacs_alts in uacs_groups.items():
                        for alt in uacs_alts:
                            data_table = [[
                                Paragraph("UACS Code", styles["SmallBoldCenter"]),
                                Paragraph("UACS Description", styles["SmallBoldCenter"]),
                                Paragraph("Allotment Amount", styles["SmallBoldCenter"]),
                                "",
                                Paragraph("Obligation Date", styles["SmallBoldCenter"]),
                                Paragraph("EN No.", styles["SmallBoldCenter"]),
                                Paragraph("ORS/BURS No.", styles["SmallBoldCenter"]),
                                Paragraph("Payee", styles["SmallBoldCenter"]),
                                Paragraph("Obligation Particulars", styles["SmallBoldCenter"]),
                                Paragraph("Obligation Amount", styles["SmallBoldCenter"]),
                                Paragraph("Allotment Balance", styles["SmallBoldCenter"]),
                                Paragraph("DV No.", styles["SmallBoldCenter"]),
                                Paragraph("Disbursement Particulars", styles["SmallBoldCenter"]),
                                Paragraph("Disbursement Amount", styles["SmallBoldCenter"])
                            ]]

                            subtotal_obligation = 0
                            subtotal_disbursement = 0

                            if alt.get("obligations"):
                                for ob in alt["obligations"]:
                                    row = [
                                        alt['UACS Code'],
                                        Paragraph(alt['UACS Description'], styles["Small"]),
                                        format_amount(alt['Amount']),
                                        "",  # Placeholder
                                        ob['Date Created'].strftime('%B %d, %Y') if ob['Date Created'] else "",
                                        ob['EN No'],
                                        ob['ORS/BURS No'],
                                        Paragraph(ob['Payee'], styles['Small']),
                                        Paragraph(ob['Particulars'], styles['Small']),
                                        format_amount(ob['Amount']),
                                        format_amount(parse_amount(alt['Amount']) - subtotal_obligation - parse_amount(ob['Amount'])),
                                        "", "", ""
                                    ]
                                    subtotal_obligation += parse_amount(ob['Amount'])

                                    if ob.get("disbursements"):
                                        for d in ob["disbursements"]:
                                            data_table.append(row.copy())
                                            data_table[-1][11] = d['DV No']
                                            data_table[-1][12] = Paragraph(d['Particulars'], styles['Small'])
                                            data_table[-1][13] = format_amount(d['Amount'])
                                            subtotal_disbursement += parse_amount(d['Amount'])
                                    else:
                                        data_table.append(row)
                            else:
                                data_table.append([
                                    alt['UACS Code'],
                                    Paragraph(alt['UACS Description'], styles['Small']),
                                    format_amount(alt['Amount'])
                                ] + [""] * 11)

                            # Subtotal row
                            data_table.append([
                                Paragraph("<b>SUBTOTAL:</b>", styles["Small"]), "", "", "", "", "", "", "", "",
                                format_amount(subtotal_obligation),
                                format_amount(parse_amount(alt['Amount']) - subtotal_obligation), "", "",
                                format_amount(subtotal_disbursement)
                            ])

                            grand_allotment += parse_amount(alt['Amount'])
                            grand_obligation += subtotal_obligation
                            grand_disbursement += subtotal_disbursement

                            # Render table
                            t = Table(
                                data_table,
                                repeatRows=1,
                                colWidths=[55, 90, 60, 5, 80, 65, 100, 100, 140, 75, 75, 55, 140, 75]
                            )
                            t.setStyle(TableStyle([
                                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#ADD8E6")),
                                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                ('FONTSIZE', (0, 0), (-1, -1), 8),
                                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                                ('GRID', (0, 0), (-1, -1), 0.3, colors.grey),
                                ('WORDWRAP', (0, 0), (-1, -1), True)
                            ]))
                            elements.append(t)
                            elements.append(Spacer(1, 6))

        # Grand total row
        total_table = Table([[
            Paragraph("<b>GRAND TOTAL:</b>", styles["Small"]), "", "", "", "", "", "", "", "",
            format_amount(grand_obligation),
            format_amount(grand_allotment - grand_obligation),
            "", "", format_amount(grand_disbursement)
        ]], colWidths=[695, 0, 0, 0, 0, 0, 0, 0, 0, 75, 75, 55, 140, 75])

        total_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#FFFACD")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), 0.3, colors.grey),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ]))

        elements.append(Spacer(1, 12))
        elements.append(total_table)

        doc.build(elements)
        messagebox.showinfo("Report", f"PDF report saved to {save_path}")

    # -------------- helpers --------------
    def _center_window(self, window, width, height):
        window.update_idletasks()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry(f"{width}x{height}+{x}+{y}")
