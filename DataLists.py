import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pyodbc
import configparser
import os
import pandas as pd
import socket
import configparser
import os
import pyodbc
import session
import customtkinter as ctk
from audit_log import log_audit_event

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

    # Force TCP/IP network library to skip named pipes and IPv6 delays
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
        #f"SERVER={server};DATABASE={database};Trusted_Connection=yes;"
        "Network=DBMSSOCN;"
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

def center_window(win):
    win.update_idletasks()
    w = win.winfo_width()
    h = win.winfo_height()
    x = (win.winfo_screenwidth() // 2) - (w // 2)
    y = (win.winfo_screenheight() // 2) - (h // 2)
    win.geometry(f"+{x}+{y}")

class DataLists(ttk.Frame):
    def __init__(self, parent, dark_mode=False):
        super().__init__(parent)
        self.master_window = self.winfo_toplevel()
        self.pack(fill="both", expand=True)
        self.dark_mode = dark_mode

        # Color Scheme
        self.bg_color = "#2c3e50" if self.dark_mode else "white"
        self.fg_color = "#ecf0f1" if self.dark_mode else "black"
        self.entry_bg = "#34495e" if self.dark_mode else "white"
        self.entry_fg = "#ecf0f1" if self.dark_mode else "black"
        self.button_bg = "#2980b9" if self.dark_mode else "#e0e0e0"
        self.button_active_bg = "#3498db" if self.dark_mode else "#d5d5d5"

        style = ttk.Style()
        style.theme_use("default")
        tv_style = "Dark.Treeview" if self.dark_mode else "Light.Treeview"
        style.configure(tv_style,
                        background=self.entry_bg,
                        foreground=self.fg_color,
                        fieldbackground=self.entry_bg,
                        font=("Calibri", 11))
        style.configure(tv_style + ".Heading",
                        background=self.bg_color,
                        foreground=self.fg_color,
                        font=("Segoe UI", 10, "bold"))
        style.map(tv_style, background=[("selected", "#9370DB")], foreground=[("selected", "#ffffff")])
        style.configure("Custom.TButton",
                        font=("Segoe UI", 10, "bold"),
                        foreground="white" if self.dark_mode else "black",
                        background=self.button_bg,
                        borderwidth=0,
                        padding=6)
        style.map("Custom.TButton", background=[("active", self.button_active_bg)])

        # Split View Layout
        self.left_panel = tk.Frame(self, bg=self.bg_color)
        self.left_panel.pack(side="left", fill="y", padx=(0, 2), pady=10)
        self.right_panel = tk.Frame(self, bg=self.bg_color)
        self.right_panel.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=10)

        # Master - Section List
        self.sections = [
            {
                "name": "Division / Offices",
                "table": "offices",
                "columns": ("ID", "Division / Office", "Office Head", "Head's Designation"),
                "db_columns": ("id", "office_name", "office_head", "head_designation"),
                "icon": "🏢"
            },
            {
                "name": "UACS",
                "table": "uacs",
                "columns": ("ID", "UACS Code", "UACS Description"),
                "db_columns": ("id", "code", "description"),
                "icon": "🔢"
            },
            {
                "name": "Funding Source",
                "table": "funding_sources",
                "columns": ("ID", "Funding Source"),
                "db_columns": ("id", "source"),
                "icon": "💵"
            },
            {
                "name": "PAP MFO",
                "table": "PAP_MFO",
                "columns": ("ID", "PAP MFO"),
                "db_columns": ("id", "pap_mfo"),
                "icon": "📊"
            },
            {
                "name": "Payee / Creditors",
                "table": "payees",
                "columns": ("ID", "Payee / Creditor Name"),
                "db_columns": ("id", "payee_name"),
                "icon": "👤"
            }



        ]
        # self.section_var = tk.StringVar()
        # for section in self.sections:
        #     b = tk.Radiobutton(
        #         self.left_panel, text=f"{section['icon']} {section['name']}", variable=self.section_var,
        #         value=section["name"], indicatoron=0, width=22,
        #         font=("Segoe UI", 11, "bold"),
        #         bg="#34495e" if self.dark_mode else "#e0e0e0",
        #         fg=self.fg_color, selectcolor="#2980b9" if self.dark_mode else "#e0e0e0",
        #         activebackground="#2980b9" if self.dark_mode else "#d5d5d5",
        #         activeforeground="white" if self.dark_mode else "black",
        #         relief="flat", bd=0,
        #         command=self.switch_section
        #     )
        #     b.pack(fill="x", padx=4, pady=6)
        # self.section_var.set(self.sections[0]["name"])
        
        self.section_var = tk.StringVar()
        self.section_buttons = []
        for section in self.sections:
            btn = ctk.CTkButton(
                self.left_panel,
                text=f"{section['icon']} {section['name']}",
                anchor="w",
                fg_color="#F8F9FA",
                text_color="#08090A",
                hover_color="#EDF2F7",
                font=("Segoe UI", 15, "bold"),
                corner_radius=8,
                border_width=1,
                border_color="#E2E8F0",
                width=200,
                height=35,
                cursor="hand2",
                command=lambda s=section: self.select_section(s["name"])
            )
            btn.pack(fill="x", padx=4, pady=6)
            self.section_buttons.append((section["name"], btn))

        self.section_var.set(self.sections[0]["name"])
        self._highlight_section_button(self.sections[0]["name"])
        
        # Detail - Table Area
        self.detail_frames = {}
        for section in self.sections:
            f = tk.Frame(self.right_panel, bg=self.bg_color)
            self.detail_frames[section["name"]] = f
            # Build the table UI for each section, but only show the selected one
            self.build_table_ui(
                frame=f,
                table_name=section["table"],
                columns=section["columns"],
                db_columns=section["db_columns"],
                tv_style=tv_style,
                paginated=(section["table"] in ("payees", "uacs", "offices", "PAP_MFO"))
            )
            f.pack(fill="both", expand=True)
            f.pack_forget()
        self.detail_frames[self.section_var.get()].pack(fill="both", expand=True)
        
    def select_section(self, name):
        self.section_var.set(name)
        self._highlight_section_button(name)
        self.switch_section()

    def _highlight_section_button(self, active_name):
        for name, btn in self.section_buttons:
            if name == active_name:
                btn.configure(
                    fg_color="#2563EB",
                    hover_color="#2563EB",
                    text_color="white",
                    border_width=0
                )
            else:
                btn.configure(
                    fg_color="#F8F9FA",
                    hover_color="#EDF2F7",
                    text_color="#08090A",
                    font=("Segoe UI", 15, "bold"),
                    border_width=1,
                    border_color="#E2E8F0"
                )
    

    def switch_section(self):
        for f in self.detail_frames.values():
            f.pack_forget()
        self.detail_frames[self.section_var.get()].pack(fill="both", expand=True)

    def build_table_ui(self, frame, table_name, columns, db_columns, tv_style, paginated=False):
        top_frame = tk.Frame(frame, bg=self.bg_color)
        top_frame.pack(fill="x", pady=(0, 5))
        tk.Label(top_frame, text="Filter: ", bg=self.bg_color, fg=self.fg_color).pack(side="left")
        filter_entry = tk.Entry(top_frame, bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg, width=30)
        filter_entry.pack(side="left", padx=(0, 10))

        # Table + controls
        tree_frame = tk.Frame(frame, bg=self.bg_color)
        tree_frame.pack(fill="both", expand=True)

        tree_scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient="horizontal")

        visible_columns = db_columns[1:]

        tree_style_name = tv_style
        tree_row_height = 32
        if table_name == "offices":             
            tree_style_name = "Offices." + tv_style
            tree_row_height = 40
            ttk.Style().configure(tree_style_name, rowheight=tree_row_height)
        elif table_name == "uacs":
            tree_style_name = "Uacs." + tv_style
            tree_row_height = 40
            ttk.Style().configure(tree_style_name, rowheight=tree_row_height)
        elif table_name == "funding_sources":
            tree_style_name = "Funding Source." + tv_style
            tree_row_height = 40
            ttk.Style().configure(tree_style_name, rowheight=tree_row_height) 
        elif table_name == "PAP_MFO":
            tree_style_name = "PAP MFO." + tv_style
            tree_row_height = 40
            ttk.Style().configure(tree_style_name, rowheight=tree_row_height)  
        elif table_name == "payees":
            tree_style_name = "Payee / Creditors." + tv_style
            tree_row_height = 40
            ttk.Style().configure(tree_style_name, rowheight=tree_row_height)   
        tree = ttk.Treeview(
            tree_frame,
            columns=visible_columns,
            show="headings",
            selectmode="extended",
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set,
            style=tree_style_name
        )

        header_labels = {
            "office_name": "🏢 Division / Office",
            "code": "🔢 UACS Code",
            "description": "📄 UACS Description",
            "source": "💵 Funding Source",
            "funding_source": "💰 Funding Source"
        }

        for col in visible_columns:
            tree.heading(col, text=header_labels.get(col, col))
            col_anchor = "w" if col == "office_name" else "center"
            tree.column(col, anchor=col_anchor, width=200)

        tree.grid(row=0, column=0, sticky="nsew")
        tree_scroll_y.config(command=tree.yview)
        tree_scroll_y.grid(row=0, column=1, sticky="ns")
        tree_scroll_x.config(command=tree.xview)
        tree_scroll_x.grid(row=1, column=0, sticky="ew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)
        
        page_state = {"current_page": 0, "all_rows": []}
        page_info_var = tk.StringVar(value="Page 1 of 1")
        record_info_var = tk.StringVar(value="Showing 0-0 of 0")

        def get_page_size():
            row_height = tree_row_height
            tree_height = tree.winfo_height()
            if tree_height <= 1: 
                return 15
            size = tree_height // row_height
            return max(size, 5) 

        def load_data():
            tree.delete(*tree.get_children())
            filter_text = filter_entry.get().strip()
            query = f"SELECT * FROM {table_name}"
            params = []
            if filter_text:
                like_clauses = " OR ".join([f"{col} LIKE ?" for col in db_columns[1:]])
                query += f" WHERE {like_clauses}"
                params = [f"%{filter_text}%"] * len(db_columns[1:])
            with get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                rows = cursor.fetchall()
            
            if paginated:
                page_state["all_rows"] = rows
                total_records = len(rows)
                page_size = get_page_size()
                total_pages = max(1, (total_records + page_size - 1) // page_size)

                if page_state["current_page"] >= total_pages:
                    page_state["current_page"] = total_pages - 1
                if page_state["current_page"] < 0:
                    page_state["current_page"] = 0

                start = page_state["current_page"] * page_size
                end = start + page_size
                display_rows = rows[start:end]

                page_info_var.set(f"Page {page_state['current_page'] + 1} of {total_pages}")
                
                start_record = start + 1
                end_record = min(end, total_records)
                
                if total_records == 0:
                    record_info_var.set("Showing 0-0 of 0")
                else:
                    record_info_var.set(f"Showing {start_record} - {end_record} of {total_records}")
            else:
                display_rows = rows     
            
            for row in display_rows:
                tree.insert("", "end", values=[str(cell) for cell in row[1:]], tags=(str(row[0]),))
            tree.selection_remove(tree.selection()) 
            
        def on_tree_resize(event=None):
                if hasattr(frame, "_resize_after_id") and frame._resize_after_id:
                    frame.after_cancel(frame._resize_after_id)
                frame._resize_after_id = frame.after(200, load_data)

        tree.bind("<Configure>", on_tree_resize)

        # filter_entry.bind("<KeyRelease>", lambda e: load_data())
        def on_filter_change(e=None):
            page_state["current_page"] = 0
            load_data()

        filter_entry.bind("<KeyRelease>", on_filter_change)
        
        #audit trail
        audit_table_labels = {
            "offices": "Data Lists - Division/Offices Table",
            "uacs": "Data Lists - UACS Table",
            "funding_sources": "Data Lists -  Funding Source Table",
            "PAP_MFO": "Data Lists - PAP/MFO Table",
            "payees": "Data Lists - Payees Table"
        }
        audit_enabled_actions = {
            "offices": ("CREATE", "UPDATE", "DELETE", "IMPORT", "EXPORT"),
            "uacs": ("CREATE", "UPDATE", "DELETE", "IMPORT", "EXPORT"),
            "funding_sources": ("CREATE", "UPDATE", "DELETE", "IMPORT", "EXPORT"),
            "PAP_MFO": ("CREATE", "UPDATE", "DELETE", "IMPORT", "EXPORT"),
            "payees": ("CREATE", "UPDATE", "DELETE", "IMPORT", "EXPORT")
        }
        audit_table_name = audit_table_labels.get(table_name)
        audit_field_labels = list(columns[1:])

        def write_audit(audit_conn, action_name, record_id, details):
            if audit_table_name is None:
                return
            if action_name not in audit_enabled_actions.get(table_name,()):
                return
            try:
                log_audit_event(
                    audit_conn,
                    session.user_data["id"],
                    session.user_data["name"],
                    action_name,
                    audit_table_name,
                    record_id=record_id,
                    details=details
                )
            except Exception as audit_error:
                print("AUDIT LOG ERROR:", audit_error)
                #audit trail end


        def add_item():
            add_win = tk.Toplevel(self.master_window, bg=self.bg_color)
            add_win.title("Add Entry")
            add_win.transient(self.master_window)
            add_win.grab_set()
            add_win.configure(padx=20, pady=20)
            add_win.resizable(False, False)
            tk.Label(add_win, text="💡 Add New Entry", font=("Segoe UI", 11, "bold"),
                     bg=self.bg_color, fg=self.fg_color).grid(
                row=0, column=0, columnspan=2, pady=(0, 15)
            )
            entries = []
            for i, col in enumerate(db_columns[1:]):
                tk.Label(add_win, text=col.replace("_", " ").title() + ":", bg=self.bg_color, fg=self.fg_color).grid(
                    row=i + 1, column=0, sticky="e", padx=(0, 10), pady=5
                )
                entry = tk.Text(add_win, width=35, height=2, wrap="word", bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg)
                entry.grid(row=i + 1, column=1, sticky="w", pady=5)
                entries.append(entry)
            def save():
                values = [entry.get("1.0", "end-1c").strip() for entry in entries]
                if not all(values):
                    messagebox.showwarning("Validation", "All fields are required.", parent=add_win)
                    return
                with get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE {db_columns[1]} = ?", (values[0],))
                    if cursor.fetchone()[0] > 0:
                        messagebox.showerror("Duplicate", f"'{values[0]}' already exists.", parent=add_win)
                        return
                    placeholders = ",".join(["?"] * len(values))
                    
                    
                #original code
                #     cursor.execute(
                #         f"INSERT INTO {table_name} ({', '.join(db_columns[1:])}) VALUES ({placeholders})", values
                #     )
                #     conn.commit()
                # add_win.destroy()
                #original code end
                
                    if audit_table_name is None:
                        cursor.execute(
                            f"INSERT INTO {table_name} ({', '.join(db_columns[1:])}) VALUES ({placeholders})", values
                        )
                        conn.commit()
                    else:
                        cursor.execute(
                            f"INSERT INTO {table_name} ({', '.join(db_columns[1:])}) OUTPUT INSERTED.{db_columns[0]} VALUES ({placeholders})", values
                        )
                        new_record_id = cursor.fetchone()[0]
                        conn.commit()

                        created_lines = []
                        for field_index, field_label in enumerate(audit_field_labels):
                            created_lines.append(f"{field_label}: '{values[field_index]}'")
                        write_audit(conn, "CREATE", str(new_record_id), "; ".join(created_lines))
                add_win.destroy()
                
                load_data()
                messagebox.showinfo("Success", "✅ Entry added successfully!", parent=self.master_window)
            button_frame = tk.Frame(add_win, bg=self.bg_color)
            button_frame.grid(row=len(db_columns) + 2, column=0, columnspan=2, pady=(20, 0), sticky="e")
            tk.Button(button_frame, text="❌ Cancel", bg="#b71c1c", fg="white", command=add_win.destroy, width=10).pack(side="right", padx=(5, 0))
            tk.Button(button_frame, text="💾 Save", bg="#388E3C", fg="white", command=save, width=10).pack(side="right")
            
            center_window(add_win)

        def delete_selected():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Delete", "No items selected.", parent=self.master_window)
                return
            confirm = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete {len(selected)} item(s)?", parent=self.master_window)
            if not confirm:
                return
            ids = [tree.item(i)['tags'][0] for i in selected]
            
            #original code
            # with get_connection() as conn:
            #     cursor = conn.cursor()
            #     cursor.executemany(f"DELETE FROM {table_name} WHERE {db_columns[0]} = ?", [(i,) for i in ids])
            #     conn.commit()
            # load_data()
            #original code end
            
            #audit trail
            with get_connection() as conn:
                cursor = conn.cursor()

                deleted_snapshots = {}
                if audit_table_name is not None:
                    for delete_id in ids:
                        cursor.execute(
                            f"SELECT {', '.join(db_columns[1:])} FROM {table_name} WHERE {db_columns[0]} = ?",
                            (delete_id,)
                        )
                        snapshot_row = cursor.fetchone()
                        snapshot_lines = []
                        if snapshot_row is not None:
                            for field_index, field_label in enumerate(audit_field_labels):
                                snapshot_lines.append(f"{field_label}: '{snapshot_row[field_index] or ''}'")
                        deleted_snapshots[delete_id] = "; ".join(snapshot_lines)

                cursor.executemany(f"DELETE FROM {table_name} WHERE {db_columns[0]} = ?", [(i,) for i in ids])
                conn.commit()

                for delete_id in ids:
                    write_audit(conn, "DELETE", str(delete_id), deleted_snapshots.get(delete_id, ""))
            load_data()
            messagebox.showinfo("Success", "✅ Deleted successfully!", parent=self.master_window)
            #audit trail end

        def edit_item():
            selected = tree.selection()
            if len(selected) != 1:
                return
            item = tree.item(selected[0])['values']
            if not item:
                return
            # ---------- design only ----------
            win_bg = "#243342" if self.dark_mode else "#f1f5f9"
            card_bg = self.bg_color
            border_color = "#4a5f75" if self.dark_mode else "#e2e8f0"
            muted_fg = "#cbd5e1" if self.dark_mode else "#64748b"
            accent = "#3498db" if self.dark_mode else "#2563eb"
            accent_hover = "#2980b9" if self.dark_mode else "#1d4ed8"
            cancel_bg = "#34495e" if self.dark_mode else "#e2e8f0"
            cancel_hover = "#4a5f75" if self.dark_mode else "#cbd5e1"
            cancel_fg = "white" if self.dark_mode else "#0f172a"

            edit_win = tk.Toplevel(self.master_window, bg=win_bg)
            edit_win.title("Edit Entry")
            edit_win.transient(self.master_window)
            edit_win.grab_set()
            edit_win.resizable(False, False)

            card = tk.Frame(edit_win, bg=card_bg, highlightthickness=1, highlightbackground=border_color)
            card.pack(padx=20, pady=20)

            tk.Label(card, text="📝 Edit Entry", font=("Segoe UI", 14, "bold"),
                     bg=card_bg, fg=accent).pack(anchor="w", padx=20, pady=(16, 0))
            tk.Label(card, text="Update the details below, then click Save.", font=("Segoe UI", 9),
                     bg=card_bg, fg=muted_fg).pack(anchor="w", padx=20, pady=(2, 0))
            tk.Frame(card, bg=border_color, height=1).pack(fill="x", padx=20, pady=(10, 12))

            form_body = tk.Frame(card, bg=card_bg)
            form_body.pack(fill="x", padx=20)
            form_body.columnconfigure(0, weight=1)

            entries = []
            for i, col in enumerate(db_columns[1:]):
                tk.Label(form_body, text=col.replace("_", " ").title(), font=("Segoe UI", 9, "bold"),
                         bg=card_bg, fg=muted_fg).grid(row=i * 2, column=0, sticky="w", pady=(6, 2))
                entry = tk.Text(form_body, width=42, height=2, wrap="word",
                                bg=self.entry_bg, fg=self.entry_fg, insertbackground=self.entry_fg,
                                relief="flat", font=("Segoe UI", 10), padx=8, pady=6,
                                highlightthickness=1, highlightbackground=border_color,
                                highlightcolor=accent)
                entry.insert("1.0", item[i])
                entry.grid(row=i * 2 + 1, column=0, sticky="ew", pady=(0, 4))
                entries.append(entry)
            def update():
                updated = [entry.get("1.0", "end-1c").strip() for entry in entries]
                if not all(updated):
                    messagebox.showwarning("Validation", "All fields are required.", parent=edit_win)
                    return
                
                #original code
                # record_id = int(tree.item(selected[0])['tags'][0])
                # with get_connection() as conn:
                #     cursor = conn.cursor()
                #     set_clause = ", ".join([f"{col} = ?" for col in db_columns[1:]])
                #     cursor.execute(
                #         f"UPDATE {table_name} SET {set_clause} WHERE {db_columns[0]} = ?",
                #         (*updated, record_id)
                #     )
                #     conn.commit()
                # edit_win.destroy()
                #original code end
                
                
                #audit trail new
                record_id = int(tree.item(selected[0])['tags'][0])
                with get_connection() as conn:
                    cursor = conn.cursor()

                    old_values = []
                    if audit_table_name is not None:
                        cursor.execute(
                            f"SELECT {', '.join(db_columns[1:])} FROM {table_name} WHERE {db_columns[0]} = ?",
                            (record_id,)
                        )
                        old_row = cursor.fetchone()
                        if old_row is not None:
                            for old_cell in old_row:
                                old_values.append(str(old_cell or "").strip())
                                
                    set_clause = ", ".join([f"{col} = ?" for col in db_columns[1:]])
                    cursor.execute(
                        f"UPDATE {table_name} SET {set_clause} WHERE {db_columns[0]} = ?",
                        (*updated, record_id)
                    )
                    conn.commit()

                    if audit_table_name is not None:
                        change_lines = []
                        for field_index, field_label in enumerate(audit_field_labels):
                            old_text = ""
                            if field_index < len(old_values):
                                old_text = old_values[field_index]
                            new_text = str(updated[field_index]).strip()
                            if old_text != new_text:
                                change_lines.append(f"{field_label}: '{old_text}' -> '{new_text}'")
                        if len(change_lines) == 0:
                            change_details = "No field changes"
                        else:
                            change_details = "; ".join(change_lines)
                        write_audit(conn, "UPDATE", str(record_id), change_details)
                edit_win.destroy()
                #audit trail end
                
                load_data()
                messagebox.showinfo("Success", "✅ Entry updated successfully!", parent=self.master_window)
            button_frame = tk.Frame(card, bg=card_bg)
            button_frame.pack(fill="x", padx=20, pady=(12, 20))

            save_btn = tk.Button(button_frame, text="💾 Save", command=update,
                                 bg=accent, fg="white", activebackground=accent_hover,
                                 activeforeground="white", relief="flat", bd=0,
                                 font=("Segoe UI", 10, "bold"), padx=20, pady=6, cursor="hand2")
            save_btn.pack(side="right")
            save_btn.bind("<Enter>", lambda e: save_btn.config(bg=accent_hover))
            save_btn.bind("<Leave>", lambda e: save_btn.config(bg=accent))

            cancel_btn = tk.Button(button_frame, text="Cancel", command=edit_win.destroy,
                                   bg=cancel_bg, fg=cancel_fg, activebackground=cancel_hover,
                                   activeforeground=cancel_fg, relief="flat", bd=0,
                                   font=("Segoe UI", 10, "bold"), padx=20, pady=6, cursor="hand2")
            cancel_btn.pack(side="right", padx=(0, 8))
            cancel_btn.bind("<Enter>", lambda e: cancel_btn.config(bg=cancel_hover))
            cancel_btn.bind("<Leave>", lambda e: cancel_btn.config(bg=cancel_bg))
            center_window(edit_win)

        def export_excel():
            file_path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")], parent=self.master_window)
            if not file_path:
                return
            with get_connection() as conn:
                df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
                df.to_excel(file_path, index=False)
                write_audit(
                    conn, "EXPORT", "0",
                    f"File: '{os.path.basename(file_path)}'; Records exported: '{len(df)}'"
                )
            messagebox.showinfo("Export", "Data exported successfully.", parent=self.master_window)

        def import_excel():
            file_path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx *.xls")], parent=self.master_window)
            if not file_path:
                return
            df = pd.read_excel(file_path)
            required_columns = db_columns[1:]
            if not all(col in df.columns for col in required_columns):
                messagebox.showerror("Import Error", f"Excel file must include columns: {', '.join(required_columns)}", parent=self.master_window)
                return
            rows_in_file = len(df)
            imported_count = 0
            df = df.drop_duplicates(subset=required_columns)
            with get_connection() as conn:
                cursor = conn.cursor()
                for _, row in df.iterrows():
                    values = [row[col] for col in required_columns]
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE {db_columns[1]} = ?", (values[0],))
                    if cursor.fetchone()[0] == 0:
                        placeholders = ",".join(["?"] * len(required_columns))
                        cursor.execute(f"INSERT INTO {table_name} ({', '.join(required_columns)}) VALUES ({placeholders})", values)
                        imported_count += 1
                conn.commit()
                write_audit(
                    conn, "IMPORT", "0",
                    f"File: '{os.path.basename(file_path)}'; Rows in file: '{rows_in_file}'; "
                    f"Records imported: '{imported_count}'; "
                    f"Skipped (duplicate): '{rows_in_file - imported_count}'"
                )
            load_data()

        # Buttons on the right
        button_fg = "white" if self.dark_mode else "black"

        tk.Button(top_frame, text="➕ Add Entry",
                  bg=self.button_bg, fg=button_fg,
                  activebackground=self.button_active_bg,
                  activeforeground=button_fg,
                  borderwidth=0, command=add_item).pack(side="left", padx=(0, 5))

        tk.Button(top_frame, text="🗑 Delete Selected",
                  bg=self.button_bg, fg=button_fg,
                  activebackground=self.button_active_bg,
                  activeforeground=button_fg,
                  borderwidth=0, command=delete_selected).pack(side="left", padx=(0, 5))

        tk.Button(top_frame, text="📥 Import Data",
                  bg=self.button_bg, fg=button_fg,
                  activebackground=self.button_active_bg,
                  activeforeground=button_fg,
                  borderwidth=0, command=import_excel).pack(side="left", padx=(0, 5))

        tk.Button(top_frame, text="📤 Export Data",
                  bg=self.button_bg, fg=button_fg,
                  activebackground=self.button_active_bg,
                  activeforeground=button_fg,
                  borderwidth=0, command=export_excel).pack(side="left", padx=(0, 5))

        tk.Button(top_frame, text="🔄 Refresh Table",
                  bg=self.button_bg, fg=button_fg,
                  activebackground=self.button_active_bg,
                  activeforeground=button_fg,
                  borderwidth=0, command=load_data).pack(side="left", padx=(0, 5))

        tree.bind("<Double-1>", lambda e: edit_item())
        if paginated:
            pagination_frame = tk.Frame(frame, bg=self.bg_color)
            pagination_frame.pack(fill="x", pady=(5, 0))

            tk.Label(pagination_frame, textvariable=record_info_var, bg=self.bg_color, fg=self.fg_color, font=("Segoe UI", 10, "bold")).pack(side="left")

            right_frame = tk.Frame(pagination_frame, bg=self.bg_color)
            right_frame.pack(side="right")

            tk.Label(right_frame, textvariable=page_info_var, bg=self.bg_color, fg=self.fg_color, font=("Segoe UI", 10, "bold")).pack(side="left", padx=3)

            def prev_page():
                if page_state["current_page"] > 0:
                    page_state["current_page"] -= 1
                    load_data()

            def next_page():
                total_records = len(page_state["all_rows"])
                page_size = get_page_size()
                total_pages = max(1, (total_records + page_size - 1) // page_size)
                if page_state["current_page"] + 1 < total_pages:
                    page_state["current_page"] += 1
                    load_data()

            tk.Button(right_frame, text="◀ Previous", command=prev_page, bg="#185FA5", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3).pack(side="left", padx=3)
            tk.Button(right_frame, text="Next ▶", command=next_page, bg="#185FA5", fg="white", activebackground="#357ABD", font=("Segoe UI", 8, "bold"), padx=10, pady=3).pack(side="left", padx=3)
            
        load_data()
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Data Lists (Split View)")
    root.geometry("1000x600")
    app = DataLists(root, dark_mode=True)
    root.configure(bg="#2c3e50")
    root.mainloop()
