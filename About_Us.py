import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import io
import pyodbc
import configparser
import session
import webbrowser
from audit_log import log_audit_event
import configparser
import os
import pyodbc

class AboutUsApp(tk.Frame):
    LABEL_MAP = {
        "Version": "Latest Available Version"
    }

    def __init__(self, master=None, controller=None, dark_mode=False):
        self.dark_mode = dark_mode
        bg_color = "#2c3e50" if dark_mode else "#ecf0f1"
        fg_color = "#ecf0f1" if dark_mode else "#2c3e50"

        super().__init__(master, bg=bg_color)
        self.master = master
        self.controller = controller
        self.pack(fill="both", expand=True)

        self.bg = bg_color
        self.fg = fg_color
        self.container_bg = "#34495e" if dark_mode else "white"
        self.text_color = "#bdc3c7" if dark_mode else "#2c3e50"
        self.label_color = "#ecf0f1" if dark_mode else "#34495e"

        self.connection = self.connect_to_db()
        self.about_info = self.load_about_info()


        self.create_widgets()



    # def connect_to_db(self):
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
    
    
    # #FOR DEVELOPMENT
    # def connect_to_db(self):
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
    
    
    #     # FOR PRODUCTION SETUP
    def connect_to_db(self):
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

    def load_about_info(self):
        info = {}
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT field_name, field_value FROM about_info")
            for field, value in cursor.fetchall():
                info[field] = value
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to load about_info:\n{e}")
        return info

    def create_widgets(self):
        canvas = tk.Canvas(self, bg=self.bg, highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        scroll_frame = tk.Frame(canvas, bg=self.bg)
        window_id = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

        self.container = tk.Frame(scroll_frame, bg=self.container_bg, padx=30, pady=30, relief="groove", bd=2)
        self.container.pack(pady=30)

        scroll_frame.grid_columnconfigure(0, weight=1)
        self.container.pack_configure(anchor="center")

        def on_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfig(window_id, width=canvas.winfo_width())

        scroll_frame.bind("<Configure>", on_configure)
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(window_id, width=e.width))

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self.build_about_page()

    # def open_edit_staff(self):
    #     from EditStaffForm import EditStaffForm
    #     EditStaffForm(self)
    
    
    def open_edit_staff(self):
        if hasattr(self, "edit_staff_window") and self.edit_staff_window.winfo_exists():
            self.edit_staff_window.lift()
            self.edit_staff_window.focus_force()
            return

        from EditStaffForm import EditStaffForm
        self.edit_staff_window = EditStaffForm(self)

    def build_about_page(self):
        for widget in self.container.winfo_children():
            widget.destroy()

        title = tk.Label(self.container, text="About This Application", font=("Segoe UI", 16, "bold"),
                         bg=self.container_bg, fg=self.label_color)
        title.pack(pady=(0, 15))

        for key in ["Application Name", "Version", "Developers", "Organization", "Last Updated"]:
            row = tk.Frame(self.container, bg=self.container_bg)
            row.pack(anchor="w", pady=2)

            display_key = self.LABEL_MAP.get(key, key) 
            tk.Label(row, text=f"{display_key}:", font=("Segoe UI", 10, "bold"),
                     bg=self.container_bg, fg=self.label_color).pack(side="left")
            tk.Label(row, text=f" {self.about_info.get(key, '')}", font=("Segoe UI", 10),
                     bg=self.container_bg, fg=self.text_color).pack(side="left")

        tk.Label(self.container, text="\nDescription:", font=("Segoe UI", 10, "bold"),
                 bg=self.container_bg, fg=self.label_color).pack(fill="x", pady=(10, 0))
        tk.Label(self.container, text=self.about_info.get("Description", ""), font=("Segoe UI", 10),
                 bg=self.container_bg, fg=self.text_color, wraplength=400, justify="left").pack(fill="x")

        tk.Label(self.container, text="\nContact Information:", font=("Segoe UI", 10, "bold"),
                 bg=self.container_bg, fg=self.label_color).pack(fill="x", pady=(10, 0))
        for line in self.about_info.get("Contact Information", "").split("\n"):
            tk.Label(self.container, text=line, font=("Segoe UI", 10), bg=self.container_bg,
                     fg=self.text_color, anchor="w").pack(fill="x")

        # User Manual link
        if "User Manual" in self.about_info:
            link = self.about_info["User Manual"]
            link_label = tk.Label(self.container, text="📘 View User Manual", font=("Segoe UI", 10, "underline"),
                                  bg=self.container_bg, fg="#3498db", cursor="hand2")
            link_label.pack(pady=(10, 0), anchor="w")
            link_label.bind("<Button-1>", lambda e: webbrowser.open_new_tab(link))

        btn_frame = tk.Frame(self.container, bg=self.container_bg)
        btn_frame.pack(pady=(20, 0))

        view_staff_btn = tk.Button(btn_frame, text="View Staff", command=self.build_staff_page,
                                   bg="#27ae60", fg="white", font=("Segoe UI", 10), relief="flat",
                                   padx=10, pady=5, cursor="hand2")
        view_staff_btn.pack(side="left", padx=5)

        if session.user_role.lower() == "administrator":
            edit_about_btn = tk.Button(self.container, text="Edit About Page", command=self.open_edit_about,
                                       bg="#e67e22", fg="white", font=("Segoe UI", 10), relief="flat",
                                       padx=10, pady=5, cursor="hand2")
            edit_about_btn.pack(pady=(10, 0))

    def open_edit_about(self):
        edit_dialog = tk.Toplevel(self.winfo_toplevel())
        edit_dialog.title("Edit About Page")
        edit_dialog.geometry("500x650")
        edit_dialog.configure(bg=self.container_bg)

        entries = {}

        for key in ["Application Name", "Version", "Developers", "Organization", "Last Updated"]:
            frame = tk.Frame(edit_dialog, bg=self.container_bg)
            frame.pack(fill="x", padx=20, pady=5)

            display_key = self.LABEL_MAP.get(key, key)  # use mapped label
            tk.Label(frame, text=display_key + ":", font=("Segoe UI", 10, "bold"),
                     bg=self.container_bg, fg=self.label_color).pack(anchor="w")

            entry = tk.Entry(frame, font=("Segoe UI", 10))
            entry.insert(0, self.about_info.get(key, ""))
            entry.pack(fill="x")
            entries[key] = entry

        tk.Label(edit_dialog, text="Description:", font=("Segoe UI", 10, "bold"), bg=self.container_bg, fg=self.label_color).pack(anchor="w", padx=20, pady=(10, 0))
        desc_text = tk.Text(edit_dialog, wrap="word", font=("Segoe UI", 10), height=5)
        desc_text.insert("1.0", self.about_info.get("Description", ""))
        desc_text.pack(fill="both", expand=False, padx=20, pady=(0, 10))

        tk.Label(edit_dialog, text="Contact Information:", font=("Segoe UI", 10, "bold"), bg=self.container_bg, fg=self.label_color).pack(anchor="w", padx=20)
        contact_text = tk.Text(edit_dialog, wrap="word", font=("Segoe UI", 10), height=3)
        contact_text.insert("1.0", self.about_info.get("Contact Information", ""))
        contact_text.pack(fill="both", expand=False, padx=20, pady=(0, 10))

        tk.Label(edit_dialog, text="User Manual (URL):", font=("Segoe UI", 10, "bold"), bg=self.container_bg, fg=self.label_color).pack(anchor="w", padx=20)
        manual_entry = tk.Entry(edit_dialog, font=("Segoe UI", 10))
        manual_entry.insert(0, self.about_info.get("User Manual", ""))
        manual_entry.pack(fill="x", padx=20, pady=(0, 10))

        def save_all():
            
            #original code
            # try:
            #     cursor = self.connection.cursor()

            #     for key in entries:
            #         new_value = entries[key].get().strip()
            #original code end
            
            
            #audit trail
            try:
                cursor = self.connection.cursor()
                old_about_values = {}
                for audited_field in list(entries.keys()) + ["Description", "Contact Information", "User Manual"]:
                    old_about_values[audited_field] = str(self.about_info.get(audited_field, "") or "").strip()

                for key in entries:
                    new_value = entries[key].get().strip()
                #audit trail end    
                    
            
                    self.about_info[key] = new_value
                    cursor.execute("UPDATE about_info SET field_value = ? WHERE field_name = ?", (new_value, key))

                desc_value = desc_text.get("1.0", "end").strip()
                self.about_info["Description"] = desc_value
                cursor.execute("UPDATE about_info SET field_value = ? WHERE field_name = ?", (desc_value, "Description"))

                contact_value = contact_text.get("1.0", "end").strip()
                self.about_info["Contact Information"] = contact_value
                cursor.execute("UPDATE about_info SET field_value = ? WHERE field_name = ?", (contact_value, "Contact Information"))

                manual_value = manual_entry.get().strip()
                self.about_info["User Manual"] = manual_value
                cursor.execute("UPDATE about_info SET field_value = ? WHERE field_name = ?", (manual_value, "User Manual"))

                #original code
                # self.connection.commit()
                # self.build_about_page()
                # messagebox.showinfo("Saved", "About page information updated successfully.")
                #original code end
                
                #audit trail
                self.connection.commit()
                audit_detail_lines = []
                for audited_field, old_text in old_about_values.items():
                    new_text = str(self.about_info.get(audited_field, "") or "").strip()
                    # Log every field (old -> new) so the reference record can
                    # display all values that were present before the edit.
                    audit_detail_lines.append(f"{audited_field}: '{old_text}' -> '{new_text}'")
                if len(audit_detail_lines) == 0:
                    about_audit_details = "No field changes"
                else:
                    about_audit_details = "; ".join(audit_detail_lines)
                try:
                    log_audit_event(
                        self.connection,
                        session.user_data["id"],
                        session.user_data["name"],
                        "UPDATE",
                        "About Us Information",
                        record_id=None,
                        details=about_audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

                self.build_about_page()
                messagebox.showinfo("Saved", "About page information updated successfully.")
                #audit trail end
                
                edit_dialog.destroy()
            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save About info:\n{e}")

        btn_frame = tk.Frame(edit_dialog, bg=self.container_bg)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Save", command=save_all,
                  bg="#27ae60", fg="white", font=("Segoe UI", 10), padx=10).pack(side="left", padx=5)

        tk.Button(btn_frame, text="Cancel", command=edit_dialog.destroy,
                  bg="#c0392b", fg="white", font=("Segoe UI", 10), padx=10).pack(side="left", padx=5)

    def build_staff_page(self):
        for widget in self.container.winfo_children():
            widget.destroy()

        title = tk.Label(
            self.container, text="Fund Monitoring System Staff Directory",
            font=("Segoe UI", 18, "bold"), bg=self.container_bg, fg=self.label_color
        )
        title.pack(pady=(0, 15))

        # Pagination variables
        self.staff_page = getattr(self, "staff_page", 1)
        staff_per_page = 6  # adjust based on screen size
        staff_data = self.fetch_staff_from_db()
        total_pages = max(1, (len(staff_data) + staff_per_page - 1) // staff_per_page)

        start = (self.staff_page - 1) * staff_per_page
        end = start + staff_per_page
        page_items = staff_data[start:end]

        # Staff frame
        staff_frame = tk.Frame(self.container, bg=self.container_bg)
        staff_frame.pack(fill="both", expand=True)

        # Configure grid for 2 columns
        staff_frame.grid_columnconfigure(0, weight=1)
        staff_frame.grid_columnconfigure(1, weight=1)

        # Display staff in 2 columns
        for idx, staff in enumerate(page_items):
            card = tk.Frame(
                staff_frame, bg=self.container_bg, bd=2, relief="ridge", padx=15, pady=15
            )
            row, col = divmod(idx, 2)
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

            # Staff photo
            try:
                if staff["photo"]:
                    image = Image.open(io.BytesIO(staff["photo"]))
                    image = image.resize((120, 120))
                    photo = ImageTk.PhotoImage(image)
                    img_label = tk.Label(card, image=photo, bg=self.container_bg)
                    img_label.image = photo
                    img_label.pack(side="left", padx=(0, 10))
                else:
                    raise ValueError("No image")
            except:
                img_label = tk.Label(card, text="[No Image]", bg=self.container_bg, fg="gray",
                                     font=("Segoe UI", 10, "italic"))
                img_label.pack(side="left", padx=(0, 10))

            # Staff info
            text_frame = tk.Frame(card, bg=self.container_bg)
            text_frame.pack(side="left", fill="both", expand=True)

            tk.Label(text_frame, text=staff["name"],
                     font=("Segoe UI", 12, "bold"), bg=self.container_bg, fg=self.label_color).pack(anchor="w")
            tk.Label(text_frame, text=staff["position"],
                     font=("Segoe UI", 11), bg=self.container_bg, fg=self.text_color).pack(anchor="w")
            tk.Label(text_frame, text=staff["description"],
                     font=("Segoe UI", 11), bg=self.container_bg, fg=self.text_color,
                     wraplength=250, justify="left").pack(anchor="w", pady=(5, 0))

        # Page navigation
        nav_frame = tk.Frame(self.container, bg=self.container_bg)
        nav_frame.pack(pady=15)

        prev_btn = tk.Button(nav_frame, text="⬅ Previous", command=self.prev_staff_page,
                             bg="#f39c12", fg="white", font=("Segoe UI", 9, "bold"),
                             padx=6, pady=3, relief="flat", cursor="hand2")
        prev_btn.pack(side="left", padx=3)

        page_label = tk.Label(nav_frame, text=f"Page {self.staff_page} of {total_pages}",
                              bg=self.container_bg, fg=self.label_color, font=("Segoe UI", 10, "bold"))
        page_label.pack(side="left", padx=5)

        next_btn = tk.Button(nav_frame, text="Next ➡", command=self.next_staff_page,
                             bg="#2ecc71", fg="white", font=("Segoe UI", 9, "bold"),
                             padx=6, pady=3, relief="flat", cursor="hand2")
        next_btn.pack(side="left", padx=3)

        # Frame to hold both buttons side by side
        btn_frame = tk.Frame(self.container)
        btn_frame.pack(pady=6)  # spacing below the row of buttons

        # Edit Staff button (admin/moderator only)
        if session.user_role.lower() in ["administrator", "moderator"]:
            edit_btn = tk.Button(
                btn_frame,
                text="Edit Staff Directory",
                command=self.open_edit_staff,
                bg="#27ae60",
                fg="white",
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                padx=8,
                pady=4,
                cursor="hand2"
            )
            edit_btn.pack(side="left", padx=(0, 6))  # spacing between buttons

        # Back button
        back_btn = tk.Button(
            btn_frame,
            text="About Us",
            command=self.build_about_page,
            bg="#2980b9",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2"
        )
        back_btn.pack(side="left")  # right next to the previous button

    def prev_staff_page(self):
        if self.staff_page > 1:
            self.staff_page -= 1
            self.build_staff_page()

    def next_staff_page(self):
        staff_data = self.fetch_staff_from_db()
        staff_per_page = 6
        total_pages = max(1, (len(staff_data) + staff_per_page - 1) // staff_per_page)
        if self.staff_page < total_pages:
            self.staff_page += 1
            self.build_staff_page()

    def fetch_staff_from_db(self):
        try:
            config = configparser.ConfigParser()
            config.read("config.ini")

            server = config.get("database", "server")
            database = config.get("database", "database")
            #this uid and pwd for production setup
            uid = config.get("database", "uid")
            pwd = config.get("database", "pwd")


            # this conn_str for production setup
            conn_str = (
                "DRIVER={ODBC Driver 17 for SQL Server};"
                f"SERVER={server};DATABASE={database};UID={uid};PWD={pwd};"
            )
            
            
            # FOR LOCAL DEVELOPMENT CONNECTION
            # conn_str = (
            #     "DRIVER={ODBC Driver 17 for SQL Server};"
            #     f"SERVER={server};"
            #     f"DATABASE={database};"
            #     "Trusted_Connection=yes;"
            #     "TrustServerCertificate=yes;"
            #     "Encrypt=no;"
            #     "Connection Timeout=5;"
            # )
            

            conn = pyodbc.connect(conn_str)
            cursor = conn.cursor()

            cursor.execute("SELECT name, position, description, photo FROM staff_directory ORDER BY display_order ASC")
            staff = [{
                "name": row[0],
                "position": row[1],
                "description": row[2],
                "photo": row[3]
            } for row in cursor.fetchall()]
            conn.close()
            return staff
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to load staff:\n{e}")
            return []
