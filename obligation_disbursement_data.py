import customtkinter as ctk
from tkinter import ttk, filedialog, messagebox
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

DISBURSEMENT_COLUMNS = [
    ("dv_no", "DV No.", 150, "text"),
    ("date_created", "Date", 110, "date"),
    ("particulars", "Particulars", 300, "text"),
    ("amount", "Amount", 150, "money"),
    ("remarks", "Remarks", 320, "text"),
]

DISBURSEMENT_PAGE_SIZE = 6


def format_disbursement_value(raw_value, column_kind):
    if column_kind == "money":
        return f"₱{float(raw_value or 0):,.2f}"
    if column_kind == "date":
        if raw_value is None:
            return "N/A"
        if hasattr(raw_value, "strftime"):
            return raw_value.strftime("%Y-%m-%d")
        return str(raw_value)
    if raw_value is None or raw_value == "":
        return "N/A"
    return str(raw_value)


def get_obligation_disbursements(app, obligation_id):
    select_columns = []
    for db_column, header_text, column_width, column_kind in DISBURSEMENT_COLUMNS:
        select_columns.append(f"disbursements.{db_column}")

    query = f"""
        SELECT {", ".join(select_columns)}
        FROM dbo.disbursements
        WHERE disbursements.obligation_id = ?
        ORDER BY disbursements.date_created DESC, disbursements.id DESC
    """

    cursor = app.db_connection.cursor()
    try:
        cursor.execute(query, [obligation_id])
        return cursor.fetchall()
    except Exception as error:
        print("obligation disbursements error", error)
        return []
    finally:
        cursor.close()
        

def get_disbursement_summary(app, obligation_id):
    cursor = app.db_connection.cursor()
    try:
        cursor.execute(
            "SELECT COUNT(*), ISNULL(SUM(disbursements.amount), 0) FROM dbo.disbursements WHERE disbursements.obligation_id = ?",
            [obligation_id],
        )
        summary_row = cursor.fetchone()
        total_record_count = int(summary_row[0] or 0)
        total_disbursed_amount = float(summary_row[1] or 0)
        return total_record_count, total_disbursed_amount
    except Exception as error:
        print("disbursement summary error", error)
        return 0, 0.0
    finally:
        cursor.close()


def get_disbursements_page(app, obligation_id, search_text, page_number, page_size):
    select_columns = []
    for db_column, header_text, column_width, column_kind in DISBURSEMENT_COLUMNS:
        select_columns.append(f"disbursements.{db_column}")

    from_clause = "FROM dbo.disbursements"
    where_clause = " WHERE disbursements.obligation_id = ?"
    query_parameters = [obligation_id]

    if search_text:
        like_text = f"%{search_text}%"
        like_text_without_commas = f"%{search_text.replace(',', '')}%"
        where_clause += """ AND (
            disbursements.dv_no LIKE ?
            OR CONVERT(VARCHAR(10), disbursements.date_created, 23) LIKE ?
            OR disbursements.particulars LIKE ?
            OR CAST(disbursements.amount AS VARCHAR(50)) LIKE ?
            OR disbursements.remarks LIKE ?
        )"""
        query_parameters.extend([like_text, like_text, like_text, like_text_without_commas, like_text])

    cursor = app.db_connection.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*) {from_clause} {where_clause}", query_parameters)
        total_count = int(cursor.fetchone()[0] or 0)

        total_pages = (total_count + page_size - 1) // page_size
        if total_pages < 1:
            total_pages = 1

        if page_number > total_pages - 1:
            page_number = total_pages - 1
        if page_number < 0:
            page_number = 0
        offset_rows = page_number * page_size

        page_query = f"""
            SELECT {", ".join(select_columns)}
            {from_clause} {where_clause}
            ORDER BY disbursements.date_created DESC, disbursements.id DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
        """
        cursor.execute(page_query, query_parameters + [offset_rows, page_size])
        return cursor.fetchall(), total_count, page_number, total_pages
    except Exception as error:
        print("disbursements page error", error)
        return [], 0, 0, 1
    finally:
        cursor.close()

        
