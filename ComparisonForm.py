# ComparisonForm.py
import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc
import webbrowser  # make sure this is at the top
import os
import socket
import configparser
import os
import pyodbc
import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
import session
from audit_log import log_audit_event
import re



def parse_comparison_audit_details(details):
    text = str(details or "").strip()
    if not text:
        return None

    field_pattern = r"(?:Year|Division/Office|Links)"
    kv_regex = (
        r"(" + field_pattern + r"): '(.*?)'"
        r"(?=; " + field_pattern + r": '|$)"
    )

    # UPDATE
    if text.startswith("Edited") or text.startswith("No field changes"):
        changed_regex = (
            r"(" + field_pattern + r") changed from '(.*?)' to '(.*?)'"
            r"(?=; " + field_pattern + r" changed from|\. Unchanged:|$)"
        )
        change_rows = [
            (field_name, old_text, new_text)
            for field_name, old_text, new_text in re.findall(changed_regex, text, re.DOTALL)
        ]

        if "Unchanged:" in text:
            unchanged_part = text.split("Unchanged:", 1)[1]
        elif text.startswith("No field changes"):
            unchanged_part = text.split("Record -", 1)[-1]
        else:
            unchanged_part = ""

        info_rows = [
            (field_name, value_text)
            for field_name, value_text in re.findall(kv_regex, unchanged_part.strip(), re.DOTALL)
        ]
        return info_rows, change_rows
    found = re.findall(kv_regex, text, re.DOTALL)
    if not found:
        return None

    change_rows = [(field_name, value_text, value_text) for field_name, value_text in found]
    return [], change_rows



