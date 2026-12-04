import tkinter as tk
import os
import configparser
import pyodbc
import session
# from EarmarkForm import EarmarkForm
from EarmarkObligationLinkForm import EarmarkObligationLinkForm
from Client_User import Client_User
from SummaryMemo import SummaryMemo
import socket
import configparser
import os
import pyodbc

import customtkinter as ctk

class ClientForm(tk.Frame):
    def __init__(self, parent, connection, dark_mode=False):
        super().__init__(parent)
        self.connection = connection
        self.dark_mode = dark_mode
        self._is_loading = False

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
        self.logo = tk.Label(self.sidebar, text="💼 Menu", font=("Segoe UI", 14, "bold"), bg=self.sidebar_bg, fg=self.sidebar_btn_fg, pady=20)
        self.logo.pack()

        # Define sidebar options
        options = [
            ("📘 Budget Utilization", self.show_budget_utilization),
            ("📄 Available Fund", self.show_pr_en),
            ("📝 Earmarked PRs Monitoring", self.show_en_ors)
        ]

        for text, command in options:
            btn_frame = tk.Frame(self.sidebar, bg=self.sidebar_bg, width=180)
            btn_frame.pack(fill="x", pady=2, padx=10)

            # btn = tk.Label(
            #     btn_frame,
            #     text=text,
            #     anchor="w",
            #     padx=12,
            #     pady=6,
            #     bg=self.sidebar_btn_bg,
            #     fg=self.sidebar_btn_fg,
            #     font=("Segoe UI", 11),
            #     relief="groove",
            #     bd=1,
            #     highlightthickness=1,
            #     highlightbackground="#555" if self.dark_mode else "#ccc",
            #     cursor="hand2"
            # )
            # btn.pack(fill="x")
            
            btn_client_dashboard = ctk.CTkButton(
                btn_frame,
                text=text,
                anchor="w",
                fg_color="#F0F2F5",
                text_color= "#000000",
                hover_color="#85EA85",
                font=("Segoe UI", 15, "bold"),
                corner_radius=8,
                border_width=1,
                width=230,
                height=38,
                border_color="#555" if self.dark_mode else "#ccc",
                cursor="hand2"
            )
            btn_client_dashboard.pack(fill="x")
            self.buttons.append(btn_client_dashboard)
            

            # Hover effect
            #btn_client_dashboard.bind("<Enter>", lambda e, b=btn_client_dashboard: b.configure(bg="#444" if self.dark_mode else "#ddd"))
            #btn_client_dashboard.bind("<Leave>", lambda e, b=btn_client_dashboard: b.configure(bg=self.sidebar_btn_bg))
            btn_client_dashboard.bind("<Enter>", lambda e, b=btn_client_dashboard: self._on_hover)
            btn_client_dashboard.bind("<Leave>", lambda e, b=btn_client_dashboard: self._on_leave)

            # Button click event
            # btn_client_dashboard.bind("<Button-1>", lambda e, cmd=command: cmd())
            btn_client_dashboard.bind("<Button-1>", lambda e, t=text, cmd=command: self.on_nav_click(t, cmd))

        # Main content container (right)
        self.main_container = tk.Frame(self, bg=self.bg)
        #with border bd
        # self.main_container = tk.Frame(self, bg=self.bg, highlightbackground="black", highlightthickness=2)
        self.main_container.grid(row=0, column=1, sticky="nsew")
        self.main_container.grid_rowconfigure(1, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        # Toggle Button (always visible, top-left inside header)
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

        self.header_label = tk.Label(self.header, text="Welcome",
                                     font=("Segoe UI", 13, "bold"),
                                     bg=self.sidebar_bg,
                                     fg=self.sidebar_btn_fg,
                                     anchor="w", padx=20)
        self.header_label.pack(side="left", fill="y")

        # Main view area
        # self.main_frame = tk.Frame(self.main_container, bg=self.bg)
        self.main_frame = tk.Frame(self.main_container, bg=self.bg, highlightbackground="black", highlightthickness=3)
        self.main_frame.grid(row=1, column=0, sticky="nsew")

    def toggle_sidebar(self):
        if self.sidebar_visible:
            self.sidebar.grid_remove()
            self.toggle_btn.config(text="☰")
            self.sidebar_visible = False
        else:
            self.sidebar.grid()
            self.toggle_btn.config(text="⫶")
            self.sidebar_visible = True

    def on_nav_click(self, button_text, command):
        for btn in self.buttons:
            if btn.cget('text') == button_text:
                btn.configure(
                    fg_color="#F0F2F5",
                    text_color="#000000",
                    font=("Segoe UI", 15, "bold"),
                    border_width=2,
                    border_color="#000000"
                )
                self.active_button = btn
            else:
                self._reset_btn_bg(btn)
        self.header_label.config(text=button_text)
        command()

    def _on_hover(self, btn):
        if btn != self.active_button:
            btn.configure(
                fg_color=self.active_btn_bg,
                text_color=self.active_btn_fg,
                #relief="groove",
                #bd=3,
                highlightbackground="#1abc9c"
            )

    def _on_leave(self, btn):
        if btn != self.active_button:
            self._reset_btn_bg(btn)

    def _reset_btn_bg(self, btn):
        btn.configure(
            fg_color="#F0F2F5",
            text_color="#000000",
            font=("Segoe UI", 15, "bold"),
            #relief="raised",
            border_width=2,
            border_color="#666" if self.dark_mode else "#aaa"
        )

    def clear_main_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def show_main_view(self):   
        self.on_nav_click("📄 Budget Utilization ", self.show_budget_utilization)

    # def show_budget_utilization(self):
    #     self.clear_main_frame()
    #     ORS_frame = Client_User(self.main_frame, connection=self.connection, dark_mode=self.dark_mode)
    #     ORS_frame.pack(fill="both", expand=True, padx=10, pady=10)
    
    def show_budget_utilization(self):
        def load():
            from Client_User import Client_User
            budget_utilization = Client_User(self.main_frame, connection=self.connection, dark_mode=self.dark_mode)
            budget_utilization.pack(fill="both", expand=True, padx=10, pady=10)
        self.show_loading(load)

    # def show_pr_en(self):
    #     self.clear_main_frame()
    #     en_frame = EarmarkForm(self.main_frame, connection=self.connection, dark_mode=self.dark_mode)
    #     en_frame.pack(fill="both", expand=True, padx=10, pady=10)
    
    def show_pr_en(self):
        def load():
            from EarmarkForm import EarmarkForm
            earmark_frame = EarmarkForm(self.main_frame, dark_mode=self.dark_mode, connection=self.connection)
            earmark_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.show_loading(load)

    # def show_en_ors(self):
    #     self.clear_main_frame()
    #     EnORS_frame = EarmarkObligationLinkForm(self.main_frame, connection=self.connection, dark_mode=self.dark_mode)
    #     EnORS_frame.pack(fill="both", expand=True, padx=10, pady=10)
    
    def show_en_ors(self):
        def load():
            from EarmarkObligationLinkForm import EarmarkObligationLinkForm
            EnORS_frame = EarmarkObligationLinkForm(self.main_frame, dark_mode=self.dark_mode)
            EnORS_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.show_loading(load)


    def show_loading(self, load_function):
        if self._is_loading:
            return
        self._is_loading = True
        self.clear_main_frame()
        loading_screen = tk.Label(self.main_frame, text="Loading please wait.....", font=("Segoe UI", 15, "bold"), bg=self.bg, fg=self.fg)
        loading_screen.pack(fill="both", expand=True)
        
        def load():
            loading_screen.destroy()
            load_function()
            self._is_loading = False
            
        self.main_frame.update()
        self.after(100, load)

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


if __name__ == "__main__":
    session.user_role = "Admin"  # Or "Disbursement Staff", "Client User"
    root = tk.Tk()
    root.title("Fund Monitoring System")
    root.geometry("1100x650")

    conn = get_connection()
    dashboard = ClientForm(root, conn, dark_mode=True)
    dashboard.pack(fill="both", expand=True)

    root.mainloop()
