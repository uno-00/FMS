import tkinter as tk
from tkinter import messagebox, filedialog
from PIL import Image, ImageTk
import pyodbc
import configparser
import os
import io
import configparser
import os
import pyodbc
import session 
from audit_log import log_audit_event

class EditStaffForm(tk.Toplevel):
    def __init__(self, master=None, dark_mode=False):
        super().__init__(master)
        self.master = master
        self.dark_mode = dark_mode
        self.bg_color = "#2c3e50" if dark_mode else "white"
        self.text_color = "white" if dark_mode else "black"
        self.label_color = "#ecf0f1" if dark_mode else "#2c3e50"
        self.button_font = ("Segoe UI", 9, "bold")
        self.title("Edit Staff Directory")
        self.geometry("1110x600")  # fixed but reasonable size for 2 columns
        self.configure(bg=self.bg_color)

        self.staff_data = []
        self.photo_cache = {}  # prevent image garbage collection

        self.create_widgets()
        self.load_staff()

    def get_connection(self):
        config = configparser.ConfigParser()
        if not os.path.exists("config.ini"):
            raise FileNotFoundError("Missing config.ini")
        config.read("config.ini")
        server = config.get("database", "server")
        database = config.get("database", "database")
        uid = config.get("database", "uid")
        pwd = config.get("database", "pwd")
        conn_str = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
            #f"SERVER={server};DATABASE={database};Trusted_Connection=yes;"
        )
        return pyodbc.connect(conn_str)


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

    def create_widgets(self):
        # Top buttons
        top_btn_frame = tk.Frame(self, bg=self.bg_color)
        top_btn_frame.pack(pady=10)

        tk.Button(
            top_btn_frame, text="➕ Add Staff", command=self.add_staff_popup,
            bg="#2ecc71", fg="white", font=self.button_font, relief="flat", padx=8, pady=3
        ).pack(side="left", padx=5)

        tk.Button(
            top_btn_frame, text="⬅ Close", command=self.destroy,
            bg="#2980b9", fg="white", font=self.button_font, relief="flat", padx=8, pady=3
        ).pack(side="left", padx=5)

        # Scrollable canvas
        canvas_frame = tk.Frame(self, bg=self.bg_color)
        canvas_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.canvas = tk.Canvas(canvas_frame, bg=self.bg_color, highlightthickness=0)
        self.scrollbar = tk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner_frame = tk.Frame(self.canvas, bg=self.bg_color)
        self.canvas.create_window((0, 0), window=self.inner_frame, anchor="nw")
        self.inner_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

