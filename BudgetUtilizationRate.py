import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import datetime
import threading
import queue
from collections import defaultdict
from tkcalendar import DateEntry  # type: ignore
import session
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side


class UtilizationRate(tk.Frame):
    def __init__(self, parent, connection, dark_mode=False):
        super().__init__(parent, bg="#2c3e50" if dark_mode else "#f0f0f0")
        self.connection = connection
        self.dark_mode = dark_mode

        self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
        self.fg = "white" if dark_mode else "black"

        self.FILTER_LABEL_FONT = ("Calibri", 11, "bold")
        self.FILTER_ACCENT = "#185FA5"

        self.year_var = tk.StringVar()
        self.division_var = tk.StringVar()
        self.funding_var = tk.StringVar()
        self.combined_var = tk.StringVar()
        self.allotment_class_names = {"501": "PS", "502": "MOOE", "506": "CO"}
        self.period_end_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))

        self.utilization_rows = []
        self.reload_job = None
        self.is_loading = False
        self.pending_reload = False
        self.result_queue = queue.Queue()
        self.tooltip_window = None
        self.tooltip_job = None
        self.tooltip_row_id = None

        self.setup_ui()
        self.load_filters()
        self.load_utilization()

    def setup_ui(self):
        container = tk.Frame(self, bg=self.bg)
        container.pack(fill="both", expand=True)

        # --- Filters ---
        filter_frame = tk.Frame(container, bg=self.bg, bd=1, relief="solid")
        filter_frame.pack(fill="x", padx=10, pady=7)

        ttk.Label(filter_frame, text="Year", background=self.bg, foreground=self.fg,font=self.FILTER_LABEL_FONT).grid(row=0, column=0, padx=(8, 2), pady=6, sticky="w")
        self.year_cb = self.add_combobox(filter_frame, self.year_var, column=1, width=5)

        ttk.Label(filter_frame, text="As of", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=2, padx=(0, 2), pady=6, sticky="w")
        self.period_end_entry = DateEntry(filter_frame, textvariable=self.period_end_var, width=12, date_pattern="yyyy-mm-dd", background="darkblue", foreground="white", borderwidth=2)
        self.period_end_entry.grid(row=0, column=3, padx=(0, 10), pady=6, sticky="w")
        self.period_end_entry.bind("<<DateEntrySelected>>", lambda event: self.schedule_load_utilization())

        ttk.Label(filter_frame, text="Division", background=self.bg, foreground=self.fg,
                  font=self.FILTER_LABEL_FONT).grid(row=0, column=4, padx=(0, 2), pady=6, sticky="w")
        self.division_cb = self.add_combobox(filter_frame, self.division_var, column=5, width=25)

        ttk.Label(filter_frame, text="Funding Source", background=self.bg, foreground=self.fg,
                  font=self.FILTER_LABEL_FONT).grid(row=0, column=6, padx=(0, 2), pady=6, sticky="w")
        self.funding_cb = self.add_combobox(filter_frame, self.funding_var, column=7, width=25)

        ttk.Label(filter_frame, text="Allotment Class:", background=self.bg, foreground=self.fg,
                  font=self.FILTER_LABEL_FONT).grid(row=0, column=8, padx=(0, 2), pady=6, sticky="w")
        self.combined_cb = self.add_combobox(filter_frame, self.combined_var, column=9, width=18)

        self.generate_report_button = ttk.Button(filter_frame, text="Generate Report", command=self.open_report_popup)
        self.generate_report_button.grid(row=0, column=10, padx=(0, 8), pady=6, sticky="w")

        # --- Title ---
        self.label_title = tk.Label(container, text="", bg=self.bg, fg=self.fg,
                                    font=("Segoe UI", 13, "bold"))
        self.label_title.pack(fill="x", pady=(0, 4))

        # --- Legend ---
        legend_frame = tk.Frame(container, bg=self.bg)
        legend_frame.pack(side="bottom", fill="x", padx=10, pady=(0, 4))

        tk.Label(legend_frame, text="Legend:", bg=self.bg, fg=self.fg,
                 font=("Calibri", 11, "bold")).pack(side="left", padx=(0, 10))

        legend_items = [
            ("#cc0000", "Low: less than 80% used"),
            ("#d98200", "Fair: 80% to 89% used"),
            ("#1a7f37", "Good: 90% or more used"),
            ("#666666", "No allotment yet")
        ]
        for legend_color, legend_text in legend_items:
            tk.Label(legend_frame, text="■", bg=self.bg, fg=legend_color,
                     font=("Calibri", 14)).pack(side="left")
            tk.Label(legend_frame, text=legend_text, bg=self.bg, fg=self.fg,
                     font=("Calibri", 11)).pack(side="left", padx=(2, 14))

        tk.Label(legend_frame, text="(Color follows the lower of the two rates: Obligation or Disbursement)",
                 bg=self.bg, fg=self.fg, font=("Calibri", 10, "italic")).pack(side="left", padx=(6, 0))

        table_frame = tk.Frame(container, bg=self.bg)
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)

        style = ttk.Style()
        style.configure("utilization.Treeview", background="#f5f5f5", foreground="#000000",
                        rowheight=30, font=("Calibri", 12), borderwidth=0, relief="flat",
                        fieldbackground="#f5f5f5")
        style.configure("utilization.Treeview.Heading", background="#000066", foreground="white",
                        font=("Calibri", 13, "bold"), relief="flat", padding=(0, 8))

        self.utilization_columns = [
            "UACS Code", "UACS Description", "Allotment", "Obligation",
            "Disbursement", "Unutilized", "Obligation Rate", "Disbursement Rate"
        ]

        vertical_scrollbar = ttk.Scrollbar(table_frame, orient="vertical")
        horizontal_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal")
        self.utilization_tree = ttk.Treeview(table_frame,style="utilization.Treeview", columns=self.utilization_columns, show="headings", yscrollcommand=vertical_scrollbar.set, xscrollcommand=horizontal_scrollbar.set, selectmode="browse")
        vertical_scrollbar.config(command=self.utilization_tree.yview)
        horizontal_scrollbar.config(command=self.utilization_tree.xview)
        self.utilization_tree.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        for column_name in self.utilization_columns:
            self.utilization_tree.heading(column_name, text=column_name, anchor="center")
            self.utilization_tree.column(column_name, width=130, anchor="center")

        self.utilization_tree.column("UACS Code", width=120, anchor="w", stretch=False)
        self.utilization_tree.column("UACS Description", width=200, anchor="w")
        self.utilization_tree.column("Obligation Rate", width=140, anchor="center", stretch=False)
        self.utilization_tree.column("Disbursement Rate", width=150, anchor="center", stretch=False)

        self.utilization_tree.tag_configure("rate_low", foreground="#cc0000")
        self.utilization_tree.tag_configure("rate_mid", foreground="#d98200")
        self.utilization_tree.tag_configure("rate_high", foreground="#1a7f37")
        self.utilization_tree.tag_configure("rate_none", foreground="#666666")

        self.loading_label = tk.Label(table_frame, text="Loading data...", bg=self.bg, fg=self.fg,
                                      font=("Segoe UI", 14, "bold"))

        self.utilization_tree.bind("<Motion>", self.on_tree_hover)
        self.utilization_tree.bind("<Leave>", self.hide_description_tooltip)
        self.utilization_tree.bind("<MouseWheel>", self.hide_description_tooltip)

        # --- Footer (overall rates) ---
        self.footer_frame = tk.Frame(self, bg=self.bg, height=30)
        self.footer_frame.pack(fill="x", side="bottom")
        self.footer_frame.pack_propagate(False)

        self.rate_label = tk.Label(self.footer_frame, text="", bg=self.bg, fg=self.fg, font=("Calibri", 11, "bold"))
        self.rate_label.pack(pady=2)

    def add_combobox(self, frame, variable, column, width=18):
        combobox = ttk.Combobox(frame, textvariable=variable, width=width, state="readonly")
        combobox.grid(row=0, column=column, padx=(0, 10), pady=6, sticky="w")
        combobox.bind("<<ComboboxSelected>>", lambda event: self.schedule_load_utilization())
        return combobox

    def load_filters(self):
        cursor = self.connection.cursor()

        filter_queries = [
            ("year_cb", "SELECT DISTINCT YEAR(date_created) FROM allotments ORDER BY 1 DESC"),
            ("division_cb", "SELECT DISTINCT division_office FROM allotments ORDER BY 1"),
            ("funding_cb", "SELECT DISTINCT funding_source FROM allotments ORDER BY 1")
        ]

        for combobox_attribute, query in filter_queries:
            cursor.execute(query)
            rows = cursor.fetchall()

            values = [str(row[0]) for row in rows]

            getattr(self, combobox_attribute)["values"] = ["All"] + values

            variable = getattr(self, combobox_attribute.replace("_cb", "_var"))
            if combobox_attribute == "year_cb" and values:
                current_year = str(datetime.date.today().year)
                if current_year in values:
                    variable.set(current_year)
                else:
                    variable.set(values[0])
            else:
                if values:
                    variable.set("All")
                else:
                    variable.set("")

        cursor.close()

        allotment_class_values = []
        for class_code, class_name in self.allotment_class_names.items():
            allotment_class_values.append(class_name)
        self.combined_cb["values"] = ["All"] + allotment_class_values
        self.combined_var.set("All")

        if session.user_role == "Client User":
            self.division_var.set(session.user_office)
            self.division_cb.config(state="disabled")
        else:
            self.division_cb.config(state="readonly")

    def get_date_range(self, year):
        try:
            if year == "All" or not year:
                start_date = datetime.date(1900, 1, 1)
            else:
                start_date = datetime.date(int(year), 1, 1)

            end_date = datetime.datetime.strptime(self.period_end_var.get(), "%Y-%m-%d").date()
        except Exception:
            start_date = datetime.date(datetime.date.today().year, 1, 1)
            end_date = datetime.date.today()
            self.period_end_var.set(end_date.strftime("%Y-%m-%d"))

        return start_date, end_date

    def build_query_and_params(self, year, division, funding, combined=None):
        start_date, end_date = self.get_date_range(year)
        query = '''
            SELECT
                a.uacs_code,
                a.uacs_description,
                a.id AS allotment_id,
                a.allotment_amount,
                o.id AS obligation_id,
                o.amount AS obligation_amount,
                o.date_created AS obligation_date,
                d.id AS disbursement_id,
                d.amount AS disbursement_amount,
                d.date_created AS disbursement_date
            FROM allotments a
            LEFT JOIN obligations o ON a.id = o.allotment_id
            LEFT JOIN disbursements d ON o.id = d.obligation_id
            WHERE a.date_created BETWEEN ? AND ?
        '''
        params = [start_date, end_date]

        if division != "All":
            query += " AND a.division_office = ?"
            params.append(division)

        if funding != "All":
            query += " AND a.funding_source = ?"
            params.append(funding)

        if combined is None:
            combined = self.combined_var.get()
        if combined != "All":
            allotment_class_code = ""
            for class_code, class_name in self.allotment_class_names.items():
                if class_name == combined:
                    allotment_class_code = class_code
            query += " AND a.uacs_code LIKE ?"
            params.append(allotment_class_code + "%")

        return query, params

    def schedule_load_utilization(self):
        if self.reload_job is not None:
            self.after_cancel(self.reload_job)
        self.reload_job = self.after(250, self.load_utilization)

    def load_utilization(self):
        self.reload_job = None

        if self.is_loading:
            self.pending_reload = True
            return

        year = self.year_var.get()
        division = self.division_var.get()
        funding = self.funding_var.get()

        start_date, end_date = self.get_date_range(year)
        self.label_title.config(
            text=f"Office: {division}, Funding Source: {funding} Period: {start_date} to {end_date}"
        )

        query, params = self.build_query_and_params(year, division, funding)

        self.is_loading = True
        self.show_table_loading()

        worker_thread = threading.Thread(
            target=self.fetch_utilization_worker,
            args=(query, params, start_date, end_date),
            daemon=True
        )
        worker_thread.start()
        self.after(50, self.check_utilization_result)

    def fetch_utilization_worker(self, query, params, start_date, end_date):
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            cursor.close()
            utilization_rows = self.compute_utilization_rows(rows, start_date, end_date)
            self.result_queue.put(("ok", utilization_rows))
        except Exception as error:
            self.result_queue.put(("error", error))

    def on_tree_hover(self, event):
        region = self.utilization_tree.identify_region(event.x, event.y)
        row_id = self.utilization_tree.identify_row(event.y)
        column_id = self.utilization_tree.identify_column(event.x)

        if region != "cell" or column_id != "#2" or not row_id:
            self.hide_description_tooltip()
            return

        if row_id == self.tooltip_row_id and self.tooltip_window is not None:
            self.tooltip_window.wm_geometry(f"+{event.x_root + 15}+{event.y_root + 15}")
            return

        self.hide_description_tooltip()

        description_text = self.utilization_tree.set(row_id, "UACS Description")
        if not description_text:
            return

        self.tooltip_row_id = row_id
        self.tooltip_job = self.after(100, lambda: self.show_description_tooltip(description_text, event.x_root, event.y_root))

    def show_description_tooltip(self, description_text, x_position, y_position):
        self.tooltip_job = None

        self.tooltip_window = tk.Toplevel(self)
        self.tooltip_window.wm_overrideredirect(True)
        self.tooltip_window.wm_attributes("-topmost", True)
        self.tooltip_window.wm_geometry(f"+{x_position + 15}+{y_position + 15}")

        tooltip_label = tk.Label(
            self.tooltip_window,
            text=description_text,
            justify="left",
            wraplength=450,
            bg="#ffffe0",
            fg="#000000",
            relief="solid",
            borderwidth=1,
            padx=6,
            pady=4,
            font=("Calibri", 12)
        )
        tooltip_label.pack()

    def hide_description_tooltip(self, event=None):
        if self.tooltip_job is not None:
            self.after_cancel(self.tooltip_job)
            self.tooltip_job = None

        if self.tooltip_window is not None:
            self.tooltip_window.destroy()
            self.tooltip_window = None

        self.tooltip_row_id = None

    def show_table_loading(self):
        self.hide_description_tooltip()
        self.utilization_tree.delete(*self.utilization_tree.get_children())
        self.loading_label.place(relx=0.5, rely=0.5, anchor="center")
        self.loading_label.lift()
        self.rate_label.config(text="")

    def hide_table_loading(self):
        self.loading_label.place_forget()

    def check_utilization_result(self):
        if not self.winfo_exists():
            return

        try:
            status, payload = self.result_queue.get_nowait()
        except queue.Empty:
            self.after(50, self.check_utilization_result)
            return

        self.is_loading = False

        if status == "error":
            self.hide_table_loading()
            self.utilization_tree.delete(*self.utilization_tree.get_children())
            self.rate_label.config(text="")
            messagebox.showerror("Error", f"Failed to load utilization: {payload}")
        else:
            self.utilization_rows = payload
            self.render_table()

        if self.pending_reload:
            self.pending_reload = False
            self.load_utilization()

    def compute_utilization_rows(self, rows, start_date, end_date):
        totals_by_uacs = defaultdict(lambda: {"allotment": 0.0, "obligation": 0.0, "disbursement": 0.0})
        counted_ids = {
            "allotment": defaultdict(set),
            "obligation": defaultdict(set),
            "disbursement": defaultdict(set)
        }

        for (uacs_code, uacs_description, allotment_id, allotment_amount,
             obligation_id, obligation_amount, obligation_date,
             disbursement_id, disbursement_amount, disbursement_date) in rows:

            if uacs_code:
                uacs_key = (uacs_code, uacs_description or "")
            else:
                uacs_key = ("", "Unknown")

            if allotment_id and allotment_id not in counted_ids["allotment"][uacs_key]:
                totals_by_uacs[uacs_key]["allotment"] += float(allotment_amount or 0)
                counted_ids["allotment"][uacs_key].add(allotment_id)

            if obligation_id and obligation_id not in counted_ids["obligation"][uacs_key]:
                if obligation_date and start_date <= obligation_date <= end_date:
                    totals_by_uacs[uacs_key]["obligation"] += float(obligation_amount or 0)
                    counted_ids["obligation"][uacs_key].add(obligation_id)

            if disbursement_id and disbursement_id not in counted_ids["disbursement"][uacs_key]:
                if disbursement_date and start_date <= disbursement_date <= end_date:
                    totals_by_uacs[uacs_key]["disbursement"] += float(disbursement_amount or 0)
                    counted_ids["disbursement"][uacs_key].add(disbursement_id)

        utilization_rows = []
        for uacs_key in sorted(totals_by_uacs.keys()):
            uacs_totals = totals_by_uacs[uacs_key]
            utilization_rows.append({
                "uacs_code": uacs_key[0],
                "uacs_description": uacs_key[1],
                "allotment": uacs_totals["allotment"],
                "obligation": uacs_totals["obligation"],
                "disbursement": uacs_totals["disbursement"]
            })
        return utilization_rows

    def compute_rate(self, numerator, denominator):
        if denominator:
            return numerator / denominator * 100
        return None

    def get_rate_tag(self, obligation_rate, disbursement_rate):
        if obligation_rate is None:
            return "rate_none"
        if disbursement_rate is None:
            lowest_rate = obligation_rate
        else:
            lowest_rate = min(obligation_rate, disbursement_rate)
        if lowest_rate < 80:
            return "rate_low"
        if lowest_rate < 90:
            return "rate_mid"
        return "rate_high"

    def format_rate(self, rate_value):
        if rate_value is None:
            return "N/A"
        return f"{rate_value:.2f}%"

    def render_table(self):
        self.hide_description_tooltip()
        self.hide_table_loading()
        self.utilization_tree.delete(*self.utilization_tree.get_children())

        total_allotment = 0.0
        total_obligation = 0.0
        total_disbursement = 0.0

        for utilization_row in self.utilization_rows:
            allotment_amount = utilization_row["allotment"]
            obligation_amount = utilization_row["obligation"]
            disbursement_amount = utilization_row["disbursement"]
            unutilized_amount = allotment_amount - obligation_amount

            obligation_rate = self.compute_rate(obligation_amount, allotment_amount)
            disbursement_rate = self.compute_rate(disbursement_amount, obligation_amount)

            total_allotment += allotment_amount
            total_obligation += obligation_amount
            total_disbursement += disbursement_amount

            self.utilization_tree.insert(
                "", "end",
                values=[
                    utilization_row["uacs_code"],
                    utilization_row["uacs_description"],
                    f"{allotment_amount:,.2f}",
                    f"{obligation_amount:,.2f}",
                    f"{disbursement_amount:,.2f}",
                    f"{unutilized_amount:,.2f}",
                    self.format_rate(obligation_rate),
                    self.format_rate(disbursement_rate)
                ],
                tags=(self.get_rate_tag(obligation_rate, disbursement_rate),)
            )

        overall_obligation_rate = self.compute_rate(total_obligation, total_allotment)
        overall_disbursement_rate = self.compute_rate(total_disbursement, total_obligation)

        if total_allotment:
            overall_unutilized_rate = 100 - overall_obligation_rate
        else:
            overall_unutilized_rate = None

        footer_color = "gray"
        if total_allotment:
            if overall_obligation_rate < 80 or (overall_disbursement_rate or 0) < 80:
                footer_color = "#cc0000"
            elif overall_obligation_rate < 90 or (overall_disbursement_rate or 0) < 90:
                footer_color = "orange"
            else:
                footer_color = "green"

        if total_allotment:
            obligation_raw = f"₱{total_obligation:,.2f} / ₱{total_allotment:,.2f}"
            unutilized_raw = f"₱{total_allotment - total_obligation:,.2f} / ₱{total_allotment:,.2f}"
        else:
            obligation_raw = "N/A"
            unutilized_raw = "N/A"

        if total_obligation:
            disbursement_raw = f"₱{total_disbursement:,.2f} / ₱{total_obligation:,.2f}"
        else:
            disbursement_raw = "N/A"

        rate_text = (
            f"Obligation Rate: {self.format_rate(overall_obligation_rate)} ({obligation_raw})    |    "
            f"Disbursement Rate: {self.format_rate(overall_disbursement_rate)} ({disbursement_raw})    |    "
            f"Unutilized Rate: {self.format_rate(overall_unutilized_rate)} ({unutilized_raw})"
        )
        self.rate_label.config(text=rate_text, fg=footer_color)

    def open_report_popup(self):
        if self.is_loading:
            messagebox.showinfo("Please wait", "Data is still loading. Try again in a moment.")
            return

        report_popup = tk.Toplevel(self)
        report_popup.title("Generate Report")
        report_popup.configure(bg=self.bg)
        report_popup.resizable(False, False)
        report_popup.transient(self.winfo_toplevel())

        report_class_var = tk.StringVar(value=self.combined_var.get())
        report_funding_var = tk.StringVar(value=self.funding_var.get())
        report_division_var = tk.StringVar(value=self.division_var.get())

        ttk.Label(report_popup, text="Allotment Class", background=self.bg, foreground=self.fg,
                  font=self.FILTER_LABEL_FONT).grid(row=0, column=0, padx=(15, 8), pady=(15, 6), sticky="w")
        report_class_cb = ttk.Combobox(report_popup, textvariable=report_class_var, width=30, state="readonly",
                                       values=list(self.combined_cb["values"]))
        report_class_cb.grid(row=0, column=1, padx=(0, 15), pady=(15, 6))

        ttk.Label(report_popup, text="Funding Source", background=self.bg, foreground=self.fg,
                  font=self.FILTER_LABEL_FONT).grid(row=1, column=0, padx=(15, 8), pady=6, sticky="w")
        report_funding_cb = ttk.Combobox(report_popup, textvariable=report_funding_var, width=30, state="readonly",
                                         values=list(self.funding_cb["values"]))
        report_funding_cb.grid(row=1, column=1, padx=(0, 15), pady=6)

        ttk.Label(report_popup, text="Division", background=self.bg, foreground=self.fg,
                  font=self.FILTER_LABEL_FONT).grid(row=2, column=0, padx=(15, 8), pady=6, sticky="w")
        report_division_cb = ttk.Combobox(report_popup, textvariable=report_division_var, width=30, state="readonly",
                                          values=list(self.division_cb["values"]))
        report_division_cb.grid(row=2, column=1, padx=(0, 15), pady=6)

        if session.user_role == "Client User":
            report_division_var.set(session.user_office)
            report_division_cb.config(state="disabled")

        button_frame = tk.Frame(report_popup, bg=self.bg)
        button_frame.grid(row=3, column=0, columnspan=2, pady=(10, 15))

        ttk.Button(
            button_frame, text="Generate",
            command=lambda: self.generate_report(
                report_popup,
                report_class_var.get(),
                report_funding_var.get(),
                report_division_var.get()
            )
        ).pack(side="left", padx=5)
        ttk.Button(button_frame, text="Cancel", command=report_popup.destroy).pack(side="left", padx=5)

        report_popup.update_idletasks()
        parent_window = self.winfo_toplevel()
        popup_x = parent_window.winfo_rootx() + (parent_window.winfo_width() - report_popup.winfo_width()) // 2
        popup_y = parent_window.winfo_rooty() + (parent_window.winfo_height() - report_popup.winfo_height()) // 2
        report_popup.geometry(f"+{popup_x}+{popup_y}")
        report_popup.grab_set()

    def generate_report(self, report_popup, allotment_class, funding, division):
        year = self.year_var.get()
        start_date, end_date = self.get_date_range(year)

        default_file_name = f"Utilization_Report_{end_date.strftime('%Y%m%d')}.xlsx"
        file_path = filedialog.asksaveasfilename(
            parent=report_popup,
            title="Save Report",
            defaultextension=".xlsx",
            filetypes=[("Excel Workbook", "*.xlsx")],
            initialfile=default_file_name
        )
        if not file_path:
            return

        try:
            query, params = self.build_query_and_params(year, division, funding, allotment_class)
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            cursor.close()

            report_rows = self.compute_utilization_rows(rows, start_date, end_date)
            self.write_report_workbook(
                file_path, report_rows, allotment_class, funding, division, start_date, end_date
            )
        except PermissionError:
            messagebox.showerror("Error", "Cannot save the file. Close it in Excel if it is open, then try again.", parent=report_popup)
            return
        except Exception as error:
            messagebox.showerror("Error", f"Failed to generate report: {error}", parent=report_popup)
            return

        report_popup.destroy()
        messagebox.showinfo("Report Generated", f"Report saved to:\n{file_path}")

    def write_report_workbook(self, file_path, report_rows, allotment_class, funding, division, start_date, end_date):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Utilization Report"

        title_font = Font(name="Calibri", size=14, bold=True)
        label_font = Font(name="Calibri", size=11, bold=True)
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="000066")
        total_fill = PatternFill("solid", fgColor="D9E1F2")
        thin_side = Side(style="thin", color="999999")
        cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        amount_format = "#,##0.00"
        rate_format = '0.00"%"'

        sheet["A1"] = "Utilization Report"
        sheet["A1"].font = title_font

        sheet["A2"] = "Allotment Class:"
        sheet["B2"] = allotment_class
        sheet["A3"] = "Funding Source:"
        sheet["B3"] = funding
        sheet["A4"] = "Division:"
        sheet["B4"] = division
        sheet["A5"] = "Period:"
        sheet["B5"] = f"{start_date} to {end_date}"
        for label_row in range(2, 6):
            sheet.cell(row=label_row, column=1).font = label_font

        header_row = 7
        report_columns = [
            "UACS Code", "UACS Description", "Allotment", "Obligation", "Disbursement", "Unutilized",
            "Obligation Rate", "Disbursement Rate", "Unutilized Rate"
        ]
        for column_index, column_name in enumerate(report_columns, start=1):
            header_cell = sheet.cell(row=header_row, column=column_index, value=column_name)
            header_cell.font = header_font
            header_cell.fill = header_fill
            header_cell.alignment = Alignment(horizontal="center", vertical="center")
            header_cell.border = cell_border

        total_allotment = 0.0
        total_obligation = 0.0
        total_disbursement = 0.0
        current_row = header_row + 1

        for report_row in report_rows:
            allotment_amount = report_row["allotment"]
            obligation_amount = report_row["obligation"]
            disbursement_amount = report_row["disbursement"]
            unutilized_amount = allotment_amount - obligation_amount

            total_allotment += allotment_amount
            total_obligation += obligation_amount
            total_disbursement += disbursement_amount

            obligation_rate = self.compute_rate(obligation_amount, allotment_amount)
            disbursement_rate = self.compute_rate(disbursement_amount, obligation_amount)
            unutilized_rate = self.compute_rate(unutilized_amount, allotment_amount)

            row_values = [
                report_row["uacs_code"],
                report_row["uacs_description"],
                allotment_amount,
                obligation_amount,
                disbursement_amount,
                unutilized_amount,
                obligation_rate if obligation_rate is not None else "N/A",
                disbursement_rate if disbursement_rate is not None else "N/A",
                unutilized_rate if unutilized_rate is not None else "N/A"
            ]
            for column_index, cell_value in enumerate(row_values, start=1):
                data_cell = sheet.cell(row=current_row, column=column_index, value=cell_value)
                data_cell.border = cell_border
                if 3 <= column_index <= 6:
                    data_cell.number_format = amount_format
                elif column_index >= 7:
                    data_cell.number_format = rate_format
                    data_cell.alignment = Alignment(horizontal="center")
            current_row += 1

        total_unutilized = total_allotment - total_obligation
        total_obligation_rate = self.compute_rate(total_obligation, total_allotment)
        total_disbursement_rate = self.compute_rate(total_disbursement, total_obligation)
        total_unutilized_rate = self.compute_rate(total_unutilized, total_allotment)

        total_values = [
            "TOTAL", "", total_allotment, total_obligation, total_disbursement, total_unutilized,
            total_obligation_rate if total_obligation_rate is not None else "N/A",
            total_disbursement_rate if total_disbursement_rate is not None else "N/A",
            total_unutilized_rate if total_unutilized_rate is not None else "N/A"
        ]
        for column_index, cell_value in enumerate(total_values, start=1):
            total_cell = sheet.cell(row=current_row, column=column_index, value=cell_value)
            total_cell.font = label_font
            total_cell.fill = total_fill
            total_cell.border = cell_border
            if 3 <= column_index <= 6:
                total_cell.number_format = amount_format
            elif column_index >= 7:
                total_cell.number_format = rate_format
                total_cell.alignment = Alignment(horizontal="center")

        sheet.column_dimensions["A"].width = 18
        sheet.column_dimensions["B"].width = 50
        for column_letter in ["C", "D", "E", "F"]:
            sheet.column_dimensions[column_letter].width = 20
        for column_letter in ["G", "H", "I"]:
            sheet.column_dimensions[column_letter].width = 18
        sheet.freeze_panes = sheet.cell(row=header_row + 1, column=1)

        workbook.save(file_path)