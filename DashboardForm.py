import tkinter as tk
import os
import configparser
import pyodbc
import session
from version_info import APP_VERSION
# from HomeFrame import HomeFrame
# from ObDisViewFrame import OBDisViewFrame
# from OfficeUtilization import OfficeUtilization
# from UACSBreakdown import UACSBreakdown
# from CentrallyManagedForm import CentrallyManagedForm

import time
import configparser
import os
import pyodbc

import socket

import customtkinter as ctk


class DashboardForm(tk.Frame):
    def __init__(self, parent, connection, dark_mode=False):
        super().__init__(parent)
        self.connection = connection
        self.dark_mode = dark_mode

        # Theme colors
        self.bg = "#2c3e50" if dark_mode else "#f0f0f0"
        self.fg = "white" if dark_mode else "black"
        self.entry_bg = "#34495e" if dark_mode else "white"
        self.entry_fg = "#ecf0f1" if dark_mode else "black"
        self.sidebar_bg = "#1e272e" if dark_mode else "#dcdcdc"
        self.sidebar_btn_bg = "#2A3341" if dark_mode else "#e0e0e0"
        self.sidebar_btn_fg = "#E0E4EA" if dark_mode else "black"
        self.active_btn_bg = "#1abc9c" if dark_mode else "#b0e0e6"
        self.active_btn_fg = "white" if dark_mode else "black"

        self.frames = {}   # cache for created frames
        self.config(bg=self.bg)
        self.active_button = None
        self.buttons = []
        self.sidebar_visible = True
        self.create_layout()
        self.show_main_view()

    def create_layout(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar = tk.Frame(self, bg=self.sidebar_bg, width=500)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)

        self.logo = tk.Label(self.sidebar, text="💼 Dashboard", font=("Segoe UI", 14, "bold"), bg=self.sidebar_bg, fg=self.sidebar_btn_fg, pady=20)
        self.logo.pack()

        options = [
            ("📰 News Feed", self.show_whats_new),
            ("📄 Claims' Status", self.show_ob_dis),
            ("🏢 Centrally Managed Claims", self.show_centrally_managed),
            ("📊 Office Utilization", self.show_office_util),
            ("📘 UACS Breakdown", self.show_uacs_breakdown),
        ]

        for text, command in options:
            btn_frame = tk.Frame(self.sidebar, bg=self.sidebar_bg, width=180)
            btn_frame.pack(fill="x", pady=2, padx=10)
            
            btn = ctk.CTkButton(
                btn_frame,
                text=text,
                anchor="w",
                fg_color="#F0F2F5",
                text_color= "#000000",
                hover_color="#EDF2F7",
                font=("Segoe UI", 15, "bold"),
                corner_radius=8,
                border_width=1,
                width=230,
                height=38,
                border_color="#555" if self.dark_mode else "#ccc",
                cursor="hand2"
            )
            btn.pack(fill="x")
            self.buttons.append(btn)
            
            
            # btn = tk.Label(btn_frame, text=text, anchor="w", padx=12, pady=6, bg=self.sidebar_btn_bg, fg=self.sidebar_btn_fg, font=("Segeo UI", 9), relief="groove", bd=1, highlightthickness=1, highlightbackground="#555" if self.dark_mode else "#ccc", cursor="hand2" )
            # btn.pack(fill="x")
            # self.buttons.append(btn)
            
            #hover
            # btn.bind("<Enter>", lambda e, b=btn: self._on_hover)
            # btn.bind("<Leave>", lambda e, b=btn: self._on_leave)
            
            btn.bind("<Button-1>", lambda e, t=text, cmd=command: self.on_nav_select(t, cmd))
            btn.bind("<Double-Button-1>", lambda e, t=text, cmd=command: self.on_nav_reload(t, cmd))

        # 
        self.main_container = tk.Frame(self, bg=self.bg)
        self.main_container.grid(row=0, column=1, sticky="nsew")
        self.main_container.grid_rowconfigure(1, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        #
        self.header = tk.Frame(self.main_container, bg=self.sidebar_bg, height=50)
        self.header.grid(row=0, column=0, sticky="ew")

        self.toggle_btn = tk.Button(self.header, text="⫶", font=("Segoe UI", 12),width=2,height=1,bg=self.sidebar_btn_bg,
            fg=self.sidebar_btn_fg,
            bd=0,
            relief="flat",
            command=self.toggle_sidebar,
            activebackground=self.active_btn_bg,
            activeforeground=self.active_btn_fg
        )
        self.toggle_btn.pack(side="left", padx=10, pady=10)

        self.header_label = tk.Label(self.header, text="Welcome", font=("Segoe UI", 13, "bold"),bg=self.sidebar_bg, fg=self.sidebar_btn_fg, anchor="w", padx=20)
        self.header_label.pack(side="left", fill="y")

        # Main view area
        self.main_frame = tk.Frame(self.main_container, bg=self.bg)
        self.main_frame.grid(row=1, column=0, sticky="nsew")
        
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

    # def on_nav_select(self, button_text, command):
    #     """Single-click: highlight and show existing frame or create once."""
    #     for btn in self.buttons:
    #         if btn['text'] == button_text:
    #             btn.config(
    #                 bg=self.active_btn_bg,
    #                 fg=self.active_btn_fg,
    #                 font=("Segoe UI", 9, "bold"),
    #                 relief="sunken",
    #                 bd=3,
    #                 highlightbackground="#16a085"
    #             )
    #             self.active_button = btn
    #         else:
    #             self._reset_btn_bg(btn)

    #     self.header_label.config(text=button_text)

    #     #inside frame of sidebar heading
    #     #self.header_label.config(text=button_text, font=("Segoe UI", 15, "bold"))

    #     # Show existing or create new
    #     if button_text not in self.frames:
    #         frame = command()
    #         self.frames[button_text] = frame
    #     else:
    #         frame = self.frames[button_text]

    #     self.clear_main_frame()
    #     frame.pack(fill="both", expand=True)
    
    def on_nav_select(self, button_text, command):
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

        self.header_label.configure(text=button_text)

        #inside frame of sidebar heading
        #self.header_label.config(text=button_text, font=("Segoe UI", 15, "bold"))

        self.clear_main_frame()
        
        if button_text in self.frames:
            self.frames[button_text].pack(fill="both", expand=True)
            return

        loading = tk.Label(self.main_frame, text="Loading Please Wait.......", font=("Segoe UI", 15, "bold"))
        loading.pack(fill="both", expand=True)

        def load_view():

            loading.destroy()

            # Show existing or create new
            if button_text not in self.frames:
                frame = command()
                self.frames[button_text] = frame
            else:
                frame = self.frames[button_text]

            frame.pack(fill="both", expand=True)

        self.main_frame.update()

        self.after(50, load_view)


    def on_nav_reload(self, button_text, command):
        if button_text in self.frames:
            self.frames[button_text].destroy()
            del self.frames[button_text]
        
        
    # def _on_hover(self, btn):
    #     if btn != self.active_button:
    #         btn.configure(
    #             bg="#444" if self.dark_mode else "#ddd",  
    #             fg=self.sidebar_btn_fg,                  
    #             relief="groove",
    #             bd=3,
    #             highlightbackground="#1abc9c"
    #         )


    # def _on_leave(self, btn):
    #         if btn != self.active_button:
    #             self._reset_btn_bg(btn)

    # def _reset_btn_bg(self, btn):
    #     btn.config(
    #         bg=self.sidebar_btn_bg,
    #         fg=self.sidebar_btn_fg,
    #         font=("Segoe UI", 9),   # keep consistent
    #         relief="raised",
    #         bd=2,
    #         highlightbackground="#666" if self.dark_mode else "#aaa"
    #     )
    
    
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
        """Hide (not destroy) all frames in the main area."""
        for widget in self.main_frame.winfo_children():
            widget.pack_forget()

    def show_main_view(self):
        self.on_nav_select("📰 News Feed", self.show_whats_new)

    def show_whats_new(self):
        from HomeFrame import HomeFrame
        return HomeFrame(
            self.main_frame,
            dark_mode=self.dark_mode,
            user_role=session.user_role  # Pass the current user's role
        )

    def show_ob_dis(self):
        from ObDisViewFrame import OBDisViewFrame
        return OBDisViewFrame(
            self.main_frame,
            connection=self.connection,
            dark_mode=self.dark_mode
        )

    def show_centrally_managed(self):
        from CentrallyManagedForm import CentrallyManagedForm
        return CentrallyManagedForm(
            self.main_frame,
            connection=self.connection,
            dark_mode=self.dark_mode
        )

    def show_office_util(self):
        from OfficeUtilization import OfficeUtilization
        return OfficeUtilization(
            self.main_frame,
            connection=self.connection,
            dark_mode=self.dark_mode
        )

    def show_uacs_breakdown(self):
        from UACSBreakdown import UACSBreakdown
        return UACSBreakdown(
            self.main_frame,
            connection=self.connection,
            dark_mode=self.dark_mode
        )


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
            pass
    except Exception:
        pass

    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
        #f"SERVER={server};DATABASE={database};Trusted_Connection=yes;"
        # "Network=DBMSSOCN;"
        # "Encrypt=no;"
        "TrustServerCertificate=yes;"
        "Connection Timeout=3;"
    )

# def get_connection():
#         config = configparser.ConfigParser()

#         if not os.path.exists("config.ini"):
#             raise FileNotFoundError("Missing config.ini")

#         config.read("config.ini")

#         server = config["database"]["server"]
#         database = config["database"]["database"]

#         conn_str = (
#             "DRIVER={ODBC Driver 17 for SQL Server};"
#             f"SERVER={server};"
#             f"DATABASE={database};"
#             "Trusted_Connection=yes;"
#             "TrustServerCertificate=yes;"
#             "Encrypt=yes;"
#             "Connection Timeout=5;"
#         )

#         return pyodbc.connect(conn_str)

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
    root.title("Dashboard")
    root.geometry("1100x650")

    conn = get_connection()
    dashboard = DashboardForm(root, conn, dark_mode=True)
    dashboard.pack(fill="both", expand=True)

    root.mainloop()
