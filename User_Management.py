import tkinter as tk
from tkinter import ttk, messagebox
import hashlib
import pyodbc
import configparser
import os
import base64
from PIL import Image, ImageTk
from tkinter import filedialog
import io
import cv2
import socket
import configparser
import os
import pyodbc
import bcrypt
import session 
from audit_log import log_audit_event

USER_TYPES = ["Administrator", "Moderator", "Budget Staff", "Disbursement Staff", "Client User"]
CHECKBOX_COLUMNS = [
    "User_Management", "Data_Lists", "Fund_Monitoring",
    "Budget_Staff_Interface", "Accounting_Staff_Interface",
    "Client_User_Interface", "About_Us"
]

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

class UserManagementForm(tk.Frame):
    def __init__(self, parent, dark_mode=False):
        super().__init__(parent, bg="#2c3e50" if dark_mode else "white")
        self.dark_mode = dark_mode
        self.filtered_users = []
        self.office_list = []
        self.checkbox_vars = {}
        self.create_widgets()
        self.load_offices()
        self.load_users()

    def create_widgets(self):
        bg_color = "#2c3e50" if self.dark_mode else "white"
        fg_color = "white" if self.dark_mode else "black"
        tree_bg = "#34495e" if self.dark_mode else "white"
        tree_fg = "white" if self.dark_mode else "black"
        header_bg = "#2c3e50" if self.dark_mode else "#d9d9d9"
        selected_bg = "#1abc9c" if self.dark_mode else "#cce5ff"

        style = ttk.Style()
        # style.theme_use("default")
        style.configure("Custom.TButton",
                        font=("Segoe UI", 10, "bold"),
                        foreground=fg_color,
                        background=bg_color,
                        padding=1)

        style.configure("Treeview", background=tree_bg, foreground=tree_fg,
                        rowheight=25, fieldbackground=tree_bg, borderwidth=1)
        style.configure("Treeview.Heading",
                        font=('Segoe UI', 9, 'bold'),  # ← increase font size here
                        background=header_bg,
                        foreground=fg_color,
                        padding=(6, 2))  # optional: small vertical padding
        style.map('Treeview', background=[('selected', selected_bg)],
                              foreground=[('selected', fg_color)])

        search_frame = tk.Frame(self, bg=bg_color)
        search_frame.pack(fill=tk.X, padx=10, pady=(10, 0))



        # Buttons
        add_btn = ttk.Button(search_frame, text="➕ Add User", style="Custom.TButton", command=self.add_user)
        add_btn.pack(side=tk.LEFT, padx=(0, 5), ipadx=6, ipady=2)

        delete_btn = ttk.Button(search_frame, text="🗑️ Delete", style="Custom.TButton", command=self.delete_users)
        delete_btn.pack(side=tk.LEFT, padx=(0, 5), ipadx=6, ipady=2)

        # Mask password toggle
        self.mask_passwords = tk.BooleanVar(value=True)

        mask_chk = ttk.Checkbutton(
            search_frame,
            text="Mask Passwords",
            variable=self.mask_passwords,
            command=lambda: self.refresh_display(
                self.filtered_users if not self.search_var.get() else [
                    row for row in self.filtered_users
                    if self.search_var.get().strip().lower() in " ".join(map(str, row[1:])).lower()
                ]
            )
        )
        mask_chk.pack(side=tk.LEFT, padx=5)

        export_btn = ttk.Button(search_frame, text="📤 Export Photo(s)", style="Custom.TButton", command=self.export_photos)
        export_btn.pack(side=tk.LEFT, padx=(10, 10))

        # Search
        tk.Label(search_frame, text="🔍 Search:", bg=bg_color, fg=fg_color).pack(side=tk.LEFT, padx=(20, 5))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self.filter_users)

        self.search_entry = tk.Entry(
            search_frame, textvariable=self.search_var, width=40,
            bg="#ffffff" if not self.dark_mode else "#3c3c3c",
            fg=fg_color, insertbackground=fg_color,
            relief="solid", highlightthickness=1,
            highlightbackground="#ccc" if not self.dark_mode else "#555"
        )
        self.search_entry.pack(side=tk.LEFT, padx=(0, 10), ipady=2)

        # Refresh button
        refresh_btn = ttk.Button(search_frame, text="🔄 Refresh", style="Custom.TButton", command=self.load_users)
        refresh_btn.pack(side=tk.RIGHT, ipadx=6, ipady=2)

        # Treeview
        tree_frame = tk.Frame(self, bd=1, relief="solid", bg=bg_color)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        tree_scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient="horizontal")
        tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

        columns = ["name", "user_id", "password", "user_type", "office"] + CHECKBOX_COLUMNS
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                 yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set,
                                 selectmode="extended")

        header_labels = {
            "name": "👤 Name",
            "user_id": "🆔 User ID",
            "password": "🔑 Password",
            "user_type": "👥 Role",
            "office": "🏢 Office",
            "User_Management": "🛠️ User Management",
            "Data_Lists": "📋 Data Lists",
            "Fund_Monitoring": "💰 Fund Monitoring",
            "Budget_Staff_Interface": "📊 Budget Staff",
            "Accounting_Staff_Interface": "📘 Accounting",
            "Client_User_Interface": "👤 Client View",
            "About_Us": "ℹ️ About Us"
        }

        for col in columns:
            self.tree.heading(col, text=header_labels.get(col, col))
            self.tree.column(col, width=130 if col in CHECKBOX_COLUMNS else 100, anchor="center")

        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<Double-1>", self.on_double_click)
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)

    def load_offices(self):
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT office_name FROM status_of_fund.dbo.offices")
            self.office_list = [row[0] for row in cursor.fetchall()]
            conn.close()
        except Exception as e:
            self.office_list = []
            messagebox.showwarning("Office Load Warning", f"Could not load offices: {e}")

    def refresh_display(self, rows=None):
        if rows is None:
            rows = self.filtered_users  # Default to all users

        self.tree.delete(*self.tree.get_children())
        for row in rows:
            row_id = str(row[0])
            pw_display = row[3] or ""
            if self.mask_passwords.get() or (pw_display and len(pw_display) == 64 and all(c in "0123456789abcdef" for c in pw_display.lower())):
                pw_display = "********"
            display_row = [row[1], row[2], pw_display, row[4], row[5]] + [
                "Yes" if val else "No" for val in row[6:]
            ]
            self.tree.insert("", tk.END, iid=row_id, values=display_row)


    def load_users(self):
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cols = ", ".join([
                "id", "name", "user_id", "password", "user_type", "office"
            ] + CHECKBOX_COLUMNS + ["face_image_base64"])
            cursor.execute(f"SELECT {cols} FROM dbo.users")
            self.filtered_users = cursor.fetchall()
            conn.close()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return

        self.refresh_display()  # Now works without rows argument

    def filter_users(self, *args):
        query = self.search_var.get().strip().lower()
        filtered = [
            row for row in self.filtered_users
            if query in " ".join(map(str, row[1:])).lower()
        ]
        self.refresh_display(filtered)

    def toggle_mask(self):
        if self.search_var.get().strip():
            self.filter_users()
        else:
            self.load_users()

    def export_photos(self):
        selected = self.tree.selection()

        # Ask user: Export Selected or All?
        if selected:
            answer = messagebox.askquestion(
                "Export Option",
                "Do you want to export only the selected user(s) photos?\n\n"
                "Click 'Yes' for Selected, 'No' for All, 'Cancel' to abort.",
                icon='question'
            )
            if answer == 'yes':
                users_to_export = []
                for user_id in selected:
                    user = next((row for row in self.filtered_users if str(row[0]) == user_id), None)
                    if user:
                        users_to_export.append(user)
            elif answer == 'no':
                users_to_export = self.filtered_users
            else:
                # Cancel
                return
        else:
            # No selection, export all
            users_to_export = self.filtered_users

        # Ask for folder to save photos
        folder = filedialog.askdirectory(title="Select Folder to Save Photos")
        if not folder:
            return

        try:
            exported_count = 0
            for user in users_to_export:
                user_id = str(user[0])
                face_b64 = user[-1] 

                if face_b64:
                    img_data = base64.b64decode(face_b64)
                    file_path = os.path.join(folder, f"{user_id}.png")
                    with open(file_path, "wb") as f:
                        f.write(img_data)
                    exported_count += 1

            messagebox.showinfo("Export Complete", f"Exported {exported_count} photo(s) to:\n{folder}")

        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export photos: {e}")

    def add_user(self):
        self.open_user_form()

    def on_double_click(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            user = next((row for row in self.filtered_users if str(row[0]) == item), None)
            if user:
                self.open_user_form(user)

    def delete_users(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Select User", "Please select user(s) to delete.")
            return

        usernames = [self.tree.item(iid)['values'][0] for iid in selected]
        confirm = messagebox.askyesno("Confirm", "Delete the following users?\n\n" + "\n".join(usernames))
        if not confirm:
            return

        #original code
        # try:
        #     conn = get_connection()
        #     cursor = conn.cursor()
        #     for iid in selected:
        #         cursor.execute("DELETE FROM dbo.users WHERE id=?", (iid,))
        #     conn.commit()
        #     conn.close()
        #     self.load_users()
        #original code end
        
        #audit trail
        try:
            conn = get_connection()
            cursor = conn.cursor()
            deleted_user_snapshots = {}
            for iid in selected:
                snapshot_text = ""
                try:
                    cursor.execute(
                        "SELECT name, user_id, user_type, office, " + ", ".join(CHECKBOX_COLUMNS) + " FROM dbo.users WHERE id=?",
                        (iid,)
                    )
                    snapshot_row = cursor.fetchone()
                    if snapshot_row is not None:
                        enabled_permissions = []
                        for permission_index, permission_column in enumerate(CHECKBOX_COLUMNS):
                            if snapshot_row[4 + permission_index]:
                                enabled_permissions.append(permission_column.replace("_", " "))
                        if len(enabled_permissions) == 0:
                            permissions_text = "None"
                        else:
                            permissions_text = ", ".join(enabled_permissions)
                        snapshot_text = (
                            f"Name: '{snapshot_row[0] or ''}'; "
                            f"User ID: '{snapshot_row[1] or ''}'; "
                            f"User Type: '{snapshot_row[2] or ''}'; "
                            f"Office: '{snapshot_row[3] or ''}'; "
                            f"Permissions: '{permissions_text}'"
                        )
                except Exception as snapshot_error:
                    print("AUDIT SNAPSHOT ERROR:", snapshot_error)
                deleted_user_snapshots[iid] = snapshot_text


            for iid in selected:
                cursor.execute("DELETE FROM dbo.users WHERE id=?", (iid,))
            conn.commit()
            
            for iid in selected:
                try:
                    log_audit_event(
                        conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "DELETE",
                        "User Management - Users Table",
                        record_id=str(iid),
                        details=deleted_user_snapshots.get(iid, "")
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
                    
            conn.close()
            self.load_users()
            messagebox.showinfo("✅ Deleted", f"{len(selected)} user(s) deleted successfully.")
            #audit trail end
        
        
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def open_user_form(self, values=None):
        face_b64_data = [None]
        def toggle_password():
            show = "" if entry_pass.cget("show") == "*" else "*"
            entry_pass.config(show=show)
            entry_confirm.config(show=show)
            toggle_btn.config(text="👁️" if show == "*" else "🙈")

        def save():
            name = entry_name.get().strip()
            user_id = entry_userid.get().strip()
            password = entry_pass.get()
            confirm_pw = entry_confirm.get()
            user_type = combo_type.get()
            office = combo_office.get()

            if not (name and user_id and user_type and office):
                messagebox.showwarning("⚠️ Missing Info", "All fields are required.")
                return
            if not values and not password:
                messagebox.showwarning("⚠️ Password Required", "Enter a password for the new user.")
                return
            if password != confirm_pw:
                messagebox.showwarning("❌ Password Mismatch", "Passwords do not match.")
                return

            permissions = [int(checkbox_vars[col].get()) for col in CHECKBOX_COLUMNS]
            if password:
                plain_pw = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
            else:   
                plain_pw = None

            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM dbo.users WHERE user_id=? AND id<>?", (user_id, values[0] if values else 0))
                if cursor.fetchone()[0] > 0:
                    messagebox.showerror("❌ Duplicate", "User ID already exists.")
                    return
                
                
                #original code
                # set_clause = ", ".join([f"{col}=?" for col in CHECKBOX_COLUMNS])
                # if values:
                #     if password:
                #original code end
                
                set_clause = ", ".join([f"{col}=?" for col in CHECKBOX_COLUMNS])

                #audit trail
                old_user_values = {}
                old_face_photo = None
                if values:
                    try:
                        cursor.execute(
                            "SELECT name, user_id, user_type, office, " + ", ".join(CHECKBOX_COLUMNS) + ", face_image_base64 FROM dbo.users WHERE id=?",
                            (values[0],)
                        )
                        old_user_row = cursor.fetchone()
                        if old_user_row is not None:
                            old_user_values["Name"] = str(old_user_row[0] or "").strip()
                            old_user_values["User ID"] = str(old_user_row[1] or "").strip()
                            old_user_values["User Type"] = str(old_user_row[2] or "").strip()
                            old_user_values["Office"] = str(old_user_row[3] or "").strip()
                            for permission_index, permission_column in enumerate(CHECKBOX_COLUMNS):
                                if old_user_row[4 + permission_index]:
                                    old_user_values[permission_column.replace("_", " ")] = "Yes"
                                else:
                                    old_user_values[permission_column.replace("_", " ")] = "No"
                            old_face_photo = old_user_row[4 + len(CHECKBOX_COLUMNS)]
                    except Exception as old_values_error:
                        print("AUDIT OLD VALUES ERROR:", old_values_error)
                        #audit trail end
                        

                if values:
                    if password:
                        cursor.execute(f"""
                            UPDATE dbo.users 
                            SET name=?, user_id=?, password=?, user_type=?, office=?, {set_clause}, face_image_base64=? 
                            WHERE id=?
                        """, (name, user_id, plain_pw, user_type, office, *permissions, face_b64_data[0], values[0]))
                    else:
                        cursor.execute(f"""
                            UPDATE dbo.users 
                            SET name=?, user_id=?, user_type=?, office=?, {set_clause}, face_image_base64=? 
                            WHERE id=?
                        """, (name, user_id, user_type, office, *permissions, face_b64_data[0], values[0]))
                #original code       
                # else:
                #     cursor.execute(f"""
                #         INSERT INTO dbo.users (name, user_id, password, user_type, office, {', '.join(CHECKBOX_COLUMNS)}, face_image_base64)
                #         VALUES (?, ?, ?, ?, ?, {', '.join('?' for _ in CHECKBOX_COLUMNS)}, ?)
                #     """, (name, user_id, plain_pw, user_type, office, *permissions, face_b64_data[0]))

                # conn.commit()
                # conn.close()
                #original code end
                
                #audit trail
                else:
                    cursor.execute(f"""
                        INSERT INTO dbo.users (name, user_id, password, user_type, office, {', '.join(CHECKBOX_COLUMNS)}, face_image_base64)
                        OUTPUT INSERTED.id
                        VALUES (?, ?, ?, ?, ?, {', '.join('?' for _ in CHECKBOX_COLUMNS)}, ?)
                    """, (name, user_id, plain_pw, user_type, office, *permissions, face_b64_data[0]))
                    new_user_record_id = cursor.fetchone()[0]

                conn.commit()

                if not values:
                    enabled_permissions = []
                    for permission_index, permission_column in enumerate(CHECKBOX_COLUMNS):
                        if permissions[permission_index]:
                            enabled_permissions.append(permission_column.replace("_", " "))
                    if len(enabled_permissions) == 0:
                        permissions_text = "None"
                    else:
                        permissions_text = ", ".join(enabled_permissions)

                    if face_b64_data[0]:
                        face_photo_text = "Yes"
                    else:
                        face_photo_text = "No"

                    created_user_details = (
                        f"Name: '{name}'; "
                        f"User ID: '{user_id}'; "
                        f"User Type: '{user_type}'; "
                        f"Office: '{office}'; "
                        f"Permissions: '{permissions_text}'; "
                        f"Face Photo: '{face_photo_text}'"
                    )
                    try:
                        log_audit_event(
                            conn,
                            session.user_data["id"],
                            session.user_data["name"],
                            "CREATE",
                            "User Management - Users Table",
                            record_id=str(new_user_record_id),
                            details=created_user_details
                        )
                    except Exception as audit_error:
                        print("AUDIT LOG ERROR:", audit_error)

                if values:
                    new_user_values = {
                        "Name": name,
                        "User ID": user_id,
                        "User Type": user_type,
                        "Office": office,
                    }
                    for permission_index, permission_column in enumerate(CHECKBOX_COLUMNS):
                        if permissions[permission_index]:
                            new_user_values[permission_column.replace("_", " ")] = "Yes"
                        else:
                            new_user_values[permission_column.replace("_", " ")] = "No"

                    audit_detail_lines = []
                    for field_name, new_text in new_user_values.items():
                        old_text = old_user_values.get(field_name, "")
                        if old_text != new_text:
                            audit_detail_lines.append(f"{field_name}: '{old_text}' -> '{new_text}'")

                    if password:
                        audit_detail_lines.append("Password: changed")

                    if (old_face_photo or None) != (face_b64_data[0] or None):
                        if not old_face_photo:
                            audit_detail_lines.append("Face Photo: added")
                        elif not face_b64_data[0]:
                            audit_detail_lines.append("Face Photo: removed")
                        else:
                            audit_detail_lines.append("Face Photo: changed")

                    if len(audit_detail_lines) == 0:
                        edited_user_details = "No field changes"
                    else:
                        edited_user_details = "; ".join(audit_detail_lines)
                    edited_user_details = f"Edited user: '{name}'; " + edited_user_details

                    try:
                        log_audit_event(
                            conn,
                            session.user_data["id"],
                            session.user_data["name"],
                            "UPDATE",
                            "User Management - Users Table",
                            record_id=str(values[0]),
                            details=edited_user_details
                        )
                    except Exception as audit_error:
                        print("AUDIT LOG ERROR:", audit_error)

                conn.close()
                #audit trail end
                
                self.load_users()
                form.destroy()
                messagebox.showinfo("✅ Success", f"Credentials updated, \nYou may need to restart user's program to see changes.")
            except Exception as e:
                messagebox.showerror("Error", str(e))
        width, height = 460, 780
        def cancel():
            form.destroy()

        # Configure window
        form = tk.Toplevel(self)
        form.title("✏️ Edit User" if values else "➕ Add User")
        form.resizable(False, False)
        form.grab_set()
        form.bind("<Escape>", lambda e: form.destroy())

        width, height = 760, 600
        self.center_window(form, width, height)

                # ---------------- COLORS (design only) ----------------
        page_bg = "#243342" if self.dark_mode else "#f1f5f9"
        card_bg = "#2c3e50" if self.dark_mode else "white"
        bg_color = card_bg
        fg_color = "white" if self.dark_mode else "#0f172a"
        muted_fg = "#cbd5e1" if self.dark_mode else "#64748b"
        entry_bg = "#34495e" if self.dark_mode else "#f8fafc"
        entry_fg = "white" if self.dark_mode else "#0f172a"
        border_color = "#4a5f75" if self.dark_mode else "#e2e8f0"
        accent = "#3498db" if self.dark_mode else "#2563eb"
        accent_hover = "#2980b9" if self.dark_mode else "#1d4ed8"

        form.configure(bg=page_bg)

        # ---------------- HELPERS (design only) ----------------
        def make_card(parent, title):
            outer = tk.Frame(parent, bg=card_bg, highlightthickness=1, highlightbackground=border_color)
            tk.Label(outer, text=title, bg=card_bg, fg=accent,
                     font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(10, 0))
            tk.Frame(outer, bg=border_color, height=1).pack(fill="x", padx=14, pady=(6, 8))
            inner = tk.Frame(outer, bg=card_bg)
            inner.pack(fill="both", expand=True, padx=14, pady=(0, 12))
            return outer, inner

        def style_entry(e):
            e.config(relief="flat", highlightthickness=1, highlightbackground=border_color,
                     highlightcolor=accent, font=("Segoe UI", 10))
            return e

        def card_label(parent, text, row):
            tk.Label(parent, text=text, bg=card_bg, fg=muted_fg,
                     font=("Segoe UI", 9)).grid(row=row, column=0, sticky="w", pady=6, padx=(0, 8))

        def flat_button(parent, text, command, bg, hover, fg="white", padx=14):
            b = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, relief="flat",
                          font=("Segoe UI", 10, "bold"), padx=padx, pady=6, cursor="hand2",
                          activebackground=hover, activeforeground=fg, bd=0)
            b.bind("<Enter>", lambda e: b.config(bg=hover))
            b.bind("<Leave>", lambda e: b.config(bg=bg))
            return b

        # ---------------- PAGE ----------------
        page = tk.Frame(form, bg=page_bg, padx=16, pady=14)
        page.pack(fill="both", expand=True)
        page.columnconfigure(0, weight=3)
        page.columnconfigure(1, weight=2)

        # ---------------- CARD 1: ACCOUNT INFO ----------------
        account_card, account = make_card(page, "👤 Account Info")
        account_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 10))
        account.columnconfigure(1, weight=1)

        row = 0
        card_label(account, "👤 Name:", row)
        entry_name = style_entry(tk.Entry(account, bg=entry_bg, fg=entry_fg, insertbackground=fg_color))
        entry_name.grid(row=row, column=1, columnspan=2, sticky="ew", pady=6, ipady=3)

        row += 1
        card_label(account, "🆔 User ID:", row)
        entry_userid = style_entry(tk.Entry(account, bg=entry_bg, fg=entry_fg, insertbackground=fg_color))
        entry_userid.grid(row=row, column=1, columnspan=2, sticky="ew", pady=6, ipady=3)

        def toggle_password():
            show = "" if entry_pass.cget("show") == "*" else "*"
            entry_pass.config(show=show)
            toggle_btn_pass.config(text="👁️" if show == "*" else "🙈")

        def toggle_confirm():
            show = "" if entry_confirm.cget("show") == "*" else "*"
            entry_confirm.config(show=show)
            toggle_btn_confirm.config(text="👁️" if show == "*" else "🙈")

        row += 1
        card_label(account, "🔑 Password:", row)
        entry_pass = style_entry(tk.Entry(account, show="*", bg=entry_bg, fg=entry_fg, insertbackground=fg_color))
        entry_pass.grid(row=row, column=1, sticky="ew", pady=6, ipady=3)
        toggle_btn_pass = tk.Button(account, text="👁️", width=3, command=toggle_password,
                                    bg=card_bg, fg=fg_color, relief="flat", cursor="hand2",
                                    activebackground=card_bg, bd=0)
        toggle_btn_pass.grid(row=row, column=2, padx=(4, 0), pady=6)

        row += 1
        card_label(account, "🔒 Confirm:", row)
        entry_confirm = style_entry(tk.Entry(account, show="*", bg=entry_bg, fg=entry_fg, insertbackground=fg_color))
        entry_confirm.grid(row=row, column=1, sticky="ew", pady=6, ipady=3)
        toggle_btn_confirm = tk.Button(account, text="👁️", width=3, command=toggle_confirm,
                                       bg=card_bg, fg=fg_color, relief="flat", cursor="hand2",
                                       activebackground=card_bg, bd=0)
        toggle_btn_confirm.grid(row=row, column=2, padx=(4, 0), pady=6)

        row += 1
        card_label(account, "👥 User Type:", row)
        combo_type = ttk.Combobox(account, values=USER_TYPES, state="readonly", font=("Segoe UI", 10))
        combo_type.grid(row=row, column=1, columnspan=2, sticky="ew", pady=6, ipady=2)

        row += 1
        card_label(account, "🏢 Office:", row)
        combo_office = ttk.Combobox(account, values=self.office_list, state="readonly", font=("Segoe UI", 10))
        combo_office.grid(row=row, column=1, columnspan=2, sticky="ew", pady=6, ipady=2)

        # ---------------- CARD 2: FACE PHOTO ----------------
        photo_card, photo = make_card(page, "🖼️ Face Photo")
        photo_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 10))

        img_frame = tk.Frame(photo, bg=card_bg, width=170, height=140)
        img_frame.pack_propagate(False)
        img_frame.pack(pady=(4, 8))

        img_preview = tk.Label(img_frame, bg="#ddd")
        img_preview.pack(fill="both", expand=True)

        def remove_photo():
            img_preview.config(image="", text="No Photo", font=("Segoe UI", 10), fg="gray", bg="#ddd")
            img_preview.image = None
            face_b64_data[0] = None

        remove_btn = tk.Button(img_frame, text="❌", command=remove_photo, bg="red", fg="white",
                               relief="flat", font=("Segoe UI", 8, "bold"), padx=2, pady=0,
                               cursor="hand2", bd=0)
        remove_btn.place(relx=1.0, rely=0.0, anchor="ne")

        # Start with no photo
        remove_photo()

        def upload_photo():
            file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.jpg *.jpeg *.png")])
            if file_path:
                img = Image.open(file_path).resize((120, 120))
                img_tk = ImageTk.PhotoImage(img)
                img_preview.config(image=img_tk, text="")
                img_preview.image = img_tk

                buffer = io.BytesIO()
                img.save(buffer, format="PNG")
                face_b64_data[0] = base64.b64encode(buffer.getvalue()).decode()

        def capture_photo():
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                messagebox.showerror("Camera Error", "Could not access the camera.")
                return

            messagebox.showinfo("Instructions", "Press 'Space' to capture, 'Esc' to cancel.")
            while True:
                ret, frame = cap.read()
                if not ret:
                    messagebox.showerror("Camera Error", "Failed to read from camera.")
                    break

                cv2.imshow("Capture Face Photo (Press Space to capture)", frame)
                key = cv2.waitKey(1)
                if key == 27:  # Esc
                    break
                elif key == 32:  # Space
                    cap.release()
                    cv2.destroyAllWindows()

                    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    img_pil = Image.fromarray(img).resize((120, 120))

                    img_tk = ImageTk.PhotoImage(img_pil)
                    img_preview.config(image=img_tk, text="")
                    img_preview.image = img_tk

                    buffer = io.BytesIO()
                    img_pil.save(buffer, format="PNG")
                    face_b64_data[0] = base64.b64encode(buffer.getvalue()).decode()
                    return

            cap.release()
            cv2.destroyAllWindows()

                # ---------------- UPLOAD / CAPTURE BUTTONS (inside Face Photo card) ----------------
        flat_button(photo, "📂 Upload Photo", upload_photo, entry_bg, border_color,
                    fg=fg_color, padx=10).pack(fill="x", pady=(0, 6))
        flat_button(photo, "📸 Capture Photo", capture_photo, entry_bg, border_color,
                    fg=fg_color, padx=10).pack(fill="x")

        perm_card, perm = make_card(page, "✅ Permissions")
        perm_card.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        checkbox_vars = {}
        for i, col in enumerate(CHECKBOX_COLUMNS):
            var = tk.BooleanVar()
            cb = tk.Checkbutton(perm, text=col.replace("_", " "), variable=var,
                                bg=card_bg, fg=fg_color, selectcolor=entry_bg,
                                activebackground=card_bg, activeforeground=fg_color,
                                font=("Segoe UI", 10), cursor="hand2")
            cb.grid(row=i // 4, column=i % 4, sticky="w", padx=(0, 18), pady=4)
            checkbox_vars[col] = var
        for c in range(4):
            perm.columnconfigure(c, weight=1)

        btn_frame = tk.Frame(page, bg=page_bg)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=(4, 0))
        flat_button(btn_frame, "💾 Save", save, accent, accent_hover, padx=24).pack(side="left", padx=8)
        flat_button(btn_frame, "❌ Cancel", cancel, "#e74c3c", "#c0392b", padx=24).pack(side="left", padx=8)

        if values:
            entry_name.insert(0, values[1])
            entry_userid.insert(0, values[2])
            combo_type.set(values[4])
            combo_office.set(values[5])
            for i, col in enumerate(CHECKBOX_COLUMNS):
                checkbox_vars[col].set(bool(values[6 + i]))

            # Load image preview if user has image
            try:
                if len(values) > 6 + len(CHECKBOX_COLUMNS):
                    base64_image_str = values[6 + len(CHECKBOX_COLUMNS)]
                    if base64_image_str:
                        image_data = base64.b64decode(base64_image_str)
                        image = Image.open(io.BytesIO(image_data)).resize((120, 120))
                        img_tk = ImageTk.PhotoImage(image)
                        img_preview.config(image=img_tk)
                        img_preview.image = img_tk
                        face_b64_data[0] = base64_image_str
            except Exception as e:
                print("Failed to load image:", e)

    def center_window(self, win, width, height):
        win.update_idletasks()
        screen_width = win.winfo_screenwidth()
        screen_height = win.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        win.geometry(f"{width}x{height}+{x}+{y}")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("User Management")
    root.geometry("1100x600")
    app = UserManagementForm(root, dark_mode=False)
    app.pack(fill="both", expand=True)
    root.mainloop()