def get_disbursements_by_obligation(app, obligation_ids):
    disbursements_by_obligation = {}
    if not obligation_ids:
        return disbursements_by_obligation

    select_columns = []
    for db_column, header_text, column_width, column_kind in DISBURSEMENT_COLUMNS:
        select_columns.append(f"disbursements.{db_column}")
    select_columns.append("disbursements.obligation_id")

    chunk_size = 1000
    cursor = app.db_connection.cursor()
    try:
        for start_index in range(0, len(obligation_ids), chunk_size):
            id_chunk = obligation_ids[start_index:start_index + chunk_size]
            placeholders = ", ".join(["?"] * len(id_chunk))
            query = f"""
                SELECT {", ".join(select_columns)}
                FROM dbo.disbursements
                WHERE disbursements.obligation_id IN ({placeholders})
                ORDER BY disbursements.date_created ASC, disbursements.id ASC
            """
            cursor.execute(query, id_chunk)
            for database_row in cursor.fetchall():
                obligation_id = database_row[len(DISBURSEMENT_COLUMNS)]
                if obligation_id not in disbursements_by_obligation:
                    disbursements_by_obligation[obligation_id] = []
                disbursements_by_obligation[obligation_id].append(database_row)
        return disbursements_by_obligation
    except Exception as error:
        print("disbursements by obligation error", error)
        return {}
    finally:
        cursor.close()


