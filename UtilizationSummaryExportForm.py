import tkinter as tk
from tkinter import filedialog, messagebox
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from datetime import datetime


class UtilizationSummaryExportForm(tk.Toplevel):
    def __init__(self, master, selected_rows, as_of_date=None):
        super().__init__(master)
        self.title("Export Summary Report")
        self.geometry("400x220")
        self.selected_rows = selected_rows  # Expecting list of dicts or tuples
        self.as_of_date = as_of_date or datetime.today().strftime("%B %d, %Y")
        self.init_ui()

    def init_ui(self):
        self.configure(padx=20, pady=20)

        # --- Title Label ---
        title_label = tk.Label(self, text="Enter Report Title:", font=("Segoe UI", 10, "bold"))
        title_label.pack(pady=(10, 5), anchor="w")

        # --- Title Entry Box ---
        self.title_entry = tk.Entry(self, width=60, font=("Segoe UI", 10))
        self.title_entry.pack(pady=(0, 15), fill="x")

        # --- Merge Option ---
        self.merge_divisions = tk.BooleanVar(value=False)
        merge_check = tk.Checkbutton(
            self, text="Merge rows with the same Division", variable=self.merge_divisions
        )
        merge_check.pack(anchor="w", pady=(0, 10))

        # --- Button Frame ---
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=10)

        export_btn = tk.Button(
            btn_frame,
            text="Export to PDF",
            width=15,
            command=self.export_pdf,
            bg="#4CAF50", fg="white", relief="raised", font=("Segoe UI", 9, "bold")
        )
        export_btn.grid(row=0, column=0, padx=10)

        cancel_btn = tk.Button(
            btn_frame,
            text="Cancel",
            width=15,
            command=self.destroy,
            bg="#f44336", fg="white", relief="raised", font=("Segoe UI", 9, "bold")
        )
        cancel_btn.grid(row=0, column=1, padx=10)

    # ------------------------------
    # PDF Export Logic
    # ------------------------------
    def export_pdf(self):
        title = self.title_entry.get().strip()
        if not title:
            messagebox.showerror("Missing Title", "Please enter a report title.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            title="Save Report As"
        )
        if not file_path:
            return

        self.generate_pdf(file_path, title)
        messagebox.showinfo("Export Successful", f"Report saved to:\n{file_path}")
        self.destroy()

    def group_by_division(self, rows):
        grouped = {}
        for row in rows:
            if isinstance(row, dict):
                div = row.get("division", "").split("-")[0].strip()
                allot = float(row.get("allotment", 0))
                oblig = float(row.get("obligation", 0))
                disb = float(row.get("disbursement", 0))
            else:
                div = row[0].split("-")[0].strip()
                allot = float(row[3])
                oblig = float(row[8])
                disb = float(row[14])

            if div not in grouped:
                grouped[div] = {"allotment": 0, "obligation": 0, "disbursement": 0}

            grouped[div]["allotment"] += allot
            grouped[div]["obligation"] += oblig
            grouped[div]["disbursement"] += disb

        # Convert grouped dict to list of rows
        merged_rows = []
        for div, values in grouped.items():
            merged_rows.append({
                "division": div,
                "allotment": values["allotment"],
                "obligation": values["obligation"],
                "disbursement": values["disbursement"]
            })
        return merged_rows

    def generate_pdf(self, file_path, title):
        c = canvas.Canvas(file_path, pagesize=landscape(A4))
        width, height = landscape(A4)

        margin = 50
        y = height - margin

        # --- Title ---
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(width / 2, y, title)
        y -= 20

        # --- As of Date ---
        c.setFont("Helvetica", 10)
        c.drawCentredString(width / 2, y, f"As of {self.as_of_date}")
        y -= 30

        # --- Table Layout ---
        headers = [
            "Office", "Allotment", "Obligation", "Obl. Rate",
            "Disbursement", "Disb. Rate", "Unutilized", "Unutil. Rate"
        ]
        col_widths = [150, 80, 80, 70, 90, 80, 90, 80]
        row_height = 20
        start_x = margin

        def draw_table_row(y_pos, row_data, bold=False, fill_color=None):
            x = start_x
            for i, val in enumerate(row_data):
                # Optional fill
                if fill_color:
                    c.setFillColor(fill_color)
                    c.rect(x, y_pos - row_height, col_widths[i], row_height, fill=1, stroke=0)
                    c.setFillColor(colors.black)

                # Cell border
                c.rect(x, y_pos - row_height, col_widths[i], row_height, stroke=1, fill=0)

                # Text
                font = "Helvetica-Bold" if bold else "Helvetica"
                c.setFont(font, 8)
                c.drawString(x + 2, y_pos - 15, str(val))
                x += col_widths[i]

        # --- Header Row ---
        draw_table_row(y, headers, bold=True, fill_color=colors.lightgrey)
        y -= row_height

        # --- Data Rows ---
        rows = self.selected_rows
        if self.merge_divisions.get():
            rows = self.group_by_division(rows)

        # --- Totals ---
        total_allot = 0
        total_oblig = 0
        total_disb = 0

        for row in rows:
            try:
                if isinstance(row, dict):
                    div = row.get("division", "").split("-")[0].strip()
                    allot = float(row.get("allotment", 0))
                    oblig = float(row.get("obligation", 0))
                    disb = float(row.get("disbursement", 0))
                else:
                    div = row[0].split("-")[0].strip()
                    allot = float(row[3])
                    oblig = float(row[8])
                    disb = float(row[14])
            except (IndexError, ValueError, TypeError):
                continue

            total_allot += allot
            total_oblig += oblig
            total_disb += disb

            unutil = allot - oblig
            rate_ob = (oblig / allot * 100) if allot else 0
            rate_disb = (disb / oblig * 100) if oblig else 0
            rate_unutil = (unutil / allot * 100) if allot else 0

            row_values = [
                div,
                f"{allot:,.2f}",
                f"{oblig:,.2f}",
                f"{rate_ob:.2f}%",
                f"{disb:,.2f}",
                f"{rate_disb:.2f}%",
                f"{unutil:,.2f}",
                f"{rate_unutil:.2f}%",
            ]

            draw_table_row(y, row_values)
            y -= row_height

            # Page break
            if y < margin + row_height:
                c.showPage()
                y = height - margin

                # Redraw title and as-of date on new page
                c.setFont("Helvetica-Bold", 14)
                c.drawCentredString(width / 2, y, title)
                y -= 20
                c.setFont("Helvetica", 10)
                c.drawCentredString(width / 2, y, f"As of {self.as_of_date}")
                y -= 30

                # Redraw header
                draw_table_row(y, headers, bold=True, fill_color=colors.lightgrey)
                y -= row_height

        # --- Grand Total Row ---
        total_unutil = total_allot - total_oblig
        total_rate_ob = (total_oblig / total_allot * 100) if total_allot else 0
        total_rate_disb = (total_disb / total_oblig * 100) if total_oblig else 0
        total_rate_unutil = (total_unutil / total_allot * 100) if total_allot else 0

        grand_total_row = [
            "GRAND TOTAL",
            f"{total_allot:,.2f}",
            f"{total_oblig:,.2f}",
            f"{total_rate_ob:.2f}%",
            f"{total_disb:,.2f}",
            f"{total_rate_disb:.2f}%",
            f"{total_unutil:,.2f}",
            f"{total_rate_unutil:.2f}%",
        ]

        if y < margin + row_height:
            c.showPage()
            y = height - margin
            draw_table_row(y, headers, bold=True, fill_color=colors.lightgrey)
            y -= row_height

        draw_table_row(y, grand_total_row, bold=True, fill_color=colors.whitesmoke)
        y -= row_height

        c.save()
