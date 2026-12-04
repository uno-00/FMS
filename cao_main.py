import tkinter as tk
from tkinter import messagebox
import pyodbc
from datetime import datetime
import customtkinter as ctk
import configparser
import os
import session
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from personnel_services_graph import personnel_services_section
from mooe_graph import mooe_section
from capital_outlay_graph import co_section
from allotment_obligations_data import show_allotment_obligations_popup
from messaging_section_data import build_messaging_section, build_notification_bell
from tkinter import ttk
import socket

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

    # Force TCP/IP network library to skip named pipes and IPv6 delays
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
#         "Connection Timeout=30;"
#     )

#     return pyodbc.connect(conn_str)


class CaoWindow(ctk.CTk):
    def __init__(self, user):
        super().__init__()

        self.user = user
        self.user_name = user.get("name", "Chief Administrative Officer")
        self.allotment_class_prefixes = {"All": "", "PS": "501", "MOOE": "502", "CO": "506"}
        self.db_connection = get_connection()
        self.ps_section_frame = None
        self.mooe_section_frame = None
        self.co_section_frame = None
        self.co_current_page = 0
        self.co_page_size = 6
        self.mooe_selected_funding_source = "All"  

        self.title("Chief Administrative Officer - Fund Monitoring System")
        self.geometry("1200x700")
        self.state("zoomed")
        self.configure(fg_color="#ecf0f1")

        self.build_ui()

    def build_ui(self):
        top_bar = ctk.CTkFrame(self, fg_color="#1c2a38", corner_radius=0, height=60)
        top_bar.pack(fill="x", side="top")

        ctk.CTkLabel(top_bar, text="Chief Administrative Officer", font=ctk.CTkFont(family="Calibri", size=20, weight="bold"), text_color="white").pack(side="left", padx=20, pady=12)
        ctk.CTkButton(top_bar, text="Logout", command=self.logout, fg_color="#e74c3c", hover_color="#c0392b", width=100, corner_radius=15).pack(side="right", padx=20, pady=12)
        build_notification_bell(self, top_bar, show_messages_page=lambda: self.show_section("Messaging"))
        self.build_layout()
        
    def build_layout(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)
        
        self.sidebar = ctk.CTkScrollableFrame(body, width=220, fg_color="#1c2a38", corner_radius=0)
        self.sidebar.pack(side="left", fill="y")

        self.content = ctk.CTkFrame(body, fg_color="transparent")
        self.content.pack(side="left", fill="both", expand=True, padx=20, pady=20)
        
        self.menu = [
                ("MAIN", [
                    ("Home", "🏠", "Home"),
                ]),
                ("MONITORING", [
                    # ("Earmark", "📑", "Earmark Table"),
                    ("Ps", "📑", "Personnel Services"),
                    ("Mooe", "📑", "MOOE"),
                    ("Co", "📑", "Capital Outlay"),
                    ("Allotment Table", "📊", "Fund Utilization"),
                    # ("Obligation", "📊", "Obligation Table"),
                    # ("Earmark", "📊", "Earmark Table"),
                    # ("Disbursement", "📊", "Disbursement Table"),
                    ("Messaging", "📑", "Messages"),
                ]),
            ]

        self.menu_buttons = {}
        for group, items in self.menu:
            ctk.CTkLabel(self.sidebar, text=group, font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="#95a5a6", anchor="w").pack(fill="x", padx=12, pady=(14, 4))
            for key, icon, text in items:
                btn = ctk.CTkButton(self.sidebar, text=f"{icon}  {text}", anchor="w", height=38, corner_radius=8, fg_color="transparent", hover_color="#3d566e", text_color="white", font=ctk.CTkFont(family="Segoe UI", size=13), command=lambda k=key: self.show_section(k))
                btn.pack(fill="x", padx=8, pady=2)
                self.menu_buttons[key] = btn

        self.show_section("Home")

    def show_section(self, key):
        for menu_key, menu_button in self.menu_buttons.items():
            if menu_key == key:
                menu_button.configure(fg_color="#27ae60")
            else:
                menu_button.configure(fg_color="transparent")

        for w in self.content.winfo_children():
            if w is self.ps_section_frame or w is self.mooe_section_frame or w is self.co_section_frame:
                w.pack_forget()
            else:
                w.destroy()
            
        if key == "Ps":
            if self.ps_section_frame is None:
                self.personnel_services_section(self.content)
            else:
                self.ps_section_frame.pack(fill="both", expand=True)
            return
        
        if key == "Mooe":
            if self.mooe_section_frame is None:
                self.maintenance_and_other_operating_expenses_section(self.content)
            else:
                self.mooe_section_frame.pack(fill="both", expand=True)
            return
        
        if key == "Co":
            if self.co_section_frame is None:
                self.capital_outlay_section(self.content)
            else:
                self.co_section_frame.pack(fill="both", expand=True)
            return
        
        options_menu = {
            "Home": self.home_section,
            "Ps": self.personnel_services_section,
            "Mooe": self.maintenance_and_other_operating_expenses_section,
            "Co":self.capital_outlay_section,
            "Allotment Table": self.allotment_section,
            #"Obligation": self.obligation_section,
            #"Earmark": self.earmark_section,
            #"Disbursement": self.disbursement_section,
            "Messaging": self.messaging_section,
        }
        builder = options_menu.get(key)
        if builder:
            builder(self.content)
        else:
            self._placeholder(self.content, key)

    def home_section(self, parent):
        ctk.CTkLabel(parent, text=f"Welcome, {self.user_name}!", font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"), text_color="#2c3e50").pack(pady=(30, 10))
        ctk.CTkLabel(parent, text="This is your dedicated CAO workspace.", font=ctk.CTkFont(family="Segoe UI", size=14), text_color="#7f8c8d").pack(pady=(0, 30))

    def allotment_section(self, parent):
        ctk.CTkLabel(parent, text="Allotment Overview", font=("Inter", 18, "bold"), text_color="black").pack(anchor="w", pady=(0, 10))

        panel_card = ctk.CTkFrame(parent, fg_color="white", corner_radius=12, border_width=1, border_color="#dfe6e9")
        panel_card.pack(fill="both", expand=True)
        ctk.CTkLabel(panel_card, text="Allotment Breakdown", font=("Inter", 18, "bold"), text_color="black").pack(anchor="w", padx=16, pady=(12, 6))

        panel_body = ctk.CTkFrame(panel_card, fg_color="transparent")
        panel_body.pack(fill="both", expand=True, padx=8, pady=(0, 10))

        self.build_allotment_breakdown(panel_body)

    def refresh_allotment_class(self, class_name):
        self.allotment_data = self.get_allotment_breakdown_data(class_name)
        self.update_allotment_total()
        self.refresh_allotment_breakdown()
        
    def build_allotment_breakdown(self, parent):
        self.allotment_data = self.get_allotment_breakdown_data("All")
        self.allotment_row_info = {} 
        self.allotment_expanded = set()      
        self.allotment_collapsed_during_search = set()

        filter_row = ctk.CTkFrame(parent, fg_color="transparent")
        filter_row.pack(fill="x", padx=8, pady=(0, 4))

        self.allotment_class_filter = ctk.CTkSegmentedButton(filter_row, values=["All", "PS", "MOOE", "CO"], command=self.refresh_allotment_class)
        self.allotment_class_filter.set("All")
        self.allotment_class_filter.pack(side="left")

        self.allotment_total_label = ctk.CTkLabel(filter_row, text="", font=("Calibri", 15, "bold"), text_color="#27ae60")
        self.allotment_total_label.pack(side="right")

        self.allotment_search_entry = ctk.CTkEntry(parent, placeholder_text="Search Division, Project Description or UACS Code....", text_color="black")
        self.allotment_search_entry.pack(fill="x", padx=8, pady=(0, 6))
        self.allotment_search_entry.bind("<KeyRelease>", lambda key_event: self.refresh_allotment_breakdown())

        style = ttk.Style()
        style.theme_use("default")
        style.configure("allotment_breakdown.Treeview", font=("Calibri", 13), rowheight=32, background="white", fieldbackground="white", foreground="black")
        style.configure("allotment_breakdown.Treeview.Heading", background="#004A77", foreground="white", font=("Calibri", 14, "bold"), padding=(0, 5))
        style.map("allotment_breakdown.Treeview", background=[("selected", "#27ae60")], foreground=[("selected", "white")])
        style.map("allotment_breakdown.Treeview.Heading", background=[("active", "#005C99")])
        style.layout("allotment_breakdown.Treeview.Item", [
            ("Treeitem.padding", {"sticky": "nswe", "children": [
                ("Treeitem.image", {"side": "left", "sticky": ""}),
                ("Treeitem.text", {"side": "left", "sticky": ""}),
            ]})
        ])

        table_frame = tk.Frame(parent, bg="white")
        table_frame.pack(fill="both", expand=True, padx=8, pady=(0, 4))

        columns = ("project_description", "amount")
        self.allotment_tree = ttk.Treeview(table_frame, columns=columns, show="tree headings", style="allotment_breakdown.Treeview", selectmode="browse")
        tree_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.allotment_tree.yview)
        self.allotment_tree.configure(yscrollcommand=tree_scrollbar.set)

        self.allotment_tree.heading("#0", text="Division / UACS Code", anchor="w")
        self.allotment_tree.heading("project_description", text="Project Description", anchor="w")
        self.allotment_tree.heading("amount", text="Amount", anchor="center")
        self.allotment_tree.column("#0", width=260, minwidth=200, anchor="w", stretch=False)
        self.allotment_tree.column("project_description", width=400, minwidth=200, anchor="w", stretch=True)
        self.allotment_tree.column("amount", width=260, minwidth=200, anchor="center", stretch=False)

        self.allotment_tree.tag_configure("division_row", background="#dfe6e9", font=("Calibri", 13))
        self.allotment_tree.tag_configure("evenrow", background="#f0f4fc")
        self.allotment_tree.tag_configure("oddrow", background="#ffffff")

        self.allotment_tree.pack(side="left", fill="both", expand=True)
        tree_scrollbar.pack(side="right", fill="y")

        self.allotment_tree.bind("<Button-1>", self.on_allotment_row_click)
        self.allotment_tree.bind("<Double-1>", self.on_allotment_row_double_click)

        self.allotment_tooltip_window = None
        self.allotment_tooltip_row = None
        self.allotment_tree.bind("<Motion>", self.on_allotment_row_hover)
        self.allotment_tree.bind("<Leave>", self.hide_allotment_tooltip)

        self.refresh_allotment_breakdown()
        self.update_allotment_total()
        
        
    def refresh_allotment_breakdown(self):
        self.hide_allotment_tooltip()
        self.allotment_tree.delete(*self.allotment_tree.get_children())
        self.allotment_row_info = {}

        search_text = self.allotment_search_entry.get().strip().lower()

        divisions = {}
        for project_name, division_office, uacs_code, amount in self.allotment_data:
            divisions.setdefault(division_office, []).append((project_name, uacs_code, amount))

        sorted_divisions = sorted(divisions.items(), key=lambda item: sum(entry[2] for entry in item[1]), reverse=True)

        for division_office, allotments in sorted_divisions:
            division_matches = search_text in division_office.lower()

            if search_text and not division_matches:
                visible_allotments = [
                    entry for entry in allotments
                    if search_text in entry[0].lower() or search_text in entry[1].lower()
                ]
            else:
                visible_allotments = allotments

            if not visible_allotments:
                continue

            division_total = sum(entry[2] for entry in allotments)

            is_open = division_office in self.allotment_expanded
            if search_text and division_office not in self.allotment_collapsed_during_search:
                is_open = True
            arrow = "▼" if is_open else "▶"

            division_iid = self.allotment_tree.insert(
                "", "end",
                text=f"{arrow}  {division_office}",
                values=("", f"₱{division_total:,.2f}"),
                tags=("division_row",),
                open=is_open
            )
            self.allotment_row_info[division_iid] = ("division", division_office)

            for row_number, (project_name, uacs_code, amount) in enumerate(visible_allotments):
                row_tag = "evenrow" if row_number % 2 == 0 else "oddrow"
                child_iid = self.allotment_tree.insert(
                    division_iid, "end",
                    text=f"        {uacs_code}",
                    values=(project_name, f"₱{amount:,.2f}"),
                    tags=(row_tag,)
                )
                self.allotment_row_info[child_iid] = ("allotment", division_office, project_name, uacs_code)
                
    def on_allotment_row_click(self, click_event):
        selected_row = self.allotment_tree.identify_row(click_event.y)
        if not selected_row:
            return
        row_info = self.allotment_row_info.get(selected_row)
        if not row_info or row_info[0] != "division":
            return

        division_office = row_info[1]
        search_text = self.allotment_search_entry.get().strip()
        is_open = self.allotment_tree.item(selected_row, "open")

        if is_open:
            self.allotment_expanded.discard(division_office)
            if search_text:
                self.allotment_collapsed_during_search.add(division_office)
        else:
            self.allotment_expanded.add(division_office)
            self.allotment_collapsed_during_search.discard(division_office)

        self.refresh_allotment_breakdown()
        return "break"
    
    def on_allotment_row_hover(self, motion_event):
        hovered_row = self.allotment_tree.identify_row(motion_event.y)
        hovered_column = self.allotment_tree.identify_column(motion_event.x)

        if not hovered_row or hovered_column != "#1":
            self.hide_allotment_tooltip()
            return

        row_info = self.allotment_row_info.get(hovered_row)
        if not row_info or row_info[0] != "allotment":
            self.hide_allotment_tooltip()
            return

        if hovered_row == self.allotment_tooltip_row:
            return

        self.hide_allotment_tooltip()
        full_project_name = row_info[2]

        self.allotment_tooltip_window = tk.Toplevel(self)
        self.allotment_tooltip_window.wm_overrideredirect(True)
        self.allotment_tooltip_window.wm_geometry(f"+{motion_event.x_root + 15}+{motion_event.y_root + 15}")
        tk.Label(
            self.allotment_tooltip_window, text=full_project_name, justify="left",
            background="white", foreground="#2c3e50", relief="solid", borderwidth=1,
            font=("Calibri", 12), wraplength=500, padx=8, pady=6
        ).pack()
        self.allotment_tooltip_row = hovered_row

    def hide_allotment_tooltip(self, event=None):
        if self.allotment_tooltip_window is not None:
            self.allotment_tooltip_window.destroy()
            self.allotment_tooltip_window = None
        self.allotment_tooltip_row = None

    def on_allotment_row_double_click(self, click_event):
        selected_row = self.allotment_tree.identify_row(click_event.y)
        if not selected_row:
            return
        row_info = self.allotment_row_info.get(selected_row)
        if not row_info or row_info[0] != "allotment":
            return  

        _, division_office, project_name, uacs_code = row_info
        self.show_allotment_obligations_popup(project_name, uacs_code, division_office)

    def update_allotment_total(self):
        grand_total = 0
        for project_name, division_office, uacs_code, amount in self.allotment_data:
            grand_total += amount
        self.allotment_total_label.configure(text=f"Grand Total: ₱{grand_total:,.2f}")
    
    def show_allotment_obligations_popup(self, project_name, uacs_code, division_office=None):
        show_allotment_obligations_popup(self, project_name, uacs_code, division_office)
    
        
    def get_funding_source_options(self):
        try:
            cursor = self.db_connection.cursor()
            cursor.execute("SELECT DISTINCT funding_source FROM dbo.allotments WHERE funding_source IS NOT NULL ORDER BY funding_source")
            funding_sources = ["All"]
            for row in cursor.fetchall():
                funding_sources.append(row[0])
            cursor.close()
            return funding_sources
        except Exception as error:
            print("funding source options error", error)
            return ["All"]

    def get_allotment_data(self, class_name, funding_source=None):
        try:
            class_prefix = self.allotment_class_prefixes[class_name]

            query = """
                SELECT project_description, uacs_code, SUM(allotment_amount)
                FROM dbo.allotments
                WHERE date_created >= ? AND date_created < ?
            """
            current_year = datetime.now().year
            year_start_date = datetime(current_year, 1, 1)
            next_year_start_date = datetime(current_year + 1, 1, 1)
            query_parameters = [year_start_date, next_year_start_date]
            
            if class_prefix:
                query += " AND uacs_code LIKE ?"    
                query_parameters.append(class_prefix + "%")
            if funding_source and funding_source != "All":
                query += " AND funding_source =?"
                query_parameters.append(funding_source)
            query += """
                GROUP BY project_description, uacs_code
                ORDER BY SUM(allotment_amount) DESC
            """

            cursor = self.db_connection.cursor()
            try:
                cursor.execute(query, query_parameters)
                database_rows = cursor.fetchall()
            finally:
                cursor.close()

            allotment_data = []
            for database_row in database_rows:
                project_name = database_row[0]
                if not project_name:
                    project_name = "N/A"
                uacs_code = database_row[1]
                if not uacs_code:
                    uacs_code = "N/A"
                total_amount = float(database_row[2] or 0)
                allotment_data.append((project_name, uacs_code, total_amount))

            return allotment_data
            
            
        except Exception as error:
            print("Allotment graph data error:", error)
            return []
        
    def get_allotment_breakdown_data(self, class_name, funding_source=None):
        try:
            class_prefix = self.allotment_class_prefixes[class_name]

            query = """
                SELECT project_description, division_office, uacs_code, SUM(allotment_amount)
                FROM dbo.allotments
                WHERE date_created >= ? AND date_created < ?
            """
            current_year = datetime.now().year
            year_start_date = datetime(current_year, 1, 1)
            next_year_start_date = datetime(current_year + 1, 1, 1)
            query_parameters = [year_start_date, next_year_start_date]

            if class_prefix:
                query += " AND uacs_code LIKE ?"
                query_parameters.append(class_prefix + "%")
            if funding_source and funding_source != "All":
                query += " AND funding_source = ?"
                query_parameters.append(funding_source)

            query += """
                GROUP BY project_description, division_office, uacs_code
                ORDER BY SUM(allotment_amount) DESC
            """

            cursor = self.db_connection.cursor()
            try:
                cursor.execute(query, query_parameters)
                database_rows = cursor.fetchall()
            finally:
                cursor.close()

            breakdown_data = []
            for database_row in database_rows:
                project_name = database_row[0] or "N/A"
                division_office = database_row[1] or "N/A"
                uacs_code = database_row[2] or "N/A"
                total_amount = float(database_row[3] or 0)
                breakdown_data.append((project_name, division_office, uacs_code, total_amount))

            return breakdown_data

        except Exception as error:
            print("Allotment breakdown data error:", error)
            return []


    def _short_money(self, amount):
        if amount >= 1_000_000:
            return f"₱{amount / 1_000_000:,.2f}M"
        if amount >= 1_000:
            return f"₱{amount / 1_000:,.1f}K"
        return f"₱{amount:,.2f}"
    
    def draw_capital_outlay_graph(self, graph_canvas, capital_outlay_data):
        graph_canvas.delete("bar")
        graph_canvas.delete("tooltip")
        canvas_width = graph_canvas.winfo_width()
        canvas_height = graph_canvas.winfo_height()
        if canvas_width < 100 or canvas_height < 100:
            return

        self.co_bar_boxes = []

        if not capital_outlay_data:
            graph_canvas.create_text(canvas_width / 2, canvas_height / 2, text="", fill="#7f8c8d", font=("Segoe UI", 11), tags="bar")
            graph_canvas.configure(scrollregion=(0, 0, canvas_width, canvas_height))
            return

        padding_left = 10
        padding_top = 25
        padding_bottom = 75

        item_count = len(capital_outlay_data)
        available_width = canvas_width - (padding_left * 2)
        even_column_width = available_width / item_count
        if even_column_width > 70:
            column_width = even_column_width
        else:
            column_width = 70

        plot_height = max(canvas_height - padding_top - padding_bottom, 20)
        baseline_y = padding_top + plot_height
        all_capital_outlay_data = getattr(self, "capital_outlay_data", None)
        if not all_capital_outlay_data:
            all_capital_outlay_data = capital_outlay_data
        max_amount = max(entry[3] for entry in all_capital_outlay_data) or 1
        total_columns_width = item_count * column_width

        highest_obligated_percentage = 0
        for entry in all_capital_outlay_data:
            if entry[3]:
                entry_obligated_percentage = entry[4] / entry[3]
            else:
                entry_obligated_percentage = 0
            if entry_obligated_percentage > highest_obligated_percentage:
                highest_obligated_percentage = entry_obligated_percentage
        if highest_obligated_percentage <= 0:
            highest_obligated_percentage = 1

        graph_canvas.create_line(padding_left, baseline_y, padding_left + total_columns_width, baseline_y, fill="#dfe6e9", tags="bar")

        for column_index, (project_name, division, uacs_code, allotment_amount, obligated_amount, remaining_amount, disbursed_amount) in enumerate(capital_outlay_data):
            column_left_x = padding_left + column_index * column_width
            column_center_x = column_left_x + column_width / 2
            maximum_bar_height = plot_height * 0.85
            minimum_bar_height = min(150, maximum_bar_height)
            if allotment_amount:
                bar_height_percentage = obligated_amount / allotment_amount
            else:
                bar_height_percentage = 0
            relative_percentage = bar_height_percentage / highest_obligated_percentage
            if relative_percentage > 1:
                relative_percentage = 1
            bar_height = minimum_bar_height + (maximum_bar_height - minimum_bar_height) * relative_percentage

            display_name = project_name
            if len(project_name) > 30:
                display_name = project_name[:29] + "…"

            bar_padding = column_width * 0.15
            bar_left = column_left_x + bar_padding
            bar_top = baseline_y - bar_height
            bar_right = column_left_x + column_width - bar_padding
            bar_bottom = baseline_y

            graph_canvas.create_rectangle(bar_left, bar_top, bar_right, bar_bottom, fill="#0D47A1", outline="", tags="bar")
            graph_canvas.create_text(column_center_x, bar_top - 10, text=self._short_money(allotment_amount), fill="black", font=("Calibri", 13, "bold"), tags="bar")

            obligated_percent = (obligated_amount / allotment_amount * 100) if allotment_amount else 0
            disbursed_percent = (disbursed_amount / allotment_amount * 100) if allotment_amount else 0
            undisbursed_amount = max(obligated_amount - disbursed_amount, 0)
            undisbursed_percent = (undisbursed_amount / allotment_amount * 100) if allotment_amount else 0
            percent_text = (
                f"Obligation Issued:\n{obligated_percent:.1f}%\n\n"
                f"Disbursed:\n{disbursed_percent:.1f}%\n\n"
                f"Undisbursed:\n{undisbursed_percent:.1f}%"
            )
            graph_canvas.create_text(column_center_x, bar_top + 8, text=percent_text, anchor="n",
                                    width=bar_right - bar_left - 4, justify="center",
                                    fill="white", font=("Calibri", 9, "bold"), tags="bar")

            label_text = f"{uacs_code}\n{display_name}"
            graph_canvas.create_text(column_center_x, baseline_y + 8, text=label_text, anchor="n", width=column_width - 6, fill="black", font=("Calibri", 9, "bold"), tags="bar")

            self.co_bar_boxes.append((bar_left, bar_top, bar_right, bar_bottom, project_name, division, uacs_code, allotment_amount, obligated_amount, remaining_amount, disbursed_amount))

        scroll_width = max(canvas_width, padding_left * 2 + total_columns_width)
        graph_canvas.configure(scrollregion=(0, 0, scroll_width, canvas_height))

    def on_capital_outlay_hover(self, graph_canvas, motion_event):
        canvas_x = graph_canvas.canvasx(motion_event.x)
        canvas_y = graph_canvas.canvasy(motion_event.y)

        hovered_bar = None
        for bar_left, bar_top, bar_right, bar_bottom, project_name, division, uacs_code, allotment_amount, obligated_amount, remaining_amount, disbursed_amount in getattr(self, "co_bar_boxes", []):
            if bar_left <= canvas_x <= bar_right and bar_top <= canvas_y <= bar_bottom:
                hovered_bar = (division, allotment_amount, obligated_amount, remaining_amount, disbursed_amount)
                break

        graph_canvas.delete("tooltip")

        if hovered_bar:
            division, allotment_amount, obligated_amount, remaining_amount, disbursed_amount = hovered_bar
            undisbursed_amount = max(obligated_amount - disbursed_amount, 0)
            tooltip_text = (
                f"Division: {division}\n"
                # f"Allotment: ₱{allotment_amount:,.2f}\n"
                f"Obligation Issued: ₱{obligated_amount:,.2f}\n"
                f"Disbursed: ₱{disbursed_amount:,.2f}\n"
                f"Undisbursed: ₱{undisbursed_amount:,.2f}\n"
                f"Unissued Obligation: ₱{remaining_amount:,.2f}\n"
            )
            tooltip_x = canvas_x + 15
            tooltip_y = canvas_y + 15

            text_item = graph_canvas.create_text(tooltip_x, tooltip_y, text=tooltip_text, anchor="nw", fill="#2c3e50", font=("Calibri", 11), tags="tooltip")
            text_bounds = graph_canvas.bbox(text_item)

            if text_bounds:
                tooltip_edge_padding = 10
                visible_right_edge = graph_canvas.canvasx(graph_canvas.winfo_width())
                visible_bottom_edge = graph_canvas.canvasy(graph_canvas.winfo_height())

                if text_bounds[2] + tooltip_edge_padding > visible_right_edge:
                    shift_left_amount = text_bounds[2] - (canvas_x - 15)
                    graph_canvas.move(text_item, -shift_left_amount, 0)
                    
                text_bounds = graph_canvas.bbox(text_item)
                if text_bounds[3] + tooltip_edge_padding > visible_bottom_edge:
                    shift_up_amount = text_bounds[3] + tooltip_edge_padding - visible_bottom_edge
                    graph_canvas.move(text_item, 0, -shift_up_amount)

                text_bounds = graph_canvas.bbox(text_item)

                padding = 10
                background_box = graph_canvas.create_rectangle(
                    text_bounds[0] - padding, text_bounds[1] - padding,
                    text_bounds[2] + padding, text_bounds[3] + padding,
                    fill="white", outline="#2c3e50", tags="tooltip"
                )
                graph_canvas.tag_raise(text_item, background_box)

    def hide_capital_outlay_tooltip(self, graph_canvas):
        graph_canvas.delete("tooltip")
        
    def messaging_section(self, parent):
        build_messaging_section(self, parent)
        
    def get_obligation_data(self, class_name, funding_source=None):
        try: 
            uacs_prefix = self.allotment_class_prefixes[class_name]
            
            query = """ SELECT SUM(obligations.amount) AS total_obligated FROM dbo.obligations JOIN dbo.allotments on obligations.allotment_id = allotments.id WHERE YEAR(obligations.date_created) = YEAR(GETDATE())"""
            params = []
            
            if uacs_prefix:
                query += " AND allotments.uacs_code LIKE ?"
                params.append(uacs_prefix + "%")
            
            if funding_source and funding_source != "All":
                query +=  " AND allotments.funding_source = ? "
                params.append(funding_source)
            
                
            cursor = self.db_connection.cursor()
            cursor.execute(query, params)
            
            row = cursor.fetchone()
            if row[0]:
                total_obligated = float(row[0])
            else:
                total_obligated = 0.0
                
            cursor.close()
            return total_obligated
    
        except Exception as error:
            print("oblgiation date error", error)
            return 0.0
    
    def get_disbursement_data(self, class_name, funding_source=None):
        try:
            uacs_prefix = self.allotment_class_prefixes[class_name]

            query = """
                SELECT SUM(disbursements.amount)
                FROM dbo.disbursements
                JOIN dbo.obligations ON disbursements.obligation_id = obligations.id
                JOIN dbo.allotments ON obligations.allotment_id = allotments.id
                WHERE YEAR(obligations.date_created) = YEAR(GETDATE())
            """
            query_parameters = []
            if uacs_prefix:
                query += " AND allotments.uacs_code LIKE ?"
                query_parameters.append(uacs_prefix + "%")
            if funding_source and funding_source != "All":
                query += " AND allotments.funding_source = ?"
                query_parameters.append(funding_source)

            cursor = self.db_connection.cursor()
            cursor.execute(query, query_parameters)
            row = cursor.fetchone()
            total_disbursed = float(row[0]) if row[0] else 0.0
            cursor.close()

            return total_disbursed

        except Exception as error:
            print("disbursement data error", error)
            return 0.0
            
    def get_earmark_ongoing_data(self, class_name, funding_source=None):
        try:
            uacs_prefix = self.allotment_class_prefixes[class_name]

            query = """
                SELECT ISNULL(SUM(earmarks.amount - ISNULL(obligation_totals.total_obligated_for_earmark, 0)), 0)
                FROM dbo.earmarks
                JOIN dbo.allotments on earmarks.allotment_id = allotments.id
                OUTER APPLY (
                    SELECT SUM(obligations.amount) AS total_obligated_for_earmark
                    FROM dbo.obligations
                    WHERE obligations.allotment_id = earmarks.allotment_id AND obligations.en_no = earmarks.earmark_no
                ) obligation_totals
                WHERE earmarks.status = 'On-going'
                AND YEAR(allotments.date_created) = YEAR(GETDATE())
            """
            params = []

            if uacs_prefix:
                query += " AND allotments.uacs_code LIKE ?"
                params.append(uacs_prefix + "%")
                
            if funding_source and funding_source != "All":
                query += " AND allotments.funding_source = ?"
                params.append(funding_source)

            cursor = self.db_connection.cursor()
            cursor.execute(query, params)

            row = cursor.fetchone()
            if row[0]:
                total_earmark_ongoing = float(row[0])
            else:
                total_earmark_ongoing = 0.0

            cursor.close()
            return total_earmark_ongoing

        except Exception as error:
            print("earmark ongoing data error", error)
            return 0.0
    
    def get_gaa_years(self):
        try:
            cursor = self.db_connection.cursor()
            try:
                cursor.execute("""
                    SELECT DISTINCT YEAR(date_created)
                    FROM dbo.allotments
                    WHERE date_created IS NOT NULL
                    AND uacs_code LIKE ?
                    ORDER BY YEAR(date_created) DESC
                """, ["506%"])

                years = []
                for database_row in cursor.fetchall():
                    years.append(database_row[0])
                return years
            finally:
                cursor.close()
        except Exception as error:
            print("gaa years error", error)
            return []
    
    # def get_capital_outlay_data(self, gaa_year=None):
    #     try:
    #         year_filter = ""
    #         year_parameters = []
    #         if gaa_year is not None:
    #             year_filter = " AND YEAR(allotments.date_created) = ?"
    #             year_parameters.append(int(gaa_year))

    #         allotment_query = """
    #             SELECT project_description, division_office, uacs_code, SUM(allotment_amount)
    #             FROM dbo.allotments
    #             WHERE uacs_code LIKE ?
    #         """ + year_filter + """
    #             GROUP BY project_description, division_office, uacs_code
    #         """
    #         cursor = self.db_connection.cursor()
    #         cursor.execute(allotment_query, ["506%"] + year_parameters)

    #         allotment_totals = {}
    #         project_order = []
    #         for database_row in cursor.fetchall():
    #             project_name = database_row[0] or "N/A"
    #             division = database_row[1] or "N/A"
    #             uacs_code = database_row[2] or "N/A"
    #             allotment_amount = float(database_row[3] or 0)
    #             project_key = (project_name, division, uacs_code)
    #             allotment_totals[project_key] = allotment_amount
    #             project_order.append(project_key)
    #         cursor.close()

    #         obligation_query = """
    #             SELECT allotments.project_description, allotments.division_office, allotments.uacs_code, SUM(obligations.amount)
    #             FROM dbo.obligations
    #             JOIN dbo.allotments ON obligations.allotment_id = allotments.id
    #             WHERE allotments.uacs_code LIKE ?
    #         """ + year_filter + """
    #             GROUP BY allotments.project_description, allotments.division_office, allotments.uacs_code
    #         """
    #         cursor = self.db_connection.cursor()
    #         cursor.execute(obligation_query, ["506%"] + year_parameters)

    #         obligation_totals = {}
    #         for database_row in cursor.fetchall():
    #             project_name = database_row[0] or "N/A"
    #             division = database_row[1] or "N/A"
    #             uacs_code = database_row[2] or "N/A"
    #             obligation_totals[(project_name, division, uacs_code)] = float(database_row[3] or 0)
    #         cursor.close()

    #         disbursement_query = """
    #             SELECT allotments.project_description, allotments.division_office, allotments.uacs_code, SUM(disbursements.amount)
    #             FROM dbo.disbursements
    #             JOIN dbo.obligations ON disbursements.obligation_id = obligations.id
    #             JOIN dbo.allotments ON obligations.allotment_id = allotments.id
    #             WHERE allotments.uacs_code LIKE ?
    #         """ + year_filter + """
    #             GROUP BY allotments.project_description, allotments.division_office, allotments.uacs_code
    #         """
    #         cursor = self.db_connection.cursor()
    #         cursor.execute(disbursement_query, ["506%"] + year_parameters)

    #         disbursement_totals = {}
    #         for database_row in cursor.fetchall():
    #             project_name = database_row[0] or "N/A"
    #             division = database_row[1] or "N/A"
    #             uacs_code = database_row[2] or "N/A"
    #             disbursement_totals[(project_name, division, uacs_code)] = float(database_row[3] or 0)
    #         cursor.close()

    #         capital_outlay_data = []
    #         for project_key in project_order:
    #             project_name, division, uacs_code = project_key
    #             allotment_amount = allotment_totals[project_key]
    #             obligated_amount = obligation_totals.get(project_key, 0.0)
    #             disbursed_amount = disbursement_totals.get(project_key, 0.0)
    #             remaining_amount = allotment_amount - obligated_amount
    #             capital_outlay_data.append((project_name, division, uacs_code, allotment_amount, obligated_amount, remaining_amount, disbursed_amount))

    #         capital_outlay_data.sort(key=lambda entry: entry[3], reverse=True)
    #         return capital_outlay_data

    #     except Exception as error:
    #         print("capital outlay data error", error)
    #         return []
    
    def get_capital_outlay_data(self, gaa_year=None):
        try:
            year_filter = ""
            year_parameters = []
            if gaa_year is not None:
                year_filter = " AND YEAR(allotments.date_created) = ?"
                year_parameters.append(int(gaa_year))

            combined_query = f"""
                SELECT 'allotment' AS source,
                    allotments.project_description, allotments.division_office, allotments.uacs_code,
                    SUM(allotments.allotment_amount) AS total
                FROM dbo.allotments
                WHERE allotments.uacs_code LIKE ? {year_filter}
                GROUP BY allotments.project_description, allotments.division_office, allotments.uacs_code

                UNION ALL

                SELECT 'obligation',
                    allotments.project_description, allotments.division_office, allotments.uacs_code,
                    SUM(obligations.amount)
                FROM dbo.obligations
                JOIN dbo.allotments ON obligations.allotment_id = allotments.id
                WHERE allotments.uacs_code LIKE ? {year_filter}
                GROUP BY allotments.project_description, allotments.division_office, allotments.uacs_code

                UNION ALL

                SELECT 'disbursement',
                    allotments.project_description, allotments.division_office, allotments.uacs_code,
                    SUM(disbursements.amount)
                FROM dbo.disbursements
                JOIN dbo.obligations ON disbursements.obligation_id = obligations.id
                JOIN dbo.allotments ON obligations.allotment_id = allotments.id
                WHERE allotments.uacs_code LIKE ? {year_filter}
                GROUP BY allotments.project_description, allotments.division_office, allotments.uacs_code
            """

            # one set of parameters per SELECT
            parameters = (["506%"] + year_parameters) * 3

            cursor = self.db_connection.cursor()
            cursor.execute(combined_query, parameters)
            rows = cursor.fetchall()
            cursor.close()

            totals = {"allotment": {}, "obligation": {}, "disbursement": {}}
            project_order = []
            for source, project_name, division, uacs_code, amount in rows:
                key = (project_name or "N/A", division or "N/A", uacs_code or "N/A")
                totals[source][key] = float(amount or 0)
                if source == "allotment":
                    project_order.append(key)

            capital_outlay_data = []
            for key in project_order:
                allotment_amount = totals["allotment"][key]
                obligated_amount = totals["obligation"].get(key, 0.0)
                disbursed_amount = totals["disbursement"].get(key, 0.0)
                remaining_amount = allotment_amount - obligated_amount
                capital_outlay_data.append(
                    (*key, allotment_amount, obligated_amount, remaining_amount, disbursed_amount)
                )

            def get_obligated_percent_sort_key(entry):
                allotment_amount = entry[3]
                obligated_amount = entry[4]
                if allotment_amount:
                    obligated_percent_value = obligated_amount / allotment_amount
                else:
                    obligated_percent_value = 0
                return (obligated_percent_value, allotment_amount)

            capital_outlay_data.sort(key=get_obligated_percent_sort_key, reverse=True)
            return capital_outlay_data

        except Exception as error:
            print("capital outlay data error", error)
            return []
    
            
    def personnel_services_section(self, parent):
        personnel_services_section(self, parent)
        
    def on_mooe_funding_source_selected(self, selected_funding_source):
        self.mooe_selected_funding_source = selected_funding_source
        self.mooe_section_frame.destroy()
        self.mooe_section_frame = None
        self.maintenance_and_other_operating_expenses_section(self.content)
        
    def maintenance_and_other_operating_expenses_section(self, parent):
        mooe_section(self, parent)
        
        
    def capital_outlay_section(self, parent):
        co_section(self, parent)


    def get_capital_outlay_page(self):
        page_start = self.co_current_page * self.co_page_size
        page_end = page_start + self.co_page_size
        return self.capital_outlay_data[page_start:page_end]

    def update_co_page_label(self):
        total_records = len(self.capital_outlay_data)
        total_pages = max(1, (total_records + self.co_page_size - 1) // self.co_page_size)
        self.co_page_label.configure(text=f"Page {self.co_current_page + 1} of {total_pages}  ({total_records} projects)")

    def co_previous_page(self):
        if self.co_current_page > 0:
            self.co_current_page -= 1
            self.co_canvas.xview_moveto(0)
            self.draw_capital_outlay_graph(self.co_canvas, self.get_capital_outlay_page())
            self.update_co_page_label()

    def co_next_page(self):
        total_pages = max(1, (len(self.capital_outlay_data) + self.co_page_size - 1) // self.co_page_size)
        if self.co_current_page < total_pages - 1:
            self.co_current_page += 1
            self.co_canvas.xview_moveto(0)
            self.draw_capital_outlay_graph(self.co_canvas, self.get_capital_outlay_page())
            self.update_co_page_label()    
        
    def _placeholder(self, parent, title):
        ctk.CTkLabel(parent, text=title, font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"), text_color="#050505").pack(anchor="w", pady=(0, 4))
        #ctk.CTkLabel(parent, text=note, font=ctk.CTkFont(family="Segoe UI", size=12), text_color="#7f8c8d").pack(anchor="w")

    def show_test_message(self):
        messagebox.showinfo("CAO Module", "This is CAO Module")

    def logout(self):
        self.db_connection.close()
        self.destroy()


if __name__ == "__main__":
    fake_user = {"name": "Juan Dela Cruz"}
    app = CaoWindow(fake_user)
    app.mainloop() 