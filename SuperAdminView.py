import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from RoleController import RoleController
from PermissionController import PermissionController
from UserController import UserController
from CTkMessagebox import CTkMessagebox
import bcrypt

import configparser
import os
import mysql.connector
import pyodbc
import audit_log_data
import sys
import mysql.connector.plugins.mysql_native_password
import mysql.connector.plugins.caching_sha2_password

def get_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_config_path():
    return os.path.join(get_app_dir(), "config.ini")

def attach_label_tooltip(widget, text, wraplength=250):
    """Attach a hover tooltip to a ctk.CTkLabel widget."""
    if not text or not str(text).strip():
        return

    def show_tooltip(event):
        if getattr(widget, "_tooltip_window", None) is not None:
            return

        tooltip_window = tk.Toplevel(widget)
        tooltip_window.wm_overrideredirect(True)
        tooltip_window.attributes("-topmost", True)

        label = tk.Label(
            tooltip_window, text=text, justify="left", wraplength=wraplength,
            background="#ffffe0", relief="solid", borderwidth=1,
            font=("Segoe UI", 9), padx=5, pady=2
        )
        label.pack(ipadx=1)

        tooltip_window.update_idletasks()
        screen_width = tooltip_window.winfo_screenwidth()
        screen_height = tooltip_window.winfo_screenheight()
        tooltip_width = tooltip_window.winfo_reqwidth()
        tooltip_height = tooltip_window.winfo_reqheight()

        x = event.x_root + 15
        y = event.y_root + 15
        if x + tooltip_width > screen_width:
            x = screen_width - tooltip_width - 10
        if y + tooltip_height > screen_height:
            y = screen_height - tooltip_height - 10
        if x < 0:
            x = 0
        if y < 0:
            y = 0

        tooltip_window.geometry(f"+{x}+{y}")
        widget._tooltip_window = tooltip_window

    def hide_tooltip(event=None):
        tooltip_window = getattr(widget, "_tooltip_window", None)
        if tooltip_window is not None:
            tooltip_window.destroy()
            widget._tooltip_window = None

    widget._tooltip_window = None
    widget.bind("<Enter>", show_tooltip, add="+")
    widget.bind("<Leave>", hide_tooltip, add="+")
    widget.bind("<ButtonPress>", hide_tooltip, add="+")
    widget.bind("<MouseWheel>", hide_tooltip, add="+")


ctk.set_widget_scaling(1.0)
ctk.set_window_scaling(1.0)
ctk.deactivate_automatic_dpi_awareness()



class RoleManagementView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent)
    
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        # self.title("Role & User Management")
        # self.geometry("1200x700")
        self.role_controller = RoleController()
        self.permission_controller = PermissionController()
        self.user_controller = UserController()

        self.buildUI()
        self.pack(fill="both", expand=True)
        
    # #FOR DEVELOPMENT
    # def get_mysql_connection(self):
    #     config = configparser.ConfigParser()
    #     config_path = os.path.join(os.path.dirname(__file__), "config.ini")
    #     #config_path = os.path.join(os.getcwd(), "config.ini")
    #     config.read(config_path)

    #     mysql_config = {
    #         "host": config["mysql"]["host"],
    #         "port": int(config["mysql"]["port"]),
    #         "user": config["mysql"]["user"],
    #         "password": config["mysql"]["password"],
    #         "database": config["mysql"]["database"],
    #     }
    #     return mysql.connector.connect(**mysql_config)

    # def get_fms_connection(self):
    #     config = configparser.ConfigParser()
    #     config_path = os.path.join(os.path.dirname(__file__), "config.ini")
    #     config.read(config_path)

    #     server = config["database"]["server"]
    #     database = config["database"]["database"]
    #     # uid = config["database"]["uid"]
    #     # pwd = config["database"]["pwd"]

    #     conn_str = (
    #         "DRIVER={ODBC Driver 17 for SQL Server};"
    #         # f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
    #         f"SERVER={server};DATABASE={database};"
    #         "Trusted_Connection=yes;"
    #         "Encrypt=no;Connection Timeout=5;"
    #     )
    #     return pyodbc.connect(conn_str)   
    
    
