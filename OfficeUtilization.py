import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pyodbc
import configparser
import os
import session
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import mplcursors
import csv
import textwrap
from collections import defaultdict
import re
from matplotlib.ticker import FuncFormatter
from matplotlib.collections import PatchCollection
from matplotlib.container import BarContainer
from matplotlib.text import Text
from matplotlib.lines import Line2D
import datetime
from tkcalendar import DateEntry
import configparser
import os
import pyodbc
import socket

def peso_formatter(x, pos):
    return f"₱{x:,.0f}"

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
#         "Encrypt=yes;"
#         "Connection Timeout=5;"
#     )

#     return pyodbc.connect(conn_str)

class OfficeUtilization(tk.Frame):
    def __init__(self, parent, connection=None, dark_mode=False):
        super().__init__(parent)
        self.connection = connection or get_connection()
        self.dark_mode = dark_mode

        self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
        self.fg = "white" if dark_mode else "black"
        self.config(bg=self.bg)

        plt.style.use("dark_background" if dark_mode else "default")

        self.year_var = tk.StringVar()
        self.division_var = tk.StringVar()
        self.funding_var = tk.StringVar()
        self.period_end_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))  # Default today
        self.orientation = "vertical"

        self.last_filtered_data = []
        
        
        self.FILTER_FONT = ("Calibri", 11)
        self.FILTER_LABEL_FONT = ("Calibri", 11, "bold")
        self.FILTER_ACCENT = "#185FA5"

        filter_style = ttk.Style()
        filter_style.theme_use("default")

        filter_style.configure(
            "office_utilization_design.TCombobox",
            fieldbackground="white",
            background="white",
            foreground="#222222",
            borderwidth=1,
            relief="flat",
            arrowsize=14,
            padding=4,
        )
        filter_style.map(
            "office_utilization_design.TCombobox",
            fieldbackground=[("readonly", "white")],
            bordercolor=[("focus", self.FILTER_ACCENT), ("!focus", "#cccccc")],
        )
        

        self.setup_ui()
        self.load_filters()
        # self.update_graph()
        self.after(10, self.update_graph)

    def get_date_range(self, year):
        start_date = datetime.date(int(year), 1, 1)
        # Try parsing user input for period covered end date
        try:
            end_date = datetime.datetime.strptime(self.period_end_var.get(), "%Y-%m-%d").date()
        except Exception:
            end_date = datetime.date.today()
            self.period_end_var.set(end_date.strftime("%Y-%m-%d"))
        return start_date, end_date

    def setup_ui(self):
        
        self.footer_frame = tk.Frame(self, bg=self.bg, height=30)
        self.footer_frame.pack(fill="x", side="bottom")
        self.footer_frame.pack_propagate(False)
        main_container = tk.Frame(self, bg=self.bg)
        main_container.pack(fill="both", expand=True)
        main_container.pack_propagate(False)
        
        # Filters
        filter_frame = tk.Frame(main_container, bg=self.bg, bd=1, relief="solid")
        filter_frame.pack(fill="x", padx=10, pady=10)
    

        # Filters label
        tk.Label(filter_frame, text="Year", bg=self.bg, fg=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=0, sticky="w", padx=(10,3), pady=8)
        tk.Label(filter_frame, text="As of", bg=self.bg, fg=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=2, sticky="w", padx=(0,3), pady=8)
        tk.Label(filter_frame, text="Division", bg=self.bg, fg=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=4, sticky="w", padx=(0,3), pady=8)
        tk.Label(filter_frame, text="Funding Source", bg=self.bg, fg=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=6, sticky="w", padx=(0,3), pady=8)

        # Filter widgets
        self.year_cb = ttk.Combobox(filter_frame, textvariable=self.year_var, width=10, state="readonly", style="office_utilization_design.TCombobox")
        self.year_cb.grid(row=0, column=1, padx=(0,15), pady=8)
        self.year_cb.bind("<<ComboboxSelected>>", lambda e: self.update_graph())

        self.period_end_entry = DateEntry(filter_frame,
                                          textvariable=self.period_end_var,
                                          width=12,
                                          date_pattern='yyyy-mm-dd',
                                          background='darkblue',
                                          foreground='white',
                                          borderwidth=2,
                                          style="office_utilization_design.TCombobox"
                                          )
        self.period_end_entry.grid(row=0, column=3, padx=(0,15), pady=8)
        self.period_end_entry.bind("<<DateEntrySelected>>", lambda e: self.update_graph())
        self.period_end_entry.bind("<Return>", lambda e: self.update_graph())

        self.division_cb = ttk.Combobox(filter_frame, textvariable=self.division_var, width=20, state="readonly", style="office_utilization_design.TCombobox")
        self.division_cb.grid(row=0, column=5, padx=(0,15), pady=8)
        self.division_cb.bind("<<ComboboxSelected>>", lambda e: self.update_graph())

        self.funding_cb = ttk.Combobox(filter_frame, textvariable=self.funding_var, width=20, state="readonly", style="office_utilization_design.TCombobox")
        self.funding_cb.grid(row=0, column=7, padx=(0,15), pady=8)
        self.funding_cb.bind("<<ComboboxSelected>>", lambda e: self.update_graph())

        # --- Row 2: Actions dropdown button right after filters ---
        button_menu = tk.Menubutton(
            filter_frame, text="Actions",
            bg="#16B316", fg="white",
            font=("Segoe UI", 9, "bold"), relief="solid",
            activebackground="#16B316",
            activeforeground="white",
            padx=10, pady=4,
            width=15
        )
        button_menu.grid(row=0, column=8, padx=(10,0), pady=2)

        menu = tk.Menu(button_menu, tearoff=0)
        button_menu.config(menu=menu)
        menu.add_command(label="Toggle Orientation", command=self.toggle_orientation)
        menu.add_command(label="Export CSV", command=self.export_csv)
        menu.add_command(label="Export Image", command=self.export_image)


        self.message_label = tk.Label(main_container, text="", bg=self.bg, fg="red", font=("Segoe UI", 10, "bold"))
        self.message_label.pack(pady=(0, 5))

        self.label_title = tk.Label(main_container, text="", bg=self.bg, fg=self.fg, font=("Segoe UI", 15, "bold"))
        self.label_title.pack(pady=(0, 5))

        graph_container = tk.Frame(main_container, bg=self.bg)
        graph_container.pack(fill="both", expand=True)

        self.figure, self.ax = plt.subplots(figsize=(8, 5))
        if self.dark_mode:
            self.figure.patch.set_facecolor(self.bg)
            self.ax.set_facecolor(self.bg)
            self.ax.tick_params(colors="white")
            self.ax.xaxis.label.set_color("white")
            self.ax.yaxis.label.set_color("white")
            self.ax.title.set_color("white")

        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_container)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        self.rate_label = tk.Label(self.footer_frame, text="", bg=self.bg, fg="white" if self.dark_mode else "black", font=("Calibri", 12, "bold"), anchor="center")
        self.rate_label.pack(pady=5)

    def load_filters(self):
        cursor = self.connection.cursor()
        cursor.execute("SELECT DISTINCT YEAR(date_created) FROM allotments ORDER BY YEAR(date_created)")
        years = [str(row[0]) for row in cursor.fetchall()]
        self.year_cb["values"] = years

        current_year = str(datetime.date.today().year)

        if current_year in years:
            self.year_var.set(current_year)
        elif years:
            self.year_var.set(years[-1])  # fallback to latest available year

        if session.user_role == "Client User":
            self.division_cb["values"] = [session.user_office]
            self.division_var.set(session.user_office)
        else:
            cursor.execute("SELECT DISTINCT division_office FROM allotments ORDER BY division_office")
            divisions = [row[0] for row in cursor.fetchall()]
            # self.division_cb["values"] = ["All"] + divisions
            self.division_cb["values"] = ["All"] + divisions
            # self.division_var.set("All")
            self.division_var.set("AABHD - Architectural Arts & Built Heritage Division")

        cursor.execute("SELECT DISTINCT funding_source FROM allotments ORDER BY funding_source")
        sources = [row[0] for row in cursor.fetchall()]
        self.funding_cb["values"] = ["All"] + sources
        self.funding_var.set("All")

    def toggle_orientation(self):
        self.orientation = "horizontal" if self.orientation == "vertical" else "vertical"
        self.update_graph()

    def build_query_and_params(self, year, division, funding):
        start_date, end_date = self.get_date_range(year)  # This gives the range for filtering obligations/disbursements

        query = """
            SELECT
                a.division_office,
                a.id AS allotment_id,
                a.allotment_amount,
                o.id AS obligation_id,
                o.amount AS obligation_amount,
                d.id AS disbursement_id,
                d.amount AS disbursement_amount
            FROM allotments a
            LEFT JOIN obligations o ON a.id = o.allotment_id AND o.date_created BETWEEN ? AND ?
            LEFT JOIN disbursements d ON o.id = d.obligation_id AND d.date_created BETWEEN ? AND ?
            WHERE YEAR(a.date_created) = ?
        """
        
        params = [start_date, end_date, start_date, end_date, year]

        if session.user_role == "Client User":
            query += " AND a.division_office = ?"
            params.append(session.user_office)
        elif division != "All":
            query += " AND a.division_office = ?"
            params.append(division)

        if funding != "All":
            query += " AND a.funding_source = ?"
            params.append(funding)

        return query, params

    def update_graph(self):
        year = self.year_var.get()
        division = self.division_var.get()
        funding = self.funding_var.get()

        self.label_title.config(text=f"Office: {division} Funding Source: {funding} Period: {self.get_date_range(year)[0]} to {self.get_date_range(year)[1]}")

        query, params = self.build_query_and_params(year, division, funding)

        cursor = self.connection.cursor()
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        self.last_filtered_data = rows

        if division == "All" and session.user_role != "Client User":
            self.draw_grouped_by_division(rows)
        else:
            allotments, obligations, disbursements = {}, {}, {}

            for div, a_id, a_amt, o_id, o_amt, d_id, d_amt in rows:
                # Always store the amount if the ID is present, even if the amount is 0 or there's no child record
                if a_id is not None:
                    allotments[a_id] = float(a_amt or 0)
                if o_id is not None:
                    obligations[o_id] = float(o_amt or 0)
                if d_id is not None:
                    disbursements[d_id] = float(d_amt or 0)
            self.ax.set_title(f"Utilization - {division}")
            self.draw_graph(sum(allotments.values()), sum(obligations.values()), sum(disbursements.values()))

    def draw_grouped_by_division(self, rows):
        def extract_acronym(name):
            match = re.match(r"([A-Z]+)", name)
            return match.group(1) if match else name

        data = defaultdict(lambda: {"a": 0, "o": 0, "d": 0})
        id_sets = {"a": defaultdict(set), "o": defaultdict(set), "d": defaultdict(set)}

        for div, a_id, a_amt, o_id, o_amt, d_id, d_amt in rows:
            if a_id and a_id not in id_sets["a"][div]:
                data[div]["a"] += float(a_amt or 0)
                id_sets["a"][div].add(a_id)
            if o_id and o_id not in id_sets["o"][div]:
                data[div]["o"] += float(o_amt or 0)
                id_sets["o"][div].add(o_id)
            if d_id and d_id not in id_sets["d"][div]:
                data[div]["d"] += float(d_amt or 0)
                id_sets["d"][div].add(d_id)

        divisions = list(data.keys())
        wrapped_labels = [extract_acronym(div) for div in divisions]
        allotments = [data[div]["a"] for div in divisions]
        obligations = [data[div]["o"] for div in divisions]
        disbursements = [data[div]["d"] for div in divisions]
        unutilizeds = [a - max(o, d) for a, o, d in zip(allotments, obligations, disbursements)]


        self.ax.clear()
        bar_width = 0.25
        x_pos = range(len(divisions))
        if self.orientation == "vertical":
            bars1 = self.ax.bar([x - bar_width for x in x_pos], allotments, width=bar_width, label="Allotments")
            bars2 = self.ax.bar(x_pos, obligations, width=bar_width, label="Obligations")
            bars3 = self.ax.bar([x + bar_width for x in x_pos], disbursements, width=bar_width, label="Disbursements")
            bars4 = self.ax.bar([x + 0.375 for x in x_pos], unutilizeds, width=bar_width, label="Unutilized", color="#e74c3c")
            for bar in bars4:
                height = bar.get_height()
                if height > 0:
                    self.ax.annotate(f"₱{height:,.0f}",
                                     xy=(bar.get_x() + bar.get_width() / 2, height),
                                     xytext=(0, 3),  # 3 points vertical offset
                                     textcoords="offset points",
                                     ha='center', va='bottom',
                                     fontsize=8, color='white' if height > 1 else 'black')

            self.ax.set_xticks(x_pos)
            self.ax.set_xticklabels(wrapped_labels, ha="center")
            self.ax.set_ylabel("Amount (₱)")
            self.ax.yaxis.set_major_formatter(FuncFormatter(peso_formatter))
        else:
            bars1 = self.ax.barh([x - bar_width for x in x_pos], allotments, height=bar_width, label="Allotments")
            bars2 = self.ax.barh(x_pos, obligations, height=bar_width, label="Obligations")
            bars3 = self.ax.barh([x + bar_width for x in x_pos], disbursements, height=bar_width, label="Disbursements")
            bars4 = self.ax.barh([x + 0.375 for x in x_pos], unutilizeds, height=bar_width, label="Unutilized", color="#e74c3c")
            for bar in bars4:
                width = bar.get_width()
                if width > 0:
                    self.ax.annotate(f"₱{width:,.0f}",
                                     xy=(width, bar.get_y() + bar.get_height() / 2),
                                     xytext=(3, 0),  # 3 points horizontal offset
                                     textcoords="offset points",
                                     ha='left', va='center',
                                     fontsize=8, color='white' if width > 1 else 'black')

            self.ax.set_yticks(x_pos)
            self.ax.set_yticklabels(wrapped_labels)
            self.ax.set_xlabel("Amount (₱)")
            self.ax.xaxis.set_major_formatter(FuncFormatter(peso_formatter))

        self.ax.set_title("Budget Utilization Overview by Division")

        # Only show legend if there are labeled bars
        handles, labels = self.ax.get_legend_handles_labels()
        if handles and labels:
            self.ax.legend()

        self.ax.grid(True, linestyle="--", alpha=0.4)

        bar_groups = [bars1, bars2, bars3, bars4]
        values_by_division = list(zip(allotments, obligations, disbursements, unutilizeds))

        if hasattr(self, "hover_annotation") and self.hover_annotation:
            self.hover_annotation.set_visible(False)
            self.hover_annotation = None

        def format_all_values(a, o, d, u):
            return f"Allotment: ₱{a:,.2f}\nObligation: ₱{o:,.2f}\nDisbursement: ₱{d:,.2f}\nUnutilized: ₱{u:,.2f}"

        def on_motion(event):
            found = False
            for bars in bar_groups:
                for idx, bar in enumerate(bars):
                    contains, _ = bar.contains(event)
                    if contains:
                        a, o, d, u = values_by_division[idx]
                        tooltip_text = format_all_values(a, o, d, u)
                        coords = (
                            (bar.get_x() + bar.get_width() / 2, bar.get_height())
                            if self.orientation == "vertical"
                            else (bar.get_width(), bar.get_y() + bar.get_height() / 2)
                        )
                        if not hasattr(self, "hover_annotation") or self.hover_annotation is None:
                            self.hover_annotation = self.ax.annotate(
                                tooltip_text,
                                xy=coords,
                                xytext=(0, -40 if self.orientation == "vertical" else 0),
                                textcoords="offset points",
                                ha="center",
                                va="bottom" if self.orientation == "vertical" else "center",
                                fontsize=9,
                                color="white",
                                bbox=dict(boxstyle="round,pad=0.3", fc="black", alpha=0.85),
                            )
                        else:
                            self.hover_annotation.set_text(tooltip_text)
                            self.hover_annotation.xy = coords
                            self.hover_annotation.set_visible(True)
                        self.canvas.draw_idle()
                        found = True
                        break
                if found:
                    break
            if not found and hasattr(self, "hover_annotation") and self.hover_annotation:
                self.hover_annotation.set_visible(False)
                self.canvas.draw_idle()

        self.canvas.mpl_connect("motion_notify_event", on_motion)

        def on_leave(event):
            self.ax.figure.canvas.draw_idle()

        self.canvas.mpl_connect("figure_leave_event", on_leave)

        self.canvas.draw()

        total_allot = sum(allotments)
        total_oblig = sum(obligations)
        total_disb = sum(disbursements)
        total_unutilized = sum(unutilizeds)

        ob_rate = (total_oblig / total_allot * 100) if total_allot > 0 else 0
        disb_rate = (total_disb / total_oblig * 100) if total_oblig > 0 else 0
        unutilized_rate = (total_unutilized / total_allot * 100) if total_allot > 0 else 0

        ob_raw = f"₱{total_oblig:,.2f} / ₱{total_allot:,.2f}"
        disb_raw = f"₱{total_disb:,.2f} / ₱{total_oblig:,.2f}" if total_oblig > 0 else "₱0.00 / ₱0.00"

        if total_allot == 0:
            color = "#bbbbbb" if self.dark_mode else "gray"
        elif ob_rate < 80 or disb_rate < 80:
            color = "#ff6666" if self.dark_mode else "red"
        elif ob_rate < 90 or disb_rate < 90:
            color = "#ffcc66" if self.dark_mode else "orange"
        else:
            color = "#66ff99" if self.dark_mode else "green"

        rate_text = (
            f"Obligation Rate: {ob_rate:.2f}% ({ob_raw})    |    "
            f"Disbursement Rate: {disb_rate:.2f}% ({disb_raw})    |    "
            f"Unutilized Rate: {unutilized_rate:.2f}% (₱{total_unutilized:,.2f})"
        )

        if hasattr(self, "rate_label"):
            self.rate_label.config(text=rate_text, fg=color)

        self.rate_label.config(text=rate_text, fg=color)
        self.footer_text = rate_text
        self.footer_color = color

        self.ax.text(
            0.5, -0.15,
            self.footer_text,
            transform=self.ax.transAxes,
            fontsize=9,
            color=self.footer_color,
            ha='center',
            va='top'
        )

        self.canvas.draw()

    def draw_graph(self, allot, oblig, disb):
        self.ax.clear()
        labels = ['Allotments', 'Obligations', 'Disbursements']
        unutilized = max(0, allot - oblig)
        labels = ['Allotments', 'Obligations', 'Disbursements', 'Unutilized']
        values = [allot, oblig, disb, unutilized]
        colors = ["#3498db", "#f1c40f", "#2ecc71", "#e74c3c"]

        if self.orientation == "vertical":
            bars = self.ax.bar(labels, values, color=colors)
            self.ax.set_ylabel("Amount (₱)")
            self.ax.yaxis.set_major_formatter(FuncFormatter(peso_formatter))
        else:
            bars = self.ax.barh(labels, values, color=colors)
            self.ax.set_xlabel("Amount (₱)")
            self.ax.xaxis.set_major_formatter(FuncFormatter(peso_formatter))

        self.ax.set_title("Office Utilization Summary")
        self.ax.grid(True, linestyle="--", alpha=0.5)

        for bar in bars:
            val = bar.get_height() if self.orientation == "vertical" else bar.get_width()
            xy = (bar.get_x() + bar.get_width() / 2, val) if self.orientation == "vertical" else (val, bar.get_y() + bar.get_height() / 2)
            offset = (0, 5) if self.orientation == "vertical" else (5, 0)
            self.ax.annotate(
                f"₱{val:,.2f}",
                xy=xy,
                xytext=offset,
                textcoords="offset points",
                ha='center' if self.orientation == "vertical" else 'left',
                va='bottom' if self.orientation == "vertical" else 'center',
                fontsize=9,
                weight="bold"
            )

        mplcursors.cursor(bars).connect("add", lambda sel:
            sel.annotation.set_text(f"{labels[sel.index]}: ₱{values[sel.index]:,.2f}"))

        try:
            total_allot = float(allot)
        except (TypeError, ValueError):
            total_allot = 0

        try:
            total_oblig = float(oblig)
        except (TypeError, ValueError):
            total_oblig = 0

        try:
            total_disb = float(disb)
        except (TypeError, ValueError):
            total_disb = 0

        ob_rate = (total_oblig / total_allot * 100) if total_allot > 0 else 0
        disb_rate = (total_disb / total_oblig * 100) if total_oblig > 0 else 0

        ob_raw = f"₱{total_oblig:,.2f} / ₱{total_allot:,.2f}"
        disb_raw = f"₱{total_disb:,.2f} / ₱{total_oblig:,.2f}" if total_oblig > 0 else "₱0.00 / ₱0.00"

        if total_allot == 0:
            color = "#bbbbbb" if self.dark_mode else "gray"
        elif ob_rate < 80 or disb_rate < 80:
            color = "#ff6666" if self.dark_mode else "red"
        elif ob_rate < 90 or disb_rate < 90:
            color = "#ffcc66" if self.dark_mode else "orange"
        else:
            color = "#66ff99" if self.dark_mode else "green"

        unutilized_rate = (unutilized / allot * 100) if allot > 0 else 0
        ...

        rate_text = (
            f"Obligation Rate: {ob_rate:.2f}% ({ob_raw})    |    "
            f"Disbursement Rate: {disb_rate:.2f}% ({disb_raw})    |    "
            f"Unutilized Rate: {unutilized_rate:.2f}% (₱{unutilized:,.2f})"
        )

        self.footer_text = rate_text
        self.footer_color = color

        if hasattr(self, "rate_label"):
            self.rate_label.config(text=rate_text, fg=color)

        self.ax.text(
            0.5, -0.15,
            self.footer_text,
            transform=self.ax.transAxes,
            fontsize=9,
            color=self.footer_color,
            ha='center',
            va='top'
        )

        self.canvas.draw()

    def export_csv(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="Office Utilization Report.csv", filetypes=[["CSV Files", "*.csv"]])
        if not file_path:
            return

        year = self.year_var.get()
        division = self.division_var.get()
        funding = self.funding_var.get()

        query, params = self.build_query_and_params(year, division, funding)

        cursor = self.connection.cursor()
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

        with open(file_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["division", "allotment_id", "allotment_amount", "obligation_id", "obligation_amount", "disbursement_id", "disbursement_amount"])
            writer.writerows(rows)
        messagebox.showinfo("Export", "Data exported to CSV successfully.")

    def export_image(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            initialfile="Office Utilization Report - Graphical Representation.png",
            filetypes=[("PNG Image", "*.png")]
        )
        if not file_path:
            return

        try:
            # Build dynamic header
            division = self.division_var.get()
            funding = self.funding_var.get()
            year = self.year_var.get()
            header_text = f"Office: {division} | Funding Source: {funding} | Period Covered: {self.get_date_range(year)[0]} to {self.get_date_range(year)[1]}"

            # --- Fix: remove any previously added suptitle ---
            if self.figure._suptitle:
                self.figure._suptitle.remove()
                self.figure._suptitle = None

            # Add temporary export header
            self.figure.suptitle(header_text, fontsize=12, weight="bold", color=self.fg)

            # Save image as shown
            self.figure.savefig(file_path, bbox_inches="tight", dpi=300)

            # Optional: remove again after export (cleanup)
            if self.figure._suptitle:
                self.figure._suptitle.remove()
                self.figure._suptitle = None

            messagebox.showinfo("Export", "Graph exported as image successfully.")

        except Exception as e:
            messagebox.showerror("Export Failed", f"An error occurred:\n{e}")

    def replot_on(self, ax):
        year = self.year_var.get()
        division = self.division_var.get()
        funding = self.funding_var.get()

        query, params = self.build_query_and_params(year, division, funding)

        cursor = self.connection.cursor()
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

        def peso_formatter(x, pos):
            return f"₱{x:,.0f}"

        if division == "All" and session.user_role != "Client User":
            data = defaultdict(lambda: {"a": 0, "o": 0, "d": 0})
            id_sets = {"a": defaultdict(set), "o": defaultdict(set), "d": defaultdict(set)}
            for div, a_id, a_amt, o_id, o_amt, d_id, d_amt in rows:
                if a_id and a_id not in id_sets["a"][div]:
                    data[div]["a"] += float(a_amt or 0)
                    id_sets["a"][div].add(a_id)
                if o_id and o_id not in id_sets["o"][div]:
                    data[div]["o"] += float(o_amt or 0)
                    id_sets["o"][div].add(o_id)
                if d_id and d_id not in id_sets["d"][div]:
                    data[div]["d"] += float(d_amt or 0)
                    id_sets["d"][div].add(d_id)

            divisions = list(data.keys())
            labels = [div[:10] for div in divisions]
            allotments = [data[d]["a"] for d in divisions]
            obligations = [data[d]["o"] for d in divisions]
            disbursements = [data[d]["d"] for d in divisions]
            unutilizeds = [max(0, data[div]["a"] - data[div]["o"]) for div in divisions]


            bar_width = 0.25
            x_pos = range(len(divisions))

            if self.orientation == "vertical":
                ax.bar([x - bar_width for x in x_pos], allotments, width=bar_width, label="Allotments")
                ax.bar(x_pos, obligations, width=bar_width, label="Obligations")
                ax.bar([x + bar_width for x in x_pos], disbursements, width=bar_width, label="Disbursements")
                ax.set_xticks(x_pos)
                ax.set_xticklabels(labels, rotation=45)
                ax.set_ylabel("Amount (₱)")
                ax.yaxis.set_major_formatter(FuncFormatter(peso_formatter))
            else:
                ax.barh([x - bar_width for x in x_pos], allotments, height=bar_width, label="Allotments")
                ax.barh(x_pos, obligations, height=bar_width, label="Obligations")
                ax.barh([x + bar_width for x in x_pos], disbursements, height=bar_width, label="Disbursements")
                ax.set_yticks(x_pos)
                ax.set_yticklabels(labels)
                ax.set_xlabel("Amount (₱)")
                ax.xaxis.set_major_formatter(FuncFormatter(peso_formatter))

        else:
            allotments, obligations, disbursements = {}, {}, {}
            for div, a_id, a_amt, o_id, o_amt, d_id, d_amt in rows:
                if a_id: allotments[a_id] = float(a_amt or 0)
                if o_id: obligations[o_id] = float(o_amt or 0)
                if d_id: disbursements[d_id] = float(d_amt or 0)

            labels = ['Allotments', 'Obligations', 'Disbursements']
            values = [sum(allotments.values()), sum(obligations.values()), sum(disbursements.values())]
            colors = ["#3498db", "#f1c40f", "#2ecc71"]

            if self.orientation == "vertical":
                ax.bar(labels, values, color=colors)
                ax.set_ylabel("Amount (₱)")
                ax.yaxis.set_major_formatter(FuncFormatter(peso_formatter))
            else:
                ax.barh(labels, values, color=colors)
                ax.set_xlabel("Amount (₱)")
                ax.xaxis.set_major_formatter(FuncFormatter(peso_formatter))

        ax.legend()
        ax.grid(True, linestyle="--", alpha=0.4)

if __name__ == "__main__":
    session.user_role = "Administrator"
    session.user_office = "Finance Division"

    root = tk.Tk()
    root.title("Office Utilization")
    root.geometry("1200x700")

    try:
        conn = get_connection()
    except Exception as e:
        messagebox.showerror("Connection Error", f"❌ Failed to connect:\n{e}")
        root.destroy()
        exit()

    viewer = OfficeUtilization(root, connection=conn, dark_mode=True)
    viewer.pack(fill="both", expand=True)
    root.mainloop()

