import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc
import configparser
import os
import socket
from datetime import datetime
import csv
from tkinter import filedialog
from tkcalendar import DateEntry
import warnings

import configparser
import os
import pyodbc
import customtkinter as ctk 
import session
from audit_log import log_audit_event

warnings.filterwarnings(
    "ignore",
    category=UserWarning,
    message="pandas only supports SQLAlchemy connectable"
)


#BFAR REPORTING ALLOTMENT

def parse_date(date_str):
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Date '{date_str}' is not in an accepted format.")


class BudgetAllotmentManager:
    def __init__(self, connection=None):
        if connection:
            self.conn = connection
        else:
            self.conn = self.get_connection()
            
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
    #             "Encrypt=no;"
    #             "Connection Timeout=5;"
    #         )

    #         return pyodbc.connect(conn_str)            

    def get_connection(self):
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

    def fetch_all_records(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT ID, [Date], [Reference ID], [Allotment Class], [Funding Source], [PAP/MFO], [UACS Code], [UACS Description], [Amount], [Status] FROM BudgetAllotments ORDER BY ID")
        return cursor.fetchall()

    #pagination
    def fetch_records_by_ids_paginated(self, id_list, offset, page_size):
        if not id_list:
            return []
        cursor = self.conn.cursor()
        placeholders = ", ".join("?" for _ in id_list)
        query = f"""
            SELECT ID, [Date], [Reference ID], [Allotment Class], [Funding Source],
                   [PAP/MFO], [UACS Code], [UACS Description], [Amount], [Status]
            FROM BudgetAllotments
            WHERE ID IN ({placeholders})
            ORDER BY ID
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
        """
        params = list(id_list) + [offset, page_size]
        cursor.execute(query, params)
        return cursor.fetchall()


    #original code
    # def insert_record(self, date, reference_id, allotment_class, funding_source,
    #                   pap_mfo, uacs_code, uacs_description, amount, status):
    #     cursor = self.conn.cursor()
    #     cursor.execute("""
    #         INSERT INTO BudgetAllotments (
    #             [Date], [Reference ID], [Allotment Class], [Funding Source],
    #             [PAP/MFO], [UACS Code], [UACS Description], [Amount], [Status]
    #         ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    #     """, (date, reference_id, allotment_class, funding_source,
    #           pap_mfo, uacs_code, uacs_description, amount, status))
    #     self.conn.commit()
    #original code
        
    #audit trail
    def insert_record(self, date, reference_id, allotment_class, funding_source,
                      pap_mfo, uacs_code, uacs_description, amount, status):
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO BudgetAllotments (
                [Date], [Reference ID], [Allotment Class], [Funding Source],
                [PAP/MFO], [UACS Code], [UACS Description], [Amount], [Status]
            ) OUTPUT INSERTED.ID
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (date, reference_id, allotment_class, funding_source,
              pap_mfo, uacs_code, uacs_description, amount, status))
        new_record_id = cursor.fetchone()[0]
        self.conn.commit()
        return new_record_id
    #audit trail end 

    def update_record(self, record_id, date, reference_id, allotment_class, funding_source,
                      pap_mfo, uacs_code, uacs_description, amount, status):
        cursor = self.conn.cursor()
        cursor.execute("""
            UPDATE BudgetAllotments SET
                [Date] = ?,
                [Reference ID] = ?,
                [Allotment Class] = ?,
                [Funding Source] = ?,
                [PAP/MFO] = ?,
                [UACS Code] = ?,
                [UACS Description] = ?,
                [Amount] = ?,
                [Status] = ?
            WHERE ID = ?
        """, (date, reference_id, allotment_class, funding_source,
              pap_mfo, uacs_code, uacs_description, amount, status, record_id))
        self.conn.commit()

    def delete_record(self, record_id):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM BudgetAllotments WHERE ID = ?", (record_id,))
        self.conn.commit()

    def fetch_funding_sources(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT source FROM funding_sources ORDER BY source")
        return [row[0] for row in cursor.fetchall()]

    def fetch_uacs(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT code, description FROM uacs ORDER BY code")
        return cursor.fetchall()

    def fetch_pap_mfo(self):
        cursor = self.conn.cursor()
        # Assuming your PAP_MFO table name and column name is pap_mfo
        cursor.execute("SELECT pap_mfo FROM PAP_MFO ORDER BY pap_mfo")
        return [row[0] for row in cursor.fetchall()]

    def close(self):
        self.conn.close()

class AddEditPopup(ctk.CTkToplevel):
    ALLOTMENT_CLASSES = [
        "01-Personnel Services (PS)",
        "02-Other Maintenance and Other Operating Expenses (MOOE)",
        "06-Capital Outlay (CO)"
    ]

    def __init__(self, parent, manager, record=None, callback=None):
        super().__init__(parent)
        self.withdraw()
        self.title("➕ Add / ✏️ Edit Budget Allotment")
        self.manager = manager
        self.record = record
        self.callback = callback
        self.transient(parent)
        self.resizable(False, False)

        # Window size
        self.geometry("900x560")  # width x height

        # Fetch data for dropdowns
        self.funding_sources = self.manager.fetch_funding_sources()
        self.uacs_list = self.manager.fetch_uacs()
        self.pap_mfo_list = self.manager.fetch_pap_mfo()

        style = ttk.Style(self)
        style.configure("AllotPopup.TCombobox", padding=1, foreground="#333", fieldbackground="white")

        self.create_widgets()
        self.populate_fields()
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

        popup_width = 900
        popup_height = 560
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (popup_width // 2)
        y = (self.winfo_screenheight() // 2) - (popup_height // 2)
        self.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        self.deiconify()
        self.lift()
        self.focus_force()
        self.after(50, self.grab_set)

    def create_widgets(self):
        COLOR_PRIMARY = "#185FA5"
        COLOR_CARD = ("#F5F7FA", "#2b2b2b")
        COLOR_CARD_BORDER = ("#DDE3EA", "#3d3d3d")
        COLOR_MUTED = ("#5F6B7A", "#9aa4b2")
        COLOR_TEXT = ("#1F2933", "#EDEDED")

        font_label = ("Segoe UI", 10)
        font_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        font_field = ctk.CTkFont(family="Segoe UI", size=11, weight="bold")
        font_value = ctk.CTkFont(family="Segoe UI", size=13)

        if self.record:
            header_title_text = "Edit Budget Allotment"
            header_subtitle_text = "Review the details and update the fields below"
        else:
            header_title_text = "Add Budget Allotment"
            header_subtitle_text = "Fill in the details of the new allotment below"

        # ---------- Header ----------
        header = ctk.CTkFrame(self, fg_color=COLOR_PRIMARY, corner_radius=0, height=72)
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
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        ctk.CTkFrame(footer, height=1, fg_color=COLOR_CARD_BORDER, corner_radius=0).pack(fill="x")
        button_frame = ctk.CTkFrame(footer, fg_color="transparent")
        button_frame.pack(fill="x", padx=24, pady=14)

        # ---------- Body ----------
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(14, 0))

        columns_row = ctk.CTkFrame(content_frame, fg_color="transparent")
        columns_row.pack(fill="both", expand=True)
        columns_row.grid_columnconfigure(0, weight=1, uniform="cols")
        columns_row.grid_columnconfigure(1, weight=1, uniform="cols")
        columns_row.grid_rowconfigure(0, weight=1)

        def make_card(parent, title, column, padx):
            card = ctk.CTkFrame(
                parent, fg_color=COLOR_CARD, corner_radius=10,
                border_width=1, border_color=COLOR_CARD_BORDER,
            )
            card.grid(row=0, column=column, sticky="nsew", padx=padx)
            ctk.CTkLabel(card, text=title, font=font_title, text_color=COLOR_TEXT, anchor="w").pack(
                fill="x", padx=18, pady=(16, 4))
            ctk.CTkFrame(card, height=2, width=36, fg_color=COLOR_PRIMARY, corner_radius=1).pack(
                anchor="w", padx=18, pady=(0, 6))
            return card

        def make_field_wrapper(card, label_text):
            wrapper = ctk.CTkFrame(card, fg_color="transparent")
            wrapper.pack(fill="x", padx=18, pady=6)
            ctk.CTkLabel(wrapper, text=label_text, font=font_field,
                         text_color=COLOR_MUTED, anchor="w").pack(fill="x", pady=(0, 4))
            return wrapper

        left_card = make_card(columns_row, "Allotment Details", 0, (0, 8))
        right_card = make_card(columns_row, "Classification & Amount", 1, (8, 0))

        self.entries = {}

        # ----- Left card -----
        date_wrapper = make_field_wrapper(left_card, "Date")
        self.entries["Date"] = DateEntry(
            date_wrapper, date_pattern='yyyy-MM-dd', font=font_label,
            background="#185FA5", foreground="white", borderwidth=2
        )
        self.entries["Date"].pack(fill="x", ipady=3)

        reference_wrapper = make_field_wrapper(left_card, "Reference ID")
        self.entries["Reference ID"] = ctk.CTkEntry(reference_wrapper, height=34, font=font_value)
        self.entries["Reference ID"].pack(fill="x")

        class_wrapper = make_field_wrapper(left_card, "Allotment Class")
        self.allotment_class_var = tk.StringVar()
        self.entries["Allotment Class"] = ttk.Combobox(
            class_wrapper, textvariable=self.allotment_class_var,
            state="readonly", values=self.ALLOTMENT_CLASSES, font=font_label,
            style="AllotPopup.TCombobox")
        self.entries["Allotment Class"].pack(fill="x", ipady=3)

        funding_wrapper = make_field_wrapper(left_card, "Funding Source")
        self.funding_source_var = tk.StringVar()
        self.entries["Funding Source"] = ttk.Combobox(
            funding_wrapper, textvariable=self.funding_source_var,
            state="readonly", values=self.funding_sources, font=font_label,
            style="AllotPopup.TCombobox")
        self.entries["Funding Source"].pack(fill="x", ipady=3)

        status_wrapper = make_field_wrapper(left_card, "Status")
        self.status_var = tk.StringVar()
        self.entries["Status"] = ttk.Combobox(
            status_wrapper, textvariable=self.status_var,
            state="readonly", values=["Original", "Adjustment"], font=font_label,
            style="AllotPopup.TCombobox")
        self.entries["Status"].pack(fill="x", ipady=3)
        ctk.CTkFrame(left_card, height=8, fg_color="transparent").pack()

        # ----- Right card -----
        pap_wrapper = make_field_wrapper(right_card, "PAP/MFO")
        self.pap_mfo_var = tk.StringVar()
        self.entries["PAP/MFO"] = ttk.Combobox(
            pap_wrapper, textvariable=self.pap_mfo_var,
            state="readonly", values=self.pap_mfo_list, font=font_label,
            style="AllotPopup.TCombobox")
        self.entries["PAP/MFO"].pack(fill="x", ipady=3)

        uacs_code_wrapper = make_field_wrapper(right_card, "UACS Code")
        self.uacs_code_var = tk.StringVar()
        self.entries["UACS Code"] = ttk.Combobox(
            uacs_code_wrapper, textvariable=self.uacs_code_var,
            state="readonly", values=[c for c, _ in self.uacs_list], font=font_label,
            style="AllotPopup.TCombobox")
        self.entries["UACS Code"].pack(fill="x", ipady=3)
        self.entries["UACS Code"].bind("<<ComboboxSelected>>", self.on_uacs_code_selected)

        uacs_desc_wrapper = make_field_wrapper(right_card, "UACS Description")
        self.uacs_desc_var = tk.StringVar()
        self.entries["UACS Description"] = ttk.Combobox(
            uacs_desc_wrapper, textvariable=self.uacs_desc_var,
            state="readonly", values=[d for _, d in self.uacs_list], font=font_label,
            style="AllotPopup.TCombobox")
        self.entries["UACS Description"].pack(fill="x", ipady=3)
        self.entries["UACS Description"].bind("<<ComboboxSelected>>", self.on_uacs_desc_selected)

        amount_wrapper = make_field_wrapper(right_card, "Amount")
        self.amount_var = tk.StringVar()
        self.entries["Amount"] = ctk.CTkEntry(
            amount_wrapper, textvariable=self.amount_var, height=34, font=font_value)
        self.entries["Amount"].pack(fill="x")
        self.amount_var.trace_add('write', self.format_amount_entry)
        ctk.CTkFrame(right_card, height=8, fg_color="transparent").pack()

        # ---------- Buttons (side="right": first packed = rightmost) ----------
        self.cancel_btn = ctk.CTkButton(
            button_frame, text="Cancel", command=self.on_cancel,
            fg_color="transparent", border_width=1,
            border_color="#dc3545", text_color="#dc3545", hover_color="#f8d7da",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13),
        )
        self.cancel_btn.pack(side="right", padx=(10, 0))

        self.save_btn = ctk.CTkButton(
            button_frame, text="Save", command=self.on_save,
            fg_color="#1D9E75", hover_color="#17805e",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        )
        self.save_btn.pack(side="right")

    # Remaining methods unchanged: on_uacs_code_selected, on_uacs_desc_selected, populate_fields, on_save, on_cancel, format_amount_entry

    def on_uacs_code_selected(self, event=None):
        code = self.uacs_code_var.get()
        for c, desc in self.uacs_list:
            if c == code:
                self.uacs_desc_var.set(desc)
                break

    def on_uacs_desc_selected(self, event=None):
        desc = self.uacs_desc_var.get()
        for c, d in self.uacs_list:
            if d == desc:
                self.uacs_code_var.set(c)
                break

    def populate_fields(self):
        if self.record:
            (_, date, reference_id, allotment_class, funding_source,
             pap_mfo, uacs_code, uacs_desc, amount, status) = self.record
            self.entries["Date"].set_date(date)
            self.entries["Reference ID"].insert(0, reference_id)
            self.allotment_class_var.set(allotment_class)
            self.funding_source_var.set(funding_source)
            self.pap_mfo_var.set(pap_mfo)
            self.uacs_code_var.set(uacs_code)
            self.uacs_desc_var.set(uacs_desc)
            self.entries["Amount"].insert(0, str(amount))
            self.status_var.set(status)
        else:
            self.allotment_class_var.set(self.ALLOTMENT_CLASSES[0])
            if self.funding_sources:
                self.funding_source_var.set(self.funding_sources[0])
            if self.pap_mfo_list:
                self.pap_mfo_var.set(self.pap_mfo_list[0])
            if self.uacs_list:
                self.uacs_code_var.set(self.uacs_list[0][0])
                self.uacs_desc_var.set(self.uacs_list[0][1])
            self.entries["Date"].set_date(datetime.today())
            self.status_var.set("Original")  # default

    def on_save(self):
        try:
            date_val = self.entries["Date"].get_date()
            reference_id = self.entries["Reference ID"].get().strip()
            allotment_class = self.allotment_class_var.get()
            funding_source = self.funding_source_var.get()
            pap_mfo = self.pap_mfo_var.get()
            uacs_code = self.uacs_code_var.get()
            uacs_desc = self.uacs_desc_var.get()
            amount_str = self.entries["Amount"].get().replace(",", "").strip()
            status = self.status_var.get()

            if not reference_id:
                messagebox.showwarning("⚠️ Validation", "Reference ID is required.")
                return
            if not amount_str:
                messagebox.showwarning("⚠️ Validation", "Amount is required.")
                return

            amount = float(amount_str)
        except Exception as e:
            messagebox.showerror("❌ Invalid input", f"Error: {e}")
            return

        try:
            #orig code
            # if self.record:
            #     record_id = self.record[0]
            #     self.manager.update_record(record_id, date_val, reference_id, allotment_class,
            #                                funding_source, pap_mfo, uacs_code, uacs_desc, amount, status)
            # else:
            #     self.manager.insert_record(date_val, reference_id, allotment_class,
            #                                funding_source, pap_mfo, uacs_code, uacs_desc, amount, status)
            # if self.callback:
            #orig code end

            if self.record:
                record_id = self.record[0]

                old_allotment_values = {}
                try:
                    old_cursor = self.manager.conn.cursor()
                    old_cursor.execute("""
                        SELECT [Date], [Reference ID], [Allotment Class], [Funding Source],
                               [PAP/MFO], [UACS Code], [UACS Description], [Amount], [Status]
                        FROM BudgetAllotments WHERE ID = ?
                    """, (record_id,))
                    old_allotment_row = old_cursor.fetchone()
                    old_cursor.close()
                    if old_allotment_row is not None:
                        old_date_value = old_allotment_row[0]
                        if hasattr(old_date_value, "strftime"):
                            old_date_text = old_date_value.strftime("%Y-%m-%d")
                        else:
                            old_date_text = str(old_date_value or "")
                        old_allotment_values["Date"] = old_date_text
                        old_allotment_values["Reference ID"] = str(old_allotment_row[1] or "").strip()
                        old_allotment_values["Allotment Class"] = str(old_allotment_row[2] or "").strip()
                        old_allotment_values["Funding Source"] = str(old_allotment_row[3] or "").strip()
                        old_allotment_values["PAP/MFO"] = str(old_allotment_row[4] or "").strip()
                        old_allotment_values["UACS Code"] = str(old_allotment_row[5] or "").strip()
                        old_allotment_values["UACS Description"] = str(old_allotment_row[6] or "").strip()
                        old_allotment_values["Amount"] = f"{float(old_allotment_row[7] or 0):.2f}"
                        old_allotment_values["Status"] = str(old_allotment_row[8] or "").strip()
                except Exception as old_values_error:
                    print("AUDIT OLD VALUES ERROR:", old_values_error)

                self.manager.update_record(record_id, date_val, reference_id, allotment_class,
                                           funding_source, pap_mfo, uacs_code, uacs_desc, amount, status)

                if hasattr(date_val, "strftime"):
                    new_date_text = date_val.strftime("%Y-%m-%d")
                else:
                    new_date_text = str(date_val or "")

                new_allotment_values = {
                    "Date": new_date_text,
                    "Reference ID": str(reference_id or "").strip(),
                    "Allotment Class": str(allotment_class or "").strip(),
                    "Funding Source": str(funding_source or "").strip(),
                    "PAP/MFO": str(pap_mfo or "").strip(),
                    "UACS Code": str(uacs_code or "").strip(),
                    "UACS Description": str(uacs_desc or "").strip(),
                    "Amount": f"{float(amount):.2f}",
                    "Status": str(status or "").strip(),
                }

                audit_detail_lines = []
                for field_name, new_text in new_allotment_values.items():
                    old_text = old_allotment_values.get(field_name, "")
                    if old_text != new_text:
                        audit_detail_lines.append(f"{field_name}: '{old_text}' -> '{new_text}'")
                if len(audit_detail_lines) == 0:
                    audit_details = "No field changes"
                else:
                    audit_details = "; ".join(audit_detail_lines)

                try:
                    log_audit_event(
                        self.manager.conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "UPDATE",
                        "Budget Module - BFAR Reporting - Allotment Section",
                        record_id=str(record_id),
                        details=audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
            
            #audit trail new
            else:
                new_record_id = self.manager.insert_record(date_val, reference_id, allotment_class,
                                           funding_source, pap_mfo, uacs_code, uacs_desc, amount, status)

                audit_details = (
                    f"Date: '{date_val}'; "
                    f"Reference ID: '{reference_id}'; "
                    f"Allotment Class: '{allotment_class}'; "
                    f"Funding Source: '{funding_source}'; "
                    f"PAP/MFO: '{pap_mfo}'; "
                    f"UACS Code: '{uacs_code}'; "
                    f"UACS Description: '{uacs_desc}'; "
                    f"Amount: '{amount:.2f}'; "
                    f"Status: '{status}'"
                )
                try:
                    log_audit_event(
                        self.manager.conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "CREATE",
                        "Budget Module - BFAR Reporting - Allotment Section",
                        record_id=str(new_record_id),
                        details=audit_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
            if self.record:
                messagebox.showinfo("✅ Success", "Budget allotment updated successfully!", parent=self)
            else:
                messagebox.showinfo("✅ Success", "Budget allotment added successfully!", parent=self)

            if self.callback:
                self.callback()
            self.destroy()
        except Exception as ex:
            messagebox.showerror("❌ Database Error", str(ex))

    def on_cancel(self):
        self.destroy()

    def format_amount_entry(self, *args):
        value = self.amount_var.get()
        clean_value = value.replace(',', '')
        if clean_value == '':
            return
        try:
            float_val = float(clean_value)
            formatted = f"{float_val:,.2f}"
            if formatted != value:
                cursor_pos = self.entries["Amount"].index(tk.INSERT)
                new_cursor_pos = cursor_pos + (len(formatted) - len(value))
                self.amount_var.set(formatted)
                if 0 <= new_cursor_pos <= len(formatted):
                    self.entries["Amount"].icursor(new_cursor_pos)
                else:
                    self.entries["Amount"].icursor(tk.END)
        except ValueError:
            pass

class BudgetAllotmentApp(tk.Frame):
    def __init__(self, parent, connection=None):
        super().__init__(parent)
        self.parent = parent
        self.manager = BudgetAllotmentManager(connection)
        self.pack(fill="both", expand=True)
        self.filter_after_id = None
        #pagination
        self._filtered_ids = []       
        self._current_page = 0
        
        self.create_widgets()
        self.load_data()
        

    def create_widgets(self):
        btn_frame = ttk.Frame(self)
        btn_frame.pack(side="top", fill="x", pady=5, padx=5)

        self.add_btn = ttk.Button(btn_frame, text="➕ Add", command=self.open_add_popup)
        self.add_btn.pack(side="left", padx=2)

        self.delete_btn = ttk.Button(btn_frame, text="🗑 Delete Selection", command=self.delete_selected)
        self.delete_btn.pack(side="left", padx=2)

        self.import_btn = ttk.Button(btn_frame, text="📂 Import", command=self.import_csv)
        self.import_btn.pack(side="left", padx=2)

        self.export_btn = ttk.Button(btn_frame, text="💾 Export", command=self.export_csv)
        self.export_btn.pack(side="left", padx=2)
        action_row_frame = btn_frame
        btn_frame = ttk.Frame(self)
        btn_frame.pack(side="top", fill="x", pady=(0, 5), padx=5)

        ttk.Label(btn_frame, text="Year:").pack(side="left", padx=(2,2))
        self.year_var = tk.StringVar()
        self.year_combo = ttk.Combobox(btn_frame, textvariable=self.year_var, values=[], width=7)
        self.year_combo.pack(side="left", padx=5)
        self.year_var.trace_add('write', self.on_filter_change)
        
        ttk.Label(btn_frame, text="From:", font=("Calibri", 12)).pack(side="left", padx=5)
        self.date_from_entry = DateEntry(btn_frame, 
            width=10, 
            date_pattern="yyyy-mm-dd",
            background="#185FA5",
            foreground="white", 
            borderwidth=2, 
            #year=current_year, 
            month=1, 
            day=1
        )
        self.date_from_entry.pack(side="left", padx=5)
        
        ttk.Label(btn_frame, text="To:", font=("Calibri", 12)).pack(side="left", padx=5)
        self.date_to_entry = DateEntry(
            btn_frame, width=10, date_pattern="yyyy-mm-dd",
            background="#185FA5", foreground="white", borderwidth=2
        )
        self.date_to_entry.pack(side="left", padx=5)
        
        self.date_from_entry.pack(side="left", padx=5)
        self.date_from_entry.bind("<<DateEntrySelected>>", self.on_filter_change)
        self.date_from_entry.bind("<FocusOut>", self.on_filter_change)

        self.date_to_entry.pack(side="left", padx=5)
        self.date_to_entry.bind("<<DateEntrySelected>>", self.on_filter_change)
        self.date_to_entry.bind("<FocusOut>", self.on_filter_change)

        allotment_apply_selected_date = ctk.CTkButton(
            btn_frame,
            width=50,
            height=25,
            text="Apply Date Filter",
            command=self.apply_select_date,
            fg_color="#185FA5",
            hover_color="#134876",
            text_color="white",
            font=("Calibri", 12),
            corner_radius=6
        )
        allotment_apply_selected_date.pack(side="left", padx=20)
            
        # Populate values dynamically
        available_years = self.get_available_years()
        year_options = [""] + [str(y) for y in available_years]
        self.year_combo.config(values=year_options)

        ttk.Label(btn_frame, text="Allotment Class:").pack(side="left", padx=(2, 2))
        self.allot_class_var = tk.StringVar()
        self.allot_class_combo = ttk.Combobox(btn_frame, textvariable=self.allot_class_var, state="readonly", width=15)
        self.allot_class_combo['values'] = [""] + self.get_available_allotment_classes()
        self.allot_class_combo.current(0)
        self.allot_class_combo.pack(side="left", padx=5)
        self.allot_class_var.trace_add('write', lambda *args: self.on_filter_change())

        ttk.Label(btn_frame, text="Funding Source:").pack(side="left", padx=(2, 2))
        self.fund_source_var = tk.StringVar()
        self.fund_source_combo = ttk.Combobox(btn_frame, textvariable=self.fund_source_var, state="readonly", width=20)
        self.fund_source_combo['values'] = [""] + self.get_available_funding_sources()
        self.fund_source_combo.current(0)
        self.fund_source_combo.pack(side="left", padx=5)
        self.fund_source_var.trace_add('write', lambda *args: self.on_filter_change())

        ttk.Label(btn_frame, text="Status:").pack(side="left", padx=(2, 2))
        self.status_filter_var = tk.StringVar()
        self.status_filter_combo = ttk.Combobox(
            btn_frame,
            textvariable=self.status_filter_var,
            state="readonly",
            width=15
        )
        self.status_filter_combo['values'] = ["", "Original", "Adjustment"]  # same as popup
        self.status_filter_combo.current(0)
        self.status_filter_combo.pack(side="left", padx=5)
        self.status_filter_var.trace_add('write', lambda *args: self.on_filter_change())

        ttk.Label(btn_frame, text="🔍 Filter:").pack(side="left", padx=(2, 2))
        self.filter_var = tk.StringVar()
        self.filter_entry = ttk.Entry(btn_frame, textvariable=self.filter_var, width=30)
        self.filter_entry.pack(side="left", padx=5)
        self.filter_var.trace_add('write', self.on_filter_change)

        self.total_label = ttk.Label(action_row_frame, text="Total Amount: 0.00", font=("Segoe UI", 10, "bold"))
        self.total_label.pack(side="right", padx=5)

        # Treeview frame
        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)

        columns = ("ID", "Date", "Reference ID", "Allotment Class", "Funding Source",
                   "PAP/MFO", "UACS Code", "UACS Description", "Amount", "Status")

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", selectmode="extended")

        # Hide ID column by setting width and minwidth to 0 and disable stretching
        col_widths = [0, 100, 120, 180, 150, 120, 100, 200, 100, 100]
        for col, width in zip(columns, col_widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, minwidth=width, stretch=False if col == "ID" else True, anchor="center")

        # Vertical scrollbar
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

        self.tree.bind("<Double-1>", self.on_double_click)

        #pagination
        self.tree.bind("<Configure>", self._on_tree_resize)

        allotment = tk.Frame(self)
        allotment.pack(fill="x", padx=10, pady=(0,10))
        
        allotment.grid_columnconfigure(0, weight=1)
        
        self.allotment_summary_record = tk.StringVar(value="Showing 0-0 of 0")
        tk.Label(allotment, textvariable=self.allotment_summary_record, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        
        right_frame = tk.Frame(allotment)
        right_frame.grid(row=0, column=1, sticky="e")
        
        self.allotment_summary_page = tk.StringVar(value="Page 1 of 1")
        tk.Label(right_frame, textvariable=self.allotment_summary_page, font=("Segoe UI", 10, "bold")).pack(side="left", padx=3)
        
        self.allotment_prev = tk.Button(right_frame, text="◀ Previous", command=self.allotment_prev_page, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.allotment_prev.pack(side="left", padx=3)
        self.allotment_next = tk.Button(right_frame, text="Next ▶", command=self.allotment_next_page, bg="#5CE65C", fg="black", activebackground="#5CE65C", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.allotment_next.pack(side="left", padx=3)

    def allotment_prev_page(self):
        self._current_page -= 1
        self._render_current_page()
    
    def allotment_next_page(self):
        self._current_page += 1
        self._render_current_page()

    #pagination
    def _on_tree_resize(self, event=None):
        new_height = event.height if event else self.tree.winfo_height()
        if not hasattr(self, '_last_tree_height') or abs(new_height - self._last_tree_height) > 30:
            self._last_tree_height = new_height
            self._current_page = 0
            self._render_current_page()

    def _render_current_page(self):
        # dynamic sizing 
        row_height = 27
        tree_height = self.tree.winfo_height()
        page_size = max(5, (tree_height // row_height))

        for row in self.tree.get_children():
            self.tree.delete(row)

        total = len(self._filtered_ids)
        total_pages = max(1, (total + page_size - 1) // page_size)
        if self._current_page >= total_pages:
            self._current_page = max(0, total_pages - 1)

        offset = self._current_page * page_size

        records = self.manager.fetch_records_by_ids_paginated(self._filtered_ids, offset, page_size)

        for rec in records:
            id_, date_val, ref_id, allot_class, fund_source, pap_mfo, uacs_code, uacs_desc, amount, status = rec
            date_str = date_val.strftime("%Y-%m-%d") if isinstance(date_val, datetime) else str(date_val)
            amount_str = f"{float(amount):,.2f}"
            self.tree.insert("", "end", values=(id_, date_str, ref_id, allot_class, fund_source,
                                                pap_mfo, uacs_code, uacs_desc, amount_str, status))

        end = min(offset + page_size, total)
        start_display = offset + 1 if total > 0 else 0
        self.allotment_summary_record.set(f"Showing {start_display}-{end} of {total}")
        self.allotment_summary_page.set(f"Page {self._current_page + 1} of {total_pages}")

        self.allotment_prev.config(state="normal" if self._current_page > 0 else "disabled")
        self.allotment_next.config(state="normal" if self._current_page < total_pages - 1 else "disabled")

    def on_filter_change(self, *args):
        if self.filter_after_id is not None:
            self.after_cancel(self.filter_after_id)
        self.filter_after_id = self.after(300, self.load_data)
        
    def apply_select_date(self):
        self.load_data()

    def get_available_years(self):
        records = self.manager.fetch_all_records()
        years = set()
        for rec in records:
            date_val = rec[1]
            if isinstance(date_val, datetime):
                years.add(date_val.year)
            else:
                try:
                    # if date_val is string, parse it (adjust format if needed)
                    dt = datetime.strptime(str(date_val), "%Y-%m-%d")
                    years.add(dt.year)
                except Exception:
                    pass
        return sorted(years)

    def get_available_allotment_classes(self):
        records = self.manager.fetch_all_records()
        allot_classes = set()
        for rec in records:
            allot_class = rec[3]  # assuming allot_class is 4th field in your record tuple
            if allot_class:
                allot_classes.add(allot_class)
        return sorted(allot_classes)

    def get_available_funding_sources(self):
        records = self.manager.fetch_all_records()
        fund_sources = set()
        for rec in records:
            fund_source = rec[4]  # assuming fund_source is 5th field
            if fund_source:
                fund_sources.add(fund_source)
        return sorted(fund_sources)


    # def load_data(self):
    #     try:
    #         filter_text = self.filter_var.get().lower()
    #         filter_year = self.year_var.get()
    #         filter_allot_class = self.allot_class_var.get().lower()
    #         filter_fund_source = self.fund_source_var.get().lower()
    #         filter_status = self.status_filter_var.get().lower()


    #         for row in self.tree.get_children():
    #             self.tree.delete(row)
    #         records = self.manager.fetch_all_records()

    #         total_amount = 0.0
    #         for rec in records:
    #             id_, date_val, ref_id, allot_class, fund_source, pap_mfo, uacs_code, uacs_desc, amount, status = rec

    #             # Extract year as string for filtering
    #             if isinstance(date_val, datetime):
    #                 record_year = str(date_val.year)
    #                 date_str = date_val.strftime("%Y-%m-%d")
    #             else:
    #                 date_str = str(date_val)
    #                 try:
    #                     dt = datetime.strptime(date_str, "%Y-%m-%d")
    #                     record_year = str(dt.year)
    #                 except Exception:
    #                     record_year = ""

    #             # Compose searchable text excluding allot_class and fund_source
    #             searchable_text = f"{ref_id} {pap_mfo} {uacs_code} {uacs_desc}".lower()

    #             # Check all filters:
    #             if (filter_text in searchable_text and
    #                 (filter_year == "" or filter_year == record_year) and
    #                 (filter_allot_class == "" or filter_allot_class == allot_class.lower()) and
    #                 (filter_fund_source == "" or filter_fund_source == fund_source.lower()) and
    #                 (filter_status == "" or filter_status == status.lower())):

    #                 amount_float = float(amount)  # Convert amount to float
    #                 amount_str = f"{amount_float:,.2f}"
    #                 self.tree.insert("", "end", values=(id_, date_str, ref_id, allot_class, fund_source,
    #                                                     pap_mfo, uacs_code, uacs_desc, amount_str, status))
    #                 total_amount += amount_float

    #         self.total_label.config(text=f"Total Amount: {total_amount:,.2f}")
    #     except Exception as ex:
    #         messagebox.showerror("Load Error", str(ex))


    def load_data(self):
        try:
            filter_text = self.filter_var.get().lower()
            filter_year = self.year_var.get()
            filter_allot_class = self.allot_class_var.get().lower()
            filter_fund_source = self.fund_source_var.get().lower()
            filter_status = self.status_filter_var.get().lower()
            filter_date_from = self.date_from_entry.get_date()
            filter_date_to = self.date_to_entry.get_date()

            records = self.manager.fetch_all_records()

            filtered_ids = []
            total_amount = 0.0
            for rec in records:
                id_, date_val, ref_id, allot_class, fund_source, pap_mfo, uacs_code, uacs_desc, amount, status = rec

                # Extract year as string for filtering
                if isinstance(date_val, datetime):
                    record_year = str(date_val.year)
                    date_obj = date_val.date()
                else:
                    date_str = str(date_val)
                    date_obj = date_val if hasattr(date_val, "year") else None
                    try:
                        dt = datetime.strptime(date_str, "%Y-%m-%d")
                        record_year = str(dt.year)
                        date_obj = dt.date()
                    except Exception:
                        record_year = ""

                # Compose searchable text excluding allot_class and fund_source
                searchable_text = f"{ref_id} {pap_mfo} {uacs_code} {uacs_desc}".lower()

                # Check all filters:
                if (filter_text in searchable_text and
                    (filter_year == "" or filter_year == record_year) and
                    (filter_allot_class == "" or filter_allot_class == allot_class.lower()) and
                    (filter_fund_source == "" or filter_fund_source == fund_source.lower()) and
                    (filter_status == "" or filter_status == status.lower()) and
                    (date_obj is None or (filter_date_from <= date_obj <= filter_date_to))):

                    filtered_ids.append(id_)
                    total_amount += float(amount)

            self._filtered_ids = filtered_ids
            self._current_page = 0
            self._render_current_page()

            self.total_label.config(text=f"Total Amount: {total_amount:,.2f}")
        except Exception as ex:
            messagebox.showerror("Load Error", str(ex))

    def open_add_popup(self):
        AddEditPopup(self.parent, self.manager, callback=self.load_data)

    def on_double_click(self, event):
        item_id = self.tree.focus()
        if not item_id:
            return
        values = self.tree.item(item_id, "values")
        if not values:
            return
        # Convert amount back to float by removing commas
        values_list = list(values)
        # Parse date string back to date object for popup usage
        try:
            date_obj = datetime.strptime(values_list[1], "%Y-%m-%d").date()
        except Exception:
            date_obj = values_list[1]
        amount_float = float(values_list[8].replace(",", ""))
        record = (
            int(values_list[0]),  # ID
            date_obj,
            values_list[2],  # Reference ID
            values_list[3],  # Allotment Class
            values_list[4],  # Funding Source
            values_list[5],  # PAP/MFO
            values_list[6],  # UACS Code
            values_list[7],  # UACS Description
            amount_float,
            values_list[9]   # ✅ Status
        )
        AddEditPopup(self.parent, self.manager, record=record, callback=self.load_data)

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("No selection", "Please select record(s) to delete.")
            return
        confirm = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete {len(selected)} record(s)?")
        if not confirm:
            return
        
        #original code
        # try:
        #     for item in selected:
        #         record_id = int(self.tree.item(item, "values")[0])
        #         self.manager.delete_record(record_id)
        #     self.load_data()
        # except Exception as ex:
        #     messagebox.showerror("Delete Error", str(ex))
        #original code end
        
        try:
            for item in selected:
                record_id = int(self.tree.item(item, "values")[0])

                deleted_allotment_details = ""
                try:
                    snapshot_cursor = self.manager.conn.cursor()
                    snapshot_cursor.execute("""
                        SELECT [Date], [Reference ID], [Allotment Class], [Funding Source],
                               [PAP/MFO], [UACS Code], [UACS Description], [Amount], [Status]
                        FROM BudgetAllotments WHERE ID = ?
                    """, (record_id,))
                    snapshot_row = snapshot_cursor.fetchone()
                    snapshot_cursor.close()
                    if snapshot_row is not None:
                        snapshot_date_value = snapshot_row[0]
                        if hasattr(snapshot_date_value, "strftime"):
                            snapshot_date_text = snapshot_date_value.strftime("%Y-%m-%d")
                        else:
                            snapshot_date_text = str(snapshot_date_value or "")
                        deleted_allotment_details = (
                            f"Date: '{snapshot_date_text}'; "
                            f"Reference ID: '{snapshot_row[1] or ''}'; "
                            f"Allotment Class: '{snapshot_row[2] or ''}'; "
                            f"Funding Source: '{snapshot_row[3] or ''}'; "
                            f"PAP/MFO: '{snapshot_row[4] or ''}'; "
                            f"UACS Code: '{snapshot_row[5] or ''}'; "
                            f"UACS Description: '{snapshot_row[6] or ''}'; "
                            f"Amount: '{float(snapshot_row[7] or 0):.2f}'; "
                            f"Status: '{snapshot_row[8] or ''}'"
                        )
                except Exception as snapshot_error:
                    print("AUDIT SNAPSHOT ERROR:", snapshot_error)

                self.manager.delete_record(record_id)

                try:
                    log_audit_event(
                        self.manager.conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "DELETE",
                        "Budget Module - BFAR Reporting - Allotment Section",
                        record_id=str(record_id),
                        details=deleted_allotment_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)
            self.load_data()
        except Exception as ex:
            messagebox.showerror("Delete Error", str(ex))


    def import_csv(self):
        file_path = filedialog.askopenfilename(
            title="Select CSV File to Import",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        if not file_path:
            return
        try:
            with open(file_path, newline="", encoding="utf-8") as csvfile:
                reader = csv.DictReader(csvfile)
                count = 0
                #for audit trail
                imported_ids = []
                #end audit trail
                for row in reader:
                    date_str = row.get("Date", "").strip()
                    if not date_str:
                        continue  # skip empty rows

                    try:
                        date_val = parse_date(date_str)
                    except ValueError as ve:
                        print(f"Skipping row due to date parse error: {ve}")
                        continue

                    reference_id = row.get("Reference ID", "").strip()
                    allotment_class = row.get("Allotment Class", "").strip()
                    funding_source = row.get("Funding Source", "").strip()
                    pap_mfo = row.get("PAP/MFO", "").strip()
                    uacs_code = row.get("UACS Code", "").strip()
                    uacs_desc = row.get("UACS Description", "").strip()
                    amount_str = row.get("Amount", "").replace(",", "").strip()
                    if not amount_str:
                        continue
                    amount = float(amount_str)

                    # ✅ NEW: get Status, default to "Original"
                    status = row.get("Status", "Original").strip()
                    if not status:
                        status = "Original"

                    #original code
                    # self.manager.insert_record(
                    #     date_val, reference_id, allotment_class,
                    #     funding_source, pap_mfo, uacs_code,
                    #     uacs_desc, amount, status
                    # )
                    # count += 1
                    #original code end
                    
                    #audit trail 
                    new_record_id = self.manager.insert_record(
                        date_val, reference_id, allotment_class,
                        funding_source, pap_mfo, uacs_code,
                        uacs_desc, amount, status
                    )
                    imported_ids.append(new_record_id)
                    count += 1
                    #audit trail end

            #original code
            # messagebox.showinfo("Import Successful", f"Imported {count} records successfully.")
            # self.load_data()
            #original code end
            
            #audit trail
            if count > 0:
                import_details = (
                    f"File: '{os.path.basename(file_path)}'; "
                    f"Records imported: {count}; "
                    f"ID range: {min(imported_ids)} to {max(imported_ids)}"
                )
                try:
                    log_audit_event(
                        self.manager.conn,
                        session.user_data["id"],
                        session.user_data["name"],
                        "IMPORT",
                        "BFAR Reporting - Budget Allotment Table",
                        record_id=None,
                        details=import_details
                    )
                except Exception as audit_error:
                    print("AUDIT LOG ERROR:", audit_error)

            messagebox.showinfo("Import Successful", f"Imported {count} records successfully.")
            self.load_data()
            #audit trail end
        except Exception as ex:
            messagebox.showerror("Import Error", str(ex))

    def export_csv(self):
        file_path = filedialog.asksaveasfilename(
            title="Save CSV File",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        if not file_path:
            return
        try:
            with open(file_path, mode="w", newline="", encoding="utf-8") as csvfile:
                fieldnames = ["ID", "Date", "Reference ID", "Allotment Class", "Funding Source",
                              "PAP/MFO", "UACS Code", "UACS Description", "Amount", "Status"]
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                for row_id in self.tree.get_children():
                    values = self.tree.item(row_id, "values")
                    writer.writerow({
                        "ID": values[0],
                        "Date": values[1],
                        "Reference ID": values[2],
                        "Allotment Class": values[3],
                        "Funding Source": values[4],
                        "PAP/MFO": values[5],
                        "UACS Code": values[6],
                        "UACS Description": values[7],
                        "Amount": values[8],
                        "Status": values[9]
                    })
            #original code
            messagebox.showinfo("Export Successful", f"Exported data to {file_path}.")
            #original code end
            
            
            #audit trail
            export_details = (
                f"File: '{os.path.basename(file_path)}'; "
                f"Records exported: {len(self.tree.get_children())}"
            )
            try:
                log_audit_event(
                    self.manager.conn,
                    session.user_data["id"],
                    session.user_data["name"],
                    "EXPORT",
                    "BFAR Reporting - Budget Allotment Table",
                    record_id=None,
                    details=export_details
                )
            except Exception as audit_error:
                print("AUDIT LOG ERROR:", audit_error)

            messagebox.showinfo("Export Successful", f"Exported data to {file_path}.")
            #audit trail end
            
        except Exception as ex:
            messagebox.showerror("Export Error", str(ex))

def main():
    root = tk.Tk()
    root.title("Budget Allotment Manager")
    root.geometry("1000x600")
    app = BudgetAllotmentApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