#    # FOR PRODUCTION
    def get_mysql_connection(self):
        config = configparser.ConfigParser()
        config_path = get_config_path()
        if not config.read(config_path):
            raise FileNotFoundError(f"config.ini not found at {config_path}")

        mysql_config = {
            "host": config["mysql"]["host"],
            "port": int(config["mysql"]["port"]),
            "user": config["mysql"]["user"],
            "password": config["mysql"]["password"],
            "database": config["mysql"]["database"],
            "use_pure": True,
        }
        return mysql.connector.connect(**mysql_config)

    def get_fms_connection(self):
        config = configparser.ConfigParser()
        config_path = get_config_path()
        if not config.read(config_path):
            raise FileNotFoundError(f"config.ini not found at {config_path}")

        server = config["database"]["server"]
        database = config["database"]["database"]
        uid = config["database"]["uid"]
        pwd = config["database"]["pwd"]

        conn_str = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
            "Encrypt=no;Connection Timeout=5;"
        )
        return pyodbc.connect(conn_str)
        

        #main side bar frame
    def buildUI(self):
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True)

        #Left sidebar
        self.sidebar = ctk.CTkFrame(self.main_frame, width=200)
        self.sidebar.pack(side="left", fill="y")

        #right content of side bar
        self.content_right_frame = ctk.CTkFrame(self.main_frame)
        self.content_right_frame.pack(side="left", fill="both", expand=True)


        #SIDE BAR BUTTONS
        ctk.CTkLabel(self.sidebar, text="ADMIN", font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold",), text_color="black").pack(pady=20)
        ctk.CTkButton(self.sidebar, text="Roles", command=self.role_content, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="black").pack(fill="x", padx=(10,10), pady=7)
        ctk.CTkButton(self.sidebar, text="Existing Users", command=self.user_list, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="black").pack(fill="x", padx=(10,10), pady=7)
        ctk.CTkButton(self.sidebar, text="Audit Log", command=self.audit_section, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="black").pack(fill="x", padx=(10, 10), pady=7)
        #ctk.CTkButton(self.sidebar, text="Create Users", command=self.create_user, text_color="black", fg_color="#e6e8e8").pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(self.sidebar, text="Pamana User List", command=self.pamana_content, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="black").pack(fill="x", padx=(10,10), pady=7)
        # DEFAULT VIEW
        self.role_content()


    def clear_content(self):
        for widget in self.content_right_frame.winfo_children():
            widget.destroy()

    def role_content(self):
        self.clear_content()
        self.build_roles_tab(self.content_right_frame)

    def user_list(self):
        self.clear_content()
        self.build_users_tab(self.content_right_frame)
        
    def audit_section(self):
        self.clear_content()
        self.audit_section_frame(self.content_right_frame)
    
    def pamana_content(self):
        self.clear_content()
        self.pamana_users(self.content_right_frame)
        
    # def pamana_users(self, parent):
    #     print("For Testing Purpose")
        
    def pamana_users(self, parent):
        pamana_frame = ctk.CTkFrame(parent)
        pamana_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        pamana_header_frame = ctk.CTkFrame(pamana_frame, height=60)
        pamana_header_frame.pack(fill="x", padx=0, pady=(15, 15))
        pamana_header_frame.pack_propagate(False)
        
        pamana_table_header = ctk.CTkLabel(pamana_header_frame, text="Pamana Username", font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"), text_color="#2b2b2b")
        pamana_table_header.pack(side="left", padx=(20, 0), pady=0)

        pamana_search_frame = ctk.CTkFrame(pamana_frame, fg_color="transparent")
        pamana_search_frame.pack(fill="x", padx=5, pady=(0, 5))

        self.pamana_search_entry = ctk.CTkEntry(pamana_search_frame, placeholder_text="Search Pamana users...", width=430)
        self.pamana_search_entry.pack(side="left", padx=(5, 10), pady=5)
        self.pamana_search_entry.bind("<KeyRelease>", self.on_pamana_search_change)
        ctk.CTkButton(pamana_search_frame, text="Sync All", command=self.sync_all_pamana_users, width=100, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="white", fg_color="#27ae60", hover_color="#2ecc71").pack(side="left", padx=(0, 10), pady=5)
        
        self.pamana_table(pamana_frame)

    def on_pamana_search_change(self, event):
        self.load_pamana_users(use_cached=True)
        
    def on_pamana_double_click(self, event):
        clicked_row_id = self.pamana_tree.identify_row(event.y)
        if not clicked_row_id:
            return

        self.pamana_tree.selection_set(clicked_row_id)
        self.activate_pamana_user()

    def pamana_table(self, parent):
        table = ctk.CTkFrame(parent)
        table.pack(fill="both", expand=True, pady=10)

        columns = ("ID", "Pamana Username", "FMS Username", "Status")
        self.pamana_tree = ttk.Treeview(table, columns=columns, show="headings", height=60)

        self.pamana_tree.heading("ID", text="ID", anchor="w")
        self.pamana_tree.heading("Pamana Username", text="Pamana Username", anchor="w")
        self.pamana_tree.heading("FMS Username", text="FMS Username", anchor="w")
        self.pamana_tree.heading("Status", text="Status", anchor="w")

        self.pamana_tree.column("ID", width=0, stretch=False)
        self.pamana_tree.column("Pamana Username", width=200, anchor="w")
        self.pamana_tree.column("FMS Username", width=250, anchor="w")
        self.pamana_tree.column("Status", width=130, anchor="w")

        self.pamana_tree.tag_configure("active", foreground="#1e8449")
        self.pamana_tree.tag_configure("inactive", foreground="#c0392b")

        pamana_scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.pamana_tree.yview)
        self.pamana_tree.configure(yscroll=pamana_scrollbar.set)

        self.pamana_tree.pack(side="left", fill="both", expand=True)
        pamana_scrollbar.pack(side="right", fill="y")

        self.pamana_tree.bind("<Double-1>", self.on_pamana_double_click)

        self.load_pamana_users()
    

    #AFTER
    def load_pamana_users(self, use_cached=False):
        if not use_cached:
            try:
                mysql_conn = self.get_mysql_connection()
                mysql_cursor = mysql_conn.cursor()
                mysql_cursor.execute("SELECT id, username FROM user ORDER BY id")
                pamana_users = mysql_cursor.fetchall()
                mysql_cursor.close()
                mysql_conn.close()
            except mysql.connector.Error as e:
                messagebox.showerror("Error", f"MySQL connection error: {e}")
                return

            try:
                fms_conn = self.get_fms_connection()
                fms_cursor = fms_conn.cursor()
                fms_cursor.execute("SELECT user_id, pamana_username FROM dbo.users WHERE pamana_username IS NOT NULL")
                fms_rows = fms_cursor.fetchall()
                fms_cursor.close()
                fms_conn.close()
            except pyodbc.Error as e:
                messagebox.showerror("Error", f"SQL Server connection error: {e}")
                return

            linked = {(p or "").strip(): u for u, p in fms_rows}

            self.pamana_rows_data = []
            for pid, username in pamana_users:
                fms_user = linked.get((username or "").strip())
                if fms_user:
                    self.pamana_rows_data.append((pid, username, fms_user, "Activated"))
                else:
                    self.pamana_rows_data.append((pid, username, "", "Not Activated"))

        self.pamana_tree.delete(*self.pamana_tree.get_children())

        search_text = self.pamana_search_entry.get().strip().lower()

        for pid, username, fms_user, status in getattr(self, "pamana_rows_data", []):
            if search_text != "":
                row_text = " ".join(str(cell_value) for cell_value in (username, fms_user, status)).lower()
                if search_text not in row_text:
                    continue

            tag = "active" if status == "Activated" else "inactive"
            self.pamana_tree.insert("", "end", iid=str(pid),
                                    values=(pid, username, fms_user, status),
                                    tags=(tag,))

    def activate_pamana_user(self):
        selected = self.pamana_tree.selection()
        if not selected:
            return

        values = self.pamana_tree.item(selected[0])["values"]
        pamana_username = str(values[1]).strip()
        already_active = (values[3] == "Activated")

        if already_active:
            msg = (f"'{pamana_username}' is already activated.\n\n"
                   "Sync the password again from Pamana?")
        else:
            msg = f"Activate '{pamana_username}' for FMS login (including password)?"

        if not messagebox.askyesno("Confirm", msg):
            return

        try:
            mysql_conn = self.get_mysql_connection()
            mysql_cursor = mysql_conn.cursor()
            mysql_cursor.execute(
                "SELECT password_hash, status FROM user WHERE username = %s",
                (pamana_username,)
            )
            mysql_row = mysql_cursor.fetchone()
            mysql_cursor.close()
            mysql_conn.close()
        except mysql.connector.Error as e:
            messagebox.showerror("Error", f"MySQL connection error: {e}")
            return

        if not mysql_row or not mysql_row[0]:
            messagebox.showerror("Error", f"'{pamana_username}' has no password hash in Pamana.")
            return

        pamana_hash, pamana_status = mysql_row

        if pamana_status != 10:
            messagebox.showwarning(
                "Inactive account",
                f"'{pamana_username}' is inactive in Pamana (status {pamana_status})."
            )
            return
        
        if pamana_hash.startswith("$2y$"):
            pamana_hash = "$2b$" + pamana_hash[4:]

        try:
            conn = self.get_fms_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT id FROM dbo.users WHERE user_id = ?", (pamana_username,))
            existing = cursor.fetchone()

            if existing:
                cursor.execute(
                    "UPDATE dbo.users SET pamana_username = ?, password = ? WHERE user_id = ?",
                    (pamana_username, pamana_hash, pamana_username)
                )
            else:
                cursor.execute("""
                    INSERT INTO dbo.users
                        (name, user_id, password, pamana_username, user_type, office,
                         User_Management, Data_Lists, Fund_Monitoring,
                         Budget_Staff_Interface, Accounting_Staff_Interface,
                         Client_User_Interface, About_Us,
                         Allotment_List, Chief_Administrative_Officer)
                    VALUES (?, ?, ?, ?, ?, ?, 0, 0, 0, 0, 0, 0, 0, 0, 0)
                """, (pamana_username, pamana_username, pamana_hash,
                      pamana_username, "", ""))

            conn.commit()
            cursor.close()
            conn.close()
        except pyodbc.Error as e:
            messagebox.showerror("Error", f"Failed: {e}")
            return

        if already_active:
            messagebox.showinfo("Success", f"Password synced for '{pamana_username}'.")
        else:
            messagebox.showinfo(
                "Success",
                f"'{pamana_username}' is now activated, including the password.\n"
                "Set their role/permissions in the 'Existing Users' tab."
            )
        self.load_pamana_users()
    

    def sync_all_pamana_users(self):
        activated_rows = [
            row for row in getattr(self, "pamana_rows_data", [])
            if row[3] == "Activated"
        ]

        if not activated_rows:
            messagebox.showinfo("Sync All", "No activated Pamana users to sync.")
            return

        if not messagebox.askyesno(
            "Confirm",
            f"Sync the password from Pamana for all {len(activated_rows)} activated users?"
        ):
            return

        try:
            mysql_conn = self.get_mysql_connection()
            mysql_cursor = mysql_conn.cursor()
            mysql_cursor.execute("SELECT username, password_hash, status FROM user")
            mysql_rows = mysql_cursor.fetchall()
            mysql_cursor.close()
            mysql_conn.close()
        except mysql.connector.Error as e:
            messagebox.showerror("Error", f"MySQL connection error: {e}")
            return

        pamana_lookup = {}
        for mysql_username, mysql_hash, mysql_status in mysql_rows:
            pamana_lookup[(mysql_username or "").strip()] = (mysql_hash, mysql_status)

        synced_count = 0
        skipped_messages = []

        try:
            conn = self.get_fms_connection()
            cursor = conn.cursor()

            for pamana_id, pamana_username, fms_user, status in activated_rows:
                pamana_username = str(pamana_username).strip()
                pamana_info = pamana_lookup.get(pamana_username)

                if not pamana_info or not pamana_info[0]:
                    skipped_messages.append(f"{pamana_username}: no password hash in Pamana")
                    continue

                pamana_hash, pamana_status = pamana_info

                if pamana_status != 10:
                    skipped_messages.append(f"{pamana_username}: inactive in Pamana (status {pamana_status})")
                    continue

                if pamana_hash.startswith("$2y$"):
                    pamana_hash = "$2b$" + pamana_hash[4:]

                cursor.execute(
                    "UPDATE dbo.users SET pamana_username = ?, password = ? WHERE user_id = ?",
                    (pamana_username, pamana_hash, pamana_username)
                )
                synced_count += 1

            conn.commit()
            cursor.close()
            conn.close()
        except pyodbc.Error as e:
            messagebox.showerror("Error", f"Failed: {e}")
            return

        result_message = f"Password synced for {synced_count} user(s)."
        if skipped_messages:
            shown_skipped = skipped_messages[:10]
            result_message += f"\n\nSkipped {len(skipped_messages)}:\n" + "\n".join(shown_skipped)
            if len(skipped_messages) > 10:
                result_message += f"\n...and {len(skipped_messages) - 10} more."

        messagebox.showinfo("Sync All", result_message)
        self.load_pamana_users()

    def build_roles_tab(self, parent):
        main_frame = ctk.CTkFrame(parent)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        header = ctk.CTkLabel(main_frame,text="Role Management",font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"), text_color="black")
        header.pack(pady=10)

        self.roleButtonFrame(main_frame)
        self.roleTable(main_frame)

    def roleButtonFrame(self, parent):
        role_button = ctk.CTkFrame(parent)
        role_button.pack(fill="x", pady=10)
        
        #ROLE FRAME BUTTON
        ctk.CTkButton(role_button, text="Add Role", command=self.add_role, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="white", fg_color="#3498db", ).pack(side="left", padx=(10, 10), pady=11)
        ctk.CTkButton(role_button, text="Edit Role", command=self.edit_role, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="white", fg_color="#3498db", hover_color="#297bb1", width=130).pack(side="left", padx=(10,10), pady=11)
        ctk.CTkButton(role_button, text="Refresh", command=self.load_roles, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), fg_color="#3498db", text_color="white").pack(side="left", padx=(10,10), pady=11)
        ctk.CTkButton(role_button, text="Delete Role", command=self.delete_role, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="white", fg_color="#ff0000", hover_color="#d20404", ).pack(side="left", padx=(10,10), pady=11)
        
        
    def roleTable(self, parent):
        scroll_frame = ctk.CTkFrame(parent)
        scroll_frame.pack(fill="both", expand=True, pady=10)

        columns = ("ID", "Role Name", "Permissions")

        self.role_tree = ttk.Treeview(scroll_frame, columns=columns, show="headings", height=20)

        self.role_tree.heading("ID", text="ID")
        self.role_tree.heading("Role Name", text="Role Name")
        self.role_tree.heading("Permissions", text="Permissions")

        self.role_tree.column("ID", width=50, anchor="center")
        self.role_tree.column("Role Name", width=200, anchor="w")
        self.role_tree.column("Permissions", width=700, anchor="w")

        scrollbar = ttk.Scrollbar(scroll_frame, orient="vertical", command=self.role_tree.yview)
        self.role_tree.configure(yscroll=scrollbar.set)

        self.role_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Double-click to edit
        self.role_tree.bind("<Double-1>", lambda e: self.edit_role())

        self.load_roles()

    def load_roles(self):
        roles = self.role_controller.getRoles()

        self.role_tree.delete(*self.role_tree.get_children())

        for role in roles:
            role_id = role[0]
            role_name = role[1]


            permission = self.role_controller.get_role_permissions(role_id)
            
            permission_names = self.get_permission_names(permission)
            # permission_text = ", ".join(permission_names) if permission_names else "No permissions"
            if permission_names:
                permission_text = ", ".join(permission_names)
            else:
                permission_text = "No permissions"

            self.role_tree.insert("", "end", iid=role_id, values=(role_id, role_name, permission_text))

    def add_role(self):
        role_name = simpledialog.askstring("Add Role",  "Enter new role name:", parent=self)
        
        if not role_name:
            return

        if self.role_controller.addRole(role_name):
            CTkMessagebox(title="Success", message="Role Added Successfully!")
            self.load_roles()
        else:
            CTkMessagebox(title="Error", message="Failed")

    def edit_role(self):
        selected = self.role_tree.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a role to edit")
            return

        role_id = selected[0]
        role = self.role_controller.get_id_role(role_id)

        if role:
            self.open_edit_window(role_id, role[1])

    def delete_role(self):
        selected = self.role_tree.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a role to delete")
            return

        role_id = selected[0]
        role_name = self.role_tree.item(role_id)["values"][1]

        if messagebox.askyesno("Confirm", f"Delete role '{role_name}'?"):
            if self.role_controller.delete_Role(role_id):
                messagebox.showinfo("Success", "Role deleted!")
                self.load_roles()
            else:
                messagebox.showerror("Error", "Failed to delete role")

    def open_edit_window(self, role_id, role_name):
        edit_win = ctk.CTkToplevel(self)
        edit_win.title(f"Edit Role - {role_name}")
        edit_win.geometry("500x700")
        edit_win.grab_set()

        frame = ctk.CTkFrame(edit_win)
        frame.pack(fill="both", expand=True, padx=15, pady=15)

        name_label = ctk.CTkLabel(frame, text="Role Name:", font=ctk.CTkFont(size=12, weight="bold"))
        name_label.pack(anchor="w", pady=(0, 5))
        
        name_entry = ctk.CTkEntry(frame, width=400, placeholder_text="Enter role name")
        name_entry.pack(fill="x", pady=(0, 20))
        name_entry.insert(0, role_name)

        permission_label = ctk.CTkLabel(frame, text="Assign Permissions:", font=ctk.CTkFont(size=12, weight="bold"))
        permission_label.pack(anchor="w", pady=(0, 10))

        permission_scroll = ctk.CTkScrollableFrame(frame, height=300)
        permission_scroll.pack(fill="both", expand=True, pady=(0, 20))

        all_permission = self.permission_controller.fetchPermission()
        role_permission = self.role_controller.get_role_permissions(role_id)

        perm_vars = {}

        for perm in all_permission:
            permission_id = perm[0] 
            permission_name = perm[1] 

            is_checked = permission_id in role_permission

            var = ctk.BooleanVar(value=is_checked)
            perm_vars[permission_id] = var

            checkbox = ctk.CTkCheckBox(permission_scroll, text=permission_name, variable=var, onvalue=True, offvalue=False, font=ctk.CTkFont(size=11))
            checkbox.pack(anchor="w", pady=8, padx=10)

        # Save Button
        def save_changes():
            new_name = name_entry.get().strip()

            if not new_name:
                messagebox.showwarning("Error", "Enter role name")
                return

            self.role_controller.update_role(role_id, new_name)
            
            selected_perms = [
                permission_id for permission_id, var in perm_vars.items() if var.get()
            ]

            self.role_controller.update_role_permissions(role_id, selected_perms)
            
            messagebox.showinfo("Success", f"Role '{new_name}' updated with {len(selected_perms)} permissions!")
            self.load_roles()
            edit_win.destroy()

        save_btn = ctk.CTkButton(frame, text="Save Changes", command=save_changes, fg_color="#27ae60", height=40,font=ctk.CTkFont(size=12, weight="bold"))
        save_btn.pack(fill="x")


    def build_users_tab(self, parent):
        main_frame = ctk.CTkFrame(parent)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        header = ctk.CTkLabel(main_frame, text="Users Information", font=ctk.CTkFont(family="Segoe UI",size=22, weight="bold"))
        header.pack(pady=10)
        
        button_frame = ctk.CTkFrame(main_frame)
        button_frame.pack(fill="x", pady=5)

        ctk.CTkButton(button_frame, text="Insert New User", command=self.open_create_user_modal, text_color="white", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),  hover_color="#297bb1", fg_color="#3498db").pack(side="left", padx=(10,10), pady=11)
        ctk.CTkButton(button_frame, text="Edit User", command=self.edit_user, text_color="white", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), hover_color="#297bb1", fg_color="#3498db",).pack(side="left", padx=(10, 10), pady=11)
        ctk.CTkButton(button_frame, text="Refresh", command=self.load_existing_users, text_color="white", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), hover_color="#297bb1", fg_color="#3498db").pack(side="left", padx=(10,10), pady=11)
        self.users_search_entry = ctk.CTkEntry(button_frame, placeholder_text="Search users...", width=430)
        self.users_search_entry.pack(side="left", padx=(10, 10), pady=11)
        self.users_search_entry.bind("<KeyRelease>", self.on_users_search_change)

        self.build_users_table(main_frame)
        
    def edit_user(self):
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Select", "Select a user")
            return

        values = self.users_tree.item(selected[0])["values"]
        user_id = values[0]

        self.open_edit_user_window(user_id)    
        
    def get_division_options(self):
        conn = None
        try:
            conn = self.get_fms_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT DISTINCT office FROM dbo.users "
                "WHERE office IS NOT NULL AND LTRIM(RTRIM(office)) <> '' "
                "ORDER BY office"
            )
            rows = [str(r[0]).strip() for r in cursor.fetchall()]
            cursor.close()
            return rows
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load divisions: {e}")
            return []
        finally:
            if conn is not None:
                conn.close()

    def get_user_office(self, row_id):
        conn = None
        try:
            conn = self.get_fms_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT office FROM dbo.users WHERE id = ?", (row_id,))
            row = cursor.fetchone()
            cursor.close()
            return (row[0] or "").strip() if row else ""
        except Exception:
            return ""
        finally:
            if conn is not None:
                conn.close()

    def update_user_office(self, row_id, office):
        conn = None
        try:
            conn = self.get_fms_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE dbo.users SET office = ? WHERE id = ?", (office, row_id))
            conn.commit()
            cursor.close()
            return True
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update division: {e}")
            return False
        finally:
            if conn is not None:
                conn.close()
    
                
    def open_edit_user_window(self, user_id):
        user = self.user_controller.get_user_edit_data(user_id)

        if not user:
            messagebox.showerror("Error", "User not found")
            return

        edit_win = ctk.CTkToplevel(self)
        edit_win.title("Edit User Permissions")
        edit_win.geometry("400x680")
        edit_win.grab_set()

        frame = ctk.CTkFrame(edit_win)
        frame.pack(fill="both", expand=True, padx=15, pady=15)

        ctk.CTkLabel(frame, text=f"{user[0]} ({user[1]})",
                    font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10)

        
        ctk.CTkLabel(frame, text="Role:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20)

        roles = self.role_controller.getRoles()
        role_names = [role[1] for role in roles]

        role_combo = ctk.CTkComboBox(frame, values=role_names, state="readonly")
        role_combo.pack(fill="x", padx=20, pady=5)

        # set current role
        current_role = user[1]
        role_combo.set(current_role)
        
        
        ctk.CTkLabel(frame, text="Division/Office:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20, pady=(10, 0))

        division_names = self.get_division_options()
        current_office = self.get_user_office(user_id)
        if current_office and current_office not in division_names:
            division_names.append(current_office)

        division_combo = ctk.CTkComboBox(frame, values=division_names, state="readonly")
        division_combo.pack(fill="x", padx=20, pady=5)
        if current_office:
            division_combo.set(current_office)
        else:
            division_combo.set("")


        permission_names = [
            "User_Management",
            "Data_Lists",
            "Fund_Monitoring",
            "Budget_Staff_Interface",
            "Accounting_Staff_Interface",
            "Client_User_Interface",
            "About_Us", 
            "Allotment_List",
            "Chief_Administrative_Officer"
        ]

        perm_vars = {}

        for i, perm in enumerate(permission_names):
            var = ctk.BooleanVar(value=bool(user[i + 2]))
            perm_vars[perm] = var

            ctk.CTkCheckBox(frame, text=perm, variable=var).pack(anchor="w", padx=20, pady=6)
            

        def on_role_change(selected_role):
            role_id = None
            for role in roles:
                if role[1] == selected_role:
                    role_id = role[0]
                    break

            if not role_id:
                return

            role_perms = self.role_controller.get_role_permissions(role_id)

            all_permission = self.permission_controller.fetchPermission()

            # map name → id
            name_to_id = {perm[1]: perm[0] for perm in all_permission}

            for perm_name, var in perm_vars.items():
                perm_id = name_to_id.get(perm_name)
                if perm_id in role_perms:
                    var.set(True)
                else:
                    var.set(False)

        # bind event
        role_combo.configure(command=on_role_change)

        def save_user_permissions():
            selected_role = role_combo.get()
            selected_office = division_combo.get().strip()
            values = [int(var.get()) for var in perm_vars.values()]

            if not selected_office:
                messagebox.showwarning("Warning", "Select a Division/Office")
                return

            success = self.user_controller.update_user_with_role(user_id, selected_role, values)

            if success and self.update_user_office(user_id, selected_office):
                messagebox.showinfo("Success", "User updated successfully!")
                self.load_existing_users()
                edit_win.destroy()
            else:
                messagebox.showerror("Error", "Update failed")

        ctk.CTkButton(frame, text="Save Changes", command=save_user_permissions, fg_color="#27ae60").pack(pady=20)

    def build_users_table(self, parent):
        scroll = ctk.CTkFrame(parent)
        scroll.pack(fill="both", expand=True)

        columns = ("ID", "Name", "User ID", "User Type", "Office", "Permissions")

        self.users_tree = ttk.Treeview(scroll, columns=columns, show="headings", height=20)

        # Columns
        self.users_tree.heading("ID", text="")
        self.users_tree.heading("Name", text="Name")
        self.users_tree.heading("User ID", text="User ID")
        self.users_tree.heading("User Type", text="User Type")
        self.users_tree.heading("Office", text="Office")
        self.users_tree.heading("Permissions", text="Permissions")

        #self.users_tree.column("ID", width=40, anchor="center")
        self.users_tree.column("ID", width=0, stretch=False)
        self.users_tree.column("Name", width=120, anchor="w")
        self.users_tree.column("User ID", width=100, anchor="w")
        self.users_tree.column("User Type", width=120, anchor="w")
        self.users_tree.column("Office", width=100, anchor="w")
        self.users_tree.column("Permissions", width=300, anchor="w")

        self.users_tree.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(scroll, orient="vertical", command=self.users_tree.yview)
        scrollbar.pack(side="right", fill="y")

        self.users_tree.configure(yscroll=scrollbar.set)
    
        self.load_existing_users()

    def load_existing_users(self, use_cached=False):
        if use_cached:
            users = self.existing_users_data
        else:
            users = self.user_controller.load_users_table()
            self.existing_users_data = users

        self.users_tree.delete(*self.users_tree.get_children())

        search_text = self.users_search_entry.get().strip().lower()

        for user in users:
            permission_map = user[5:]

            permission_names = [
                "User_Management", "Data_Lists", "Fund_Monitoring",
                "Budget_Staff_Interface", "Accounting_Staff_Interface",
                "Client_User_Interface", "About_Us", "Allotment_List", "Chief_Administrative_Officer"
            ]

            enabled = [
                permission_names[i]
                for i, bit in enumerate(permission_map)
                if bit
            ]

            perm_text = ", ".join(enabled) if enabled else "No permissions"

            user_row_values = (user[0], user[1], user[2], user[3], user[4], perm_text)

            if search_text != "":
                user_row_text = " ".join(str(cell_value) for cell_value in user_row_values).lower()
                if search_text not in user_row_text:
                    continue

            self.users_tree.insert("", "end", values=user_row_values)
            
            
    def on_users_search_change(self, event):
        self.load_existing_users(use_cached=True)

    def get_permission_names(self, permission_ids):
        all_permission = self.permission_controller.fetchPermission()
        permission_list = {perm[0]: perm[1] for perm in all_permission}
        return [permission_list.get(pid, "") for pid in permission_ids]

    def open_create_user_modal(self):
        modal = ctk.CTkToplevel(self)
        modal.title("Create User")
        modal.geometry("500x650")
        modal.grab_set()

        main_frame = ctk.CTkFrame(modal)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        header = ctk.CTkLabel(main_frame, text="User Management Account", font=ctk.CTkFont(size=18, weight="bold"))
        header.pack(pady=10)

        form_frame = ctk.CTkFrame(main_frame)
        form_frame.pack(fill="x", padx=20, pady=20)

        ctk.CTkLabel(form_frame, text="Name:", font=("Arial", 12)).pack(anchor="w", pady=(12, 0))
        name_entry = ctk.CTkEntry(form_frame, placeholder_text="Full name")
        name_entry.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(form_frame, text="User ID:", font=("Arial", 12)).pack(anchor="w", pady=(12, 0))
        user_id_entry = ctk.CTkEntry(form_frame, placeholder_text="Username")
        user_id_entry.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(form_frame, text="Password:", font=("Arial", 12)).pack(anchor="w", pady=(12, 0))
        password_entry = ctk.CTkEntry(form_frame, placeholder_text="Password", show="*")
        password_entry.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(form_frame, text="Office/Division:", font=("Arial", 12)).pack(anchor="w", pady=(12, 0))
        office_entry = ctk.CTkEntry(form_frame, placeholder_text="e.g. Finance")
        office_entry.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(form_frame, text="Role:", font=("Arial", 12)).pack(anchor="w", pady=(12, 0))

        roles = self.role_controller.getRoles()
        role_names = [role[1] for role in roles]

        role_combo = ctk.CTkComboBox(form_frame, values=role_names, state="readonly")
        role_combo.pack(fill="x", pady=(0, 20))

        def insertUser():
            name = name_entry.get().strip()
            user_id = user_id_entry.get().strip()
            password = password_entry.get().strip()
            office = office_entry.get().strip()
            role_name = role_combo.get()

            if not all([name, user_id, password, office, role_name]):
                messagebox.showwarning("Warning", "Fill all fields")
                return

            hash_password = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

            if self.create_new_user(name, user_id, hash_password, role_name, office):
                CTkMessagebox(title="Success", message="User Created!")
                modal.destroy()
                self.load_existing_users()
            else:
                messagebox.showerror("Error", "Failed to create user")

        ctk.CTkButton(form_frame, text="Insert User", command=insertUser, height=40, width=150).pack(fill="x", padx=5, pady=18)


    def create_new_user(self, name, user_id, password, role_name, office):
        try:
            
            all_roles = self.role_controller.getRoles()
            role_id = None

            for role in all_roles:
                if role[1] == role_name:
                    role_id = role[0]
                    break

            if not role_id:
                messagebox.showerror("Error", "Role not found")
                return False

            role_permission = self.role_controller.get_role_permissions(role_id)
            all_permission = self.permission_controller.fetchPermission()

            # permission_list = {perm[1]: perm[0] for perm in all_permission}
            permission_list = {}

            for perm in all_permission:
                permission_name = perm[1]
                permission_id = perm[0]

                permission_list[permission_name] = permission_id


            map_permission_order = [
                "User_Management",
                "Data_Lists",
                "Fund_Monitoring",
                "Budget_Staff_Interface",
                "Accounting_Staff_Interface",
                "Client_User_Interface",
                "About_Us",
                "Allotment_List",
                "Chief_Administrative_Officer"
            ]

            bits = []
            for p in map_permission_order:
                permission_id = permission_list.get(p)

                if permission_id in role_permission:
                    bit = 1
                else:
                    bit = 0

                bits.append(bit)


            return self.user_controller.insert_user(
                name, user_id, password, role_name, office, bits
            )

        except Exception as e:
            messagebox.showerror("Error", str(e))
            return False
        
    def audit_section_frame(self, parent):
        audit_frame = ctk.CTkFrame(parent)
        audit_frame.pack(fill="both", expand=True, padx=10, pady=10)
    

        audit_header_frame = ctk.CTkFrame(audit_frame, fg_color="transparent")
        audit_header_frame.pack(fill="x", padx=5, pady=10)

        ctk.CTkLabel(audit_header_frame, text="Audit Log", font=ctk.CTkFont(family="Inter", size=22, weight="bold"), text_color="black").pack(side="left", padx=(5, 10))
        self.audit_count_label = ctk.CTkLabel(audit_header_frame, text="", font=ctk.CTkFont(family="Segoe UI", size=13), text_color="gray40")
        self.audit_count_label.pack(side="left", pady=(6, 0))

        filter_frame = ctk.CTkFrame(audit_frame, fg_color="transparent")
        filter_frame.pack(fill="x", padx=5, pady=(0, 5))

        ctk.CTkLabel(filter_frame, text="Action:", font=ctk.CTkFont(family="Inter", size=13, weight="bold"), text_color="black").pack(side="left", padx=(5, 8))
        self.audit_action_filter = ctk.CTkComboBox(filter_frame, values=[audit_log_data.ALL_ACTIONS_FILTER_TEXT], state="readonly", width=160, command=self.on_audit_action_filter_change)
        self.audit_action_filter.set(audit_log_data.ALL_ACTIONS_FILTER_TEXT)
        self.audit_action_filter.pack(side="left")
        
        ctk.CTkLabel(filter_frame, text="Name:", font=ctk.CTkFont(family="Inter", size=13, weight="bold"), text_color="black").pack(side="left", padx=(15, 6))
        self.audit_user_filter = ctk.CTkComboBox(filter_frame, values=[audit_log_data.ALL_USERS_FILTER_TEXT], state="readonly", width=200, command=self.on_audit_user_filter_change,)
        self.audit_user_filter.set(audit_log_data.ALL_USERS_FILTER_TEXT)
        self.audit_user_filter.pack(side="left")

        self.audit_search_entry = ctk.CTkEntry(filter_frame, placeholder_text="Search...", width=350)
        self.audit_search_entry.pack(side="left", padx=(15, 0))
        self.audit_search_entry.bind("<KeyRelease>", self.on_audit_search_change)

        ctk.CTkButton(filter_frame, text="Clear", width=100, fg_color="transparent", border_width=1, border_color="#D3D1C7", text_color="black", command=self.clear_audit_filters).pack(side="left", padx=(10, 0))
        ctk.CTkButton(filter_frame, text="Refresh", width=100, command=lambda: self.load_audit_logs(reset_page=False), text_color="black").pack(side="left", padx=(8, 0))

        self.audit_current_page = 1
        self.audit_total_pages = 1
        self.audit_page_size = audit_log_data.AUDIT_PAGE_SIZE
        self.audit_search_after_id = None
        self.audit_resize_after_id = None

        audit_footer_frame = ctk.CTkFrame(audit_frame, fg_color="transparent")
        audit_footer_frame.pack(side="bottom", fill="x", padx=8, pady=(0, 4))

        ctk.CTkLabel(audit_footer_frame, text="Double-click a row to view details", font=ctk.CTkFont(family="Segoe UI", size=11), text_color="gray50", anchor="w").pack(side="left")

        self.audit_next_button = ctk.CTkButton(audit_footer_frame, text="Next", width=70, command=self.go_to_next_audit_page, text_color="black")
        self.audit_next_button.pack(side="right", padx=(8, 0))
        self.audit_page_label = ctk.CTkLabel(audit_footer_frame, text="", font=ctk.CTkFont(family="Calibri", size=12), text_color="black")
        self.audit_page_label.pack(side="right", padx=(8, 0))
        self.audit_prev_button = ctk.CTkButton(audit_footer_frame, text="Prev", width=70, command=self.go_to_previous_audit_page, text_color="black")
        self.audit_prev_button.pack(side="right")
        
        
        table_frame = ctk.CTkFrame(audit_frame)
        table_frame.pack(fill="both", expand=True, pady=5)

        audit_tree_style = ttk.Style()
        audit_tree_style.configure("Audit.Treeview", rowheight=28, font=("Segoe UI", 10))
        audit_tree_style.configure("Audit.Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=(6, 6))
        audit_tree_style.map("Audit.Treeview", background=[("selected", "#B5D4F4")], foreground=[("selected", "#042C53")])

        column_field_names = [audit_column["field"] for audit_column in audit_log_data.AUDIT_COLUMNS]
        visible_column_fields = audit_log_data.get_visible_column_fields()
        self.audit_tree = ttk.Treeview(table_frame, columns=column_field_names, displaycolumns=visible_column_fields, show="headings", height=5, style="Audit.Treeview")

        for audit_column in audit_log_data.AUDIT_COLUMNS:
            self.audit_tree.heading(audit_column["field"], text=audit_column["heading"], anchor="w")
            self.audit_tree.column(audit_column["field"], width=audit_column["width"], anchor="w")

        audit_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.audit_tree.yview)
        self.audit_tree.configure(yscroll=audit_scrollbar.set)
        self.audit_tree.pack(side="left", fill="both", expand=True)
        audit_scrollbar.pack(side="right", fill="y")

        self.audit_tree.bind("<Double-1>", self.show_audit_details)
        self.audit_tree.bind("<Configure>", self.on_audit_tree_resize)

        self.load_audit_action_options()
        self.load_audit_user_options()
        self.load_audit_logs()
        
    def load_audit_user_options(self):
        database_connection = None
        user_names = []
        try:
            database_connection = self.get_fms_connection()
            user_names = audit_log_data.get_audit_user_names(database_connection)
        except Exception as error:
            messagebox.showerror("Error", f"Failed to load audit users: {error}")
        finally:
            if database_connection is not None:
                database_connection.close()

        filter_values = [audit_log_data.ALL_USERS_FILTER_TEXT] + user_names
        self.audit_user_filter.configure(values=filter_values)

    def on_audit_user_filter_change(self, selected_user):
        self.load_audit_logs()

    def get_selected_audit_user(self):
        selected_user = self.audit_user_filter.get()
        if selected_user == audit_log_data.ALL_USERS_FILTER_TEXT:
            return None
        return selected_user


    def load_audit_action_options(self):
        database_connection = None
        action_names = []
        try:
            database_connection = self.get_fms_connection()
            action_names = audit_log_data.get_audit_action_names(database_connection)
        except Exception as error:
            messagebox.showerror("Error", f"Failed to load audit actions: {error}")
        finally:
            if database_connection is not None:
                database_connection.close()

        filter_values = [audit_log_data.ALL_ACTIONS_FILTER_TEXT] + action_names
        self.audit_action_filter.configure(values=filter_values)

    def on_audit_action_filter_change(self, selected_action):
        self.load_audit_logs()

    def get_selected_audit_action(self):
        selected_action = self.audit_action_filter.get()
        if selected_action == audit_log_data.ALL_ACTIONS_FILTER_TEXT:
            return None
        return selected_action

    def load_audit_logs(self, reset_page=True):
        if reset_page:
            self.audit_current_page = 1

        selected_action_name = self.get_selected_audit_action()
        selected_user_name = self.get_selected_audit_user()
        search_text = self.audit_search_entry.get().strip()
        page_size = self.audit_page_size

        database_connection = None
        try:
            database_connection = self.get_fms_connection()

            total_count = audit_log_data.count_audit_rows(
                database_connection,
                action_name=selected_action_name,
                user_name=selected_user_name,
                search_text=search_text
            )

            total_pages = (total_count + page_size - 1) // page_size
            if total_pages < 1:
                total_pages = 1
            if self.audit_current_page > total_pages:
                self.audit_current_page = total_pages

            formatted_rows = audit_log_data.get_audit_logs(
                database_connection,
                page_number=self.audit_current_page,
                page_size=page_size,
                action_name=selected_action_name,
                user_name=selected_user_name,
                search_text=search_text
            )
        except Exception as error:
            messagebox.showerror("Error", f"Failed to load audit log: {error}")
            return
        finally:
            if database_connection is not None:
                database_connection.close()

        self.audit_total_pages = total_pages
        self.audit_tree.delete(*self.audit_tree.get_children())

        for row_values in formatted_rows:
            self.audit_tree.insert("", "end", values=row_values)

        self.audit_count_label.configure(text=str(total_count) + " records")

        if total_count == 0:
            first_row_number = 0
            last_row_number = 0
        else:
            first_row_number = (self.audit_current_page - 1) * page_size + 1
            last_row_number = first_row_number + len(formatted_rows) - 1

        self.audit_page_label.configure(text="Page " + str(self.audit_current_page) + " of " + str(total_pages) + "  (" + str(first_row_number) + "-" + str(last_row_number) + " of " + str(total_count) + ")")

        if self.audit_current_page > 1:
            self.audit_prev_button.configure(state="normal")
        else:
            self.audit_prev_button.configure(state="disabled")

        if self.audit_current_page < total_pages:
            self.audit_next_button.configure(state="normal")
        else:
            self.audit_next_button.configure(state="disabled")

    def go_to_previous_audit_page(self):
        if self.audit_current_page > 1:
            self.audit_current_page = self.audit_current_page - 1
            self.load_audit_logs(reset_page=False)

    def go_to_next_audit_page(self):
        if self.audit_current_page < self.audit_total_pages:
            self.audit_current_page = self.audit_current_page + 1
            self.load_audit_logs(reset_page=False)

    def on_audit_search_change(self, event):
        if self.audit_search_after_id is not None:
            self.after_cancel(self.audit_search_after_id)
        self.audit_search_after_id = self.after(400, self.run_audit_search)

    def run_audit_search(self):
        self.audit_search_after_id = None
        if self.audit_tree.winfo_exists():
            self.load_audit_logs()

    def on_audit_tree_resize(self, resize_event):
        if self.audit_resize_after_id is not None:
            self.after_cancel(self.audit_resize_after_id)
        self.audit_resize_after_id = self.after(250, self.apply_audit_page_size)

    def apply_audit_page_size(self):
        self.audit_resize_after_id = None
        if not self.audit_tree.winfo_exists():
            return

        tree_pixel_height = self.audit_tree.winfo_height()
        heading_pixel_height = 32
        row_pixel_height = 28

        fitted_row_count = (tree_pixel_height - heading_pixel_height) // row_pixel_height
        if fitted_row_count < 5:
            fitted_row_count = 5
        if fitted_row_count > 200:
            fitted_row_count = 200

        if fitted_row_count == self.audit_page_size:
            return

        first_row_index = (self.audit_current_page - 1) * self.audit_page_size
        self.audit_page_size = fitted_row_count
        self.audit_current_page = first_row_index // self.audit_page_size + 1
        self.load_audit_logs(reset_page=False)

    def clear_audit_filters(self):
        self.audit_action_filter.set(audit_log_data.ALL_ACTIONS_FILTER_TEXT)
        self.audit_user_filter.set(audit_log_data.ALL_USERS_FILTER_TEXT)
        self.audit_search_entry.delete(0, "end")
        self.load_audit_logs()

    
    #original code        
    # def show_audit_details(self, event):
    #     clicked_row_id = self.audit_tree.identify_row(event.y)
    #     if not clicked_row_id:
    #         return

    #     self.audit_tree.selection_set(clicked_row_id)

    #     row_values = self.audit_tree.item(clicked_row_id, "values")
    #     audit_record = audit_log_data.build_audit_record(row_values)
    #     action_key = audit_record["action_name"].strip().upper()
    #     info_rows = []
    #     single_value_rows = None
    #     change_rows = audit_log_data.parse_audit_change_rows(audit_record["details"])

    #     if change_rows is None:
    #         text_details = audit_log_data.parse_audit_text_details(audit_record["details"])
    #         if text_details is not None:
    #             text_info_rows, text_change_rows = text_details
    #             if text_change_rows:
    #                 info_rows = text_info_rows
    #                 change_rows = text_change_rows
    #             else:
    #                 single_value_rows = text_info_rows

    #     # Hide "Reference ORS Number" from the form (the sidebar still shows ORS/BURS NO)
    #     def is_hidden_field(field_name):
    #         normalized_name = str(field_name).lower().replace("_", "").replace(" ", "")
    #         return "reference" in normalized_name and "ors" in normalized_name

    #     if change_rows is not None:
    #         change_rows = [row for row in change_rows if not is_hidden_field(row[0])]
    #     if single_value_rows is not None:
    #         single_value_rows = [row for row in single_value_rows if not is_hidden_field(row[0])]
    #     info_rows = [row for row in info_rows if not is_hidden_field(row[0])]

    #     old_value_style = ("#A32D2D", "#FCEBEB")
    #     new_value_style = ("#27500A", "#EAF3DE")
    #     neutral_value_style = ("black", "#F1EFE8")

    #     table_rows = None
    #     header_texts = []
    #     value_styles = []

    #     if change_rows is not None:
    #         if action_key in audit_log_data.CREATE_ACTION_NAMES:
    #             header_texts = ["Field", "Created value"]
    #             table_rows = [(field_name, new_text) for field_name, old_text, new_text in change_rows]
    #             value_styles = [new_value_style]
    #         elif action_key in audit_log_data.DELETE_ACTION_NAMES:
    #             header_texts = ["Field", "Deleted value"]
    #             table_rows = [(field_name, old_text) for field_name, old_text, new_text in change_rows]
    #             value_styles = [old_value_style]
    #         else:
    #             header_texts = ["Field", "Old value", "New value"]
    #             table_rows = list(change_rows)
    #             value_styles = [old_value_style, new_value_style]
    #     elif single_value_rows:
    #         table_rows = list(single_value_rows)
    #         if action_key in audit_log_data.CREATE_ACTION_NAMES:
    #             header_texts = ["Field", "Created value"]
    #             value_styles = [new_value_style]
    #         elif action_key in audit_log_data.DELETE_ACTION_NAMES:
    #             header_texts = ["Field", "Deleted value"]
    #             value_styles = [old_value_style]
    #         else:
    #             header_texts = ["Field", "Value"]
    #             value_styles = [neutral_value_style]

    #     detail_window = ctk.CTkToplevel(self)
    #     detail_window.title("Audit Information Details")
    #     detail_window.geometry("900x520")
    #     detail_window.minsize(760, 420)
    #     detail_window.transient(self)
    #     detail_window.after(100, detail_window.grab_set)
    #     detail_window.bind("<Escape>", lambda escape_event: detail_window.destroy())

    #     if action_key in audit_log_data.CREATE_ACTION_NAMES:
    #         badge_text_color = "#27500A"
    #         badge_background_color = "#EAF3DE"
    #     elif action_key in audit_log_data.DELETE_ACTION_NAMES:
    #         badge_text_color = "#A32D2D"
    #         badge_background_color = "#FCEBEB"
    #     else:
    #         badge_text_color = "#7A4B00"
    #         badge_background_color = "#FFF1D6"

    #     user_full_name_text = audit_record["user_full_name"]

    #     sidebar_frame = ctk.CTkFrame(detail_window, width=230, corner_radius=0, fg_color="#F4F4F2")
    #     sidebar_frame.pack(side="left", fill="y")
    #     sidebar_frame.pack_propagate(False)

    #     ctk.CTkLabel(sidebar_frame, text=user_full_name_text, font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), text_color="black", anchor="w", justify="left", wraplength=190).pack(fill="x", padx=18, pady=(22, 0))
    #     ctk.CTkLabel(sidebar_frame, text=audit_record["action_name"].upper(), font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color=badge_text_color, fg_color=badge_background_color, corner_radius=10, width=80, height=24).pack(anchor="w", padx=18, pady=(8, 14))

    #     sidebar_items = [
    #         ("DATE / TIME", audit_record["created_at"]),
    #         ("TABLE", audit_record["table_name"]),
    #         ("RECORD ID", audit_record["record_id"]),
    #     ]

    #     ors_label_text = "ORS/BURS NO"
    #     ors_number_text = audit_log_data.find_ors_number(audit_record["details"])
    #     if ors_number_text == "" and "Obligation Table" in audit_record["table_name"]:
    #         lookup_connection = None
    #         try:
    #             lookup_connection = self.get_fms_connection()
    #             ors_number_text = audit_log_data.lookup_obligation_ors(lookup_connection, audit_record["record_id"])
    #             if ors_number_text != "":
    #                 ors_label_text = "ORS/BURS NO (CURRENT)"
    #         except Exception as lookup_error:
    #             print("ORS LOOKUP ERROR:", lookup_error)
    #         finally:
    #             if lookup_connection is not None:
    #                 lookup_connection.close()

    #     if ors_number_text != "":
    #         sidebar_items.append((ors_label_text, ors_number_text))
            
    #     project_label_text = "PROJECT DESCRIPTION"
    #     project_description_text = ""
    #     if "Allotment Table" in audit_record["table_name"]:
    #         project_description_text = audit_log_data.find_project_description(audit_record["details"])
    #         if project_description_text == "":
    #             lookup_connection = None
    #             try:
    #                 lookup_connection = self.get_fms_connection()
    #                 project_description_text = audit_log_data.lookup_allotment_project_description(lookup_connection, audit_record["record_id"])
    #                 if project_description_text != "":
    #                     project_label_text = "PROJECT DESCRIPTION (CURRENT)"
    #             except Exception as lookup_error:
    #                 print("PROJECT DESCRIPTION LOOKUP ERROR:", lookup_error)
    #             finally:
    #                 if lookup_connection is not None:
    #                     lookup_connection.close()

    #     project_description_text = " ".join(project_description_text.split())
    #     if project_description_text != "":
    #         sidebar_items.append((project_label_text, project_description_text))
            
        
    #     if "Earmark Table" in audit_record["table_name"]:
    #         linked_allotment_text = ""
    #         earmark_summary = {}
    #         lookup_connection = None
    #         try:
    #             lookup_connection = self.get_fms_connection()
    #             linked_allotment_id = audit_log_data.find_earmark_allotment_id(audit_record["details"])
    #             linked_allotment_text = audit_log_data.lookup_earmark_allotment_project(
    #                 lookup_connection, audit_record["record_id"], linked_allotment_id
    #             )
    #             earmark_summary = audit_log_data.lookup_earmark_summary(
    #                 lookup_connection, audit_record["record_id"]
    #             )
    #         except Exception as lookup_error:
    #             print("EARMARK LOOKUP ERROR:", lookup_error)
    #         finally:
    #             if lookup_connection is not None:
    #                 lookup_connection.close()

    #         linked_allotment_text = " ".join(linked_allotment_text.split())
    #         if linked_allotment_text != "":
    #             sidebar_items.append(("LINKED ALLOTMENT", linked_allotment_text))

    #         if earmark_summary:
    #             sidebar_items.append(("EARMARK NO", earmark_summary["earmark_no"]))
    #             sidebar_items.append(("REQUISITIONIST", earmark_summary["requisitionist"]))
    #             sidebar_items.append(("EARMARK AMOUNT (CURRENT)", earmark_summary["amount"]))
    #             sidebar_items.append(("EARMARK STATUS (CURRENT)", earmark_summary["status"]))
    #             sidebar_items.append(("LINKED OBLIGATIONS", earmark_summary["obligation_count"] + " (total " + earmark_summary["obligation_total"] + ")"))

    #     if "Obligation Table" in audit_record["table_name"]:
    #         linked_allotment_text = ""
    #         lookup_connection = None
    #         try:
    #             lookup_connection = self.get_fms_connection()
    #             linked_allotment_id = audit_log_data.find_earmark_allotment_id(audit_record["details"])
    #             linked_allotment_text = audit_log_data.lookup_obligation_allotment_project(
    #                 lookup_connection, audit_record["record_id"], linked_allotment_id
    #             )
    #         except Exception as lookup_error:
    #             print("OBLIGATION ALLOTMENT LOOKUP ERROR:", lookup_error)
    #         finally:
    #             if lookup_connection is not None:
    #                 lookup_connection.close()

    #         linked_allotment_text = " ".join(linked_allotment_text.split())
    #         if linked_allotment_text != "":
    #             sidebar_items.append(("LINKED ALLOTMENT", linked_allotment_text))
        

    #     for sidebar_label, sidebar_value in sidebar_items:
    #         ctk.CTkLabel(sidebar_frame, text=sidebar_label, font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), text_color="gray45", anchor="w").pack(fill="x", padx=18, pady=(10, 0))
    #         ctk.CTkLabel(sidebar_frame, text=sidebar_value, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="black", anchor="w", justify="left", wraplength=190).pack(fill="x", padx=18)

    #     content_frame = ctk.CTkFrame(detail_window, fg_color="transparent")
    #     content_frame.pack(side="left", fill="both", expand=True)

    #     footer_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
    #     footer_frame.pack(side="bottom", fill="x", padx=18, pady=(0, 16))

    #     ctk.CTkLabel(footer_frame, text="Press Esc to close", font=ctk.CTkFont(family="Segoe UI", size=11), text_color="gray50").pack(side="left")
    #     ctk.CTkButton(footer_frame, text="Close", width=100, command=detail_window.destroy).pack(side="right")

    #     if table_rows is None:
    #         section_title_text = "Details"
    #     else:
    #         section_title_text = "Changes (" + str(len(table_rows)) + " fields)"

    #     ctk.CTkLabel(content_frame, text=section_title_text, font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"), text_color="gray20", anchor="w").pack(fill="x", padx=18, pady=(18, 6))

    #     for info_field_name, info_value_text in info_rows:
    #         ctk.CTkLabel(content_frame, text=info_field_name + ": " + info_value_text, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="black", anchor="w", justify="left", wraplength=600).pack(fill="x", padx=18, pady=(2, 0))

    #     table_frame = ctk.CTkScrollableFrame(content_frame, fg_color="transparent")
    #     table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 8))

    #     if table_rows is None:
    #         raw_details_box = ctk.CTkTextbox(table_frame, height=240, wrap="word", font=ctk.CTkFont(family="Consolas", size=12), fg_color="#F8F8F6")
    #         raw_details_box.pack(fill="both", expand=True)
    #         raw_details_box.insert("1.0", audit_record["details"])
    #         raw_details_box.configure(state="disabled")
    #     else:
    #         if len(value_styles) == 1:
    #             value_wraplength = 540
    #         else:
    #             value_wraplength = 260

    #         for row_cells in table_rows:
    #             field_display_name = str(row_cells[0]).replace("_", " ").title()

    #             field_card = ctk.CTkFrame(table_frame, corner_radius=8, fg_color="white", border_width=1, border_color="#E0DED6")
    #             field_card.pack(fill="x", padx=6, pady=4)
    #             ctk.CTkLabel(field_card, text=field_display_name, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="gray25", anchor="w").pack(fill="x", padx=12, pady=(8, 2))

    #             values_frame = ctk.CTkFrame(field_card, fg_color="transparent")
    #             values_frame.pack(fill="x", padx=8, pady=(0, 10))

    #             for value_index, value_text in enumerate(row_cells[1:]):
    #                 values_frame.grid_columnconfigure(value_index, weight=1, uniform="vals")
    #                 value_text_color, value_background_color = value_styles[value_index]
    #                 if str(value_text).strip() == "":
    #                     display_value_text = "—"
    #                 else:
    #                     display_value_text = value_text

    #                 value_cell = ctk.CTkFrame(values_frame, corner_radius=6, fg_color=value_background_color)
    #                 value_cell.grid(row=0, column=value_index, sticky="nsew", padx=4)

    #                 ctk.CTkLabel(value_cell, text=header_texts[value_index + 1].upper(), font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), text_color=value_text_color, anchor="w").pack(fill="x", padx=10, pady=(6, 0))
    #                 ctk.CTkLabel(value_cell, text=display_value_text, font=ctk.CTkFont(family="Segoe UI", size=12), text_color=value_text_color, anchor="w", justify="left", wraplength=value_wraplength).pack(fill="x", padx=10, pady=(0, 8))
    #Original


    def show_audit_details(self, event):
        clicked_row_id = self.audit_tree.identify_row(event.y)
        if not clicked_row_id:
            return

        self.audit_tree.selection_set(clicked_row_id)

        row_values = self.audit_tree.item(clicked_row_id, "values")
        audit_record = audit_log_data.build_audit_record(row_values)
        action_key = audit_record["action_name"].strip().upper()
        info_rows = []
        single_value_rows = None
        change_rows = audit_log_data.parse_audit_change_rows(audit_record["details"])

        if change_rows is None:
            text_details = audit_log_data.parse_audit_text_details(audit_record["details"])
            if text_details is not None:
                text_info_rows, text_change_rows = text_details
                if text_change_rows:
                    info_rows = text_info_rows
                    change_rows = text_change_rows
                else:
                    single_value_rows = text_info_rows
                    
        comparison_summary_items = []

        if "Comparison" in audit_record["table_name"]:
            comparison_parsed = audit_log_data.parse_comparison_audit_details(audit_record["details"])
            if comparison_parsed is not None:
                comparison_info_rows, comparison_change_rows = comparison_parsed
                info_rows = comparison_info_rows
                change_rows = comparison_change_rows
                single_value_rows = None

            comparison_reference_values = {}

            for comparison_field_name, comparison_field_value in info_rows:
                comparison_reference_values[comparison_field_name] = comparison_field_value

            if change_rows is not None:
                for comparison_field_name, comparison_old_value, comparison_new_value in change_rows:
                    comparison_reference_values[comparison_field_name] = comparison_old_value

            for comparison_field_name in ["Year", "Division/Office", "Links"]:
                if comparison_field_name in comparison_reference_values:
                    comparison_summary_items.append(
                        (comparison_field_name.upper(), comparison_reference_values[comparison_field_name])
                    )

            info_rows = []

        # Hide "Reference ORS Number"
        def is_hidden_field(field_name):
            normalized_name = str(field_name).lower().replace("_", "").replace(" ", "")
            if "reference" in normalized_name and "ors" in normalized_name:
                return True
            if normalized_name == "allotmentid" and "Obligation Table" in audit_record["table_name"]:
                return True
            if "pr monitoring" in audit_record["table_name"].lower() and normalized_name in ("earmarkno", "allotmentid"):
                return True
            if "user" in audit_record["table_name"].lower() and "role" not in audit_record["table_name"].lower() and normalized_name in ("editeduser", "edituser", "updateduser"):
                return True
            return "reference" in normalized_name and "projectdescription" in normalized_name

        if change_rows is not None:
            change_rows = [row for row in change_rows if not is_hidden_field(row[0])]
        if single_value_rows is not None:
            single_value_rows = [row for row in single_value_rows if not is_hidden_field(row[0])]
        info_rows = [row for row in info_rows if not is_hidden_field(row[0])]

        old_value_style = ("#A32D2D", "#FCEBEB")
        new_value_style = ("#27500A", "#EAF3DE")
        neutral_value_style = ("black", "#F1EFE8")

        table_rows = None
        header_texts = []
        value_styles = []

        if change_rows is not None:
            if action_key in audit_log_data.CREATE_ACTION_NAMES:
                header_texts = ["Field", "Created value"]
                table_rows = [(field_name, new_text) for field_name, old_text, new_text in change_rows]
                value_styles = [new_value_style]
            elif action_key in audit_log_data.DELETE_ACTION_NAMES:
                header_texts = ["Field", "Deleted value"]
                table_rows = [(field_name, old_text) for field_name, old_text, new_text in change_rows]
                value_styles = [old_value_style]
            else:
                header_texts = ["Field", "Old value", "New value"]
                table_rows = list(change_rows)
                value_styles = [old_value_style, new_value_style]
        elif single_value_rows:
            table_rows = list(single_value_rows)
            if action_key in audit_log_data.CREATE_ACTION_NAMES:
                header_texts = ["Field", "Created value"]
                value_styles = [new_value_style]
            elif action_key in audit_log_data.DELETE_ACTION_NAMES:
                header_texts = ["Field", "Deleted value"]
                value_styles = [old_value_style]
            else:
                header_texts = ["Field", "Value"]
                value_styles = [neutral_value_style]

        detail_window = ctk.CTkToplevel(self)
        detail_window.title("Audit Information Details")
        detail_window.minsize(950, 600)
        detail_window.transient(self)
        detail_window.after(100, detail_window.grab_set)
        detail_window.bind("<Escape>", lambda escape_event: detail_window.destroy())

        # Center the window on screen
        detail_window.update_idletasks()
        screen_width = detail_window.winfo_screenwidth()
        screen_height = detail_window.winfo_screenheight()
        window_width = 800
        window_height = 560
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        detail_window.geometry(f"{window_width}x{window_height}+{x}+{y}")

        if action_key in audit_log_data.CREATE_ACTION_NAMES:
            badge_text_color = "#27500A"
            badge_background_color = "#EAF3DE"
        elif action_key in audit_log_data.DELETE_ACTION_NAMES:
            badge_text_color = "#A32D2D"
            badge_background_color = "#FCEBEB"
        elif action_key in ("IMPORT", "EXPORT"):
            badge_text_color = "#0C447C"
            badge_background_color = "#E6F1FB"
        else:
            badge_text_color = "#7A4B00"
            badge_background_color = "#FFF1D6"

        user_full_name_text = audit_record["user_full_name"]

        sidebar_frame = ctk.CTkFrame(detail_window, width=230, corner_radius=0, fg_color="#F4F4F2")
        sidebar_frame.pack(side="left", fill="y")
        sidebar_frame.pack_propagate(False)

        ctk.CTkLabel(sidebar_frame, text=user_full_name_text, font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), text_color="black", anchor="w", justify="left", wraplength=190).pack(fill="x", padx=18, pady=(22, 0))
        ctk.CTkLabel(sidebar_frame, text=audit_record["action_name"].upper(), font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color=badge_text_color, fg_color=badge_background_color, corner_radius=10, width=80, height=24).pack(anchor="w", padx=18, pady=(8, 14))

        earmark_summary_items = []
        budget_summary_items = []
        obligation_earmark_record = {}
        obligation_earmark_items = []
        table_name_lower = audit_record["table_name"].lower()
        is_bfar_allotment_log = "bfar reporting" in table_name_lower and "allotment" in table_name_lower
        is_bfar_obligation_log = "bfar reporting" in table_name_lower and "obligation" in table_name_lower
        is_allotment_table_log = "Allotment Table" in audit_record["table_name"] and not is_bfar_allotment_log
        is_budget_utilization_log = ("Budget Utilization" in audit_record["table_name"] and "Earmark" not in audit_record["table_name"]) or is_bfar_allotment_log
        is_allotment_create_log = is_budget_utilization_log and (is_allotment_table_log or is_bfar_allotment_log) and action_key in audit_log_data.CREATE_ACTION_NAMES
        is_disbursement_log = "Cashier and Accounting" in audit_record["table_name"] and "Disbursement Table" in audit_record["table_name"]
        is_user_management_log = "user" in table_name_lower and "role" not in table_name_lower and not is_budget_utilization_log and not is_disbursement_log
        is_newsfeed_log = "news" in table_name_lower or "latest update" in table_name_lower or "what's new" in table_name_lower or "whats new" in table_name_lower
        is_staff_directory_log = "staff directory" in table_name_lower.replace("_", " ")
        is_division_office_log = "division office" in table_name_lower.replace("_", " ").replace("-", " ").replace("/", " ") and "comparison" not in table_name_lower
        is_uacs_table_log = "data lists" in table_name_lower and "uacs" in table_name_lower
        is_funding_source_log = "data list" in table_name_lower and "fund" in table_name_lower and "budget utilization" not in table_name_lower and "earmark" not in table_name_lower
        is_pap_mfo_log = "data list" in table_name_lower and "pap" in table_name_lower and "mfo" in table_name_lower and "budget utilization" not in table_name_lower and "earmark" not in table_name_lower
        is_payee_creditor_log = "data list" in table_name_lower and ("payee" in table_name_lower or "creditor" in table_name_lower) and "budget utilization" not in table_name_lower and "earmark" not in table_name_lower
        is_data_list_transfer_log = "data list" in table_name_lower and action_key in ("IMPORT", "EXPORT")
        is_budget_transfer_log = action_key in ("IMPORT", "EXPORT") and ("obligations table" in table_name_lower or "budget utilization" in table_name_lower or "bfar reporting" in table_name_lower)
        earmark_reference_title_text = "Earmark - Reference Record"
        
        
        sidebar_items = [
            ("DATE / TIME", audit_record["created_at"]),
            ("TABLE", audit_record["table_name"]),
        ]
        if "Comparison" not in audit_record["table_name"] and not is_budget_utilization_log and not is_data_list_transfer_log and not is_budget_transfer_log:
            sidebar_items.append(("RECORD ID", audit_record["record_id"]))

        ors_label_text = "ORS/BURS NO"
        ors_number_text = audit_log_data.find_ors_number(audit_record["details"])
        if ors_number_text == "" and "Obligation Table" in audit_record["table_name"]:
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                ors_number_text = audit_log_data.lookup_obligation_ors(lookup_connection, audit_record["record_id"])
                if ors_number_text != "":
                    ors_label_text = "ORS/BURS NO (CURRENT)"
            except Exception as lookup_error:
                print("ORS LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

        if ors_number_text != "":
            sidebar_items.append((ors_label_text, ors_number_text))

        project_label_text = "PROJECT DESCRIPTION"
        project_description_text = ""
        if is_allotment_table_log and not is_allotment_create_log:
            project_description_text = audit_log_data.find_project_description(audit_record["details"])
            if project_description_text == "":
                lookup_connection = None
                try:
                    lookup_connection = self.get_fms_connection()
                    project_description_text = audit_log_data.lookup_allotment_project_description(lookup_connection, audit_record["record_id"])
                    if project_description_text != "":
                        project_label_text = "PROJECT DESCRIPTION (CURRENT)"
                except Exception as lookup_error:
                    print("PROJECT DESCRIPTION LOOKUP ERROR:", lookup_error)
                finally:
                    if lookup_connection is not None:
                        lookup_connection.close()

        project_description_text = " ".join(project_description_text.split())
        if project_description_text != "":
            sidebar_items.append((project_label_text, project_description_text))
            
        
        if "Earmark Table" in audit_record["table_name"]:
            obligation_allotment_summary = {}
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                linked_allotment_id = audit_log_data.find_earmark_allotment_id(audit_record["details"])

                if not linked_allotment_id:
                    earmark_current_record = audit_log_data.lookup_earmark_full_record(
                        lookup_connection, audit_record["record_id"]
                    )
                    if earmark_current_record:
                        linked_allotment_id = earmark_current_record.get("allotment_id", "")
                obligation_allotment_summary = audit_log_data.lookup_obligation_allotment_summary(
                    lookup_connection, audit_record["record_id"], linked_allotment_id
                )
            except Exception as lookup_error:
                print("EARMARK ALLOTMENT LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

            if obligation_allotment_summary:
                budget_summary_items.append(("DIVISION", obligation_allotment_summary["division"]))
                budget_summary_items.append(("ALLOTMENT DATE", obligation_allotment_summary["date_created"]))
                budget_summary_items.append(("UACS CODE", obligation_allotment_summary["uacs_code"]))
                budget_summary_items.append(("UACS DESCRIPTION", obligation_allotment_summary["uacs_description"]))
                budget_summary_items.append(("FUNDING SOURCE", obligation_allotment_summary["funding_source"]))
                budget_summary_items.append(("ALLOTMENT AMOUNT", obligation_allotment_summary["amount"]))
                budget_summary_items.append(("PROJECT DESCRIPTION", obligation_allotment_summary["project_description"]))
                
        if "pr monitoring" in audit_record["table_name"].lower():
            pr_allotment_id = audit_log_data.find_earmark_allotment_id(audit_record["details"])
            pr_earmark_no = audit_log_data.find_earmark_no(audit_record["details"])
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                obligation_earmark_record = audit_log_data.lookup_earmark_full_record(
                    lookup_connection, audit_record["record_id"]
                )
                if not obligation_earmark_record:
                    obligation_earmark_record = audit_log_data.lookup_obligation_earmark_record(
                        lookup_connection, "", pr_allotment_id, pr_earmark_no
                    )
            except Exception as lookup_error:
                print("PR MONITORING EARMARK LOOKUP ERROR:", lookup_error)
                obligation_earmark_record = {}
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

        if "Obligation Table" in audit_record["table_name"]:
            obligation_allotment_summary = {}
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                linked_allotment_id = audit_log_data.find_earmark_allotment_id(audit_record["details"])
                obligation_allotment_summary = audit_log_data.lookup_obligation_allotment_summary(
                    lookup_connection, audit_record["record_id"], linked_allotment_id
                )

                if not is_budget_utilization_log:
                    linked_en_no = audit_log_data.find_obligation_en_no(audit_record["details"])
                    obligation_earmark_record = audit_log_data.lookup_obligation_earmark_record(
                        lookup_connection, audit_record["record_id"], linked_allotment_id, linked_en_no
                    )
            except Exception as lookup_error:
                print("OBLIGATION ALLOTMENT LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

            if obligation_allotment_summary:
                budget_summary_items.append(("DIVISION", obligation_allotment_summary["division"]))
                budget_summary_items.append(("ALLOTMENT DATE", obligation_allotment_summary["date_created"]))
                budget_summary_items.append(("UACS CODE", obligation_allotment_summary["uacs_code"]))
                budget_summary_items.append(("UACS DESCRIPTION", obligation_allotment_summary["uacs_description"]))
                budget_summary_items.append(("FUNDING SOURCE", obligation_allotment_summary["funding_source"]))
                budget_summary_items.append(("PROJECT DESCRIPTION", obligation_allotment_summary["project_description"]))

        if obligation_earmark_record:
            obligation_earmark_items.append(("EARMARK NO", obligation_earmark_record["earmark_no"]))
            obligation_earmark_items.append(("DATE CREATED", obligation_earmark_record["date_created"]))
            obligation_earmark_items.append(("REQUISITIONIST", obligation_earmark_record["requisitionist"]))
            obligation_earmark_items.append(("STATUS", obligation_earmark_record["status"]))
            obligation_earmark_items.append(("AMOUNT", obligation_earmark_record["amount"]))
            obligation_earmark_items.append(("PARTICULARS", obligation_earmark_record["particulars"]))
            obligation_earmark_items.append(("REMARKS", obligation_earmark_record["remarks"]))

        # fetch the full record and display OLD VALUES + CHANGES sections
        old_values_rows = []
        changes_rows = []
        is_obligation_update_action = action_key not in audit_log_data.CREATE_ACTION_NAMES and action_key not in audit_log_data.DELETE_ACTION_NAMES

        if is_disbursement_log:
            earmark_reference_title_text = "Obligation - Reference Record"
            linked_obligation_record = {}
            linked_funding_source_text = ""
            disbursement_full_record = {}
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                linked_obligation_id = audit_log_data.lookup_disbursement_obligation_id(
                    lookup_connection, audit_record["record_id"], audit_log_data.find_ors_number(audit_record["details"])
                )
                if linked_obligation_id != "":
                    linked_obligation_record = audit_log_data.lookup_obligation_full_record(lookup_connection, linked_obligation_id)
                    funding_allotment_summary = audit_log_data.lookup_obligation_allotment_summary(lookup_connection, linked_obligation_id)
                    if funding_allotment_summary:
                        linked_funding_source_text = funding_allotment_summary["funding_source"]
                if change_rows is not None and is_obligation_update_action:
                    disbursement_full_record = audit_log_data.lookup_disbursement_full_record(lookup_connection, audit_record["record_id"])
            except Exception as lookup_error:
                print("DISBURSEMENT REFERENCE LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

            if linked_obligation_record:
                obligation_earmark_items.append(("ORS/BURS NO", linked_obligation_record["ors_burs_no"]))
                obligation_earmark_items.append(("FUNDING SOURCE", linked_funding_source_text))
                obligation_earmark_items.append(("EN NO", linked_obligation_record["en_no"]))
                obligation_earmark_items.append(("OBLIGATION DATE", linked_obligation_record["date_created"]))
                obligation_earmark_items.append(("PAYEE", linked_obligation_record["payee"]))
                obligation_earmark_items.append(("AMOUNT", linked_obligation_record["amount"]))
                obligation_earmark_items.append(("PARTICULARS", linked_obligation_record["particulars"]))
                obligation_earmark_items.append(("REMARKS", linked_obligation_record["remarks"]))

            if disbursement_full_record:
                disbursement_field_key_map = {
                    "date": "date_created",
                    "dv no": "dv_no",
                    "particulars": "particulars",
                    "amount": "amount",
                    "remarks": "remarks",
                }

                def format_disbursement_value(database_key, field_value):
                    clean_value = " ".join(str(field_value).split())
                    if database_key == "amount":
                        try:
                            return f"{float(clean_value.replace(',', '')):,.2f}"
                        except ValueError:
                            return clean_value
                    return clean_value

                changed_old_values = {}
                changed_new_values = {}
                for change_row in change_rows:
                    audit_field_key = str(change_row[0]).strip().lower().replace("_", " ")
                    database_key = disbursement_field_key_map.get(audit_field_key, audit_field_key)
                    changed_old_values[database_key] = format_disbursement_value(database_key, change_row[1])
                    if len(change_row) > 2:
                        changed_new_values[database_key] = format_disbursement_value(database_key, change_row[2])
                    else:
                        changed_new_values[database_key] = ""

                old_values_rows = []
                for display_name, database_key in [
                    ("Date", "date_created"),
                    ("DV No", "dv_no"),
                    ("Particulars", "particulars"),
                    ("Amount", "amount"),
                    ("Remarks", "remarks"),
                ]:
                    if database_key in changed_old_values:
                        old_values_rows.append((display_name, changed_old_values[database_key]))
                    else:
                        old_values_rows.append((display_name, disbursement_full_record.get(database_key, "")))

                changes_rows = []
                for change_row in change_rows:
                    audit_field_key = str(change_row[0]).strip().lower().replace("_", " ")
                    database_key = disbursement_field_key_map.get(audit_field_key, audit_field_key)
                    changes_rows.append((str(change_row[0]).replace("_", " ").title(), changed_new_values.get(database_key, "")))
                    
        if is_user_management_log:
            earmark_reference_title_text = "User - Reference Record"
            user_reference_record = {}
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                user_reference_record = audit_log_data.lookup_user_reference_record(
                    lookup_connection, audit_record["record_id"], audit_record["details"]
                )
            except Exception as lookup_error:
                print("USER REFERENCE LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

            if user_reference_record:
                obligation_earmark_items.append(("NAME", user_reference_record["name"]))
                obligation_earmark_items.append(("USER ID", user_reference_record["user_id"]))
                obligation_earmark_items.append(("USER TYPE", user_reference_record["user_type"]))
                obligation_earmark_items.append(("OFFICE", user_reference_record["office"]))

        if is_newsfeed_log:
            earmark_reference_title_text = "News Feed - Reference Record"
            newsfeed_keywords = ("title", "headline", "subject", "version", "category", "posted", "author", "date", "feature")
            if table_rows is not None:
                for newsfeed_row in table_rows:
                    newsfeed_field_text = str(newsfeed_row[0]).replace("_", " ")
                    newsfeed_field_lower = newsfeed_field_text.lower()
                    newsfeed_value_text = ""
                    if len(newsfeed_row) > 1:
                        newsfeed_value_text = " ".join(str(newsfeed_row[1]).split())
                    is_reference_field = False
                    for newsfeed_keyword in newsfeed_keywords:
                        if newsfeed_keyword in newsfeed_field_lower:
                            is_reference_field = True
                    if is_reference_field:
                        obligation_earmark_items.append((newsfeed_field_text.upper(), newsfeed_value_text))

                if not obligation_earmark_items:
                    for newsfeed_row in table_rows[:3]:
                        newsfeed_field_text = str(newsfeed_row[0]).replace("_", " ")
                        newsfeed_value_text = ""
                        if len(newsfeed_row) > 1:
                            newsfeed_value_text = " ".join(str(newsfeed_row[1]).split())
                        obligation_earmark_items.append((newsfeed_field_text.upper(), newsfeed_value_text))

        if "Obligation Table" in audit_record["table_name"] and change_rows is not None and (is_budget_utilization_log or is_obligation_update_action):
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                full_record = audit_log_data.lookup_obligation_full_record(lookup_connection, audit_record["record_id"])
                if full_record:
                    # Map audit log field names (as they appear in the audit details) to database field keys
                    field_key_map = {
                        "id": "id",
                        "allotment id": "allotment_id",
                        "obligation date": "date_created",
                        "en no": "en_no",
                        "ors/burs no": "ors_burs_no",
                        "payee": "payee",
                        "obligation particulars": "particulars",
                        "obligation amount": "amount",
                        "obligation remarks": "remarks",
                        "centrally managed": "centrally_managed",
                        "mfo_pap": "mfo_pap",
                    }

                    # Map changed field names to their pre-update and new values from audit log
                    # Use the field_key_map to convert audit log field names to DB keys
                    changed_old_values = {}
                    changed_new_values = {}
                    for change_row in change_rows:
                        audit_field_key = str(change_row[0]).strip().lower()
                        db_key = field_key_map.get(audit_field_key, audit_field_key)
                        changed_old_values[db_key] = " ".join(str(change_row[1]).split())
                        changed_new_values[db_key] = " ".join(str(change_row[2]).split()) if len(change_row) > 2 else ""

                    # Build OLD VALUES: use audit log old values for changed fields,
                    # fall back to current DB only for fields not in the audit log
                    old_values_rows = []
                    for display_name, db_key in [
                        ("ID", "id"),
                        ("Allotment ID", "allotment_id"),
                        ("Obligation Date", "date_created"),
                        ("EN No", "en_no"),
                        ("ORS/BURS No", "ors_burs_no"),
                        ("Payee", "payee"),
                        ("Obligation Particulars", "particulars"),
                        ("Obligation Amount", "amount"),
                        ("Obligation Remarks", "remarks"),
                        ("Centrally Managed", "centrally_managed"),
                    ]:
                        if db_key in changed_old_values:
                            old_values_rows.append((display_name, changed_old_values[db_key]))
                        else:
                            # Field not changed - use current DB value
                            old_values_rows.append((display_name, full_record.get(db_key, "")))

                    # CHANGES: only the modified field(s), with their new values
                    changes_rows = [
                        (str(change_row[0]).replace("_", " ").title(),
                         changed_new_values.get(field_key_map.get(str(change_row[0]).strip().lower(), str(change_row[0]).strip().lower()), ""))
                        for change_row in change_rows
                    ]
            except Exception as lookup_error:
                print("OBLIGATION FULL RECORD LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

        if "pr monitoring" in audit_record["table_name"].lower() and change_rows is not None and is_obligation_update_action:
            old_values_rows = [
                (str(change_row[0]).replace("_", " ").title(), " ".join(str(change_row[1]).split()))
                for change_row in change_rows
            ]
            changes_rows = [
                (str(change_row[0]).replace("_", " ").title(), " ".join(str(change_row[2]).split()))
                for change_row in change_rows
            ]
            
        if "Earmark Table" in audit_record["table_name"] and change_rows is not None:
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                full_record = audit_log_data.lookup_earmark_full_record(lookup_connection, audit_record["record_id"])
                if full_record:
                    # Map audit log field names (as they appear in the audit details) to database field keys
                    field_key_map = {
                        "id": "id",
                        "allotment id": "allotment_id",
                        "date created": "date_created",
                        "earmark no": "earmark_no",
                        "requisitionist": "requisitionist",
                        "particulars": "particulars",
                        "amount": "amount",
                        "remarks": "remarks",
                        "status": "status",
                    }

                    # Map changed field names to their pre-update and new values from audit log
                    # Use the field_key_map to convert audit log field names to DB keys
                    changed_old_values = {}
                    changed_new_values = {}
                    for change_row in change_rows:
                        audit_field_key = str(change_row[0]).strip().lower()
                        db_key = field_key_map.get(audit_field_key, audit_field_key)
                        changed_old_values[db_key] = " ".join(str(change_row[1]).split())
                        changed_new_values[db_key] = " ".join(str(change_row[2]).split()) if len(change_row) > 2 else ""

                    # Build OLD VALUES: use audit log old values for changed fields,
                    # fall back to current DB only for fields not in the audit log
                    old_values_rows = []
                    for display_name, db_key in [
                        ("ID", "id"),
                        ("Allotment ID", "allotment_id"),
                        ("Date Created", "date_created"),
                        ("Earmark No", "earmark_no"),
                        ("Requisitionist", "requisitionist"),
                        ("Particulars", "particulars"),
                        ("Amount", "amount"),
                        ("Remarks", "remarks"),
                        ("Status", "status"),
                    ]:
                        if db_key in changed_old_values:
                            old_values_rows.append((display_name, changed_old_values[db_key]))
                        else:
                            # Field not changed - use current DB value
                            old_values_rows.append((display_name, full_record.get(db_key, "")))

                    # CHANGES: only the modified field(s), with their new values
                    changes_rows = [
                        (str(change_row[0]).replace("_", " ").title(),
                         changed_new_values.get(field_key_map.get(str(change_row[0]).strip().lower(), str(change_row[0]).strip().lower()), ""))
                        for change_row in change_rows
                    ]
            except Exception as lookup_error:
                print("EARMARK FULL RECORD LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

        if is_budget_utilization_log and "Obligation Table" not in audit_record["table_name"]:
            card_label_names = ("ORS/BURS NO", "ORS/BURS NO (CURRENT)", "PROJECT DESCRIPTION", "PROJECT DESCRIPTION (CURRENT)", "LINKED ALLOTMENT")
            remaining_sidebar_items = []
            for sidebar_item in sidebar_items:
                if sidebar_item[0] in card_label_names:
                    if sidebar_item[0] == "LINKED ALLOTMENT":
                        budget_summary_items.append(("PROJECT DESCRIPTION", sidebar_item[1]))
                    else:
                        budget_summary_items.append(sidebar_item)
                else:
                    remaining_sidebar_items.append(sidebar_item)
            sidebar_items = remaining_sidebar_items

        if is_allotment_table_log and change_rows is not None and is_obligation_update_action:
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                full_record = audit_log_data.lookup_allotment_full_record(lookup_connection, audit_record["record_id"])
                if full_record:
                    field_key_map = {
                        "id": "id",
                        "date created": "date_created",
                        "allotment date": "date_created",
                        "division": "division",
                        "division/office": "division",
                        "division office": "division",
                        "funding source": "funding_source",
                        "project description": "project_description",
                        "uacs code": "uacs_code",
                        "uacs description": "uacs_description",
                        "amount": "amount",
                        "allotment amount": "amount",
                        "remarks": "remarks",
                    }

                    changed_old_values = {}
                    changed_new_values = {}
                    changed_field_keys = []
                    for change_row in change_rows:
                        audit_field_key = str(change_row[0]).strip().lower().replace("_", " ")
                        db_key = field_key_map.get(audit_field_key, audit_field_key)
                        changed_field_keys.append(db_key)
                        changed_old_values[db_key] = " ".join(str(change_row[1]).split())
                        changed_new_values[db_key] = " ".join(str(change_row[2]).split()) if len(change_row) > 2 else ""

                    old_values_rows = []
                    for display_name, db_key in [
                        ("ID", "id"),
                        ("Allotment Date", "date_created"),
                        ("Division", "division"),
                        ("UACS Code", "uacs_code"),
                        ("UACS Description", "uacs_description"),
                        ("Funding Source", "funding_source"),
                        ("Allotment Amount", "amount"),
                        ("Project Description", "project_description"),
                        ("Remarks", "remarks"),
                    ]:
                        if db_key in changed_old_values:
                            old_values_rows.append((display_name, changed_old_values[db_key]))
                        else:
                            old_values_rows.append((display_name, full_record.get(db_key, "")))

                    changes_rows = []
                    for change_index, change_row in enumerate(change_rows):
                        changed_db_key = changed_field_keys[change_index]
                        changes_rows.append((str(change_row[0]).replace("_", " ").title(), changed_new_values.get(changed_db_key, "")))

                    # The full record already includes Project Description, so the separate reference card is not needed
                    budget_summary_items = []
                    sidebar_items = [sidebar_item for sidebar_item in sidebar_items if not sidebar_item[0].startswith("PROJECT DESCRIPTION")]
            except Exception as lookup_error:
                print("ALLOTMENT FULL RECORD LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()
                    
        if is_bfar_allotment_log and change_rows is not None and is_obligation_update_action:
            def format_bfar_value(field_label, field_value):
                clean_value = " ".join(str(field_value).split())
                if str(field_label).strip().lower() == "amount":
                    try:
                        return f"{float(clean_value.replace(',', '')):,.2f}"
                    except ValueError:
                        return clean_value
                return clean_value

            bfar_changed_old = {}
            bfar_changed_new = {}
            for change_row in change_rows:
                bfar_field_key = str(change_row[0]).strip().lower()
                bfar_changed_old[bfar_field_key] = format_bfar_value(change_row[0], change_row[1])
                bfar_changed_new[bfar_field_key] = format_bfar_value(change_row[0], change_row[2]) if len(change_row) > 2 else ""

            bfar_full_record = []
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                bfar_full_record = audit_log_data.lookup_bfar_allotment_full_record(lookup_connection, audit_record["record_id"])
            except Exception as lookup_error:
                print("BFAR ALLOTMENT FULL RECORD LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

            old_values_rows = []
            if bfar_full_record:
                for bfar_label, bfar_db_value in bfar_full_record:
                    old_values_rows.append((bfar_label, bfar_changed_old.get(bfar_label.lower(), bfar_db_value)))
            else:
                for change_row in change_rows:
                    old_values_rows.append((str(change_row[0]), bfar_changed_old[str(change_row[0]).strip().lower()]))

            changes_rows = [
                (str(change_row[0]), bfar_changed_new[str(change_row[0]).strip().lower()])
                for change_row in change_rows
            ]

        if is_bfar_obligation_log and change_rows is not None and is_obligation_update_action:
            def format_bfar_obligation_value(field_label, field_value):
                clean_value = " ".join(str(field_value).split())
                if "amount" in str(field_label).strip().lower():
                    try:
                        return f"{float(clean_value.replace(',', '')):,.2f}"
                    except ValueError:
                        return clean_value
                return clean_value

            bfar_obligation_changed_old = {}
            bfar_obligation_changed_new = {}
            for change_row in change_rows:
                bfar_obligation_field_key = str(change_row[0]).strip().lower()
                bfar_obligation_changed_old[bfar_obligation_field_key] = format_bfar_obligation_value(change_row[0], change_row[1])
                if len(change_row) > 2:
                    bfar_obligation_changed_new[bfar_obligation_field_key] = format_bfar_obligation_value(change_row[0], change_row[2])
                else:
                    bfar_obligation_changed_new[bfar_obligation_field_key] = ""

            bfar_obligation_full_record = []
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                bfar_obligation_full_record = audit_log_data.lookup_bfar_obligation_full_record(lookup_connection, audit_record["record_id"])
            except Exception as lookup_error:
                print("BFAR OBLIGATION FULL RECORD LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

            old_values_rows = []
            if bfar_obligation_full_record:
                for bfar_obligation_label, bfar_obligation_db_value in bfar_obligation_full_record:
                    old_values_rows.append((bfar_obligation_label, bfar_obligation_changed_old.get(bfar_obligation_label.lower(), bfar_obligation_db_value)))
            else:
                for change_row in change_rows:
                    old_values_rows.append((str(change_row[0]), bfar_obligation_changed_old[str(change_row[0]).strip().lower()]))

            changes_rows = [
                (str(change_row[0]), bfar_obligation_changed_new[str(change_row[0]).strip().lower()])
                for change_row in change_rows
            ]
            
        if is_staff_directory_log and change_rows is not None and is_obligation_update_action:
            def normalize_staff_key(field_label):
                return "".join(ch for ch in str(field_label).lower() if ch.isalnum())

            staff_changed_old = {}
            staff_changed_new = {}
            for change_row in change_rows:
                staff_field_key = normalize_staff_key(change_row[0])
                staff_changed_old[staff_field_key] = " ".join(str(change_row[1]).split())
                staff_changed_new[staff_field_key] = " ".join(str(change_row[2]).split()) if len(change_row) > 2 else ""

            staff_full_record = []
            lookup_connection = None
            try:
                lookup_connection = self.get_fms_connection()
                staff_full_record = audit_log_data.lookup_staff_directory_full_record(lookup_connection, audit_record["record_id"])
            except Exception as lookup_error:
                print("STAFF DIRECTORY FULL RECORD LOOKUP ERROR:", lookup_error)
            finally:
                if lookup_connection is not None:
                    lookup_connection.close()

            old_values_rows = []
            matched_staff_keys = set()
            for staff_label, staff_db_value in staff_full_record:
                staff_label_key = normalize_staff_key(staff_label)
                if staff_label_key in staff_changed_old:
                    old_values_rows.append((staff_label, staff_changed_old[staff_label_key]))
                    matched_staff_keys.add(staff_label_key)
                else:
                    old_values_rows.append((staff_label, staff_db_value))

            for change_row in change_rows:
                if normalize_staff_key(change_row[0]) not in matched_staff_keys:
                    old_values_rows.append((str(change_row[0]).replace("_", " ").title(), " ".join(str(change_row[1]).split())))

            changes_rows = [
                (str(change_row[0]).replace("_", " ").title(), " ".join(str(change_row[2]).split()) if len(change_row) > 2 else "")
                for change_row in change_rows
            ]
            info_rows = []

        tooltip_fields = {"project description", "particulars"} 

        for sidebar_label, sidebar_value in sidebar_items:
            ctk.CTkLabel(sidebar_frame, text=sidebar_label, font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), text_color="gray45", anchor="w").pack(fill="x", padx=18, pady=(10, 0))
            sidebar_value_label = ctk.CTkLabel(sidebar_frame, text=sidebar_value, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="black", anchor="w", justify="left", wraplength=190)
            sidebar_value_label.pack(fill="x", padx=18)
            if sidebar_label.lower() in tooltip_fields:
                attach_label_tooltip(sidebar_value_label, sidebar_value)

        content_frame = ctk.CTkFrame(detail_window, fg_color="transparent")
        content_frame.pack(side="left", fill="both", expand=True)

        footer_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        footer_frame.pack(side="bottom", fill="x", padx=18, pady=(0, 16))

        ctk.CTkLabel(footer_frame, text="Press Esc to close", font=ctk.CTkFont(family="Segoe UI", size=11), text_color="gray50").pack(side="left")
        ctk.CTkButton(footer_frame, text="Close", width=100, command=detail_window.destroy).pack(side="right")

        summary_card_items = earmark_summary_items + comparison_summary_items + budget_summary_items

        if summary_card_items:
            summary_card_top_padding = 18
            if comparison_summary_items:
                summary_card_top_padding = 4
                ctk.CTkLabel(content_frame, text="Comparison - Reference Record", font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"), text_color="gray20", anchor="w").pack(fill="x", padx=18, pady=(18, 0))
            elif budget_summary_items:
                if "Earmark Table" in audit_record["table_name"]:
                    summary_card_top_padding = 4
                    ctk.CTkLabel(content_frame, text="Available Fund - Allotment Reference", font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"), text_color="gray20", anchor="w").pack(fill="x", padx=18, pady=(18, 0))
                elif "Obligation Table" in audit_record["table_name"]:
                    summary_card_top_padding = 4
                    ctk.CTkLabel(content_frame, text="Allotment - Reference", font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"), text_color="gray20", anchor="w").pack(fill="x", padx=18, pady=(18, 0))
            else:
                summary_card_top_padding = 4
                reference_title_text = "Reference Record"
                if is_budget_utilization_log:
                    reference_table_label = audit_record["table_name"].replace("Budget Utilization - ", "").replace(" Table", "")
                    reference_title_text = reference_table_label + " - Reference Record"
                    if "Obligation Table" in audit_record["table_name"] or is_bfar_allotment_log:
                        reference_title_text = "Allotment - Reference Record"
                elif "Earmark Table" in audit_record["table_name"]:
                    reference_title_text = "Allotment - Reference (Earmark Table)"
                elif "pr monitoring" in audit_record["table_name"].lower():
                    reference_title_text = "Earmark - Reference Record"
                ctk.CTkLabel(content_frame, text=reference_title_text, font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"), text_color="gray20", anchor="w").pack(fill="x", padx=18, pady=(18, 0))
                

            if obligation_earmark_items:
                ctk.CTkLabel(content_frame, text="Allotment - Reference Record", font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"), text_color="gray20", anchor="w").pack(fill="x", padx=18, pady=(18, 0))
                summary_card_top_padding = 4

            summary_card = ctk.CTkFrame(content_frame, corner_radius=8, fg_color="#F4F4F2", border_width=1, border_color="#E0DED6")
            summary_card.pack(fill="x", padx=18, pady=(summary_card_top_padding, 0))
            summary_card.grid_columnconfigure(0, weight=1, uniform="summary_columns")
            summary_card.grid_columnconfigure(1, weight=1, uniform="summary_columns")

            for summary_index, summary_item in enumerate(summary_card_items):
                summary_label_text = summary_item[0]
                summary_value_text = " ".join(str(summary_item[1]).split())
                summary_row_number = summary_index // 2
                summary_column_number = summary_index % 2

                summary_cell = ctk.CTkFrame(summary_card, fg_color="transparent")
                summary_cell.grid(row=summary_row_number, column=summary_column_number, sticky="nsew", padx=10, pady=2)
                summary_cell.grid_columnconfigure(0, weight=0)
                summary_cell.grid_columnconfigure(1, weight=1)

                ctk.CTkLabel(summary_cell, text=summary_label_text + ":", font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="gray45", anchor="w").grid(row=0, column=0, sticky="w")
                summary_value_label = ctk.CTkLabel(summary_cell, text=summary_value_text, font=ctk.CTkFont(family="Segoe UI", size=11), text_color="black", anchor="w", justify="left", wraplength=240)
                summary_value_label.grid(row=0, column=1, sticky="w", padx=(8, 0))
                if summary_label_text.lower() in tooltip_fields:
                    attach_label_tooltip(summary_value_label, summary_value_text)

        if obligation_earmark_items:
            ctk.CTkLabel(content_frame, text=earmark_reference_title_text, font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"), text_color="gray20", anchor="w").pack(fill="x", padx=18, pady=(18, 0))

            earmark_reference_card = ctk.CTkFrame(content_frame, corner_radius=8, fg_color="#F4F4F2", border_width=1, border_color="#E0DED6")
            earmark_reference_card.pack(fill="x", padx=18, pady=(4, 0))
            earmark_reference_card.grid_columnconfigure(0, weight=1, uniform="earmark_reference_columns")
            earmark_reference_card.grid_columnconfigure(1, weight=1, uniform="earmark_reference_columns")

            for earmark_index, earmark_item in enumerate(obligation_earmark_items):
                earmark_label_text = earmark_item[0]
                earmark_value_text = " ".join(str(earmark_item[1]).split())
                earmark_row_number = earmark_index // 2
                earmark_column_number = earmark_index % 2

                earmark_cell = ctk.CTkFrame(earmark_reference_card, fg_color="transparent")
                earmark_cell.grid(row=earmark_row_number, column=earmark_column_number, sticky="nsew", padx=10, pady=2)
                earmark_cell.grid_columnconfigure(0, weight=0)
                earmark_cell.grid_columnconfigure(1, weight=1)

                ctk.CTkLabel(earmark_cell, text=earmark_label_text + ":", font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="gray45", anchor="w").grid(row=0, column=0, sticky="w")
                earmark_value_label = ctk.CTkLabel(earmark_cell, text=earmark_value_text if earmark_value_text else "—", font=ctk.CTkFont(family="Segoe UI", size=11), text_color="black", anchor="w", justify="left", wraplength=240)
                earmark_value_label.grid(row=0, column=1, sticky="w", padx=(8, 0))
                if earmark_label_text.lower() in tooltip_fields:
                    attach_label_tooltip(earmark_value_label, earmark_value_text)
                    
        if is_obligation_update_action and change_rows and not old_values_rows:
            actually_changed_rows = [
                change_row for change_row in change_rows
                if len(change_row) > 2 and " ".join(str(change_row[1]).split()) != " ".join(str(change_row[2]).split())
            ]
            if not actually_changed_rows:
                actually_changed_rows = list(change_rows)

            change_field_names = {str(change_row[0]).strip().lower() for change_row in change_rows}

            old_values_rows = []
            for info_field_name, info_field_value in info_rows:
                if str(info_field_name).strip().lower() not in change_field_names:
                    old_values_rows.append((str(info_field_name).replace("_", " ").title(), " ".join(str(info_field_value).split())))

            for change_row in change_rows:
                old_values_rows.append((str(change_row[0]).replace("_", " ").title(), " ".join(str(change_row[1]).split())))

            changes_rows = [
                (str(change_row[0]).replace("_", " ").title(), " ".join(str(change_row[2]).split()) if len(change_row) > 2 else "")
                for change_row in actually_changed_rows
            ]

            info_rows = []

        is_full_record_view = bool(old_values_rows)
        is_delete_snapshot = action_key in audit_log_data.DELETE_ACTION_NAMES and table_rows is not None and not is_full_record_view

        if table_rows is None:
            section_title_text = "Details"
        else:
            if is_full_record_view:
                if is_bfar_allotment_log:
                    section_title_text = "BFAR Allotment - Reference"
                elif is_bfar_obligation_log:
                    section_title_text = "BFAR Obligation - Reference"
                elif is_allotment_table_log:
                    section_title_text = "Available Fund - Allotment Reference"
                elif is_disbursement_log:
                    section_title_text = "Disbursement - OLD VALUES"
                elif "Earmark Table" in audit_record["table_name"]:
                    section_title_text = "Available Fund - Earmark Reference"
                elif is_staff_directory_log:
                    section_title_text = "Staff Directory - Reference"
                elif is_division_office_log:
                    section_title_text = "Division/Offices - Reference"
                elif is_uacs_table_log:
                    section_title_text = "UACS - Reference"
                elif is_funding_source_log:
                    section_title_text = "Funding Source - Reference"
                elif is_pap_mfo_log:
                    section_title_text = "PAP/MFO - Reference"
                elif is_payee_creditor_log:
                    section_title_text = "Payee/Creditors - Reference"    
                elif "About Us" in audit_record["table_name"]:
                    section_title_text = "About Us Information - Reference"
                else:
                    section_title_text = "OLD VALUES"
            elif is_delete_snapshot:
                section_title_text = "Deleted Record (" + str(len(table_rows)) + " fields)"
            elif is_allotment_create_log or (action_key in audit_log_data.CREATE_ACTION_NAMES and (is_allotment_table_log or is_disbursement_log or is_user_management_log or is_division_office_log or is_uacs_table_log or is_funding_source_log or is_pap_mfo_log or is_payee_creditor_log or "Earmark Table" in audit_record["table_name"])):
                section_title_text = "New Insert (" + str(len(table_rows)) + " fields)"
            elif is_data_list_transfer_log or is_budget_transfer_log:
                section_title_text = action_key.title() + " Summary"
            else:
                section_title_text = "Changes (" + str(len(table_rows)) + " fields)"

        if obligation_earmark_items and not is_disbursement_log and not is_user_management_log and not is_newsfeed_log and "pr monitoring" not in audit_record["table_name"].lower():
            section_title_text = "Obligation - " + section_title_text

        ctk.CTkLabel(content_frame, text=section_title_text, font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"), text_color="gray20", anchor="w").pack(fill="x", padx=18, pady=(18, 6))

        for info_field_name, info_value_text in info_rows:
            info_label = ctk.CTkLabel(content_frame, text=info_field_name + ": " + info_value_text, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="black", anchor="w", justify="left", wraplength=520)
            info_label.pack(fill="x", padx=18, pady=(2, 0))
            if info_field_name.lower() in tooltip_fields:
                attach_label_tooltip(info_label, info_value_text)

        table_frame = ctk.CTkScrollableFrame(content_frame, fg_color="transparent")
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        is_delete_action = action_key in audit_log_data.DELETE_ACTION_NAMES
        is_create_action = action_key in audit_log_data.CREATE_ACTION_NAMES

        if table_rows is None:
            raw_details_box = ctk.CTkTextbox(table_frame, height=240, wrap="word", font=ctk.CTkFont(family="Consolas", size=12), fg_color="#F8F8F6")
            raw_details_box.pack(fill="both", expand=True)
            raw_details_box.insert("1.0", audit_record["details"])
            raw_details_box.configure(state="disabled")
        elif is_full_record_view:
            # OLD VALUES: two-column grid card (matches Allotment - Reference Record format)
            old_values_card = ctk.CTkFrame(table_frame, corner_radius=8, fg_color="#F4F4F2", border_width=1, border_color="#E0DED6")
            old_values_card.pack(fill="x", padx=18, pady=(0, 8))
            old_values_card.grid_columnconfigure(0, weight=1, uniform="obligation_columns")
            old_values_card.grid_columnconfigure(1, weight=1, uniform="obligation_columns")

            for old_index, old_item in enumerate(old_values_rows):
                old_label_text = old_item[0] + ":"
                old_value_text = " ".join(str(old_item[1]).split())
                old_row_number = old_index // 2
                old_column_number = old_index % 2

                old_cell = ctk.CTkFrame(old_values_card, fg_color="transparent")
                old_cell.grid(row=old_row_number, column=old_column_number, sticky="nsew", padx=10, pady=2)
                old_cell.grid_columnconfigure(0, weight=0)
                old_cell.grid_columnconfigure(1, weight=1)

                ctk.CTkLabel(old_cell, text=old_label_text, font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="gray45", anchor="w").grid(row=0, column=0, sticky="w")
                old_value_label = ctk.CTkLabel(old_cell, text=old_value_text if old_value_text else "—", font=ctk.CTkFont(family="Segoe UI", size=11), text_color="black", anchor="w", justify="left", wraplength=240)
                old_value_label.grid(row=0, column=1, sticky="w", padx=(8, 0))
                if old_item[0].lower() in tooltip_fields:
                    attach_label_tooltip(old_value_label, old_value_text if old_value_text else "—")

            if changes_rows:
                ctk.CTkLabel(table_frame, text="Changes (" + str(len(changes_rows)) + " fields)", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="#7A4B00", anchor="w").pack(fill="x", padx=18, pady=(8, 0))

                changes_card = ctk.CTkFrame(table_frame, corner_radius=8, fg_color="#F4F4F2", border_width=1, border_color="#E0DED6")
                changes_card.pack(fill="x", padx=18, pady=(0, 8))
                changes_card.grid_columnconfigure(0, weight=1, uniform="obligation_columns")
                changes_card.grid_columnconfigure(1, weight=1, uniform="obligation_columns")

                for change_index, change_item in enumerate(changes_rows):
                    change_label_text = change_item[0] + ":"
                    change_value_text = " ".join(str(change_item[1]).split())
                    change_row_number = change_index // 2
                    change_column_number = change_index % 2

                    change_cell = ctk.CTkFrame(changes_card, fg_color="transparent")
                    change_cell.grid(row=change_row_number, column=change_column_number, sticky="nsew", padx=10, pady=2)
                    change_cell.grid_columnconfigure(0, weight=0)
                    change_cell.grid_columnconfigure(1, weight=1)

                    ctk.CTkLabel(change_cell, text=change_label_text, font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="#7A4B00", anchor="w").grid(row=0, column=0, sticky="w")
                    change_value_label = ctk.CTkLabel(change_cell, text=change_value_text if change_value_text else "—", font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="#7A4B00", anchor="w", justify="left", wraplength=240)
                    change_value_label.grid(row=0, column=1, sticky="w", padx=(8, 0))
                    if change_item[0].lower() in tooltip_fields:
                        attach_label_tooltip(change_value_label, change_value_text if change_value_text else "—")
        
        elif is_delete_snapshot:
            snapshot_card = ctk.CTkFrame(table_frame, corner_radius=8, fg_color="#F4F4F2", border_width=1, border_color="#E0DED6")
            snapshot_card.pack(fill="x", padx=18, pady=(0, 8))
            snapshot_card.grid_columnconfigure(0, weight=1, uniform="snapshot_columns")
            snapshot_card.grid_columnconfigure(1, weight=1, uniform="snapshot_columns")

            for snapshot_index, snapshot_row in enumerate(table_rows):
                snapshot_label_text = str(snapshot_row[0]).replace("_", " ").title()
                snapshot_value_text = " ".join(str(snapshot_row[1]).split()) if len(snapshot_row) > 1 else ""
                snapshot_row_number = snapshot_index // 2
                snapshot_column_number = snapshot_index % 2

                snapshot_cell = ctk.CTkFrame(snapshot_card, fg_color="transparent")
                snapshot_cell.grid(row=snapshot_row_number, column=snapshot_column_number, sticky="nsew", padx=10, pady=2)
                snapshot_cell.grid_columnconfigure(0, weight=0)
                snapshot_cell.grid_columnconfigure(1, weight=1)

                ctk.CTkLabel(snapshot_cell, text=snapshot_label_text + ":", font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="#A32D2D", anchor="w").grid(row=0, column=0, sticky="w")
                snapshot_value_label = ctk.CTkLabel(snapshot_cell, text=snapshot_value_text if snapshot_value_text else "—", font=ctk.CTkFont(family="Segoe UI", size=11), text_color="black", anchor="w", justify="left", wraplength=240)
                snapshot_value_label.grid(row=0, column=1, sticky="w", padx=(8, 0))
                if snapshot_label_text.lower() in tooltip_fields:
                    attach_label_tooltip(snapshot_value_label, snapshot_value_text if snapshot_value_text else "—")
                    
        elif is_create_action:
            for row_cells in table_rows:
                field_display_name = str(row_cells[0]).replace("_", " ").title()

                row_frame = ctk.CTkFrame(table_frame, fg_color="transparent")
                row_frame.pack(fill="x", padx=6, pady=2)
                ctk.CTkLabel(row_frame, text=field_display_name, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="#27500A", anchor="w", width=200).pack(side="left")
                create_value_text = " ".join(str(row_cells[1]).split()) if len(row_cells) > 1 else ""
                create_value_label = ctk.CTkLabel(row_frame, text=create_value_text, font=ctk.CTkFont(family="Segoe UI", size=12), text_color="black", anchor="w", justify="left", wraplength=500)
                create_value_label.pack(side="left", fill="x", expand=True, padx=(10, 0))
                if field_display_name.lower() in tooltip_fields:
                    attach_label_tooltip(create_value_label, create_value_text)
        else:
            if len(value_styles) == 1:
                value_wraplength = 520
            else:
                value_wraplength = 240

            for row_cells in table_rows:
                field_display_name = str(row_cells[0]).replace("_", " ").title()

                if is_delete_action:
                    # Deleted records render as a clean key/value list (no card)
                    deleted_value_text = " ".join(str(row_cells[1]).split()) if len(row_cells) > 1 else ""
                    row_frame = ctk.CTkFrame(table_frame, fg_color="transparent")
                    row_frame.pack(fill="x", padx=6, pady=2)
                    ctk.CTkLabel(row_frame, text=field_display_name, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="#A32D2D", anchor="w", width=200).pack(side="left")
                    delete_value_label = ctk.CTkLabel(row_frame, text=deleted_value_text if deleted_value_text else "—", font=ctk.CTkFont(family="Segoe UI", size=12), text_color="black", anchor="w", justify="left", wraplength=500)
                    delete_value_label.pack(side="left", fill="x", expand=True, padx=(10, 0))
                    if field_display_name.lower() in tooltip_fields:
                        attach_label_tooltip(delete_value_label, deleted_value_text if deleted_value_text else "—")
                else:
                    field_card = ctk.CTkFrame(table_frame, corner_radius=8, fg_color="white", border_width=1, border_color="#E0DED6")
                    field_card.pack(fill="x", padx=6, pady=4)
                    ctk.CTkLabel(field_card, text=field_display_name, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="gray25", anchor="w").pack(fill="x", padx=12, pady=(8, 2))

                    values_frame = ctk.CTkFrame(field_card, fg_color="transparent")
                    values_frame.pack(fill="x", padx=8, pady=(0, 10))

                    for value_index, value_text in enumerate(row_cells[1:]):
                        values_frame.grid_columnconfigure(value_index, weight=1, uniform="vals")
                        value_text_color, value_background_color = value_styles[value_index]
                        if str(value_text).strip() == "":
                            display_value_text = "—"
                        else:
                            display_value_text = value_text

                        value_cell = ctk.CTkFrame(values_frame, corner_radius=6, fg_color=value_background_color)
                        value_cell.grid(row=0, column=value_index, sticky="nsew", padx=4)

                        ctk.CTkLabel(value_cell, text=header_texts[value_index + 1].upper(), font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), text_color=value_text_color, anchor="w").pack(fill="x", padx=10, pady=(6, 0))
                        value_label = ctk.CTkLabel(value_cell, text=display_value_text, font=ctk.CTkFont(family="Segoe UI", size=12), text_color=value_text_color, anchor="w", justify="left", wraplength=value_wraplength)
                        value_label.pack(fill="x", padx=10, pady=(0, 8))
                        if header_texts[value_index + 1].lower() in tooltip_fields:
                            attach_label_tooltip(value_label, display_value_text)
        
if __name__ == "__main__":
    root = ctk.CTk()
    root.geometry("1200x700")

    app = RoleManagementView(root)
    app.pack(fill="both", expand=True)

    root.mainloop()