##        # Replace previous mouse wheel line
##        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._on_mousewheel))
##        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))
##
##        # Add this helper method in the class
##        def _on_mousewheel(self, event):
##            self.canvas.yview_scroll(-1 * (event.delta // 120), "units")

    def load_staff(self):
        # Clear previous
        for widget in self.inner_frame.winfo_children():
            widget.destroy()
        self.photo_cache.clear()

        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, position, description, photo FROM staff_directory ORDER BY display_order ASC")
            self.staff_data = cursor.fetchall()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load staff: {e}")
            return

        # Display cards in 2 columns
        for idx, staff in enumerate(self.staff_data):
            card = tk.Frame(self.inner_frame, bg=self.bg_color, bd=2, relief="ridge", padx=10, pady=10)
            row, col = divmod(idx, 2)
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

            # Staff photo
            try:
                if staff[4]:
                    image = Image.open(io.BytesIO(staff[4]))
                    image = image.resize((100, 100))  # slightly smaller
                    photo = ImageTk.PhotoImage(image)
                    self.photo_cache[staff[0]] = photo  # prevent GC
                    img_label = tk.Label(card, image=photo, bg=self.bg_color)
                    img_label.pack(side="left", padx=(0, 8))
                else:
                    raise ValueError("No image")
            except:
                img_label = tk.Label(card, text="[No Image]", bg=self.bg_color, fg="gray",
                                     font=("Segoe UI", 9, "italic"))
                img_label.pack(side="left", padx=(0, 8))

            # Staff info
            text_frame = tk.Frame(card, bg=self.bg_color)
            text_frame.pack(side="left", fill="both", expand=True)

            tk.Label(text_frame, text=staff[1],
                     font=("Segoe UI", 11, "bold"), bg=self.bg_color, fg=self.label_color).pack(anchor="w")
            tk.Label(text_frame, text=staff[2],
                     font=("Segoe UI", 10), bg=self.bg_color, fg=self.text_color).pack(anchor="w")
            tk.Label(text_frame, text=staff[3],
                     font=("Segoe UI", 10), bg=self.bg_color, fg=self.text_color,
                     wraplength=200, justify="left").pack(anchor="w", pady=(4, 0))

            # Edit/Delete/Move buttons
            btn_frame = tk.Frame(card, bg=self.bg_color)
            btn_frame.pack(anchor="e", pady=(8, 0))

            tk.Button(btn_frame, text="⬆", command=lambda s=staff: self.swap_display_order(s[0], "up"),
                      bg="#f39c12", fg="white", font=("Segoe UI", 9, "bold"), padx=4, pady=2).pack(side="left", padx=2)
            tk.Button(btn_frame, text="⬇", command=lambda s=staff: self.swap_display_order(s[0], "down"),
                      bg="#8e44ad", fg="white", font=("Segoe UI", 9, "bold"), padx=4, pady=2).pack(side="left", padx=2)
            tk.Button(btn_frame, text="Edit", command=lambda s=staff: self.open_staff_popup(s),
                      bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), padx=6, pady=2).pack(side="left", padx=2)
            tk.Button(btn_frame, text="Delete", command=lambda s=staff: self.delete_staff(s),
                      bg="#e74c3c", fg="white", font=("Segoe UI", 9, "bold"), padx=6, pady=2).pack(side="left", padx=2)

    # --- CRUD popup ---
    def open_staff_popup(self, staff=None):
        popup = tk.Toplevel(self)
        popup.title("Edit Staff" if staff else "Add Staff")
        popup.geometry("500x300")
        popup.configure(bg=self.bg_color)
        popup.grab_set()
        popup.bind("<Escape>", lambda e: popup.destroy())

        photo_preview = tk.Label(popup, bg=self.bg_color)
        photo_preview.grid(row=0, column=2, rowspan=4, padx=10, pady=10)

        def label(text, row):
            tk.Label(popup, text=text, bg=self.bg_color, fg=self.text_color).grid(row=row, column=0, sticky="w", padx=10, pady=5)

        label("Name:", 0)
        name_entry = tk.Entry(popup, width=40)
        name_entry.grid(row=0, column=1, padx=10, pady=5)

        label("Position:", 1)
        position_entry = tk.Entry(popup, width=40)
        position_entry.grid(row=1, column=1, padx=10, pady=5)

        label("Description:", 2)
        description_text = tk.Text(popup, width=30, height=5)
        description_text.grid(row=2, column=1, padx=10, pady=5)

        photo_path = None

        def update_preview(data):
            try:
                img = Image.open(io.BytesIO(data)) if isinstance(data, bytes) else Image.open(data)
                img = img.resize((100, 100))
                photo = ImageTk.PhotoImage(img)
                photo_preview.config(image=photo)
                photo_preview.image = photo
            except:
                photo_preview.config(text="[No Preview]", image="")

        if staff:
            name_entry.insert(0, staff[1])
            position_entry.insert(0, staff[2])
            description_text.insert("1.0", staff[3])
            if staff[4]:
                update_preview(staff[4])

        def browse():
            nonlocal photo_path
            path = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg")])
            if path:
                photo_path = path
                update_preview(path)

        tk.Button(popup, text="Browse Photo", command=browse, width=20).grid(row=3, column=1, sticky="w", padx=10, pady=5)

        def save():
            name = name_entry.get().strip()
            position = position_entry.get().strip()
            description = description_text.get("1.0", "end").strip()
            if not name or not position:
                messagebox.showwarning("Missing Info", "Name and Position are required.")
                return
            try:
                photo_data = None
                if photo_path:
                    with open(photo_path, "rb") as f:
                        photo_data = f.read()
                elif staff and isinstance(staff[4], bytes):
                    photo_data = staff[4]
                    
                    
                #original code
                # conn = self.get_connection()
                # cursor = conn.cursor()
                # if staff:
                #     cursor.execute(
                #         "UPDATE staff_directory SET name=?, position=?, description=?, photo=? WHERE id=?",
                #         (name, position, description, photo_data, staff[0])
                #     )
                # else:
                #     cursor.execute("SELECT ISNULL(MAX(display_order),0)+1 FROM staff_directory")
                #     next_order = cursor.fetchone()[0]
                #     cursor.execute(
                #         "INSERT INTO staff_directory (name, position, description, photo, display_order) VALUES (?, ?, ?, ?, ?)",
                #         (name, position, description, photo_data, next_order)
                #     )
                # conn.commit()
                # conn.close()
                #original code end
                
                
                #audit trail
                conn = self.get_connection()
                cursor = conn.cursor()

                old_staff_values = {}
                old_staff_photo = None
                if staff:
                    try:
                        cursor.execute("SELECT name, position, description, photo FROM staff_directory WHERE id=?", (staff[0],))
                        old_staff_row = cursor.fetchone()
                        if old_staff_row is not None:
                            old_staff_values["Name"] = str(old_staff_row[0] or "").strip()
                            old_staff_values["Position"] = str(old_staff_row[1] or "").strip()
                            old_staff_values["Description"] = str(old_staff_row[2] or "").strip()
                            old_staff_photo = old_staff_row[3]
                    except Exception as old_values_error:
                        print("AUDIT OLD VALUES ERROR:", old_values_error)

                if staff:
                    cursor.execute(
                        "UPDATE staff_directory SET name=?, position=?, description=?, photo=? WHERE id=?",
                        (name, position, description, photo_data, staff[0])
                    )
                else:
                    cursor.execute("SELECT ISNULL(MAX(display_order),0)+1 FROM staff_directory")
                    next_order = cursor.fetchone()[0]
                    cursor.execute(
                        "INSERT INTO staff_directory (name, position, description, photo, display_order) OUTPUT INSERTED.id VALUES (?, ?, ?, ?, ?)",
                        (name, position, description, photo_data, next_order)
                    )
                    new_staff_id = cursor.fetchone()[0]
                conn.commit()

                new_staff_values = {
                    "Name": name,
                    "Position": position,
                    "Description": description,
                }
                audit_detail_lines = []
                if staff:
                    audit_action_name = "UPDATE"
                    staff_record_id = str(staff[0])
                    for field_name, new_text in new_staff_values.items():
                        old_text = old_staff_values.get(field_name, "")
                        if old_text != new_text:
                            audit_detail_lines.append(f"{field_name}: '{old_text}' -> '{new_text}'")
                    if (old_staff_photo or None) != (photo_data or None):
                        if not old_staff_photo:
                            audit_detail_lines.append("Photo: added")
                        elif not photo_data:
                            audit_detail_lines.append("Photo: removed")
                        else:
                            audit_detail_lines.append("Photo: changed")
                    if len(audit_detail_lines) == 0:
                        staff_audit_details = "No field changes"
                    else:
                        staff_audit_details = "; ".join(audit_detail_lines)
                    staff_audit_details = f"Staff: '{name}'; " + staff_audit_details
                else:
                    audit_action_name = "CREATE"
                    staff_record_id = str(new_staff_id)
                    for field_name, new_text in new_staff_values.items():
                        audit_detail_lines.append(f"{field_name}: '{new_text}'")
                    if photo_data:
                        audit_detail_lines.append("Photo: 'Yes'")
                    else:
                        audit_detail_lines.append("Photo: 'No'")
                    staff_audit_details = "; ".join(audit_detail_lines)
                try:
                    log_audit_event(
                        conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        audit_action_name,
                        "About Us - Staff Directory Table",
                        record_id=staff_record_id,
                        details=staff_audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
                conn.close()
                #audit trail end
                
                
                self.load_staff()
                popup.destroy()
                messagebox.showinfo("Success", "Staff saved successfully.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save staff: {e}")

        btn_frame = tk.Frame(popup, bg=self.bg_color)
        btn_frame.grid(row=4, column=0, columnspan=3, pady=20)

        tk.Button(btn_frame, text="Confirm", command=save, bg="#27ae60", fg="white", width=15).pack(side="left", padx=10)
        tk.Button(btn_frame, text="Cancel", command=popup.destroy, bg="#c0392b", fg="white", width=15).pack(side="left", padx=10)

    def add_staff_popup(self):
        self.open_staff_popup()

    def delete_staff(self, staff):
        confirm = messagebox.askyesno("Confirm Delete", f"Delete staff '{staff[1]}'?")
        if confirm:
            try:
                
                #original code
                # conn = self.get_connection()
                # cursor = conn.cursor()
                # cursor.execute("DELETE FROM staff_directory WHERE id=?", (staff[0],))
                # conn.commit()
                # conn.close()
                #original code end
                
                
                #audit trail
                conn = self.get_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM staff_directory WHERE id=?", (staff[0],))
                conn.commit()
                try:
                    log_audit_event(
                        conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "DELETE",
                        "About Us - Staff Directory Table",
                        record_id=str(staff[0]),
                        details=(
                            f"Name: '{staff[1] or ''}'; "
                            f"Position: '{staff[2] or ''}'; "
                            f"Description: '{staff[3] or ''}'; "
                            f"Photo: '{'Yes' if staff[4] else 'No'}'"
                        )
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
                conn.close()
                #audit trail end
                
                
                self.load_staff()
                messagebox.showinfo("Deleted", "Staff deleted successfully.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete staff: {e}")

    def swap_display_order(self, staff_id, direction="up"):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT id, display_order FROM staff_directory ORDER BY display_order ASC")
            rows = cursor.fetchall()

            index_map = {row[0]: i for i, row in enumerate(rows)}
            current_index = index_map.get(staff_id)
            if current_index is None:
                conn.close()
                return

            if direction == "up" and current_index > 0:
                target_index = current_index - 1
            elif direction == "down" and current_index < len(rows) - 1:
                target_index = current_index + 1
            else:
                conn.close()
                return

            target_id, target_order = rows[target_index]
            current_order = rows[current_index][1]

            cursor.execute("UPDATE staff_directory SET display_order=? WHERE id=?", (target_order, staff_id))
            cursor.execute("UPDATE staff_directory SET display_order=? WHERE id=?", (current_order, target_id))

            conn.commit()
            conn.close()
            self.load_staff()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to reorder: {e}")
