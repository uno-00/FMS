import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc
import configparser
from datetime import datetime
from tkcalendar import DateEntry
from PIL import Image, ImageTk, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageEnhance
from version_info import APP_VERSION

import configparser
import os
import pyodbc
import session 
from audit_log import log_audit_event

class WhatsNewFrame(tk.Frame):
    def __init__(self, master, version, dark_mode=False, user_role=None, embedded=False):
        super().__init__(master, bg="#2c3e50" if dark_mode else "#ffffff")
        self.version = version
        self.dark_mode = dark_mode
        self.user_role = user_role
        self.embedded = embedded
        self.user_id = 1  # Replace with the real user ID if available
        self.conn = self.get_connection()

        self.current_page = 1
        self.page_size = 5
        self.sort_desc = True

        # ✅ Define this before using it
        self.is_admin = (user_role or "").strip().lower() == "administrator"
        self.show_admin_controls = (not embedded) and self.is_admin

        if self.is_admin:
            self.version_filter = tk.StringVar(value="") 
        else:
            self.version_filter = tk.StringVar(value=version)

        # ✅ Now safe to build UI
        self._build_ui()

    def _build_ui(self):
        # --- Build static UI (only once) ---
        if not hasattr(self, "initialized"):
            self.canvas = tk.Canvas(self, bg=self["bg"], highlightthickness=0)
            scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
            self.scrollable_frame = tk.Frame(self.canvas, bg=self["bg"])

            self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
            self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))
            self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
            self.canvas.configure(yscrollcommand=scrollbar.set)

            self.canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

            self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._on_mousewheel))
            self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

            # === Top Section (filters and controls) ===
            bg = "#2c3e50" if self.dark_mode else "#ffffff"
            fg = "#ffffff" if self.dark_mode else "#000000"
            btn_bg = "#34495e" if self.dark_mode else "#dddddd"

            #original for ui bug when refreshing button not visible
            # if not self.embedded and self.is_admin:
            #     filter_frame = tk.Frame(self.scrollable_frame, bg=bg)
            #original for ui bug when refreshing button not visible end
            
            if self.show_admin_controls:
                filter_frame = tk.Frame(self.scrollable_frame, bg=bg)
                tk.Label(filter_frame, text="Filter by Version:", bg=bg, fg=fg).pack(side="left", padx=(10, 5))

                cursor = self.conn.cursor()
                cursor.execute("SELECT DISTINCT version FROM WhatsNew ORDER BY version DESC")
                versions = [row[0] for row in cursor.fetchall()]

                filter_combo = ttk.Combobox(filter_frame, textvariable=self.version_filter, values=versions, state="readonly")
                filter_combo.pack(side="left")
                filter_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filter())

                sort_text = "⇅ Sort Version (↓)" if self.sort_desc else "⇅ Sort Version (↑)"
                tk.Button(filter_frame, text=sort_text, bg=btn_bg, fg=fg, command=self.toggle_sort).pack(side="left", padx=5)

                filter_frame.pack(anchor="w", padx=10, pady=(10, 5))

                tk.Button(self.scrollable_frame, text="➕ Add What's New", bg=btn_bg, fg=fg,
                          command=self.show_add_popup).pack(anchor="w", padx=10, pady=5)

            else:
                title_frame = tk.Frame(self.scrollable_frame, bg=bg)
                tk.Label(
                    title_frame,
                    text=f"Latest update(s) on version {self.version}",
                    bg=bg, fg=fg,
                    font=("Segoe UI", 15, "bold")
                ).pack(pady=(10, 5), expand=True)
                title_frame.pack(fill="x", pady=(0, 5))

            # --- Create a container for dynamic data ---
            self.content_frame = tk.Frame(self.scrollable_frame, bg=bg)
            self.content_frame.pack(fill="both", expand=True)

            self.initialized = True

        # --- Refresh only the content area ---
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        page_rows = self.get_filtered_data()

        bg = "#2c3e50" if self.dark_mode else "#ffffff"
        fg = "#ffffff" if self.dark_mode else "#000000"
        btn_bg = "#34495e" if self.dark_mode else "#dddddd"
        date_fg = "#bdc3c7" if self.dark_mode else "#555555"

        if not page_rows:
            tk.Label(self.content_frame, text="No entries found.", bg=bg, fg="gray").pack(pady=20)
            return

        for row in page_rows:
            feature_id, version, feature, release_date, seen = row
            container = tk.Frame(self.content_frame, bg=bg, bd=1, relief="solid", padx=10, pady=5)

            #original for ui bug when refreshing button not visible
            # if not self.embedded and self.is_admin:
            #     tk.Label(container, text=f"Version: {version}", font=("Segoe UI", 12, "bold"), bg=bg, fg=fg).pack(anchor="w")
            #original for ui bug when refreshing button not visible end
            
            if self.show_admin_controls:
                tk.Label(container, text=f"Version: {version}", font=("Segoe UI", 12, "bold"), bg=bg, fg=fg).pack(anchor="w")

            badge = "🆕 " if not seen else "" 
            feature_label = tk.Label(container, text=badge + feature, font=("Calibri", 14),
                                     justify="left", bg=bg, fg=fg)
            feature_label.pack(anchor="w")

            tk.Label(
                container,
                text=f"📅 Released: {release_date.strftime('%B %d, %Y')}",
                bg=bg, fg=date_fg,
                font=("Segoe UI", 10, "italic")
            ).pack(anchor="w", pady=(3, 0))

            #orignal
            # if not self.embedded and self.is_admin:
            #     btn_frame = tk.Frame(container, bg=bg)
            #original end   

            if self.show_admin_controls:   # CHANGED
                btn_frame = tk.Frame(container, bg=bg)            
            
            
                tk.Button(btn_frame, text="✏️ Edit", bg=btn_bg, fg=fg,
                          command=lambda r=row: self.show_edit_popup(r)).pack(side="left", padx=5)
                tk.Button(btn_frame, text="🗑 Delete", bg="#e74c3c", fg="white",
                          command=lambda fid=feature_id: self.delete_entry(fid)).pack(side="left", padx=5)
                btn_frame.pack(anchor="e", pady=(5, 0))

            container.pack(fill="x", padx=10, pady=5)

            def adjust_wrap(event, label=feature_label, pad=20):
                label.config(wraplength=max(50, event.width - pad))
            container.bind("<Configure>", adjust_wrap)

    def _on_mousewheel(self, event):
        try:
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except (tk.TclError, AttributeError):
            pass

    def _bind_mousewheel(self):
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def destroy(self):
        self.unbind_all("<MouseWheel>")
        super().destroy()

    def mark_updates_as_seen(self, feature_ids):
        cursor = self.conn.cursor()
        for fid in feature_ids:
            cursor.execute("IF NOT EXISTS (SELECT 1 FROM UserSeenWhatsNew WHERE user_id = ? AND feature_id = ?) "
                           "INSERT INTO UserSeenWhatsNew (user_id, feature_id) VALUES (?, ?)",
                           (self.user_id, fid, self.user_id, fid))
        self.conn.commit()


    def get_filtered_data(self):
        cursor = self.conn.cursor()
        version_filter = (self.version_filter.get() or "").strip()

        query = """
            SELECT W.id, W.version, W.feature, W.release_date,
                   CASE WHEN S.feature_id IS NOT NULL THEN 1 ELSE 0 END AS seen
            FROM WhatsNew W
            LEFT JOIN UserSeenWhatsNew S ON S.feature_id = W.id AND S.user_id = ?
        """
        params = [self.user_id]

        if self.is_admin:
            # ✅ Only filter if user actually entered something
            if version_filter:
                query += " WHERE W.version = ?"
                params.append(version_filter)
        else:
            # ✅ Non-admin always locked to current version
            query += " WHERE W.version = ?"
            params.append(self.version)

        query += f" ORDER BY W.version {'DESC' if self.sort_desc else 'ASC'}"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        # Mark them as seen
        unseen_ids = [row[0] for row in rows if not row[-1]]
        if unseen_ids:
            self.mark_updates_as_seen(unseen_ids)

        return rows

    def show_add_popup(self):
        bg = "#2c3e50" if self.dark_mode else "#ffffff"
        fg = "#ffffff" if self.dark_mode else "#000000"

        popup = tk.Toplevel(self)
        popup.title("Add What's New")
        popup.geometry("400x350")
        popup.configure(bg=bg)

        # === Version Field ===
        tk.Label(popup, text="Version:", bg=bg, fg=fg).pack(anchor="w", padx=10, pady=(10, 0))
        version_frame = tk.Frame(popup, bg=bg)
        version_frame.pack(fill="x", padx=10, pady=5)
        version_entry = ttk.Entry(version_frame)
        version_entry.insert(0, self.version)
        version_entry.pack(fill="x")

        # === Feature Field ===
        tk.Label(popup, text="Feature:", bg=bg, fg=fg).pack(anchor="w", padx=10, pady=(10, 0))
        feature_frame = tk.Frame(popup, bg=bg)
        feature_frame.pack(fill="x", padx=10, pady=5)
        feature_text = tk.Text(feature_frame, height=6)
        feature_text.pack(fill="x")

        # === Release Date Field ===
        tk.Label(popup, text="Release Date:", bg=bg, fg=fg).pack(anchor="w", padx=10, pady=(10, 0))
        date_frame = tk.Frame(popup, bg=bg)
        date_frame.pack(fill="x", padx=10, pady=5)
        date_entry = DateEntry(date_frame, date_pattern="yyyy-mm-dd")
        date_entry.set_date(datetime.today())
        date_entry.pack(fill="x")

        def save_new():
            version_val = version_entry.get().strip()
            feature = feature_text.get("1.0", "end").strip()
            date_val = date_entry.get_date()

            if not version_val or not feature or not date_val:
                messagebox.showwarning("Input Needed", "Please enter version, feature, and date.")
                return

            #original code
            # try:
            #     cursor = self.conn.cursor()
            #     cursor.execute(
            #         "INSERT INTO WhatsNew (version, feature, release_date) VALUES (?, ?, ?)",
            #         (version_val, feature, date_val)
            #     )
            #     self.conn.commit()
            #     popup.destroy()
            #     self.refresh()
            # except Exception as e:
            #     messagebox.showerror("Error", f"Failed to add: {e}")
            #original code end

            
            #audit trail
            try:
                cursor = self.conn.cursor()
                cursor.execute(
                    "INSERT INTO WhatsNew (version, feature, release_date) OUTPUT INSERTED.id VALUES (?, ?, ?)",
                    (version_val, feature, date_val)
                )
                new_id = cursor.fetchone()[0]                                                                 
                self._write_audit(
                    "CREATE", new_id,
                    f"Version: '{version_val}'; Feature: '{feature}'; Release Date: '{date_val}'"
                )

                self.conn.commit()
                popup.destroy()
                self.refresh()
                messagebox.showinfo("Success", "✅ Latest updates added successfully!", parent=self)          
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add: {e}")
            #audit trail end
            
            

        tk.Button(popup, text="Save", command=save_new, bg="#27ae60", fg="white").pack(pady=10)

    def show_edit_popup(self, row):
        feature_id, version, feature, release_date, seen = row  # Unpack all values
        bg = "#2c3e50" if self.dark_mode else "#ffffff"
        fg = "#ffffff" if self.dark_mode else "#000000"

        popup = tk.Toplevel(self)
        popup.title("Edit Feature")
        popup.geometry("400x350")
        popup.configure(bg=bg)

        # --- Version ---
        tk.Label(popup, text="Version:", bg=bg, fg=fg).pack(anchor="w", padx=10, pady=(10, 0))
        version_frame = tk.Frame(popup, bg=bg)
        version_frame.pack(fill="x", padx=10, pady=5)
        version_entry = ttk.Entry(version_frame)
        version_entry.insert(0, version)
        version_entry.pack(fill="x")

        # --- Feature Text ---
        tk.Label(popup, text="Feature:", bg=bg, fg=fg).pack(anchor="w", padx=10, pady=(10, 0))
        feature_frame = tk.Frame(popup, bg=bg)
        feature_frame.pack(fill="x", padx=10, pady=5)
        feature_text = tk.Text(feature_frame, height=6)
        feature_text.insert("1.0", feature)
        feature_text.pack(fill="x")

        # --- Release Date ---
        tk.Label(popup, text="Release Date:", bg=bg, fg=fg).pack(anchor="w", padx=10, pady=(10, 0))
        date_frame = tk.Frame(popup, bg=bg)
        date_frame.pack(fill="x", padx=10, pady=5)
        date_entry = DateEntry(date_frame, date_pattern="yyyy-mm-dd")
        date_entry.set_date(release_date)
        date_entry.pack(fill="x")

        def update_entry():
            new_version = version_entry.get().strip()
            new_feature = feature_text.get("1.0", "end").strip()
            new_date = date_entry.get_date()

            if not new_version or not new_feature or not new_date:
                messagebox.showwarning("Input Needed", "Please fill out all fields.")
                return


            #orginal code  
            # try:
            #     cursor = self.conn.cursor()
            #     cursor.execute(
            #         "UPDATE WhatsNew SET version = ?, feature = ?, release_date = ? WHERE id = ?",
            #         (new_version, new_feature, new_date, feature_id)
            #     )
            #     self.conn.commit()
            #     popup.destroy()
            #     self.refresh()
            # except Exception as e:
            #     messagebox.showerror("Error", f"Failed to update: {e}")
            #original code end 
            
            
            #audit trail
            try:
                cursor = self.conn.cursor()
                cursor.execute("SELECT version, feature, release_date FROM WhatsNew WHERE id = ?", (feature_id,))
                old_row = cursor.fetchone()

                cursor.execute(
                    "UPDATE WhatsNew SET version = ?, feature = ?, release_date = ? WHERE id = ?",
                    (new_version, new_feature, new_date, feature_id)
                )

                change_lines = []
                if old_row is not None:
                    old_values = [
                        str(old_row[0] or "").strip(),
                        str(old_row[1] or "").strip(),
                        str(old_row[2] or "")[:10],
                    ]
                    new_values = [new_version, new_feature, str(new_date)[:10]]
                    labels = ["Version", "Feature", "Release Date"]
                    # Log every field (old -> new) so the reference record can
                    # display all values that were present before the edit.
                    for label, old_text, new_text in zip(labels, old_values, new_values):
                        change_lines.append(f"{label}: '{old_text}' -> '{new_text}'")
                change_details = "; ".join(change_lines) if change_lines else "No field changes"
                self._write_audit("UPDATE", feature_id, change_details)

                self.conn.commit()
                popup.destroy()
                self.refresh()
                messagebox.showinfo("Success", "✅ Latest Updates entry updated successfully!", parent=self)  
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update: {e}")
                #audit trail end

            
            
            
            
            

        tk.Button(popup, text="Update", command=update_entry, bg="#2980b9", fg="white").pack(pady=10)

    def delete_entry(self, feature_id):
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this entry?"):
            #original code
            # try:
            #     cursor = self.conn.cursor()
            #     cursor.execute("DELETE FROM WhatsNew WHERE id = ?", (feature_id,))
            #     self.conn.commit()
            #     self.refresh()
            # except Exception as e:
            #     messagebox.showerror("Error", f"Failed to delete: {e}")
            #original code end
            
            #audit trail
            try:
                cursor = self.conn.cursor()
                cursor.execute("SELECT version, feature, release_date FROM WhatsNew WHERE id = ?", (feature_id,))
                row = cursor.fetchone()
                if row is not None:
                    snapshot = f"Version: '{row[0] or ''}'; Feature: '{row[1] or ''}'; Release Date: '{str(row[2] or '')[:10]}'"
                else:
                    snapshot = "Record not found"

                cursor.execute("DELETE FROM WhatsNew WHERE id = ?", (feature_id,))
                self._write_audit("DELETE", feature_id, snapshot)

                self.conn.commit()
                self.refresh()
                messagebox.showinfo("Success", "✅ Latest Update deleted successfully!", parent=self)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete: {e}")
            #audit trail end
            
            

    def toggle_sort(self):
        self.sort_desc = not self.sort_desc
        self.current_page = 1
        self._build_ui()

    def apply_filter(self):
        self.current_page = 1
        self._build_ui()

    def change_page(self, direction):
        self.current_page += direction
        self._build_ui()

    def refresh(self):
        self.version_filter.set("") if self.is_admin else self.version
        self._build_ui()

    def get_connection(self):
        config = configparser.ConfigParser()
        config.read("config.ini")
        return pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={config['database']['server']};"
            f"DATABASE={config['database']['database']};"
            f"UID={config['database']['uid']};"
            f"PWD={config['database']['pwd']};"
        )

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
    #         "Encrypt=yes;"
    #         "Connection Timeout=5;"
    #     )

    #     return pyodbc.connect(conn_str)
    
    def _write_audit(self, action_name, record_id, details):
        try:
            log_audit_event(
                self.conn,
                session.user_data["id"],
                session.user_data["name"],
                action_name,
                "Dashboard Newsfeed - Latest Updates",
                record_id=str(record_id),
                details=details
            )
        except Exception as audit_error:
            print("AUDIT LOG ERROR:", audit_error)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("📢 What's New")
    root.geometry("720x480")

    current_version = APP_VERSION
    dark_mode = True

    frame = WhatsNewFrame(root, version=current_version, dark_mode=dark_mode, user_role="Administrator")
    frame.pack(fill="both", expand=True)

    root.mainloop()
