import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc
import configparser
import os, socket
import session  # keep import for real use
import configparser
import os
import pyodbc
import customtkinter as ctk

# --- Database connection ---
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

# --- Messages Window ---
class MessagesWindow(ctk.CTkToplevel):
    def __init__(self, gui_parent, conn, current_user=None, test_mode=False, parent=None):
        super().__init__(gui_parent)
        self.conn = conn
        self.current_user = current_user  # must be numeric user_id
        self.test_mode = test_mode
        self.parent = parent  # logical app parent

        self.admin_mode = False  # default off


        self.title("Support Inbox")
        self.center_window(900, 500)

        style = ttk.Style()
        style.configure("Treeview", rowheight=30, font=("Segoe UI", 11))
        style.configure("Treeview.Heading", font=("Segoe UI", 11, "bold"), padding=(0, 8))

        # Treeview setup
        self.tree = ttk.Treeview(
            self,
            columns=("msg_id", "table", "sender", "recipient", "message", "date", "status"),
            displaycolumns=("table", "sender", "recipient", "message", "date", "status"),
            show="headings"
        )

        for col, width in zip(("msg_id", "table","sender","recipient","message","date","status"),
                              (80, 70 ,100,100,250,100, 40)):
            self.tree.heading(col, text=col.capitalize())
            self.tree.column(col, width=width, anchor='n')

        # --- Filter Frame ---
        filter_frame = tk.Frame(self)
        filter_frame.pack(fill="x", padx=5, pady=5)

        # Label
        tk.Label(filter_frame, text="🔍 Filter:").grid(row=0, column=0, padx=(0,5))

        # Filter entry
        self.filter_var = tk.StringVar()
        filter_entry = tk.Entry(filter_frame, textvariable=self.filter_var, width=40)
        filter_entry.grid(row=0, column=1, sticky="w")
        self.filter_var.trace_add("write", lambda *args: self.apply_filter())

        # Delete button (visible for Administrator or None)
        if getattr(session, "user_role", "") in ("Administrator", "None"):
            btn_delete = tk.Button(
                filter_frame, text="🗑️Delete Selected", bg="#f44336", fg="white",
                command=self.delete_selected_messages
            )
            btn_delete.grid(row=0, column=2, padx=5)

        # Admin mode button (for Administrator only)
        if getattr(session, "user_role", "") == "Administrator":
            self.admin_btn = tk.Button(
                filter_frame,
                text="Admin Mode: OFF",
                command=self.toggle_admin_mode,
                bg="#1976d2",
                fg="white"
            )
            self.admin_btn.grid(row=0, column=3, padx=5)


        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self.open_selected_message)
        self.load_messages()

    def load_messages(self):
        # Clear the tree first
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Reset storage for filtering
        self.all_items = {}

        cursor = self.conn.cursor()
        try:
            # --- Fetch top-level messages (threads) ---
            if self.test_mode or self.current_user is None or (getattr(session, "user_role", "") == "Administrator" and self.admin_mode):
                cursor.execute("""
                    SELECT m.id, m.parent_message_id, m.table_name, m.record_id,
                           s.name AS sender_name, r.name AS recipient_name,
                           m.message, m.created_at, m.status
                    FROM Messages m
                    JOIN dbo.Users s ON m.sender = s.user_id
                    JOIN dbo.Users r ON m.recipient = r.user_id
                    WHERE m.parent_message_id IS NULL
                    ORDER BY m.created_at DESC
                """)
            else:
                # Only messages involving current user
                cursor.execute("""
                    SELECT m.id, m.parent_message_id, m.table_name, m.record_id,
                           s.name AS sender_name, r.name AS recipient_name,
                           m.message, m.created_at, m.status
                    FROM Messages m
                    JOIN dbo.Users s ON m.sender = s.user_id
                    JOIN dbo.Users r ON m.recipient = r.user_id
                    WHERE (r.user_id = ? OR s.user_id = ?) AND m.parent_message_id IS NULL
                    ORDER BY m.created_at DESC
                """, (self.current_user, self.current_user))

            rows = cursor.fetchall()

            for msg in rows:
                # display_id = parent_message_id if exists, else msg.id
                display_id = msg.parent_message_id if msg.parent_message_id else msg.id

                safe_msg = str(msg.message).replace("\t", " ").replace("\n", " ")
                display_date = (
                    msg.created_at.strftime("%Y-%m-%d %H:%M")
                    if hasattr(msg.created_at, "strftime") else str(msg.created_at)
                )

                self.tree.insert("", "end", iid=msg.id,
                                 values=(display_id, msg.table_name, msg.sender_name,
                                         msg.recipient_name, safe_msg, display_date, msg.status))

                # Save for filtering
                self.all_items[msg.id] = (
                    display_id, msg.table_name, msg.sender_name,
                    msg.recipient_name, safe_msg, display_date, msg.status
                )
        finally:
            cursor.close()

    # --- Open message and record details ---
    def open_selected_message(self, event):
        item = self.tree.selection()
        if not item:
            return
        msg_id = int(item[0])

        cursor = self.conn.cursor()
        try:
            # --- Fetch the full thread recursively ---
            messages = self.fetch_thread(cursor, msg_id)
            if not messages:
                messagebox.showwarning("Not Found", "Message not found.")
                return

            main_msg = messages[0]
            table_name = main_msg.table_name.lower()
            record_id = main_msg.record_id

            # Primary key mapping per table
            PK_MAP = {
                "allotments": "id",
                "obligations": "id",
                "disbursements": "id",
                "earmarks": "id"
            }
            pk_col = PK_MAP.get(table_name, "id")

            # Fetch main record
            row = None
            if record_id is not None:
                cursor.execute(f"SELECT * FROM {table_name.capitalize()} WHERE {pk_col} = ?", (record_id,))
                row = cursor.fetchone()

            if not row:
                messagebox.showerror("Error", f"Record not found in {table_name.capitalize()}.")
                return

            # Load parent records based on hierarchy
            parent_data = {}
            try:
                if table_name == "disbursements":
                    if hasattr(row, "obligation_id") and row.obligation_id:
                        cursor.execute("SELECT * FROM Obligations WHERE id = ?", (row.obligation_id,))
                        obli_row = cursor.fetchone()
                        if obli_row:
                            parent_data["obligation"] = obli_row
                            if hasattr(obli_row, "allotment_id") and obli_row.allotment_id:
                                cursor.execute("SELECT * FROM Allotments WHERE id = ?", (obli_row.allotment_id,))
                                allot_row = cursor.fetchone()
                                if allot_row:
                                    parent_data["allotment"] = allot_row

                elif table_name == "obligations":
                    if hasattr(row, "allotment_id") and row.allotment_id:
                        cursor.execute("SELECT * FROM Allotments WHERE id = ?", (row.allotment_id,))
                        allot_row = cursor.fetchone()
                        if allot_row:
                            parent_data["allotment"] = allot_row

                elif table_name == "earmarks":
                    if hasattr(row, "allotment_id") and row.allotment_id:
                        cursor.execute("SELECT * FROM Allotments WHERE id = ?", (row.allotment_id,))
                        allot_row = cursor.fetchone()
                        if allot_row:
                            parent_data["allotment"] = allot_row
            except Exception:
                pass

            # Open the Record Details window with full thread
            RecordDetailsWindow(self, table_name.capitalize(), row, parent_data, msg_id, messages)

        finally:
            cursor.close()


    # --- Helper methods for recursive fetching ---
    def fetch_thread(self, cursor, message_id):
        """
        Fetch full thread starting from message_id, including all replies recursively.
        Returns a list of messages sorted by created_at.
        """
        messages = []

        # Fetch the starting message
        cursor.execute("""
            SELECT m.id, m.table_name, m.record_id,
                   s.name AS sender_name, r.name AS recipient_name,
                   m.message, m.created_at, m.status,
                   m.sender, m.recipient, m.parent_message_id
            FROM Messages m
            JOIN dbo.Users s ON m.sender = s.user_id
            JOIN dbo.Users r ON m.recipient = r.user_id
            WHERE m.id = ?
        """, (message_id,))
        row = cursor.fetchone()
        if row:
            messages.append(row)
            messages += self.fetch_replies(cursor, row.id)

        # Sort by creation time
        messages.sort(key=lambda m: m.created_at)
        return messages

    def fetch_replies(self, cursor, parent_id):
        """
        Recursively fetch all messages whose parent_message_id = parent_id
        """
        all_rows = []
        cursor.execute("""
            SELECT m.id, m.table_name, m.record_id,
                   s.name AS sender_name, r.name AS recipient_name,
                   m.message, m.created_at, m.status,
                   m.sender, m.recipient, m.parent_message_id
            FROM Messages m
            JOIN dbo.Users s ON m.sender = s.user_id
            JOIN dbo.Users r ON m.recipient = r.user_id
            WHERE m.parent_message_id = ?
        """, (parent_id,))
        rows = cursor.fetchall()
        for r in rows:
            all_rows.append(r)
            all_rows += self.fetch_replies(cursor, r.id)
        return all_rows

    # --- Mark as resolved ---
    # def mark_as_resolved(self, message_id):
    #     cursor = self.conn.cursor()
    #     try:
    #         cursor.execute("UPDATE Messages SET status='Resolved' WHERE id = ?", (message_id,))
    #         self.conn.commit()
    #     finally:
    #         cursor.close()
    
    def mark_as_resolved(self, message_id):
        cursor = self.conn.cursor()
        try:
            # Gather the full thread (root + every reply) so resolving clears it for everyone involved
            thread_messages = self.fetch_thread(cursor, message_id)
            thread_ids = [m.id for m in thread_messages] if thread_messages else [message_id]

            placeholders = ",".join("?" for _ in thread_ids)
            cursor.execute(
                f"UPDATE Messages SET status='Resolved' WHERE id IN ({placeholders})",
                thread_ids
            )
            self.conn.commit()
        finally:
            cursor.close()


        if hasattr(self.parent, "refresh_notification_badge"):
            self.parent.refresh_notification_badge()
    

    # --- Reply to message ---
    def reply_message(self, original_id, reply_text):
        if not reply_text.strip():
            messagebox.showwarning("Empty Reply", "Please enter a message.")
            return
        if self.current_user is None:
            messagebox.showerror("Error", "Current user not found.")
            return

        sender_id = self.current_user  # the replier

        cursor = self.conn.cursor()
        try:
            # Fetch original message details
            cursor.execute("SELECT table_name, record_id, sender, recipient FROM Messages WHERE id=?", (original_id,))
            orig = cursor.fetchone()
            if not orig:
                messagebox.showerror("Error", "Original message not found.")
                return

            table_name = orig.table_name
            record_id = orig.record_id

            # Flip recipient logic:
            # If current user was recipient, reply goes to sender
            # If current user was sender, reply goes to recipient
            if orig.recipient == sender_id:
                recipient_id = orig.sender
            else:
                recipient_id = orig.recipient

            # Insert reply
            cursor.execute("""
                INSERT INTO Messages (table_name, record_id, sender, recipient, message, status, parent_message_id)
                VALUES (?, ?, ?, ?, ?, 'Pending', ?)
            """, (table_name, record_id, sender_id, recipient_id, reply_text, original_id))

            # Update original message status
            cursor.execute("UPDATE Messages SET status='Replied' WHERE id=?", (original_id,))
            self.conn.commit()
        finally:
            cursor.close()

    def apply_filter(self):
        filter_text = self.filter_var.get().lower()

        for iid in self.all_items:
            values = self.tree.item(iid, "values")
            row_text = " ".join(str(v).lower() for v in values)

            # Always detach first (ensures we reset state)
            self.tree.detach(iid)

            if filter_text in row_text:
                self.tree.reattach(iid, "", "end")

    def delete_selected_messages(self):
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("No Selection", "Please select at least one message to delete.")
            return

        if not messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete {len(selected_items)} message(s)?"):
            return

        cursor = self.conn.cursor()
        try:
            for item in selected_items:
                cursor.execute("DELETE FROM Messages WHERE id = ?", (int(item),))
            self.conn.commit()
            self.load_messages()
        finally:
            cursor.close()

    def toggle_admin_mode(self):
        self.admin_mode = not self.admin_mode
        if self.admin_mode:
            self.admin_btn.config(text="Admin Mode: ON", bg="#d32f2f")
        else:
            self.admin_btn.config(text="Admin Mode: OFF", bg="#1976d2")
        self.load_messages()

    def center_window(self, width, height):
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")