class ComparisonForm(tk.Frame):
    def __init__(self, parent, connection, dark_mode=False):
        super().__init__(parent, bg="#2c3e50" if dark_mode else "#f0f0f0")
        self.connection = connection
        self.dark_mode = dark_mode

        # Title
        title_label = tk.Label(
            self,
            text="PPMP Revisions & Quick Access Links",
            font=("Segoe UI", 15, "bold"),
            fg="white" if dark_mode else "black",
            bg="#2c3e50" if dark_mode else "#f0f0f0"
        )
        title_label.pack(pady=10)

        # Buttons + Filter in the same row
        top_frame = tk.Frame(self, bg=self.cget("bg"))
        top_frame.pack(fill="x", padx=10, pady=5)

        # Add button
        add_btn = tk.Button(
            top_frame,
            text="➕ Add",
            command=self.add_entry,
            bg="#2563EB",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            activebackground="#2ecc71",
            activeforeground="white",
            padx=10, pady=4
        )
        add_btn.pack(side="left", padx=2, ipady=1, ipadx=50)


        # Delete button
        delete_btn = tk.Button(
            top_frame,
            text="🗑️ Delete",
            command=self.delete_selected,
            bg="#DC2626",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            activebackground="#e74c3c",
            activeforeground="white",
            padx=2, pady=2
        )
        delete_btn.pack(side="left", padx=2, ipady=1, ipadx=50)

        # Filter label (right after Delete)
        tk.Label(
            top_frame,
            text="🔍 Filter:",
            bg=self.cget("bg"),
            fg="white" if self.dark_mode else "black",
            font=("Segoe UI", 10, "bold")
        ).pack(side="left", padx=(10, 5))
        
        self.page = 0
        self.page_size = 16
        self.total_rows = 0

        # Filter entry
        self.filter_var = tk.StringVar()
        filter_entry = tk.Entry(top_frame, textvariable=self.filter_var, width=40, insertbackground="black", bd=2, relief="solid")
        filter_entry.pack(side="left", padx=5)
        self.filter_var.trace_add("write", lambda *args: self.load_data())
        
        
        style = ttk.Style()
        
        #row
        style.configure("comparison.Treeview", font=("Calibri UI", 12), rowheight=32,  background="#F9FAFB", foreground="#111827")
        #heading
        style.configure("comparison.Treeview.Heading", font=("Segoe UI", 11, "bold"), background="#000066", foreground="white", padding=(0,5))

        # Treeview
        
        columns = ("Year", "DivisionOffice", "Links")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", style="comparison.Treeview")
        self.tree.heading("Year", text="Year")
        self.tree.column("Year", width=120, anchor="center", stretch=False)

        self.tree.heading("DivisionOffice", text="Division/Office")
        self.tree.column("DivisionOffice", width=300, anchor="w", stretch=False)

        self.tree.heading("Links", text="Links")
        self.tree.column("Links", width=500, anchor="w")  # stretch allowed

        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        self.tree.bind("<Double-1>", self.edit_entry)
        # Make links column interactive
        self.tree.bind("<Motion>", self.on_tree_motion)
        self.tree.bind("<Button-1>", self.on_link_click)
        
        self.tree.bind("<Configure>", self._on_tree_resize)

        
        
        comparison_pagination_frame = tk.Frame(self)
        comparison_pagination_frame.pack(fill="x", padx=10, pady=(0,10))
        
        comparison_pagination_frame.grid_columnconfigure(0, weight=1)
        
        self.comparison_table_record = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(comparison_pagination_frame, textvariable=self.comparison_table_record, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        
        right_frame = tk.Frame(comparison_pagination_frame)
        right_frame.grid(row=0, column=1, sticky="e")
        
        self.comparison_table_page = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.comparison_table_page, font=("Segoe UI", 10, "bold")).pack(side="left", padx=3)
        
        self.comparison_table_prev = tk.Button(right_frame, text="◀ Previous", command=self.comparison_table_prev_page, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.comparison_table_prev.pack(side="left", padx=3)
        self.comparison_table_next = tk.Button(right_frame, text="Next ▶", command=self.comparison_table_next_page, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.comparison_table_next.pack(side="left", padx=3)
        
        self.after(30, self.load_data)
        
    def _on_tree_resize(self, event):
        new_height = event.height
        if not hasattr(self, '_last_tree_height') or abs(new_height - self._last_tree_height) > 30:
            self._last_tree_height = new_height
            self.page = 0
            self.load_data()
    

    # def load_data(self):
    #     """Load comparison data into the table, with optional filtering."""
    #     for i in self.tree.get_children():
    #         self.tree.delete(i)

    #     cursor = self.connection.cursor()
    #     filter_text = self.filter_var.get().strip() if hasattr(self, "filter_var") else ""

    #     if filter_text:
    #         cursor.execute("""
    #             SELECT Year, DivisionOffice, Links
    #             FROM dbo.comparison
    #             WHERE CAST(Year AS NVARCHAR) LIKE ? 
    #                OR DivisionOffice LIKE ? 
    #                OR Links LIKE ?
    #             ORDER BY Year DESC;
    #         """, (f"%{filter_text}%", f"%{filter_text}%", f"%{filter_text}%"))
    #     else:
    #         cursor.execute("SELECT Year, DivisionOffice, Links FROM dbo.comparison ORDER BY Year DESC;")

    #     for row in cursor.fetchall():
    #         self.tree.insert("", "end", values=[str(col) if col is not None else "" for col in row])
    
    def load_data(self):
        """Load comparison data into the table, with optional filtering."""
        for i in self.tree.get_children():
            self.tree.delete(i)
            
        
        row_height = 32
        tree_height = self.tree.winfo_height()
        self.page_size = max(5, (tree_height // row_height) -1)


        cursor = self.connection.cursor()
        filter_text = self.filter_var.get().strip() if hasattr(self, "filter_var") else ""

        if filter_text:
            cursor.execute("""
                SELECT Year, DivisionOffice, Links
                FROM dbo.comparison
                WHERE CAST(Year AS NVARCHAR) LIKE ? 
                OR DivisionOffice LIKE ? 
                OR Links LIKE ?
                ORDER BY Year DESC;
            """, (f"%{filter_text}%", f"%{filter_text}%", f"%{filter_text}%"))
        else:
            cursor.execute("SELECT Year, DivisionOffice, Links FROM dbo.comparison ORDER BY Year DESC;")

        all_rows = cursor.fetchall()
        self.total_rows = len(all_rows)
        start = self.page * self.page_size

        for row in all_rows[start : start + self.page_size]:
            self.tree.insert("", "end", values=[str(col) if col is not None else "" for col in row])
            
        end = min(start + self.page_size, self.total_rows)
        self.comparison_table_record.set(f"Showing {start + 1}-{end} of {self.total_rows}")

        total_pages = max(1, (self.total_rows + self.page_size - 1) // self.page_size)
        self.comparison_table_page.set(f"Page {self.page + 1} of {total_pages}")

    def comparison_table_prev_page(self):
        if self.page > 0:
            self.page -= 1
            self.load_data()

    def comparison_table_next_page(self):
        if self.page < (self.total_rows - 1) // self.page_size:
            self.page += 1
            self.load_data()


    def get_offices(self):
        """Fetch office names for dropdown."""
        cursor = self.connection.cursor()
        cursor.execute("SELECT office_name FROM dbo.offices ORDER BY office_name;")
        return [row[0] for row in cursor.fetchall()]

    def add_entry(self):
        self.entry_popup()

    def edit_entry(self, event=None):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.entry_popup(values, edit_id=selected[0])

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select at least one entry to delete.")
            return

        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete selected entries?"):
            #original
            # cursor = self.connection.cursor()
            # for sel in selected:
            #     year, division, _ = self.tree.item(sel, "values")
            #     cursor.execute(
            #         "DELETE FROM dbo.comparison WHERE Year=? AND DivisionOffice=?",
            #         (year, division)
            #     )
            # self.connection.commit()
            # self.load_data()
            #original
            
            #for audit trail
            cursor = self.connection.cursor()
            deleted_comparison_entries = []
            for sel in selected:
                year, division, _ = self.tree.item(sel, "values")

                cursor.execute(
                    "SELECT Links FROM dbo.comparison WHERE Year=? AND DivisionOffice=?",
                    (year, division)
                )
                snapshot_row = cursor.fetchone()
                snapshot_links = ""
                if snapshot_row is not None:
                    snapshot_links = str(snapshot_row[0] or "")
                deleted_comparison_entries.append((year, division, snapshot_links))

                cursor.execute(
                    "DELETE FROM dbo.comparison WHERE Year=? AND DivisionOffice=?",
                    (year, division)
                )
            self.connection.commit()

            for deleted_year, deleted_division, deleted_links in deleted_comparison_entries:
                try:
                    log_audit_event(
                        self.connection,
                        session.user_data["id"],
                        session.user_data["name"],
                        "DELETE",
                        "PPMP Revisions - Comparison Table",
                        record_id=str(deleted_year),
                        details=f"Year: '{deleted_year}'; Division/Office: '{deleted_division}'; Links: '{deleted_links}'"
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

            self.load_data()
            CTkMessagebox(title="Success", message="Entry deleted successfully!", icon="check")
            #end audit trail

    def entry_popup(self, values=None, edit_id=None):
        popup = ctk.CTkToplevel(self)
        popup.withdraw()
        popup.resizable(False, False)
        popup.transient(self)

        if values:
            popup.title("Edit Entry")
            header_title_text = "Edit Entry"
            header_subtitle_text = "Review the details and update the fields below"
        else:
            popup.title("Add Entry")
            header_title_text = "Add Entry"
            header_subtitle_text = "Fill in the details of the new entry below"

        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_label = ("Segoe UI", 10)
        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        font_field = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")
        font_value = ctk.CTkFont(family="Segoe UI", size=13)

        # ---------- Header ----------
        header = ctk.CTkFrame(popup, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=24, pady=10)
        ctk.CTkLabel(
            title_box, text=header_title_text,
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            title_box, text=header_subtitle_text,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#D6E6F5", anchor="w",
        ).pack(fill="x")

        # ---------- Footer (packed before body so it is always visible) ----------
        footer = ctk.CTkFrame(popup, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        # ---------- Body ----------
        content_frame = ctk.CTkFrame(popup, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(14, 0))

        card = ctk.CTkFrame(
            content_frame, fg_color=COLOR_CARD, corner_radius=10,
            border_width=1, border_color=COLOR_CARD_BORDER,
        )
        card.pack(fill="both", expand=True)
        ctk.CTkLabel(card, text="Entry Details", font=font_title, text_color=COLOR_TEXT, anchor="w").pack(
            fill="x", padx=18, pady=(16, 4))
        ctk.CTkFrame(card, height=2, width=36, fg_color=COLOR_PRIMARY, corner_radius=1).pack(
            anchor="w", padx=18, pady=(0, 6))

        # Year
        year_wrapper = ctk.CTkFrame(card, fg_color="transparent")
        year_wrapper.pack(fill="x", padx=18, pady=6)
        ctk.CTkLabel(year_wrapper, text="Year", font=font_field,
                     text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
        year_entry = ctk.CTkEntry(year_wrapper, height=34, font=font_value)
        year_entry.pack(fill="x")
        if values:
            year_entry.insert(0, values[0])

        # Division/Office
        office_wrapper = ctk.CTkFrame(card, fg_color="transparent")
        office_wrapper.pack(fill="x", padx=18, pady=6)
        ctk.CTkLabel(office_wrapper, text="Division/Office", font=font_field,
                     text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
        office_cb = ttk.Combobox(office_wrapper, values=self.get_offices(), state="readonly", font=font_label)
        office_cb.pack(fill="x", ipady=3)
        if values:
            office_cb.set(values[1])

        # Links
        link_wrapper = ctk.CTkFrame(card, fg_color="transparent")
        link_wrapper.pack(fill="x", padx=18, pady=6)
        ctk.CTkLabel(link_wrapper, text="Links", font=font_field,
                     text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
        link_text = ctk.CTkTextbox(
            link_wrapper, height=90, wrap="word", font=font_value,
            border_width=1, border_color=COLOR_CARD_BORDER,
            fg_color=("#FFFFFF", "#1f1f1f"),
        )
        link_text.pack(fill="x")
        if values:
            link_text.insert("1.0", values[2])
        ctk.CTkFrame(card, height=8, fg_color="transparent").pack()

        # Save function
        def save():
            year = year_entry.get().strip()
            office = office_cb.get().strip()
            link = link_text.get("1.0", "end-1c").strip()

            if not year or not office or not link:
                messagebox.showerror("Error", "All fields are required.", parent=popup)
                return

            cursor = self.connection.cursor()
            #old value 
            old_comparison_values = {}
            if edit_id:
                old_tree_values = self.tree.item(edit_id, "values")
                cursor.execute(
                    "SELECT Year, DivisionOffice, Links FROM dbo.comparison WHERE Year=? AND DivisionOffice=?",
                    (old_tree_values[0], old_tree_values[1])
                )
                old_comparison_row = cursor.fetchone()
                if old_comparison_row is not None:
                    old_comparison_values["Year"] = str(old_comparison_row[0] or "").strip()
                    old_comparison_values["Division/Office"] = str(old_comparison_row[1] or "").strip()
                    old_comparison_values["Links"] = str(old_comparison_row[2] or "").strip()
                    #old value end

            #original
            if edit_id: 
                old_values = self.tree.item(edit_id, "values")
                cursor.execute(
                    """
                    UPDATE dbo.comparison
                    SET Year=?, DivisionOffice=?, Links=?
                    WHERE Year=? AND DivisionOffice=?
                    """,
                    (year, office, link, old_values[0], old_values[1])
                )
            else:  # Insert new
                cursor.execute(
                    "INSERT INTO dbo.comparison (Year, DivisionOffice, Links) VALUES (?, ?, ?)",
                    (year, office, link)
                )
            #original
            self.connection.commit()

            new_comparison_values = {
                "Year": str(year).strip(),
                "Division/Office": str(office).strip(),
                "Links": str(link).strip(),
            }

            audit_detail_lines = []
            if edit_id:
                audit_action_name = "UPDATE"
                changed_fields = []
                unchanged_fields = []

                for field_name, new_text in new_comparison_values.items():
                    old_text = old_comparison_values.get(field_name, "")
                    if old_text != new_text:
                        changed_fields.append(field_name)
                        audit_detail_lines.append(
                            f"{field_name} changed from '{old_text}' to '{new_text}'"
                        )
                    else:
                        unchanged_fields.append(f"{field_name}: '{new_text}'")

                if len(changed_fields) == 0:
                    audit_details = (
                        f"No field changes. "
                        f"Record - Year: '{new_comparison_values['Year']}'; "
                        f"Division/Office: '{new_comparison_values['Division/Office']}'"
                    )
                else:
                    audit_details = (
                        f"Edited Year '{old_comparison_values.get('Year', '')}' / "
                        f"Division/Office '{old_comparison_values.get('Division/Office', '')}'. "
                        f"Fields changed ({len(changed_fields)}): {', '.join(changed_fields)}. "
                        + "; ".join(audit_detail_lines)
                    )
                    if unchanged_fields:
                        audit_details += f". Unchanged: {'; '.join(unchanged_fields)}"
            else:
                audit_action_name = "CREATE"
                for field_name, new_text in new_comparison_values.items():
                    audit_detail_lines.append(f"{field_name}: '{new_text}'")
                audit_details = "Added new entry. " + "; ".join(audit_detail_lines)

            if edit_id:
                old_year_text   = str(old_comparison_values.get("Year") or "").strip()
                old_office_text = str(old_comparison_values.get("Division/Office") or "").strip()
                old_links_text  = str(old_comparison_values.get("Links") or "").strip()

                if len(old_links_text) > 25:
                    old_links_preview = old_links_text[:25] + "…"
                else:
                    old_links_preview = old_links_text

                audit_record_id = f"{old_year_text} | {old_office_text} | {old_links_preview}".strip(" |")[:100]
            else:
                new_year_text   = str(year).strip()
                new_office_text = str(office).strip()
                new_links_text  = str(link).strip()

                if len(new_links_text) > 25:
                    new_links_preview = new_links_text[:25] + "…"
                else:
                    new_links_preview = new_links_text

                audit_record_id = f"{new_year_text} | {new_office_text} | {new_links_preview}".strip(" |")[:100]

            try:
                log_audit_event(
                    self.connection,
                    session.user_data["id"],
                    session.user_data["name"], 
                    audit_action_name,
                    "PPMP Revisions - Comparison Table",    
                    record_id=audit_record_id,
                    details=audit_details
                )
            except Exception as audit_error:
                print("AUDIT LOG ERROR:", audit_error)
                
            #original
            self.load_data()
            popup.destroy()
            if edit_id:
                CTkMessagebox(title="Success", message="Entry updated successfully!", icon="check")
            else:
                CTkMessagebox(title="Success", message="Entry updated successfully!", icon="check")

        ctk.CTkButton(
            button_frame, text="Cancel", command=popup.destroy,
            fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            button_frame, text="Save", command=save,
            fg_color="#1D9E75", hover_color="#17805e",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        ).pack(side="right")

        popup.bind("<Return>", lambda event: save())

        popup_width = 520
        popup_height = 500
        popup.update_idletasks()
        center_x = (popup.winfo_screenwidth() // 2) - (popup_width // 2)
        center_y = (popup.winfo_screenheight() // 2) - (popup_height // 2)
        popup.geometry(f"{popup_width}x{popup_height}+{center_x}+{center_y}")
        popup.deiconify()
        popup.lift()
        popup.focus_force()
        popup.after(50, popup.grab_set)
        year_entry.focus()


    def on_tree_motion(self, event):
        """Change cursor to hand when hovering over the Links column."""
        region = self.tree.identify_region(event.x, event.y)
        col = self.tree.identify_column(event.x)
        if region == "cell" and col == "#3":  # 3rd column = Links
            self.tree.config(cursor="hand2")
        else:
            self.tree.config(cursor="")

    def on_link_click(self, event):
        """Open link when clicking on the Links column."""
        col = self.tree.identify_column(event.x)
        if col != "#3":  # Only trigger for Links column
            return
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return
        values = self.tree.item(row_id, "values")
        link = values[2]
        if link.startswith("http"):
            webbrowser.open(link)


# Standalone testing
if __name__ == "__main__":
    import configparser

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

    root = tk.Tk()
    root.title("ComparisonForm Test")
    conn = get_connection()
    app = ComparisonForm(root, conn, dark_mode=False)
    app.pack(fill="both", expand=True)
    root.mainloop()
