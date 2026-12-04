import tkinter as tk
import os
import configparser
import pyodbc
import session
# from EarmarkForm import EarmarkForm
# from EarmarkObligationLinkForm import EarmarkObligationLinkForm
# from ObligationForm import ObligationForm
# from SummaryMemo import SummaryMemo
# from ComparisonForm import ComparisonForm
# from BFARForm import BFARForm
import customtkinter as ctk
import socket


class BudgetForm(tk.Frame):
    def __init__(self, parent, connection, dark_mode=False):
        super().__init__(parent)
        self.connection = connection
        self.dark_mode = dark_mode
        self.active_view = None  # track current view
        self.view_cache = {}

        
        # Theme colors
        self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
        self.fg = "white" if dark_mode else "black"
        self.entry_bg = "#34495e" if dark_mode else "white"
        self.entry_fg = "#ecf0f1" if dark_mode else "black"
        self.sidebar_bg = "#1e272e" if dark_mode else "#dcdcdc"
        self.sidebar_btn_bg = "#34495e" if dark_mode else "#e0e0e0"
        self.sidebar_btn_fg = "white" if dark_mode else "black"
        self.active_btn_bg = "#1abc9c" if dark_mode else "#b0e0e6"
        self.active_btn_fg = "white" if dark_mode else "black"

        self.config(bg=self.bg)
        self.active_button = None
        self.buttons = []
        self.sidebar_visible = True
        self.create_layout()
        self.show_main_view()

    def create_layout(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Sidebar (left)
        self.sidebar = tk.Frame(self, bg=self.sidebar_bg, width=200)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)

        # Sidebar content
        self.logo = tk.Label(
            self.sidebar, text="💼 Menu",
            font=("Segoe UI", 14, "bold"),
            bg=self.sidebar_bg, fg=self.sidebar_btn_fg, pady=20
        )
        self.logo.pack()

        #
        self.main_container = tk.Frame(self, bg=self.bg)
        self.main_container.grid(row=0, column=1, sticky="nsew")
        self.main_container.grid_rowconfigure(1, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        #
        self.header = tk.Frame(self.main_container, bg=self.sidebar_bg, height=50)
        self.header.grid(row=0, column=0, sticky="ew")

        self.toggle_btn = tk.Button(
            self.header,
            text="⫶",
            font=("Segoe UI", 12),
            width=2,
            height=1,
            bg=self.sidebar_btn_bg,
            fg=self.sidebar_btn_fg,
            bd=0,
            relief="flat",
            command=self.toggle_sidebar,
            activebackground=self.active_btn_bg,
            activeforeground=self.active_btn_fg
        )
        self.toggle_btn.pack(side="left", padx=10, pady=10)

        self.header_label = tk.Label(
            self.header, text="Welcome",
            font=("Segoe UI", 13, "bold"),
            bg=self.sidebar_bg,
            fg=self.sidebar_btn_fg,
            anchor="w", padx=20
        )
        self.header_label.pack(side="left", fill="y")

        # Sidebar options
        options = [
            ("📘 Budget Utilization", self.show_budget_utilization),
            ("📄 Available Fund", self.show_pr_en),
            ("📝 Earmarked PRs Monitoring", self.show_en_ors),
            ("📊 Comparison Forms", self.show_comparison),
            ("📝 BFAR Reporting", self.show_budget_far1),            
            ("📝 Summary Report and Memo", self.show_reports),
            ("◔ Budget Utilization Rate", self.show_utilization_rate)
        ]

        for text, command in options:
            btn_frame = tk.Frame(self.sidebar, bg=self.sidebar_bg, width=500)
            btn_frame.pack(fill="x", pady=2, padx=10)

            # btn = tk.Label(btn_frame, text=text, anchor="w", padx=12, pady=6, bg=self.sidebar_btn_bg, fg=self.sidebar_btn_fg, font=("Segoe UI", 9), relief="groove", bd=1, highlightthickness=1, highlightbackground="#555" if self.dark_mode else "#ccc", cursor="hand2")
            # btn.pack(fill="x")

            # # Store in list for active-button styling
            # self.buttons.append(btn)
            
            budget_dashboard = ctk.CTkButton(
                btn_frame,
                text=text,
                anchor="w",
                fg_color="#F0F2F5",
                text_color="#000000",
                hover_color="#DBEAFE",
                font=("Segoe UI", 15, "bold"),
                corner_radius=8,
                border_width=1,
                width=230,
                height=38,
                border_color="#555" if self.dark_mode else "#ccc",
                cursor="hand2"
            )
            budget_dashboard.pack(fill="x")
            self.buttons.append(budget_dashboard)
            

            #
            # budgetdashboard.bind("<Enter>", lambda e, b=budgetdashboard: b.configure(fg_color="#444" if self.dark_mode else "#ddd"))
            # budgetdashboard.bind("<Leave>", lambda e, b=budgetdashboard: b.configure(fg_color=self.sidebar_btn_bg))

            budget_dashboard.bind("<Button-1>", lambda e, t=text, cmd=command: self.handle_click(t, cmd, force_reload=False))
            budget_dashboard.bind("<Double-1>", lambda e, t=text, cmd=command: self.handle_click(t, cmd, force_reload=True))

        # Main view area
        self.main_frame = tk.Frame(self.main_container, bg=self.bg, highlightthickness=3, highlightbackground="black")
        self.main_frame.grid(row=1, column=0, sticky="nsew")

    # def handle_click(self, view_name, command, force_reload=False):
    #     """Decide whether to load or reload a view."""
    #     if not force_reload and self.active_view == view_name:
    #         return  # Skip reload if same view clicked again

    #     self.active_view = view_name
    #     self.on_nav_click(view_name)  # Update UI state

    #     # Hide current frames
    #     self.clear_main_frame()

    #     # If cached and not forcing reload → show cached
    #     if view_name in self.view_cache and not force_reload:
    #         self.view_cache[view_name].pack(fill="both", expand=True, padx=10, pady=10)
    #     else:
    #         # If forcing reload, destroy old and rebuild
    #         if view_name in self.view_cache and force_reload:
    #             self.view_cache[view_name].destroy()
    #             del self.view_cache[view_name]

    #         frame = command()  # Create new frame
    #         self.view_cache[view_name] = frame
    #         frame.pack(fill="both", expand=True, padx=10, pady=10)


#loading ui
    def handle_click(self, view_name, command, force_reload=False):

        if not force_reload and self.active_view == view_name:
            return

        self.active_view = view_name
        self.on_nav_click(view_name)

        self.clear_main_frame()

        loading = tk.Label(self.main_frame, text="Loading Please Wait.......", font=("Segoe UI", 15, "bold"))
        loading.pack(expand=True, fill="both")

        def load_view():
            loading.destroy()

            # cached version
            if view_name in self.view_cache and not force_reload:
                frame = self.view_cache[view_name]

            else:
                if view_name in self.view_cache and force_reload:
                    self.view_cache[view_name].destroy()
                    del self.view_cache[view_name]

                frame = command()
                self.view_cache[view_name] = frame

            frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.main_frame.update()
        
        self.after(100, load_view)

    def toggle_sidebar(self):
        if self.sidebar_visible:
            self.sidebar.grid_remove()
            self.toggle_btn.config(text="☰")
            self.sidebar_visible = False
        else:
            self.sidebar.grid()
            self.toggle_btn.config(text="⫶")
            self.sidebar_visible = True

    def on_nav_click(self, button_text):
        for btn in self.buttons:
            if btn.cget("text") == button_text:
                btn.configure(
                    fg_color="#2563EB",
                    hover_color="#2563EB",
                    text_color="white",
                    border_width=0
                )
                self.active_button = btn
            else:
                self._reset_btn_bg(btn)
        self.header_label.config(text=button_text)

    # def _on_hover(self, btn):
    #     if btn != self.active_button:
    #         btn.configure(
    #             bg=self.active_btn_bg,
    #             fg=self.active_btn_fg,
    #             relief="groove",
    #             bd=3,
    #             highlightbackground="#1abc9c"
    #         )

    # def _on_leave(self, btn):
    #     if btn != self.active_button:
    #         self._reset_btn_bg(btn)

    def _reset_btn_bg(self, btn):
        btn.configure(
            fg_color="#F8F9FA",
            hover_color="#EDF2F7",
            text_color="#08090A",
            font=("Segoe UI", 15, "bold"),
            border_width=1,
            border_color="#E2E8F0"
        )

    def clear_main_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.pack_forget()

    def show_main_view(self):
        self.handle_click("📄 Budget Staff Interface", self.show_budget_utilization, force_reload=True)

    def show_budget_utilization(self):
        from ObligationForm import ObligationForm
        return ObligationForm(self.main_frame, connection=self.connection, dark_mode=self.dark_mode)

    def show_budget_far1(self):
        from BFARForm import BFARForm
        return BFARForm(self.main_frame, connection=self.connection)

    def show_pr_en(self):
        from EarmarkForm import EarmarkForm
        return EarmarkForm(self.main_frame, connection=self.connection, dark_mode=self.dark_mode)

    #Earmark Table
    def show_en_ors(self):
        from EarmarkObligationLinkForm import EarmarkObligationLinkForm
        return EarmarkObligationLinkForm(self.main_frame, connection=self.connection, dark_mode=self.dark_mode)

    def show_comparison(self):
        from ComparisonForm import ComparisonForm
        return ComparisonForm(self.main_frame, connection=self.connection, dark_mode=self.dark_mode)

    def show_reports(self):
        from SummaryMemo import SummaryMemo
        return SummaryMemo(self.main_frame, connection=self.connection, dark_mode=self.dark_mode)
    
    def show_utilization_rate(self):
        from BudgetUtilizationRate import UtilizationRate
        return UtilizationRate(self.main_frame, self.connection, dark_mode=self.dark_mode)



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
            # Use loopback for fastest local connection
            server = "127.0.0.1,1433"
    except Exception:
        pass  # Fallback to original server if detection fails

    # Force TCP/IP network library to skip named pipes and IPv6 delays
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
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




if __name__ == "__main__":
    session.user_role = "Admin"  # Or "Disbursement Staff", "Client User"
    root = tk.Tk()
    root.title("Fund Monitoring System")
    root.geometry("1100x650")

    conn = get_connection()
    dashboard = BudgetForm(root, conn, dark_mode=True)
    dashboard.pack(fill="both", expand=True)

    root.mainloop()