# --- Record Details Window ---
class RecordDetailsWindow(ctk.CTkToplevel):
    def __init__(self, parent, record_type, record_data, parent_records=None, message_id=None, messages=None):
        super().__init__(parent)
        self.title(f"{record_type} Details")
        self.center_window(1050,600)
        self.configure(bg="#f0f2f5")
        parent_records = parent_records or {}

        # Scrollable frame
        # canvas = tk.Canvas(self, bg="#f0f2f5")
        # scrollbar = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        # scrollable_frame = tk.Frame(canvas, bg="#f0f2f5")
        # scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        # canvas.create_window((0,0), window=scrollable_frame, anchor="nw")
        # canvas.configure(yscrollcommand=scrollbar.set)
        # canvas.pack(side="left", fill="both", expand=True)
        # scrollbar.pack(side="right", fill="y")

        # # Helper to add fields
        # def add_field(name, val):
        #     frame = tk.Frame(scrollable_frame, bg="#f0f2f5")
        #     frame.pack(fill="x", padx=10, pady=2)
        #     label = tk.Label(frame, text=f"{name}:", width=20, anchor="w", bg="#f0f2f5", font=("TkDefaultFont",9,"bold"))
        #     label.pack(side="left")
        #     text_value = str(val) if val is not None else ""
        #     if len(text_value) > 40:
        #         text_value = "\n".join([text_value[i:i+40] for i in range(0, min(len(text_value),100), 40)])
        #     entry = tk.Text(frame, height=max(1, text_value.count("\n")+1), wrap="word", width=40)
        #     entry.insert("1.0", text_value)
        #     entry.config(state="disabled", bg="#ffffff")
        #     entry.pack(side="left", fill="x", expand=False)

        # # Parent records
        # for key in ("allotment","obligation"):
        #     if key in parent_records:
        #         tk.Label(scrollable_frame, text=f"📁 Parent {key.capitalize()}", bg="#d9edf7" if key=="allotment" else "#fcf8e3", font=("TkDefaultFont",10,"bold")).pack(fill="x", pady=5, padx=5)
        #         rec = parent_records[key]
        #         for col in rec.cursor_description:
        #             add_field(col[0], getattr(rec, col[0], ""))

        # # Selected record
        # tk.Label(scrollable_frame, text=f"✅ Selected {record_type}", bg="#dff0d8", font=("TkDefaultFont",10,"bold")).pack(fill="x", pady=5, padx=5)
        # row = record_data
        # for col in row.cursor_description:
        #     add_field(col[0], getattr(row, col[0], ""))

        # # Display message thread
        # if messages:
        #     tk.Label(scrollable_frame, text="Message Thread:", font=("TkDefaultFont", 10, "bold")).pack(pady=5, anchor="w")
        #     self.display_message_thread(scrollable_frame, messages)

        #     # Check if the main message is resolved
        #     main_msg = messages[0]
        #     is_resolved = getattr(main_msg, "status", "").lower() == "resolved"

        #     # Only show reply UI if user is allowed AND message is not resolved
        #     if not is_resolved and not (getattr(session, "user_role", "") == "Administrator" and parent.admin_mode):
        #         tk.Label(scrollable_frame, text="Your Reply:", font=("TkDefaultFont",10,"bold")).pack(pady=5, anchor="w")
        #         self.reply_textbox = tk.Text(scrollable_frame, height=5, wrap="word", width=30)
        #         self.reply_textbox.pack(fill="x", padx=10, pady=5, expand=False)

        #     self.btn_frame = tk.Frame(scrollable_frame, bg="#f0f2f5")
        #     self.btn_frame.pack(fill="x", pady=5)

        canvas = tk.Canvas(self, bg="#f0f2f5")
        scrollbar = ctk.CTkScrollbar(self, orientation="vertical", command=canvas.yview)
        scrollable_frame = ctk.CTkFrame(canvas, fg_color="#f0f2f5")
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- Two-column layout: left = record details, right = message thread ---
        left_frame = ctk.CTkFrame(scrollable_frame, fg_color="#f0f2f5")
        left_frame.pack(side="left", fill="both", expand=True, padx=(0,5), anchor="n")
        
        divider = ctk.CTkFrame(scrollable_frame, fg_color="black", width=2)
        divider.pack(side="left", fill="y", padx=0)

        right_frame = ctk.CTkFrame(scrollable_frame, fg_color="#f0f2f5")
        right_frame.pack(side="left", fill="both", expand=True, padx=(5,0), anchor="n")

        # Helper to add fields
        def add_field(name, val):
            if name.lower() in ("id", "allotment_id"):
                return
            frame = ctk.CTkFrame(left_frame, fg_color="#f0f2f5")
            frame.pack(fill="x", padx=10, pady=2)
            display_name = name.replace("_", " ").title()
            label = ctk.CTkLabel(frame, text=f"{display_name}:", width=135, anchor="w", font=("Segoe UI",14,"bold"))
            label.pack(side="left", padx=(0,8))
            text_value = str(val) if val is not None else ""
            if len(text_value) > 40:
                text_value = "\n".join([text_value[i:i+40] for i in range(0, min(len(text_value),100), 40)])
            entry = tk.Text(frame, height=max(1, text_value.count("\n")+1), wrap="word", width=40, relief='flat', font=("Calibri", 12))
            entry.insert("1.0", text_value)
            entry.config(state="disabled", bg="#f0f2f5")
            entry.pack(side="left", fill="x", expand=False)

        # Parent records
        for key in ("allotment","obligation"):
            if key in parent_records:
                ctk.CTkLabel(left_frame, text=f"📁 Parent {key.capitalize()}", fg_color="#4dbcf4" if key=="allotment" else "#fcf8e3", font=("Segoe UI", 12,"bold")).pack(fill="x", pady=5, padx=5)
                rec = parent_records[key]
                for col in rec.cursor_description:
                    add_field(col[0], getattr(rec, col[0], ""))

        # Selected record
        ctk.CTkLabel(left_frame, text=f"✅ Selected {record_type}", fg_color="#84f358", font=("Segoe UI",12,"bold")).pack(fill="x", pady=5, padx=5)
        row = record_data
        for col in row.cursor_description:
            add_field(col[0], getattr(row, col[0], ""))

        # Display message thread
        if messages:
            ctk.CTkLabel(right_frame, text="Message Thread", font=("Segoe UI", 15, "bold")).pack(pady=5, anchor="n")
            self.display_message_thread(right_frame, messages)

            # Check if the main message is resolved
            main_msg = messages[0]
            is_resolved = getattr(main_msg, "status", "").lower() == "resolved"

            # Only show reply UI if user is allowed AND message is not resolved
            if not is_resolved and not (getattr(session, "user_role", "") == "Administrator" and parent.admin_mode):
                ctk.CTkLabel(right_frame, text="Your Reply:", font=("Segoe UI", 12, "bold")).pack(pady=5, anchor="w")
                self.reply_textbox = tk.Text(right_frame, height=5, wrap="word", width=30)
                self.reply_textbox.pack(fill="x", padx=10, pady=5, expand=False)

            self.btn_frame = ctk.CTkFrame(right_frame, fg_color="#f0f2f5")
            self.btn_frame.pack(fill="x", pady=5)

            # Reply button
            if not is_resolved and not (getattr(session, "user_role", "") == "Administrator" and parent.admin_mode):
                self.reply_btn = ctk.CTkButton(
                    self.btn_frame, text="💬 Reply", fg_color="#4caf50", text_color="white", font=("Segoe UI", 12, "bold"),
                    command=lambda: [
                        parent.reply_message(message_id, self.reply_textbox.get("1.0", "end").strip()),
                        parent.load_messages(),
                        self.destroy()
                    ]
                )
                self.reply_btn.pack(side="left", padx=5)

            # Resolve button
            if not is_resolved and getattr(session, "user_role", "") != "Client User" and not (getattr(session, "user_role", "") == "Administrator" and parent.admin_mode):
                self.resolve_btn = ctk.CTkButton(self.btn_frame, text="✅ Mark as Resolved", fg_color="#2196f3", text_color="white", font=("Segoe UI", 12, "bold"),
                                             command=lambda: self.mark_resolved(parent, message_id))
                self.resolve_btn.pack(side="left", padx=5)

            # Close button (always visible)
            close_btn = ctk.CTkButton(self.btn_frame, text="❌ Close", fg_color="#ff4d4f", text_color="white", font=("Segoe UI",12,"bold"),
                                  command=self.destroy)
            close_btn.pack(side="left", padx=5)



    def center_window(self, width, height):
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def display_message_thread(self, parent_frame, messages, parent_id=None, level=0):
        """
        Recursively display messages in the thread with indentation and alternating colors.
        """
        colors = ["#ffffff", "#f0f7ff", "#f9f9f9", "#fff7e6"]  # alternating colors per level
        for msg in messages:
            if (msg.parent_message_id is None and parent_id is None) or msg.parent_message_id == parent_id:
                indent = "    " * level
                bg_color = colors[level % len(colors)]

                # Message header
                header = f"{indent}{msg.sender_name} → {msg.recipient_name} ({msg.created_at})"
                tk.Label(parent_frame, text=header, font=("TkDefaultFont", 9, "bold"),
                         anchor="w", bg=bg_color).pack(fill="x", padx=10, pady=1)

                # Message content
                text_widget = tk.Text(parent_frame, height=3, wrap="word", width=50)
                text_widget.insert("1.0", f"{indent}{msg.message}")
                text_widget.config(state="disabled", bg=bg_color, relief="flat")
                text_widget.pack(fill="x", padx=10, pady=2)

                # Recursively display replies
                self.display_message_thread(parent_frame, messages, parent_id=msg.id, level=level+1)


    def mark_resolved(self, parent, message_id):
        # Update DB
        parent.mark_as_resolved(message_id)

        # Hide the widgets
        if hasattr(self, "reply_textbox"):
            self.reply_textbox.destroy()
        if hasattr(self, "reply_btn"):
            self.reply_btn.destroy()
        if hasattr(self, "resolve_btn"):
            self.resolve_btn.destroy()


if __name__ == "__main__":
    import session
    import tkinter as tk
    from tkinter import messagebox

    # --- Dummy session for standalone testing ---
    session.user_role = "None"  # or "Administrator" to test admin features

    root = tk.Tk()
    root.withdraw()  # hide main window

    class DummyParent:
        def select_allotment(self, rid, load_parents=False): print(f"[Dummy] Allotment {rid}")
        def select_obligation(self, rid, load_parents=False): print(f"[Dummy] Obligation {rid}")
        def select_disbursement(self, rid, load_parents=False): print(f"[Dummy] Disbursement {rid}")

    try:
        conn = get_connection()  # your database connection
    except Exception as e:
        messagebox.showerror("Connection Error", str(e))
        exit()

    # --- Create MessagesWindow with dummy parent ---
    MessagesWindow(root, conn, current_user=1, test_mode=True, parent=DummyParent())

    root.mainloop()
