import tkinter as tk
from tkinter import messagebox
import configparser
import pyodbc
from datetime import datetime
from PIL import Image, ImageTk
    
import configparser
import os
import pyodbc
import session 
from audit_log import log_audit_event




class BulletinFrame(tk.Frame):
    def __init__(self, master=None, user_role="User", bg_color="#000000", fg_color="#ffffff"):
        super().__init__(master, bg=bg_color)
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.user_role = user_role
        self.conn = self.get_connection()
        self.current_page = 0
        self.items_per_page = 5
        self._build_bulletin()
        
    # def get_connection(self):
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

    # # FOR PRODUCTION SETUP
    def get_connection(self):
        config = configparser.ConfigParser()

        if not os.path.exists("config.ini"):
            raise FileNotFoundError("Missing config.ini")

        config.read("config.ini")

        server = config["database"]["server"]
        database = config["database"]["database"]
        uid = config["database"]["uid"]
        pwd = config["database"]["pwd"]

        conn_str = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
        )

        return pyodbc.connect(conn_str)
    
    
    #audit trail
    def _write_audit(self, action_name, record_id, details):
        try:
            log_audit_event(
                self.conn,
                session.user_data["id"],
                session.user_data["name"],
                action_name,
                "Dashboard Newsfeed - Bulletins",
                record_id=str(record_id),
                details=details
            )
        except Exception as audit_error:
            print("AUDIT LOG ERROR:", audit_error)
    #audit trail end

    

    def _build_bulletin(self):
        for widget in self.winfo_children():
            widget.destroy()

        self.canvas = tk.Canvas(self, bg=self.bg_color, highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scroll_frame = tk.Frame(self.canvas, bg=self.bg_color)

        self.canvas_window = self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")

        def resize_scroll_frame(event):
            canvas_width = event.width
            self.canvas.itemconfig(self.canvas_window, width=canvas_width)

        self.canvas.bind("<Configure>", resize_scroll_frame)
        self.scroll_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # === Header ===
        header = tk.Frame(self.scroll_frame, bg=self.bg_color)
        header.pack(fill="x", padx=10, pady=5)

        tk.Label(
            header, text="📌 Bulletins",
            font=("Segoe UI", 15, "bold"),
            bg=self.bg_color, fg=self.fg_color,
            anchor="w"
        ).pack(side="left", fill="x", expand=True)

        if self.user_role in ("Administrator", "Moderator", "None"):
            tk.Button(header, text="➕ Add", command=self._add_bulletin).pack(side="right", padx=10)

        # === Fetch All Bulletins for Pagination ===
        cursor = self.conn.cursor()
        cursor.execute("SELECT BulletinID, Message, CreatedAt FROM Bulletins ORDER BY CreatedAt DESC")
        all_bulletins = cursor.fetchall()
        total_pages = (len(all_bulletins) + self.items_per_page - 1) // self.items_per_page

        start = self.current_page * self.items_per_page
        end = start + self.items_per_page
        page_bulletins = all_bulletins[start:end]

        for bulletin_id, message, created_at in page_bulletins:
            container = tk.Frame(self.scroll_frame, bg=self.bg_color, bd=1, relief="solid")
            container.pack(fill="x", padx=10, pady=5)

            bulletin_label = tk.Label(
                container,
                text="• " + message,
                font=("Calibri", 14),
                bg=self.bg_color, fg=self.fg_color,
                anchor="w", justify="left"
            )
            bulletin_label.pack(fill="x", padx=10, pady=(8, 0))

            # Dynamically adjust wraplength based on container width
            def adjust_wrap(event, label=bulletin_label, pad=20):
                label.config(wraplength=event.width - pad)

            container.bind("<Configure>", adjust_wrap)

            tk.Label(
                container,
                text=f"📅 Posted: {created_at.strftime('%B %d, %Y %I:%M %p')}",
                font=("Segoe UI", 8, "italic"),
                bg=self.bg_color, fg="#aaaaaa"
            ).pack(anchor="w", padx=10, pady=(0, 8))

            if self.user_role in ("Administrator", "Moderator", "None"):
                btn_frame = tk.Frame(container, bg=self.bg_color)
                btn_frame.pack(anchor="e", padx=10, pady=(0, 8))

                tk.Button(btn_frame, text="✏️ Edit", command=lambda bid=bulletin_id: self._edit_bulletin(bid)).pack(side="left", padx=5)
                tk.Button(btn_frame, text="🗑 Delete", command=lambda bid=bulletin_id: self._delete_bulletin(bid)).pack(side="left")

        # === Pagination Controls ===
        nav_frame = tk.Frame(self.scroll_frame, bg=self.bg_color)
        nav_frame.pack(pady=10)

        # Display: ⬅ Previous    Page 1 of 3    Next ➡
        if self.current_page > 0:
            tk.Button(nav_frame, text="⬅ Previous", command=self._prev_page).pack(side="left", padx=5)

        tk.Label(
            nav_frame,
            text=f"Page {self.current_page + 1} of {total_pages}",
            bg=self.bg_color, fg=self.fg_color,
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=10)

        if self.current_page < total_pages - 1:
            tk.Button(nav_frame, text="Next ➡", command=self._next_page).pack(side="left", padx=5)

    def _next_page(self):
        self.current_page += 1
        self._build_bulletin()

    def _prev_page(self):
        self.current_page -= 1
        self._build_bulletin()

    def _add_bulletin(self):
        self._show_popup("Add Bulletin")

    def _edit_bulletin(self, bulletin_id):
        cursor = self.conn.cursor()
        cursor.execute("SELECT Message FROM Bulletins WHERE BulletinID = ?", (bulletin_id,))
        row = cursor.fetchone()
        if row:
            self._show_popup("Edit Bulletin", bulletin_id, row[0])

    def _show_popup(self, title, bulletin_id=None, initial_msg=""):
        popup = tk.Toplevel(self)
        popup.title(title)
        popup.geometry("500x300")
        popup.configure(bg=self.bg_color)
        popup.transient(self)
        popup.grab_set()

        tk.Label(popup, text="Bulletin Message:", bg=self.bg_color, fg=self.fg_color).pack(anchor="w", padx=10, pady=10)

        text_box = tk.Text(popup, height=8, wrap="word", font=("Segoe UI", 10))
        text_box.insert("1.0", initial_msg)
        text_box.pack(fill="both", expand=True, padx=10)

        def save():
            msg = text_box.get("1.0", "end").strip()
            if not msg:
                messagebox.showwarning("Empty Message", "Bulletin message cannot be empty.")
                return


            #original code
            # cursor = self.conn.cursor()
            # if bulletin_id:
            #     cursor.execute("UPDATE Bulletins SET Message = ? WHERE BulletinID = ?", (msg, bulletin_id))
            # else:
            #     cursor.execute("INSERT INTO Bulletins (Message) VALUES (?)", (msg,))
            # self.conn.commit()
            # popup.destroy()
            # self._build_bulletin()
            #original code end
            
            #audit trail
            cursor = self.conn.cursor()
            if bulletin_id:
                cursor.execute("SELECT Message FROM Bulletins WHERE BulletinID = ?", (bulletin_id,))
                old_row = cursor.fetchone()
                old_msg = (old_row[0] or "").strip() if old_row else ""

                cursor.execute("UPDATE Bulletins SET Message = ? WHERE BulletinID = ?", (msg, bulletin_id))
                if old_msg != msg:
                    details = f"Message: '{old_msg}' -> '{msg}'"
                else:
                    details = "No field changes"
                self._write_audit("UPDATE", bulletin_id, details)
                success_msg = "✅ Bulletin updated successfully!"
            else:
                cursor.execute("INSERT INTO Bulletins (Message) OUTPUT INSERTED.BulletinID VALUES (?)", (msg,))
                new_id = cursor.fetchone()[0]                       
                self._write_audit("CREATE", new_id, f"Message: '{msg}'")
                success_msg = "✅ Bulletin added successfully!"
            self.conn.commit()
            popup.destroy()
            self._build_bulletin()
            messagebox.showinfo("Success", success_msg, parent=self)
            #audit trail end

        btn_frame = tk.Frame(popup, bg=self.bg_color)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Save", command=save, bg="#27ae60", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Cancel", command=popup.destroy, bg="#7f8c8d", fg="white").pack(side="left", padx=5)

    def _delete_bulletin(self, bulletin_id):
        #original code
        # if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this bulletin?"):
        #     cursor = self.conn.cursor()
        #     cursor.execute("DELETE FROM Bulletins WHERE BulletinID = ?", (bulletin_id,))
        #     self.conn.commit()
        #     self._build_bulletin()
        #original code end
        
        #audit trail
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this bulletin?"):
            cursor = self.conn.cursor()

            cursor.execute("SELECT Message FROM Bulletins WHERE BulletinID = ?", (bulletin_id,))
            row = cursor.fetchone()
            snapshot = f"Message: '{(row[0] or '') if row else ''}'"

            cursor.execute("DELETE FROM Bulletins WHERE BulletinID = ?", (bulletin_id,))
            self._write_audit("DELETE", bulletin_id, snapshot)

            self.conn.commit()
            self._build_bulletin()
            messagebox.showinfo("Success", "✅ Bulletin deleted successfully!", parent=self)
        #audit trail end

# === Standalone Preview ===
if __name__ == "__main__":
    root = tk.Tk()
    root.title("📌 Bulletin Viewer")
    root.geometry("900x600")
    frame = BulletinFrame(root, user_role="Administrator", bg_color="#1e1e1e", fg_color="#ffffff")
    frame.pack(fill="both", expand=True)
    root.mainloop()