def export_disbursements_to_excel(parent_window, ors_burs_no, total_disbursed, database_rows):
    if not database_rows:
        messagebox.showinfo("Export", "There are no disbursements to export.", parent=parent_window)
        return

    invalid_filename_characters = '\\/:*?"<>|'
    safe_file_name = str(ors_burs_no)
    for invalid_character in invalid_filename_characters:
        safe_file_name = safe_file_name.replace(invalid_character, "-")

    save_path = filedialog.asksaveasfilename(
        parent=parent_window,
        defaultextension=".xlsx",
        filetypes=[("Excel files", "*.xlsx")],
        initialfile=f"Disbursements - {safe_file_name}",
        title="Save Disbursements Report",
    )
    if not save_path:
        return

    try:
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Disbursements"

        thin_side = Side(style="thin", color="B0B0B0")
        cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        header_fill = PatternFill("solid", fgColor="DCE6F5")
        total_fill = PatternFill("solid", fgColor="DCE6F5")

        last_column_number = len(DISBURSEMENT_COLUMNS)

        # Title rows
        worksheet.cell(row=1, column=1, value=f"Disbursements - {ors_burs_no}").font = Font(size=14, bold=True)
        worksheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_column_number)

        worksheet.cell(row=2, column=1, value=f"Total Disbursed: ₱{total_disbursed:,.2f}").font = Font(size=10, bold=True)
        worksheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_column_number)
        

        # Column headers
        header_row_number = 4
        for column_number, (db_column, header_text, column_width, column_kind) in enumerate(DISBURSEMENT_COLUMNS, start=1):
            header_cell = worksheet.cell(row=header_row_number, column=column_number, value=header_text)
            header_cell.font = Font(size=10, bold=True)
            header_cell.fill = header_fill
            header_cell.border = cell_border
            if column_kind == "money":
                header_cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                header_cell.alignment = Alignment(horizontal="left", vertical="center")
            worksheet.column_dimensions[get_column_letter(column_number)].width = max(column_width // 7, 12)

        # Data rows
        total_amount = 0.0
        current_row_number = header_row_number + 1
        for database_row in database_rows:
            for column_number, (db_column, header_text, column_width, column_kind) in enumerate(DISBURSEMENT_COLUMNS, start=1):
                raw_value = database_row[column_number - 1]

                if column_kind == "money":
                    cell_value = float(raw_value or 0)
                    total_amount += cell_value
                elif column_kind == "date":
                    if hasattr(raw_value, "strftime"):
                        cell_value = raw_value
                    else:
                        cell_value = raw_value or "N/A"
                else:
                    if raw_value in (None, ""):
                        cell_value = "N/A"
                    else:
                        cell_value = raw_value

                data_cell = worksheet.cell(row=current_row_number, column=column_number, value=cell_value)
                data_cell.font = Font(size=10)
                data_cell.border = cell_border

                if column_kind == "money":
                    data_cell.alignment = Alignment(horizontal="right", vertical="top")
                    data_cell.number_format = '"₱"#,##0.00'
                else:
                    data_cell.alignment = Alignment(
                        horizontal="left", vertical="top", wrap_text=(column_kind == "text")
                    )
                    if column_kind == "date" and hasattr(cell_value, "strftime"):
                        data_cell.number_format = "yyyy-mm-dd"
            current_row_number += 1

        # Total row
        total_label_cell = worksheet.cell(row=current_row_number, column=1, value="TOTAL DISBURSED")
        total_label_cell.font = Font(size=10, bold=True)
        worksheet.merge_cells(start_row=current_row_number, start_column=1, end_row=current_row_number, end_column=last_column_number - 1)

        for column_number in range(1, last_column_number + 1):
            total_row_cell = worksheet.cell(row=current_row_number, column=column_number)
            total_row_cell.fill = total_fill
            total_row_cell.border = cell_border

        total_amount_cell = worksheet.cell(row=current_row_number, column=last_column_number, value=total_amount)
        total_amount_cell.font = Font(size=10, bold=True)
        total_amount_cell.alignment = Alignment(horizontal="right")
        total_amount_cell.number_format = '"₱"#,##0.00'

        worksheet.freeze_panes = worksheet.cell(row=header_row_number + 1, column=1)

        workbook.save(save_path)
        messagebox.showinfo("Success", f"Disbursements report saved to:\n{save_path}", parent=parent_window)

    except Exception as error:
        messagebox.showerror("Excel Generation Error", str(error), parent=parent_window)


def show_obligation_disbursements_popup(app, parent_window, obligation_id, ors_burs_no):
    existing_popup = getattr(app, "disbursements_popup", None)
    if existing_popup is not None and existing_popup.winfo_exists():
        if getattr(app, "disbursements_popup_obligation_id", None) == obligation_id:
            existing_popup.deiconify()
            existing_popup.lift()
            existing_popup.focus_force()
            return
        existing_popup.destroy()

    total_record_count, total_disbursed = get_disbursement_summary(app, obligation_id)

    total_columns_width = 0
    for db_column, header_text, column_width, column_kind in DISBURSEMENT_COLUMNS:
        total_columns_width += column_width
    popup_width = max(total_columns_width + 80, 600)
    popup_height = 500
    popup_window = ctk.CTkToplevel(app)
    app.disbursements_popup = popup_window
    app.disbursements_popup_obligation_id = obligation_id

    popup_window.after(100, lambda: popup_window.iconbitmap(default=""))
    popup_window.title("Disbursements")

    parent_window.update_idletasks()
    popup_x = parent_window.winfo_x() + (parent_window.winfo_width() - popup_width) // 2
    popup_y = parent_window.winfo_y() + (parent_window.winfo_height() - popup_height) // 2
    popup_window.geometry(f"{popup_width}x{popup_height}+{max(popup_x, 0)}+{max(popup_y, 0)}")

    popup_window.configure(fg_color="white")
    popup_window.transient(parent_window)
    popup_window.after(150, popup_window.focus)

    header_area = ctk.CTkFrame(popup_window, fg_color="transparent")
    header_area.pack(fill="x", padx=16, pady=(14, 8))

    header_text_area = ctk.CTkFrame(header_area, fg_color="transparent")
    header_text_area.pack(side="left", fill="x", expand=True)

    ctk.CTkLabel(header_text_area, text=f"Disbursements - {ors_burs_no}", font=ctk.CTkFont(family="Calibri", size=16, weight="bold"), text_color="#2c3e50", wraplength=popup_width - 220, justify="left", anchor="w").pack(fill="x")
    ctk.CTkLabel(header_text_area, text=f"Total Disbursed: ₱{total_disbursed:,.2f}", font=ctk.CTkFont(family="Calibri", size=13, weight="bold"), text_color="#2c3e50", anchor="w").pack(fill="x")
    disbursement_search_entry = ctk.CTkEntry(header_text_area, placeholder_text="Search DV no, Date, Particulars, Amount and Remarks....", text_color="black", font=("Calibri", 13, "bold"), height=30)
    disbursement_search_entry.pack(fill="x", padx=8, pady=(0, 4))


    if total_record_count == 0:
            ctk.CTkLabel(popup_window, text="No Disbursements Found", text_color="black").pack(anchor="w", padx=16)

    table_style = ttk.Style()
    table_style.configure("Disbursements.Treeview", font=("Calibri", 13), rowheight=35)
    table_style.configure("Disbursements.Treeview.Heading", font=("Calibri", 13, "bold"))

    disbursement_page_state = {"page_number": 0, "total_pages": 1}
    disbursement_search_timer = {"after_id": None}

    disbursement_pagination_area = ctk.CTkFrame(popup_window, fg_color="transparent")
    disbursement_pagination_area.pack(side="bottom", fill="x", padx=8, pady=(0, 8))

    disbursement_record_label = ctk.CTkLabel(disbursement_pagination_area, text="Showing 0-0 of 0", font=("Calibri", 12, "bold"), text_color="#2c3e50")
    disbursement_record_label.pack(side="left")

    ctk.CTkButton(disbursement_pagination_area, text="Next ▶", command=lambda: go_to_next_disbursement_page(), fg_color="#1D9E75", hover_color="#17805e", text_color="white", font=("Segoe UI", 12, "bold"), corner_radius=5, width=90, height=26).pack(side="right")
    ctk.CTkButton(disbursement_pagination_area, text="◀ Previous", command=lambda: go_to_previous_disbursement_page(), fg_color="#1D9E75", hover_color="#17805e", text_color="white", font=("Segoe UI", 12, "bold"), corner_radius=5, width=90, height=26).pack(side="right", padx=(0, 6))

    table_frame = ctk.CTkFrame(popup_window, fg_color="transparent")
    table_frame.pack(fill="both", expand=True, padx=8, pady=(0, 4))

    column_ids = []
    for db_column, header_text, column_width, column_kind in DISBURSEMENT_COLUMNS:
        column_ids.append(db_column)

    disbursements_table = ttk.Treeview(table_frame, columns=column_ids, show="headings", style="Disbursements.Treeview")
    vertical_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=disbursements_table.yview)
    horizontal_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=disbursements_table.xview)
    disbursements_table.configure(yscrollcommand=vertical_scrollbar.set, xscrollcommand=horizontal_scrollbar.set)

    vertical_scrollbar.pack(side="right", fill="y")
    horizontal_scrollbar.pack(side="bottom", fill="x")
    disbursements_table.pack(side="left", fill="both", expand=True)

    for db_column, header_text, column_width, column_kind in DISBURSEMENT_COLUMNS:
        column_anchor = "w"
        if column_kind == "money":
            column_anchor = "e"
        disbursements_table.heading(db_column, text=header_text, anchor="center")
        column_stretch = False
        if db_column == "remarks":
            column_stretch = True
        disbursements_table.column(db_column, width=column_width, anchor=column_anchor, stretch=column_stretch)
        
    
    def load_disbursements_page(reset_to_first_page=False):
        if reset_to_first_page:
            disbursement_page_state["page_number"] = 0

        page_rows, total_count, current_page_number, total_pages = get_disbursements_page(
            app, obligation_id,
            disbursement_search_entry.get().strip(),
            disbursement_page_state["page_number"], DISBURSEMENT_PAGE_SIZE,
        )
        disbursement_page_state["page_number"] = current_page_number
        disbursement_page_state["total_pages"] = total_pages

        for existing_item_id in disbursements_table.get_children():
            disbursements_table.delete(existing_item_id)

        for page_row in page_rows:
            display_values = []
            for column_index, (db_column, header_text, column_width, column_kind) in enumerate(DISBURSEMENT_COLUMNS):
                display_values.append(format_disbursement_value(page_row[column_index], column_kind))
            disbursements_table.insert("", "end", values=display_values)

        first_record_number = 0
        if total_count > 0:
            first_record_number = current_page_number * DISBURSEMENT_PAGE_SIZE + 1
        last_record_number = current_page_number * DISBURSEMENT_PAGE_SIZE + len(page_rows)
        disbursement_record_label.configure(text=f"Showing {first_record_number}-{last_record_number} of {total_count}   |   Page {current_page_number + 1} of {total_pages}")

    def go_to_previous_disbursement_page():
        if disbursement_page_state["page_number"] > 0:
            disbursement_page_state["page_number"] -= 1
            load_disbursements_page()

    def go_to_next_disbursement_page():
        if disbursement_page_state["page_number"] < disbursement_page_state["total_pages"] - 1:
            disbursement_page_state["page_number"] += 1
            load_disbursements_page()

    def on_disbursement_search_key_release(event=None):
        if disbursement_search_timer["after_id"] is not None:
            popup_window.after_cancel(disbursement_search_timer["after_id"])
        disbursement_search_timer["after_id"] = popup_window.after(300, lambda: load_disbursements_page(True))

    disbursement_search_entry.bind("<KeyRelease>", on_disbursement_search_key_release)

    load_disbursements_page()