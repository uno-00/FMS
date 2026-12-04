#with paginate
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
from collections import defaultdict
import datetime
from matplotlib.ticker import FuncFormatter
from tkcalendar import DateEntry
import socket
import textwrap

import customtkinter as ctk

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

    # Detect if this machine is the SQL Server itself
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

class UACSBreakdown(tk.Frame):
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
        self.orientation = "horizontal"

        self.last_filtered_data = []
        self.PAGE_SIZE = 7
        self.current_page = 0
        self.all_labels = []
        self.all_allotments = []
        self.all_obligations = []
        self.all_disbursements = []
        
        self.FILTER_FONT = ("Calibri", 10)
        self.FILTER_LABEL_FONT = ("Calibri", 11, "bold")
        self.FILTER_ACCENT = "#185FA5"

        filter_style = ttk.Style()
        filter_style.theme_use("default")

        filter_style.configure(
            "uacs_breakdown_design.TCombobox",
            fieldbackground="white",
            background="white",
            foreground="#222222",
            borderwidth=1,
            relief="flat",
            arrowsize=14,
            padding=4,
        )
        filter_style.map(
            "uacs_breakdown_design.TCombobox",
            fieldbackground=[("readonly", "white")],
            bordercolor=[("focus", self.FILTER_ACCENT), ("!focus", "#cccccc")],
        )

        self.setup_ui()
        self.load_filters()
        if session.user_role == "Client User":
            self.division_var.set(session.user_office)
            self.division_cb.config(state="disabled")
        else:
            self.division_cb.config(state="readonly")
            

        self.current_annotation = None
        self.update_graph()
        # self.after(10, self.update_graph)
        

    def get_date_range(self, year):
        start_date = datetime.date(int(year), 1, 1)
        try:
            end_date = datetime.datetime.strptime(self.period_end_var.get(), "%Y-%m-%d").date()
        except Exception:
            end_date = datetime.date.today()
            self.period_end_var.set(end_date.strftime("%Y-%m-%d"))
        return start_date, end_date

    
    def setup_ui(self):
        container = tk.Frame(self, bg=self.bg)


        container.grid_rowconfigure(0, weight=0) 
        container.grid_rowconfigure(1, weight=0)
        container.grid_rowconfigure(2, weight=0) 
        container.grid_rowconfigure(3, weight=1)
        container.grid_rowconfigure(4, weight=0)
        container.grid_columnconfigure(0, weight=1)


        filter_frame = tk.Frame(container, bg=self.bg, bd=1, relief="solid")
        filter_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=7)

        for i in range(6):
            filter_frame.grid_columnconfigure(i, weight=0)

        ttk.Label(filter_frame, text="Year", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=0, padx=(8, 2), pady=6, sticky="w")
        self._add_filter(filter_frame, "", self.year_var, "year_cb", col=1, width=5)

        
        ttk.Label(filter_frame, text="As of", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=2, padx=(0,2), pady=6, sticky="w")
        self.period_end_entry = DateEntry(
            filter_frame,
            textvariable=self.period_end_var,
            width=12,
            date_pattern="yyyy-mm-dd",
            background="darkblue",
            foreground="white",
            borderwidth=2,
            style="uacs_breakdown_design.TCombobox"
        )
        self.period_end_entry.grid(row=0, column=3, padx=(0,10), pady=6, sticky="w")
        self.period_end_entry.bind("<<DateEntrySelected>>", lambda e: self.update_graph())
        
        ttk.Label(filter_frame, text="Division", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=4, padx=(0, 2), pady=6, sticky="w")
        self._add_filter(filter_frame, "", self.division_var, "division_cb", col=5, width=25)

        ttk.Label(filter_frame, text="Funding Source", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=6, padx=(0, 2), pady=6, sticky="w")
        self._add_filter(filter_frame, "", self.funding_var, "funding_cb", col=7, width=25)

        self.combined_var = tk.StringVar()
        ttk.Label(filter_frame, text="UACS:", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=8, padx=(0, 2), pady=6, sticky="w")
        self._add_filter(filter_frame, "", self.combined_var, "combined_cb", col=9, width=30)

        self.option_menu_btn = tk.Menubutton(
            filter_frame, text="Actions",
            bg="#16B316", fg="white",
            font=("Segoe UI", 9, "bold"), relief="solid",
            activebackground="#16B316",
            activeforeground="white",
            padx=10, pady=4, 
            width=15
        )
        self.option_menu_btn.grid(row=0, column=10, padx=(0, 8), pady=6, sticky="w")
        menu = tk.Menu(self.option_menu_btn, tearoff=0)
        menu.add_command(label="Toggle Orientation", command=self.toggle_orientation)
        menu.add_command(label="Export CSV", command=self.export_csv)
        menu.add_command(label="Export Image", command=self.export_image)
        self.option_menu_btn["menu"] = menu

        # --- Message label ---
        self.message_label = tk.Label(container, text="", bg=self.bg, fg="red", font=("Segoe UI", 10, "bold"))
        self.message_label.grid(row=1, column=0, sticky="ew", pady=0)

        # --- Title ---
        self.label_title = tk.Label(container, text="", bg=self.bg, fg=self.fg, font=("Segoe UI", 15, "bold"))
        self.label_title.grid(row=2, column=0, sticky="ew", pady=0)
        

        # --- Graph ---
        graph_container = tk.Frame(container, bg=self.bg)
        graph_container.grid(row=3, column=0, sticky="nsew", padx=0, pady=0)

        self.figure, self.ax = plt.subplots(figsize=(9, 6))
        if self.dark_mode:
            self.figure.patch.set_facecolor(self.bg)
            self.ax.set_facecolor(self.bg)
            self.ax.tick_params(colors="white")
            self.ax.xaxis.label.set_color("white")
            self.ax.yaxis.label.set_color("white")
            self.ax.title.set_color("white")

        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_container)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        
        
        
        pagination_frame = tk.Frame(container, bg=self.bg)
        pagination_frame.grid(row=4, column=0, pady=6)
        
        if True:
            self.prev_btn = ctk.CTkButton(
                pagination_frame,
                text="Previous",
                command=self.prev_page,
                font=("Segoe UI", 12, "bold"),
                state="disabled",
                fg_color=self.FILTER_ACCENT,
                hover_color="#1c558e",
                width=100
            )
            self.prev_btn.pack(side="left", padx=5)
        
            self.page_label = ctk.CTkLabel(pagination_frame, text="", text_color=self.fg, fg_color=self.bg, font=("Segoe UI", 12, "bold"))
            self.page_label.pack(side="left", padx=10)
            
            self.next_btn = ctk.CTkButton(
                pagination_frame, 
                text="Next",
                command=self.next_page,
                font=("Segoe UI", 12, "bold"),
                state="disabled",
                fg_color=self.FILTER_ACCENT,
                hover_color="#1c558e",
                width=100
            )
            self.next_btn.pack(side="left", padx=5)

        # --- Footer ---
        self.footer_frame = tk.Frame(self, bg=self.bg, height=30)
        self.footer_frame.pack(fill="x", side="bottom")
        self.footer_frame.pack_propagate(False)

        self.rate_label = tk.Label(self.footer_frame, text="", bg=self.bg, fg=self.fg, font=("Segoe UI", 10, "bold"))
        self.rate_label.pack(pady=2)
        
        container.pack(fill="both", expand=True)

    def get_date_range(self, year):
        try:
            if year == "All" or not year:
                start_date = datetime.date(1900, 1, 1)  
            else:
                start_date = datetime.date(int(year), 1, 1)

            end_date = datetime.datetime.strptime(self.period_end_var.get(), "%Y-%m-%d").date()
        except Exception:
            end_date = datetime.date.today()
            self.period_end_var.set(end_date.strftime("%Y-%m-%d"))

        return start_date, end_date


    def _add_filter(self, frame, label, var, cb_attr, col, width=18):
        if label:
            ttk.Label(frame, text=label, background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(
                row=0, column=col, padx=5, sticky="w"
            )

        cb = ttk.Combobox(frame, textvariable=var, width=width, state="readonly", style="uacs_breakdown_design.TCombobox")
        cb.grid(row=0, column=col, padx=(0, 10), pady=6, sticky="w")

        cb.bind("<<ComboboxSelected>>", lambda e: self.update_graph())
        setattr(self, cb_attr, cb)
        
        

    # def load_filters(self):
    #     cursor = self.connection.cursor()
    #     filter_queries = [
    #         ("year_cb", "SELECT DISTINCT YEAR(date_created) FROM allotments ORDER BY 1 DESC"),
    #         ("division_cb", "SELECT DISTINCT division_office FROM allotments ORDER BY 1"),
    #         ("funding_cb", "SELECT DISTINCT funding_source FROM allotments ORDER BY 1"),
    #         ("combined_cb", "SELECT DISTINCT uacs_code, uacs_description FROM allotments ORDER BY uacs_code")
    #     ]
    #     for attr, query in filter_queries:
    #         cursor.execute(query)
    #         if attr == "combined_cb":
    #             values = [f"{row[0]} - {row[1]}" for row in cursor.fetchall()]
    #         else:
    #             values = [str(row[0]) for row in cursor.fetchall()]

    #         getattr(self, attr)["values"] = ["All"] + values

    #         if attr == "year_cb" and values:
    #             current_year = str(datetime.date.today().year)
    #             if current_year in values:
    #                 getattr(self, attr.replace("_cb", "_var")).set(current_year)
    #             else:
    #                 getattr(self, attr.replace("_cb", "_var")).set(values[0])  # fallback if current year not in DB
    #         else:
    #             getattr(self, attr.replace("_cb", "_var")).set("All" if values else "")

    #     if session.user_role == "Client User":
    #         self.division_var.set(session.user_office)
    #         self.division_cb.config(state="disabled")
    #     else:
    #         self.division_cb.config(state="readonly")
            
            
        #With Default Value
    def load_filters(self):
        cursor = self.connection.cursor()

        filter_queries = [
            ("year_cb", "SELECT DISTINCT YEAR(date_created) FROM allotments ORDER BY 1 DESC"),
            ("division_cb", "SELECT DISTINCT division_office FROM allotments ORDER BY 1"),
            ("funding_cb", "SELECT DISTINCT funding_source FROM allotments ORDER BY 1"),
            ("combined_cb", "SELECT DISTINCT uacs_code, uacs_description FROM allotments ORDER BY uacs_code")
        ]

        for attr, query in filter_queries:
            cursor.execute(query)
            rows = cursor.fetchall()

            # Prepare values for the combobox
            if attr == "combined_cb":
                values = [f"{row[0]} - {row[1]}" for row in rows]
            else:
                values = [str(row[0]) for row in rows]

            getattr(self, attr)["values"] = ["All"] + values


            # Set default values
            var = getattr(self, attr.replace("_cb", "_var"))
            if attr == "year_cb" and values:
                current_year = str(datetime.date.today().year)
                if current_year in values:
                    var.set(current_year)
                else:
                    var.set(values[0])  # fallback if current year not in DB
            elif attr == "combined_cb" and values:
                default_uacs = "50202010 00"
                default_value = next((v for v in values if v.startswith(default_uacs)), values[0])
                var.set(default_value)
            else:
                var.set("All" if values else "")

        # Handle client role
        if session.user_role == "Client User":
            self.division_var.set(session.user_office)
            self.division_cb.config(state="disabled")
            self.combined_var.set("All")
        else:
            self.division_cb.config(state="readonly")


    def toggle_orientation(self):
        self.orientation = "horizontal" if self.orientation == "vertical" else "vertical"
        self.update_graph()

    def on_mouse_move(self, event):
        if self.current_annotation:
            bars = getattr(self, "last_bars", [])
            contains = any(bar.contains(event)[0] for bar in bars)
            if not contains:
                self.current_annotation.set_visible(False)
                self.canvas.draw_idle()

    def build_query_and_params(self, year, division, funding):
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

        combined = self.combined_var.get()
        if combined != "All":
            uacs_code = combined.split(" - ")[0].strip()
            query += " AND a.uacs_code = ?"
            params.append(uacs_code)

        return query, params

    def update_graph(self):
        year = self.year_var.get()
        division = self.division_var.get()
        funding = self.funding_var.get()

        start_date, end_date = self.get_date_range(year)
        self.label_title.config(
            text=f"Office: {division}, Funding Source: {funding} Period: {start_date} to {end_date}"
        )

        query, params = self.build_query_and_params(year, division, funding)


        cursor = self.connection.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        self.last_filtered_data = rows

        data = defaultdict(lambda: {"a": 0, "o": 0, "d": 0})
        id_sets = {"a": defaultdict(set), "o": defaultdict(set), "d": defaultdict(set)}

        for code, desc, a_id, a_amt, o_id, o_amt, o_date, d_id, d_amt, d_date in rows:
            label = f"{code}\n{desc}" if code else "Unknown"

            if a_id and a_id not in id_sets["a"][label]:
                data[label]["a"] += float(a_amt or 0)
                id_sets["a"][label].add(a_id)

            if o_id and o_id not in id_sets["o"][label]:
                if o_date and start_date <= o_date <= end_date:
                    data[label]["o"] += float(o_amt or 0)
                    id_sets["o"][label].add(o_id)

            if d_id and d_id not in id_sets["d"][label]:
                if d_date and start_date <= d_date <= end_date:
                    data[label]["d"] += float(d_amt or 0)
                    id_sets["d"][label].add(d_id)

        labels = list(data.keys())
        allotments = [data[l]["a"] for l in labels]
        obligations = [data[l]["o"] for l in labels]
        disbursements = [data[l]["d"] for l in labels]

        #self.draw_grouped_bars(labels, allotments, obligations, disbursements)
        
        self.all_labels = labels
        self.all_allotments = allotments
        self.all_obligations = obligations
        self.all_disbursements = disbursements
        self.current_page = 0

        self.render_current_page()
        
    def render_current_page(self):
        start = self.current_page * self.PAGE_SIZE
        end = start + self.PAGE_SIZE

        page_labels = self.all_labels[start:end]
        page_allotments = self.all_allotments[start:end]
        page_obligations = self.all_obligations[start:end]
        page_disbursements = self.all_disbursements[start:end]

        total_items = len(self.all_labels)
        total_pages = max(1, -(-total_items // self.PAGE_SIZE))
        if True:
            self.page_label.configure(text=f"Page {self.current_page + 1} of {total_pages}")
            if self.current_page > 0:
                self.prev_btn.configure(state="normal")
            else:
                self.prev_btn.configure(state="disabled")

            if end < total_items:
                self.next_btn.configure(state="normal")
            else:
                self.next_btn.configure(state="disabled")

        self.draw_grouped_bars(page_labels, page_allotments, page_obligations, page_disbursements)
        
    def next_page(self):
        total_items = len(self.all_labels)
        if (self.current_page + 1) * self.PAGE_SIZE < total_items:
            self.current_page += 1
            self.render_current_page()

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.render_current_page()  

    def draw_grouped_bars(self, labels, a_list, o_list, d_list):
        self.ax.clear()
        bar_width = 0.2
        x = range(len(labels))

        unutilized = [a - o for a, o in zip(a_list, o_list)]


        def truncate_label(label, max_lines=3, max_chars=20):
            lines = label.split("\n")
            desc = lines[1] if len(lines) > 1 else ""

            # Wrap description into multiple lines
            wrapped = textwrap.wrap(desc, max_chars)

            # Limit to max_lines - 1 because line[0] is the code
            wrapped = wrapped[: max_lines - 1]

            return "\n".join([lines[0]] + wrapped)

        short_labels = [truncate_label(l) for l in labels]

        if self.orientation == "vertical":
            b1 = self.ax.bar([i - 1.5 * bar_width for i in x], a_list, bar_width, label="Allotments")
            b2 = self.ax.bar([i - 0.5 * bar_width for i in x], o_list, bar_width, label="Obligations")
            b3 = self.ax.bar([i + 0.5 * bar_width for i in x], d_list, bar_width, label="Disbursements")
            b4 = self.ax.bar([i + 1.5 * bar_width for i in x], unutilized, bar_width, label="Unutilized")
            self.ax.set_xticks(list(x))
            self.ax.set_xticklabels(short_labels, rotation=45, ha="right", fontsize=8)
            self.ax.set_ylabel("Amount (₱)")
            self.ax.yaxis.set_major_formatter(FuncFormatter(peso_formatter))
        else:
            b1 = self.ax.barh([i - 1.5 * bar_width for i in x], a_list, bar_width, label="Allotments")
            b2 = self.ax.barh([i - 0.5 * bar_width for i in x], o_list, bar_width, label="Obligations")
            b3 = self.ax.barh([i + 0.5 * bar_width for i in x], d_list, bar_width, label="Disbursements")
            b4 = self.ax.barh([i + 1.5 * bar_width for i in x], unutilized, bar_width, label="Unutilized")
            self.ax.set_yticks(list(x))
            self.ax.set_yticklabels(short_labels, fontsize=8)
            self.ax.set_xlabel("Amount (₱)")
            self.ax.xaxis.set_major_formatter(FuncFormatter(peso_formatter))

        self.ax.set_title("UACS Breakdown", pad=20)
        self.ax.legend()
        self.ax.grid(True, linestyle="--", alpha=0.5)

        def label_bars(bars, orientation="v"):
            for bar in bars:
                val = bar.get_height() if orientation == "v" else bar.get_width()
                if val > 0:
                    if orientation == "v":
                        self.ax.text(
                            bar.get_x() + bar.get_width() / 2,
                            bar.get_height(),
                            f"₱{val:,.0f}",
                            ha="center", va="bottom",
                            fontsize=7,
                            color="white" if self.dark_mode else "black"
                        )
                    else:
                        self.ax.text(
                            bar.get_width(),
                            bar.get_y() + bar.get_height() / 2,
                            f"₱{val:,.0f}",
                            va="center", ha="left",
                            fontsize=7,
                            color="white" if self.dark_mode else "black"
                        )

        if self.orientation == "vertical":
            label_bars(b1)
            label_bars(b2)
            label_bars(b3)
            label_bars(b4)
        else:
            label_bars(b1, "h")
            label_bars(b2, "h")
            label_bars(b3, "h")
            label_bars(b4, "h")

        def on_hover(sel):
            idx = sel.index
            label = labels[idx]
            a_val = a_list[idx]
            o_val = o_list[idx]
            d_val = d_list[idx]
            u_val = unutilized[idx]

            sel.annotation.set_visible(True)
            sel.annotation.set_text(
                f"{label}\n"
                f"Allotments: ₱{a_val:,.2f}\n"
                f"Obligations: ₱{o_val:,.2f}\n"
                f"Disbursements: ₱{d_val:,.2f}\n"
                f"Unutilized: ₱{u_val:,.2f}"
            )

            if self.dark_mode:
                sel.annotation.set_color("white")
                sel.annotation.get_bbox_patch().set_facecolor("#1c1c1c")
                sel.annotation.get_bbox_patch().set_edgecolor("white")
                sel.annotation.get_bbox_patch().set_alpha(0.9)
            else:
                sel.annotation.set_color("black")
                sel.annotation.get_bbox_patch().set_facecolor("white")
                sel.annotation.get_bbox_patch().set_edgecolor("black")
                sel.annotation.get_bbox_patch().set_alpha(0.9)

            self.current_annotation = sel.annotation

        cursor = mplcursors.cursor([b1, b2, b3, b4], hover=True)
        cursor.connect("add", on_hover)

        self.last_bars = list(b1) + list(b2) + list(b3) + list(b4)
        self.canvas.mpl_connect("motion_notify_event", self.on_mouse_move)

        # total_a = sum(a_list)
        # total_o = sum(o_list)
        # total_d = sum(d_list)
        
        total_a = sum(self.all_allotments)
        total_o = sum(self.all_obligations)
        total_d = sum(self.all_disbursements)

        ob_rate = (total_o / total_a * 100) if total_a else 0
        disb_rate = (total_d / total_o * 100) if total_o else 0
        unutilized_rate = 100 - ob_rate if total_a else 0

        ob_raw = f"₱{total_o:,.2f} / ₱{total_a:,.2f}" if total_a else "N/A"
        disb_raw = f"₱{total_d:,.2f} / ₱{total_o:,.2f}" if total_o else "N/A"
        unutilized_raw = f"₱{total_a - total_o:,.2f} / ₱{total_a:,.2f}" if total_a else "N/A"

        color = "gray"
        if total_a:
            if ob_rate < 80 or disb_rate < 80:
                color = "#cc0000" #darker red
            elif ob_rate < 90 or disb_rate < 90:
                color = "orange"
            else:
                color = "green"

        rate_text = (
            f"Obligation Rate: {ob_rate:.2f}% ({ob_raw})    |    "
            f"Disbursement Rate: {disb_rate:.2f}% ({disb_raw})    |    "
            f"Unutilized Rate: {unutilized_rate:.2f}% ({unutilized_raw})"
        )

        self.footer_text = rate_text
        self.footer_color = color
        self.rate_label.config(text=rate_text, fg=color)

        self.figure.subplots_adjust(bottom=0.25 if self.orientation == "vertical" else 0.15)

        self.canvas.draw()

    def export_csv(self):
        if not self.last_filtered_data:
            messagebox.showinfo("Export", "No data to export.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="UACS Breakdown.csv",filetypes=[["CSV Files", "*.csv"]])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["UACS Code", "UACS Desc", "Allotment ID", "Allotment", "Obligation ID", "Obligation", "Disbursement ID", "Disbursement"])
            writer.writerows(self.last_filtered_data)
        messagebox.showinfo("Export", "CSV export successful.")

    # def export_image(self):
    #     if not self.last_filtered_data:
    #         messagebox.showinfo("Export", "No data to export.")
    #         return
        

    #     path = filedialog.asksaveasfilename(defaultextension=".png", initialfile="UACS Breakdown - Graphical Representation.png", filetypes=[["PNG Image", "*.png"]])
    #     if not path:
    #         return

    #     # Add temporary header and footer as plain Text objects
    #     temp_title = self.figure.text(
    #         0.5, 0.98,
    #         self.label_title.cget("text"),
    #         ha="center",
    #         fontsize=12,
    #         color=self.fg
    #     )

    #     temp_footer = self.figure.text(
    #         0.5, 0.01,
    #         self.footer_text,
    #         ha="center",
    #         fontsize=9,
    #         color=self.footer_color
    #     )

    #     # Save image
    #     self.figure.savefig(path, bbox_inches="tight", dpi=300)

    #     # Clean up
    #     temp_title.remove()
    #     temp_footer.remove()

    #     self.canvas.draw()
    #     messagebox.showinfo("Export", "Image export successful.")
    
    
    def export_image(self):
        if not self.last_filtered_data:
            messagebox.showinfo("Export", "No data to export.")
            return

        total_items = len(self.all_labels)
        total_pages = max(1, -(-total_items // self.PAGE_SIZE))

        self._show_export_options_popup(total_pages)

    def _show_export_options_popup(self, total_pages):
        popup = ctk.CTkToplevel(self)
        popup.title("Export Options")
        popup.geometry("320x220")
        popup.transient(self.winfo_toplevel())
        popup.grab_set()
        popup.resizable(False, False)

        popup.update_idletasks()
        screen_width = popup.winfo_screenwidth()
        screen_height = popup.winfo_screenheight()
        x = (screen_width // 2) - (320 // 2)
        y = (screen_height // 2) - (220 // 2)
        popup.geometry(f"320x220+{x}+{y}")

        ctk.CTkLabel(popup, text="Export Image", font=("Segoe UI", 14, "bold")).pack(pady=(16, 4))
        ctk.CTkLabel(popup, text=f"Total Pages: {total_pages}", font=("Segoe UI", 10)).pack(pady=(0, 12))

        export_choice = tk.StringVar(value="all")

        ctk.CTkRadioButton(popup, text="All Pages", variable=export_choice, value="all").pack(anchor="w", padx=30, pady=4)

        page_frame = ctk.CTkFrame(popup, fg_color="transparent")
        page_frame.pack(anchor="w", padx=30, pady=4, fill="x")

        ctk.CTkRadioButton(page_frame, text="Specific Page:", variable=export_choice, value="specific").pack(side="left")

        page_options = [str(i) for i in range(1, total_pages + 1)]
        page_var = tk.StringVar(value=page_options[0])
        page_dropdown = ttk.Combobox(page_frame, textvariable=page_var, values=page_options, width=6, state="readonly")
        page_dropdown.pack(side="left", padx=(8, 0))

        def confirm_export():
            choice = export_choice.get()
            if choice == "all":
                self.export_image_data(self.all_labels, self.all_allotments, self.all_obligations, self.all_disbursements, is_all_pages=True)
            else:
                page_num = int(page_var.get())
                start = (page_num - 1) * self.PAGE_SIZE
                end = start + self.PAGE_SIZE
                self.export_image_data(
                    self.all_labels[start:end],
                    self.all_allotments[start:end],
                    self.all_obligations[start:end],
                    self.all_disbursements[start:end],
                    is_all_pages=False
                )
            popup.destroy()

        btn_frame = ctk.CTkFrame(popup, fg_color="transparent")
        btn_frame.pack(pady=16)

        ctk.CTkButton(btn_frame, text="Export", command=confirm_export, fg_color="#22c55e",hover_color="#16a34a", width=100).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Cancel", command=popup.destroy, fg_color="#6b7280",hover_color="#4b5563", width=100).pack(side="left", padx=5)

    def export_image_data(self, labels, a_list, o_list, d_list, is_all_pages=False):
        if is_all_pages:
            folder = filedialog.askdirectory(title="Select folder to save all page images")
            if not folder:
                return

            total_items = len(labels)
            total_pages = max(1, -(-total_items // self.PAGE_SIZE))

            for page_num in range(1, total_pages + 1):
                start = (page_num - 1) * self.PAGE_SIZE
                end = start + self.PAGE_SIZE
                page_labels = labels[start:end]
                page_a = a_list[start:end]
                page_o = o_list[start:end]
                page_d = d_list[start:end]

                self.draw_grouped_bars(page_labels, page_a, page_o, page_d)

                temp_title = self.figure.text(
                    0.5, 0.98,
                    self.label_title.cget("text"),
                    ha="center",
                    fontsize=12,
                    color=self.fg
                )

                temp_footer = self.figure.text(
                    0.5, 0.01,
                    self.footer_text,
                    ha="center",
                    fontsize=9,
                    color=self.footer_color
                )

                filepath = f"{folder}/UACS Breakdown - Page {page_num} of {total_pages}.png"
                self.figure.savefig(filepath, bbox_inches="tight", dpi=300)

                temp_title.remove()
                temp_footer.remove()

            self.render_current_page()
            messagebox.showinfo("Export", f"Exported {total_pages} image(s) successfully to:\n{folder}")

        else:
            path = filedialog.asksaveasfilename(defaultextension=".png", initialfile="UACS Breakdown - Graphical Representation.png", filetypes=[["PNG Image", "*.png"]])
            if not path:
                return

            self.draw_grouped_bars(labels, a_list, o_list, d_list)

            temp_title = self.figure.text(
                0.5, 0.98,
                self.label_title.cget("text"),
                ha="center",
                fontsize=12,
                color=self.fg
            )

            temp_footer = self.figure.text(
                0.5, 0.01,
                self.footer_text,
                ha="center",
                fontsize=9,
                color=self.footer_color
            )

            self.figure.savefig(path, bbox_inches="tight", dpi=300)

            temp_title.remove()
            temp_footer.remove()

            self.render_current_page()
            messagebox.showinfo("Export", "Image export successful.")


if __name__ == "__main__":
    session.user_role = "Administrator"
    session.user_office = "Finance Division"

    root = tk.Tk()
    root.title("UACS Breakdown")
    root.geometry("1200x700")

    try:
        conn = get_connection()
    except Exception as e:
        messagebox.showerror("Connection Error", f"Failed to connect:\n{e}")
        root.destroy()
        exit()

    app = UACSBreakdown(root, connection=conn, dark_mode=True)
    app.pack(fill="both", expand=True)
    root.mainloop()

#ORIG FOR VERIFYING CODE
# import tkinter as tk
# from tkinter import ttk, messagebox, filedialog
# import pyodbc
# import configparser
# import os
# import session
# from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# import matplotlib.pyplot as plt
# import mplcursors
# import csv
# from collections import defaultdict
# import datetime
# from matplotlib.ticker import FuncFormatter
# from tkcalendar import DateEntry
# import socket
# import textwrap

# def peso_formatter(x, pos):
#     return f"₱{x:,.0f}"

# # def get_connection():
# #     config = configparser.ConfigParser()
# #     if not os.path.exists("config.ini"):
# #         raise FileNotFoundError("Missing config.ini")
# #     config.read("config.ini")

# #     server = config["database"]["server"]
# #     database = config["database"]["database"]
# #     # uid = config["database"]["uid"]
# #     # pwd = config["database"]["pwd"]

# #     # Detect if this machine is the SQL Server itself
# #     try:
# #         local_ips = socket.gethostbyname_ex(socket.gethostname())[2]
# #         if server.split(",")[0] in local_ips:
# #             # Use loopback for fastest local connection
# #             server = "127.0.0.1,1433"
# #     except Exception:
# #         pass  # Fallback to original server if detection fails

# #     # Force TCP/IP network library to skip named pipes and IPv6 delays
# #     conn_str = (
# #         f"DRIVER={{ODBC Driver 17 for SQL Server}};"
# #         # f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
# #         f"SERVER={server};DATABASE={database};Trusted_Connection=yes;"
# #         "Network=DBMSSOCN;"
# #         "Encrypt=no;"
# #         "TrustServerCertificate=yes;"
# #         "Connection Timeout=3;"
# #     )

# #     return pyodbc.connect(conn_str)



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

# class UACSBreakdown(tk.Frame):
#     def __init__(self, parent, connection=None, dark_mode=False):
#         super().__init__(parent)
#         self.connection = connection or get_connection()
#         self.dark_mode = dark_mode

#         self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
#         self.fg = "white" if dark_mode else "black"
#         self.config(bg=self.bg)

#         plt.style.use("dark_background" if dark_mode else "default")

#         self.year_var = tk.StringVar()
#         self.division_var = tk.StringVar()
#         self.funding_var = tk.StringVar()
#         self.period_end_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))  # Default today
#         self.orientation = "horizontal"

#         self.last_filtered_data = []
        
        
#         self.FILTER_FONT = ("Calibri", 10)
#         self.FILTER_LABEL_FONT = ("Calibri", 11, "bold")
#         self.FILTER_ACCENT = "#185FA5"

#         filter_style = ttk.Style()
#         filter_style.theme_use("default")

#         filter_style.configure(
#             "uacs_breakdown_design.TCombobox",
#             fieldbackground="white",
#             background="white",
#             foreground="#222222",
#             borderwidth=1,
#             relief="flat",
#             arrowsize=14,
#             padding=4,
#         )
#         filter_style.map(
#             "uacs_breakdown_design.TCombobox",
#             fieldbackground=[("readonly", "white")],
#             bordercolor=[("focus", self.FILTER_ACCENT), ("!focus", "#cccccc")],
#         )

#         self.setup_ui()
#         self.load_filters()
#         if session.user_role == "Client User":
#             self.division_var.set(session.user_office)
#             self.division_cb.config(state="disabled")
#         else:
#             self.division_cb.config(state="readonly")
            

#         self.current_annotation = None
#         self.update_graph()
#         # self.after(10, self.update_graph)
        

#     def get_date_range(self, year):
#         start_date = datetime.date(int(year), 1, 1)
#         try:
#             end_date = datetime.datetime.strptime(self.period_end_var.get(), "%Y-%m-%d").date()
#         except Exception:
#             end_date = datetime.date.today()
#             self.period_end_var.set(end_date.strftime("%Y-%m-%d"))
#         return start_date, end_date

#     def setup_ui(self):
#         container = tk.Frame(self, bg=self.bg)
#         container.pack(fill="both", expand=True)

#         # --- Filters row ---
#         filter_frame = tk.Frame(container, bg=self.bg, bd=1, relief="solid")
#         filter_frame.pack(fill="x", padx=10, pady=7)
        
#         # Configure columns so they expand nicely
#         for i in range(6):
#             filter_frame.grid_columnconfigure(i, weight=0)

#         ttk.Label(filter_frame, text="Year", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=0, padx=(8, 2), pady=6, sticky="w")
#         self._add_filter(filter_frame, "", self.year_var, "year_cb", col=1, width=5)

        
#         ttk.Label(filter_frame, text="As of", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=2, padx=(0,2), pady=6, sticky="w")
#         self.period_end_entry = DateEntry(
#             filter_frame,
#             textvariable=self.period_end_var,
#             width=12,
#             date_pattern="yyyy-mm-dd",
#             background="darkblue",
#             foreground="white",
#             borderwidth=2,
#             style="uacs_breakdown_design.TCombobox"
#         )
#         self.period_end_entry.grid(row=0, column=3, padx=(0,10), pady=6, sticky="w")
#         self.period_end_entry.bind("<<DateEntrySelected>>", lambda e: self.update_graph())
        
#         ttk.Label(filter_frame, text="Division", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=4, padx=(0, 2), pady=6, sticky="w")
#         self._add_filter(filter_frame, "", self.division_var, "division_cb", col=5, width=25)

#         ttk.Label(filter_frame, text="Funding Source", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=6, padx=(0, 2), pady=6, sticky="w")
#         self._add_filter(filter_frame, "", self.funding_var, "funding_cb", col=7, width=25)

#         self.combined_var = tk.StringVar()
#         ttk.Label(filter_frame, text="UACS:", background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(row=0, column=8, padx=(0, 2), pady=6, sticky="w")
#         self._add_filter(filter_frame, "", self.combined_var, "combined_cb", col=9, width=30)

#         self.option_menu_btn = tk.Menubutton(
#             filter_frame, text="Actions",
#             bg="#16B316", fg="white",
#             font=("Segoe UI", 9, "bold"), relief="solid",
#             activebackground="#16B316",
#             activeforeground="white",
#             padx=10, pady=4, 
#             width=15
#         )
#         self.option_menu_btn.grid(row=0, column=10, padx=(0, 8), pady=6, sticky="w")
#         menu = tk.Menu(self.option_menu_btn, tearoff=0)
#         menu.add_command(label="Toggle Orientation", command=self.toggle_orientation)
#         menu.add_command(label="Export CSV", command=self.export_csv)
#         menu.add_command(label="Export Image", command=self.export_image)
#         self.option_menu_btn["menu"] = menu

#         # --- Message label ---
#         self.message_label = tk.Label(container, text="", bg=self.bg, fg="red", font=("Segoe UI", 10, "bold"))
#         self.message_label.pack(pady=0)

#         # --- Title ---
#         self.label_title = tk.Label(container, text="", bg=self.bg, fg=self.fg, font=("Segoe UI", 15, "bold"))
#         self.label_title.pack(pady=0)

#         # --- Graph ---
#         graph_container = tk.Frame(container, bg=self.bg)
#         graph_container.pack(fill="both", expand=True, padx=0, pady=0)

#         self.figure, self.ax = plt.subplots(figsize=(8, 5))
#         if self.dark_mode:
#             self.figure.patch.set_facecolor(self.bg)
#             self.ax.set_facecolor(self.bg)
#             self.ax.tick_params(colors="white")
#             self.ax.xaxis.label.set_color("white")
#             self.ax.yaxis.label.set_color("white")
#             self.ax.title.set_color("white")

#         self.canvas = FigureCanvasTkAgg(self.figure, master=graph_container)
#         self.canvas.get_tk_widget().pack(fill="both", expand=True)

#         # --- Footer ---
#         self.footer_frame = tk.Frame(self, bg=self.bg, height=30)
#         self.footer_frame.pack(fill="x", side="bottom")
#         self.footer_frame.pack_propagate(False)

#         self.rate_label = tk.Label(self.footer_frame, text="", bg=self.bg, fg=self.fg, font=("Segoe UI", 10, "bold"))
#         self.rate_label.pack(pady=2)

#     def get_date_range(self, year):
#         try:
#             if year == "All" or not year:
#                 start_date = datetime.date(1900, 1, 1)  # or earliest cutoff you prefer
#             else:
#                 start_date = datetime.date(int(year), 1, 1)

#             end_date = datetime.datetime.strptime(self.period_end_var.get(), "%Y-%m-%d").date()
#         except Exception:
#             end_date = datetime.date.today()
#             self.period_end_var.set(end_date.strftime("%Y-%m-%d"))

#         return start_date, end_date


#     def _add_filter(self, frame, label, var, cb_attr, col, width=18):
#         if label:
#             ttk.Label(frame, text=label, background=self.bg, foreground=self.fg, font=self.FILTER_LABEL_FONT).grid(
#                 row=0, column=col, padx=5, sticky="w"
#             )

#         cb = ttk.Combobox(frame, textvariable=var, width=width, state="readonly", style="uacs_breakdown_design.TCombobox")
#         cb.grid(row=0, column=col, padx=(0, 10), pady=6, sticky="w")

#         cb.bind("<<ComboboxSelected>>", lambda e: self.update_graph())
#         setattr(self, cb_attr, cb)
        
        

#     # def load_filters(self):
#     #     cursor = self.connection.cursor()
#     #     filter_queries = [
#     #         ("year_cb", "SELECT DISTINCT YEAR(date_created) FROM allotments ORDER BY 1 DESC"),
#     #         ("division_cb", "SELECT DISTINCT division_office FROM allotments ORDER BY 1"),
#     #         ("funding_cb", "SELECT DISTINCT funding_source FROM allotments ORDER BY 1"),
#     #         ("combined_cb", "SELECT DISTINCT uacs_code, uacs_description FROM allotments ORDER BY uacs_code")
#     #     ]
#     #     for attr, query in filter_queries:
#     #         cursor.execute(query)
#     #         if attr == "combined_cb":
#     #             values = [f"{row[0]} - {row[1]}" for row in cursor.fetchall()]
#     #         else:
#     #             values = [str(row[0]) for row in cursor.fetchall()]

#     #         getattr(self, attr)["values"] = ["All"] + values

#     #         if attr == "year_cb" and values:
#     #             current_year = str(datetime.date.today().year)
#     #             if current_year in values:
#     #                 getattr(self, attr.replace("_cb", "_var")).set(current_year)
#     #             else:
#     #                 getattr(self, attr.replace("_cb", "_var")).set(values[0])  # fallback if current year not in DB
#     #         else:
#     #             getattr(self, attr.replace("_cb", "_var")).set("All" if values else "")

#     #     if session.user_role == "Client User":
#     #         self.division_var.set(session.user_office)
#     #         self.division_cb.config(state="disabled")
#     #     else:
#     #         self.division_cb.config(state="readonly")
            
            
#         #With Default Value
#     def load_filters(self):
#         cursor = self.connection.cursor()

#         filter_queries = [
#             ("year_cb", "SELECT DISTINCT YEAR(date_created) FROM allotments ORDER BY 1 DESC"),
#             ("division_cb", "SELECT DISTINCT division_office FROM allotments ORDER BY 1"),
#             ("funding_cb", "SELECT DISTINCT funding_source FROM allotments ORDER BY 1"),
#             ("combined_cb", "SELECT DISTINCT uacs_code, uacs_description FROM allotments ORDER BY uacs_code")
#         ]

#         for attr, query in filter_queries:
#             cursor.execute(query)
#             rows = cursor.fetchall()

#             # Prepare values for the combobox
#             if attr == "combined_cb":
#                 values = [f"{row[0]} - {row[1]}" for row in rows]
#             else:
#                 values = [str(row[0]) for row in rows]

#             getattr(self, attr)["values"] = ["All"] + values


#             # Set default values
#             var = getattr(self, attr.replace("_cb", "_var"))
#             if attr == "year_cb" and values:
#                 current_year = str(datetime.date.today().year)
#                 if current_year in values:
#                     var.set(current_year)
#                 else:
#                     var.set(values[0])  # fallback if current year not in DB
#             elif attr == "combined_cb" and values:
#                 default_uacs = "50202010 00"
#                 default_value = next((v for v in values if v.startswith(default_uacs)), values[0])
#                 var.set(default_value)
#             else:
#                 var.set("All" if values else "")

#         # Handle client role
#         if session.user_role == "Client User":
#             self.division_var.set(session.user_office)
#             self.division_cb.config(state="disabled")
#             self.combined_var.set("All")
#         else:
#             self.division_cb.config(state="readonly")


#     def toggle_orientation(self):
#         self.orientation = "horizontal" if self.orientation == "vertical" else "vertical"
#         self.update_graph()

#     def on_mouse_move(self, event):
#         if self.current_annotation:
#             bars = getattr(self, "last_bars", [])
#             contains = any(bar.contains(event)[0] for bar in bars)
#             if not contains:
#                 self.current_annotation.set_visible(False)
#                 self.canvas.draw_idle()

#     def build_query_and_params(self, year, division, funding):
#         start_date, end_date = self.get_date_range(year)
#         query = '''
#             SELECT
#                 a.uacs_code,
#                 a.uacs_description,
#                 a.id AS allotment_id,
#                 a.allotment_amount,
#                 o.id AS obligation_id,
#                 o.amount AS obligation_amount,
#                 o.date_created AS obligation_date,
#                 d.id AS disbursement_id,
#                 d.amount AS disbursement_amount,
#                 d.date_created AS disbursement_date
#             FROM allotments a
#             LEFT JOIN obligations o ON a.id = o.allotment_id
#             LEFT JOIN disbursements d ON o.id = d.obligation_id
#             WHERE a.date_created BETWEEN ? AND ?
#         '''
#         params = [start_date, end_date]

#         if division != "All":
#             query += " AND a.division_office = ?"
#             params.append(division)

#         if funding != "All":
#             query += " AND a.funding_source = ?"
#             params.append(funding)

#         combined = self.combined_var.get()
#         if combined != "All":
#             uacs_code = combined.split(" - ")[0].strip()
#             query += " AND a.uacs_code = ?"
#             params.append(uacs_code)

#         return query, params

#     def update_graph(self):
#         year = self.year_var.get()
#         division = self.division_var.get()
#         funding = self.funding_var.get()

#         start_date, end_date = self.get_date_range(year)
#         self.label_title.config(
#             text=f"Office: {division}, Funding Source: {funding} Period: {start_date} to {end_date}"
#         )

#         query, params = self.build_query_and_params(year, division, funding)


#         cursor = self.connection.cursor()
#         cursor.execute(query, params)
#         rows = cursor.fetchall()
#         self.last_filtered_data = rows

#         data = defaultdict(lambda: {"a": 0, "o": 0, "d": 0})
#         id_sets = {"a": defaultdict(set), "o": defaultdict(set), "d": defaultdict(set)}

#         for code, desc, a_id, a_amt, o_id, o_amt, o_date, d_id, d_amt, d_date in rows:
#             label = f"{code}\n{desc}" if code else "Unknown"

#             if a_id and a_id not in id_sets["a"][label]:
#                 data[label]["a"] += float(a_amt or 0)
#                 id_sets["a"][label].add(a_id)

#             if o_id and o_id not in id_sets["o"][label]:
#                 if o_date and start_date <= o_date <= end_date:
#                     data[label]["o"] += float(o_amt or 0)
#                     id_sets["o"][label].add(o_id)

#             if d_id and d_id not in id_sets["d"][label]:
#                 if d_date and start_date <= d_date <= end_date:
#                     data[label]["d"] += float(d_amt or 0)
#                     id_sets["d"][label].add(d_id)

#         labels = list(data.keys())
#         allotments = [data[l]["a"] for l in labels]
#         obligations = [data[l]["o"] for l in labels]
#         disbursements = [data[l]["d"] for l in labels]

#         self.draw_grouped_bars(labels, allotments, obligations, disbursements)

#     def draw_grouped_bars(self, labels, a_list, o_list, d_list):
#         self.ax.clear()
#         bar_width = 0.2
#         x = range(len(labels))

#         unutilized = [a - o for a, o in zip(a_list, o_list)]


#         def truncate_label(label, max_lines=3, max_chars=20):
#             lines = label.split("\n")
#             desc = lines[1] if len(lines) > 1 else ""

#             # Wrap description into multiple lines
#             wrapped = textwrap.wrap(desc, max_chars)

#             # Limit to max_lines - 1 because line[0] is the code
#             wrapped = wrapped[: max_lines - 1]

#             return "\n".join([lines[0]] + wrapped)

#         short_labels = [truncate_label(l) for l in labels]

#         if self.orientation == "vertical":
#             b1 = self.ax.bar([i - 1.5 * bar_width for i in x], a_list, bar_width, label="Allotments")
#             b2 = self.ax.bar([i - 0.5 * bar_width for i in x], o_list, bar_width, label="Obligations")
#             b3 = self.ax.bar([i + 0.5 * bar_width for i in x], d_list, bar_width, label="Disbursements")
#             b4 = self.ax.bar([i + 1.5 * bar_width for i in x], unutilized, bar_width, label="Unutilized")
#             self.ax.set_xticks(list(x))
#             self.ax.set_xticklabels(short_labels, rotation=45, ha="right", fontsize=8)
#             self.ax.set_ylabel("Amount (₱)")
#             self.ax.yaxis.set_major_formatter(FuncFormatter(peso_formatter))
#         else:
#             b1 = self.ax.barh([i - 1.5 * bar_width for i in x], a_list, bar_width, label="Allotments")
#             b2 = self.ax.barh([i - 0.5 * bar_width for i in x], o_list, bar_width, label="Obligations")
#             b3 = self.ax.barh([i + 0.5 * bar_width for i in x], d_list, bar_width, label="Disbursements")
#             b4 = self.ax.barh([i + 1.5 * bar_width for i in x], unutilized, bar_width, label="Unutilized")
#             self.ax.set_yticks(list(x))
#             self.ax.set_yticklabels(short_labels, fontsize=8)
#             self.ax.set_xlabel("Amount (₱)")
#             self.ax.xaxis.set_major_formatter(FuncFormatter(peso_formatter))

#         self.ax.set_title("UACS Breakdown", pad=20)
#         self.ax.legend()
#         self.ax.grid(True, linestyle="--", alpha=0.5)

#         def label_bars(bars, orientation="v"):
#             for bar in bars:
#                 val = bar.get_height() if orientation == "v" else bar.get_width()
#                 if val > 0:
#                     if orientation == "v":
#                         self.ax.text(
#                             bar.get_x() + bar.get_width() / 2,
#                             bar.get_height(),
#                             f"₱{val:,.0f}",
#                             ha="center", va="bottom",
#                             fontsize=7,
#                             color="white" if self.dark_mode else "black"
#                         )
#                     else:
#                         self.ax.text(
#                             bar.get_width(),
#                             bar.get_y() + bar.get_height() / 2,
#                             f"₱{val:,.0f}",
#                             va="center", ha="left",
#                             fontsize=7,
#                             color="white" if self.dark_mode else "black"
#                         )

#         if self.orientation == "vertical":
#             label_bars(b1)
#             label_bars(b2)
#             label_bars(b3)
#             label_bars(b4)
#         else:
#             label_bars(b1, "h")
#             label_bars(b2, "h")
#             label_bars(b3, "h")
#             label_bars(b4, "h")

#         def on_hover(sel):
#             idx = sel.index
#             label = labels[idx]
#             a_val = a_list[idx]
#             o_val = o_list[idx]
#             d_val = d_list[idx]
#             u_val = unutilized[idx]

#             sel.annotation.set_visible(True)
#             sel.annotation.set_text(
#                 f"{label}\n"
#                 f"Allotments: ₱{a_val:,.2f}\n"
#                 f"Obligations: ₱{o_val:,.2f}\n"
#                 f"Disbursements: ₱{d_val:,.2f}\n"
#                 f"Unutilized: ₱{u_val:,.2f}"
#             )

#             if self.dark_mode:
#                 sel.annotation.set_color("white")
#                 sel.annotation.get_bbox_patch().set_facecolor("#1c1c1c")
#                 sel.annotation.get_bbox_patch().set_edgecolor("white")
#                 sel.annotation.get_bbox_patch().set_alpha(0.9)
#             else:
#                 sel.annotation.set_color("black")
#                 sel.annotation.get_bbox_patch().set_facecolor("white")
#                 sel.annotation.get_bbox_patch().set_edgecolor("black")
#                 sel.annotation.get_bbox_patch().set_alpha(0.9)

#             self.current_annotation = sel.annotation

#         cursor = mplcursors.cursor([b1, b2, b3, b4], hover=True)
#         cursor.connect("add", on_hover)

#         self.last_bars = list(b1) + list(b2) + list(b3) + list(b4)
#         self.canvas.mpl_connect("motion_notify_event", self.on_mouse_move)

#         total_a = sum(a_list)
#         total_o = sum(o_list)
#         total_d = sum(d_list)

#         ob_rate = (total_o / total_a * 100) if total_a else 0
#         disb_rate = (total_d / total_o * 100) if total_o else 0
#         unutilized_rate = 100 - ob_rate if total_a else 0

#         ob_raw = f"₱{total_o:,.2f} / ₱{total_a:,.2f}" if total_a else "N/A"
#         disb_raw = f"₱{total_d:,.2f} / ₱{total_o:,.2f}" if total_o else "N/A"
#         unutilized_raw = f"₱{total_a - total_o:,.2f} / ₱{total_a:,.2f}" if total_a else "N/A"

#         color = "gray"
#         if total_a:
#             if ob_rate < 80 or disb_rate < 80:
#                 color = "#cc0000" #darker red
#             elif ob_rate < 90 or disb_rate < 90:
#                 color = "orange"
#             else:
#                 color = "green"

#         rate_text = (
#             f"Obligation Rate: {ob_rate:.2f}% ({ob_raw})    |    "
#             f"Disbursement Rate: {disb_rate:.2f}% ({disb_raw})    |    "
#             f"Unutilized Rate: {unutilized_rate:.2f}% ({unutilized_raw})"
#         )

#         self.footer_text = rate_text
#         self.footer_color = color
#         self.rate_label.config(text=rate_text, fg=color)

#         self.figure.subplots_adjust(bottom=0.25 if self.orientation == "vertical" else 0.15)

#         self.canvas.draw()

#     def export_csv(self):
#         if not self.last_filtered_data:
#             messagebox.showinfo("Export", "No data to export.")
#             return
#         path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="UACS Breakdown.csv",filetypes=[["CSV Files", "*.csv"]])
#         if not path:
#             return
#         with open(path, "w", newline="", encoding="utf-8") as f:
#             writer = csv.writer(f)
#             writer.writerow(["UACS Code", "UACS Desc", "Allotment ID", "Allotment", "Obligation ID", "Obligation", "Disbursement ID", "Disbursement"])
#             writer.writerows(self.last_filtered_data)
#         messagebox.showinfo("Export", "CSV export successful.")

#     def export_image(self):
#         if not self.last_filtered_data:
#             messagebox.showinfo("Export", "No data to export.")
#             return

#         path = filedialog.asksaveasfilename(defaultextension=".png", initialfile="UACS Breakdown - Graphical Representation.png", filetypes=[["PNG Image", "*.png"]])
#         if not path:
#             return

#         # Add temporary header and footer as plain Text objects
#         temp_title = self.figure.text(
#             0.5, 0.98,
#             self.label_title.cget("text"),
#             ha="center",
#             fontsize=12,
#             color=self.fg
#         )

#         temp_footer = self.figure.text(
#             0.5, 0.01,
#             self.footer_text,
#             ha="center",
#             fontsize=9,
#             color=self.footer_color
#         )

#         # Save image
#         self.figure.savefig(path, bbox_inches="tight", dpi=300)

#         # Clean up
#         temp_title.remove()
#         temp_footer.remove()

#         self.canvas.draw()
#         messagebox.showinfo("Export", "Image export successful.")


# if __name__ == "__main__":
#     session.user_role = "Administrator"
#     session.user_office = "Finance Division"

#     root = tk.Tk()
#     root.title("UACS Breakdown")
#     root.geometry("1200x700")

#     try:
#         conn = get_connection()
#     except Exception as e:
#         messagebox.showerror("Connection Error", f"Failed to connect:\n{e}")
#         root.destroy()
#         exit()

#     app = UACSBreakdown(root, connection=conn, dark_mode=True)
#     app.pack(fill="both", expand=True)
#     root.mainloop()

