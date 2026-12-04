import os
import customtkinter as ctk
from datetime import datetime
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, filedialog, messagebox
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from obligation_disbursement_data import show_obligation_disbursements_popup, get_disbursements_by_obligation, DISBURSEMENT_COLUMNS

OBLIGATION_COLUMNS = [
    ("en_no", "EN No.", 100, "text"),
    ("ors_burs_no", "ORS/BURS No.", 230, "text"),
    ("date_created", "Date Created", 100, "date"),
    ("payee", "Payee", 250, "text"),    
    ("particulars", "Particulars", 480, "text"),
    ("amount", "Remaining Amount", 140, "money"),
]

ACTION_COLUMN_WIDTH = 180
TOTAL_COLUMN = "amount"
OBLIGATION_PAGE_SIZE = 5
EARMARK_PAGE_SIZE = 4


EARMARK_COLUMNS = [
    ("date_created", "Date", 110, "date"),
    ("earmark_no", "Earmark No.", 150, "text"),
    ("requisitionist", "Requisitionist", 290, "text"),
    ("particulars", "Particulars", 600, "text"),
    ("amount", "Amount", 150, "money"),
    ("status", "Status", 190, "text"),
]
open_obligations_popup = None


def format_obligation_value(raw_value, column_kind):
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


def get_division_display_name(division_office):
    if not division_office or division_office in ("All", "N/A"):
        return ""
    if " - " in division_office:
        return division_office.split(" - ", 1)[1]
    return division_office

def get_divisions_for_allotment(app, project_name, uacs_code):
    current_year = datetime.now().year
    year_start_date = datetime(current_year, 1, 1)
    next_year_start_date = datetime(current_year + 1, 1, 1)

    query = """
        SELECT DISTINCT allotments.division_office
        FROM dbo.allotments
        WHERE allotments.date_created >= ? AND allotments.date_created < ?
    """
    query_parameters = [year_start_date, next_year_start_date]

    if project_name is None:
        pass
    elif project_name == "N/A":
        query += " AND (allotments.project_description IS NULL OR allotments.project_description = '')"
    else:
        query += " AND allotments.project_description = ?"
        query_parameters.append(project_name)

    if uacs_code is None:
        pass
    elif uacs_code == "N/A":
        query += " AND (allotments.uacs_code IS NULL OR allotments.uacs_code = '')"
    else:
        query += " AND allotments.uacs_code = ?"
        query_parameters.append(uacs_code)

    cursor = app.db_connection.cursor()
    try:
        cursor.execute(query, query_parameters)
        division_names = []
        for database_row in cursor.fetchall():
            division_display_name = get_division_display_name(database_row[0])
            if division_display_name:
                division_names.append(division_display_name)
        return sorted(division_names)
    except Exception as error:
        print("divisions lookup error", error)
        return []
    finally:
        cursor.close()
        
def get_total_allotment(app, project_name, uacs_code, division_office=None):
    try:
        current_year = datetime.now().year
        year_start_date = datetime(current_year, 1, 1)
        next_year_start_date = datetime(current_year + 1, 1, 1)

        query = """
            SELECT ISNULL(SUM(allotments.allotment_amount), 0)
            FROM dbo.allotments
            WHERE allotments.date_created >= ? AND allotments.date_created < ?
        """
        query_parameters = [year_start_date, next_year_start_date]

        if division_office == "N/A":
            query += " AND (allotments.division_office IS NULL OR allotments.division_office = '')"
        elif division_office and division_office != "All":
            query += " AND allotments.division_office = ?"
            query_parameters.append(division_office)

        if project_name is None:
            pass
        elif project_name == "N/A":
            query += " AND (allotments.project_description IS NULL OR allotments.project_description = '')"
        else:
            query += " AND allotments.project_description = ?"
            query_parameters.append(project_name)

        if uacs_code is None:
            pass
        elif uacs_code == "N/A":
            query += " AND (allotments.uacs_code IS NULL OR allotments.uacs_code = '')"
        else:
            query += " AND allotments.uacs_code = ?"
            query_parameters.append(uacs_code)

        cursor = app.db_connection.cursor()
        try:
            cursor.execute(query, query_parameters)
            return float(cursor.fetchone()[0] or 0)
        finally:
            cursor.close()

    except Exception as error:
        print("total allotment error", error)
        return 0.0
def get_allotment_records(app, project_name, uacs_code, division_office=None):
    try:
        current_year = datetime.now().year
        year_start_date = datetime(current_year, 1, 1)
        next_year_start_date = datetime(current_year + 1, 1, 1)

        query = """
            SELECT allotments.date_created, allotments.division_office, allotments.project_description, allotments.uacs_code, allotments.allotment_amount, allotments.id
            FROM dbo.allotments
            WHERE allotments.date_created >= ? AND allotments.date_created < ?
        """
        query_parameters = [year_start_date, next_year_start_date]

        if division_office == "N/A":
            query += " AND (allotments.division_office IS NULL OR allotments.division_office = '')"
        elif division_office and division_office != "All":
            query += " AND allotments.division_office = ?"
            query_parameters.append(division_office)

        if project_name is None:
            pass
        elif project_name == "N/A":
            query += " AND (allotments.project_description IS NULL OR allotments.project_description = '')"
        else:
            query += " AND allotments.project_description = ?"
            query_parameters.append(project_name)

        if uacs_code is None:
            pass
        elif uacs_code == "N/A":
            query += " AND (allotments.uacs_code IS NULL OR allotments.uacs_code = '')"
        else:
            query += " AND allotments.uacs_code = ?"
            query_parameters.append(uacs_code)

        query += " ORDER BY allotments.date_created ASC"

        cursor = app.db_connection.cursor()
        try:
            cursor.execute(query, query_parameters)
            return cursor.fetchall()
        finally:
            cursor.close()

    except Exception as error:
        print("allotment records error", error)
        return []


def get_allotment_obligations(app, project_name, uacs_code, division_office=None):
    try:
        current_year = datetime.now().year
        year_start_date = datetime(current_year, 1, 1)
        next_year_start_date = datetime(current_year + 1, 1, 1)

        select_columns = []
        for db_column, header_text, column_width, column_kind in OBLIGATION_COLUMNS:
            select_columns.append(f"obligations.{db_column}")
        select_columns.append("obligations.id")
        select_columns.append("obligations.allotment_id")

        query = f"""
            SELECT {", ".join(select_columns)}
            FROM dbo.obligations
            JOIN dbo.allotments ON obligations.allotment_id = allotments.id
            WHERE allotments.date_created >= ? AND allotments.date_created < ?
        """
        query_parameters = [year_start_date, next_year_start_date]

        if division_office == "N/A":
            query += " AND (allotments.division_office IS NULL OR allotments.division_office = '')"
        elif division_office and division_office != "All":
            query += " AND allotments.division_office = ?"
            query_parameters.append(division_office)

        if project_name is None:
            pass
        elif project_name == "N/A":
            query += " AND (allotments.project_description IS NULL OR allotments.project_description = '')"
        else:
            query += " AND allotments.project_description = ?"
            query_parameters.append(project_name)

        if uacs_code is None:
            pass
        elif uacs_code == "N/A":
            query += " AND (allotments.uacs_code IS NULL OR allotments.uacs_code = '')"
        else:
            query += " AND allotments.uacs_code = ?"
            query_parameters.append(uacs_code)

        query += " ORDER BY obligations.date_created DESC"

        cursor = app.db_connection.cursor()
        try:
            cursor.execute(query, query_parameters)
            database_rows = cursor.fetchall()
        finally:
            cursor.close()

        return database_rows

    except Exception as error:
        print("allotment obligations error", error)
        return []
    
def get_total_disbursed(app, project_name, uacs_code, division_office=None):
    try:
        current_year = datetime.now().year
        year_start_date = datetime(current_year, 1, 1)
        next_year_start_date = datetime(current_year + 1, 1, 1)

        query = """
            SELECT ISNULL(SUM(disbursements.amount), 0)
            FROM dbo.disbursements
            JOIN dbo.obligations ON disbursements.obligation_id = obligations.id
            JOIN dbo.allotments ON obligations.allotment_id = allotments.id
            WHERE allotments.date_created >= ? AND allotments.date_created < ?
        """
        query_parameters = [year_start_date, next_year_start_date]

        if division_office == "N/A":
            query += " AND (allotments.division_office IS NULL OR allotments.division_office = '')"
        elif division_office and division_office != "All":
            query += " AND allotments.division_office = ?"
            query_parameters.append(division_office)

        if project_name is None:
            pass
        elif project_name == "N/A":
            query += " AND (allotments.project_description IS NULL OR allotments.project_description = '')"
        else:
            query += " AND allotments.project_description = ?"
            query_parameters.append(project_name)

        if uacs_code is None:
            pass
        elif uacs_code == "N/A":
            query += " AND (allotments.uacs_code IS NULL OR allotments.uacs_code = '')"
        else:
            query += " AND allotments.uacs_code = ?"
            query_parameters.append(uacs_code)

        cursor = app.db_connection.cursor()
        try:
            cursor.execute(query, query_parameters)
            return float(cursor.fetchone()[0] or 0)
        finally:
            cursor.close()

    except Exception as error:
        print("total disbursed error", error)
        return 0.0

    
def get_allotment_earmarks(app, allotment_ids):
    earmark_rows = []
    if not allotment_ids:
        return earmark_rows

    select_columns = []
    for db_column, header_text, column_width, column_kind in EARMARK_COLUMNS:
        select_columns.append(f"earmarks.{db_column}")
    select_columns.append("earmarks.id")
    select_columns.append("earmarks.allotment_id")

    chunk_size = 1000
    cursor = app.db_connection.cursor()
    try:
        for start_index in range(0, len(allotment_ids), chunk_size):
            id_chunk = allotment_ids[start_index:start_index + chunk_size]
            placeholders = ", ".join(["?"] * len(id_chunk))
            query = f"""
                SELECT {", ".join(select_columns)}
                FROM dbo.earmarks
                WHERE earmarks.allotment_id IN ({placeholders})
                ORDER BY earmarks.earmark_no DESC
            """
            cursor.execute(query, id_chunk)
            earmark_rows.extend(cursor.fetchall())
        return earmark_rows
    except Exception as error:
        print("allotment earmarks error", error)
        return []
    finally:
        cursor.close()
        
def get_earmarks_page(app, project_name, uacs_code, division_office, no_earmark_count, page_number, page_size):
    current_year = datetime.now().year
    year_start_date = datetime(current_year, 1, 1)
    next_year_start_date = datetime(current_year + 1, 1, 1)

    select_columns = []
    for db_column, header_text, column_width, column_kind in EARMARK_COLUMNS:
        select_columns.append(f"earmarks.{db_column}")
    select_columns.append("earmarks.id")
    select_columns.append("earmarks.allotment_id")

    from_clause = """
        FROM dbo.earmarks
        JOIN dbo.allotments ON earmarks.allotment_id = allotments.id
    """
    where_clause = " WHERE allotments.date_created >= ? AND allotments.date_created < ?"
    query_parameters = [year_start_date, next_year_start_date]

    if division_office == "N/A":
        where_clause += " AND (allotments.division_office IS NULL OR allotments.division_office = '')"
    elif division_office and division_office != "All":
        where_clause += " AND allotments.division_office = ?"
        query_parameters.append(division_office)

    if project_name is None:
        pass
    elif project_name == "N/A":
        where_clause += " AND (allotments.project_description IS NULL OR allotments.project_description = '')"
    else:
        where_clause += " AND allotments.project_description = ?"
        query_parameters.append(project_name)

    if uacs_code is None:
        pass
    elif uacs_code == "N/A":
        where_clause += " AND (allotments.uacs_code IS NULL OR allotments.uacs_code = '')"
    else:
        where_clause += " AND allotments.uacs_code = ?"
        query_parameters.append(uacs_code)

    cursor = app.db_connection.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*) {from_clause} {where_clause}", query_parameters)
        total_earmark_count = int(cursor.fetchone()[0] or 0)

        total_item_count = total_earmark_count
        if no_earmark_count > 0:
            total_item_count += 1

        total_pages = max(1, (total_item_count + page_size - 1) // page_size)
        if page_number > total_pages - 1:
            page_number = total_pages - 1
        if page_number < 0:
            page_number = 0
        offset_rows = page_number * page_size

        earmark_rows = []
        if offset_rows < total_earmark_count:
            page_query = f"""
                SELECT {", ".join(select_columns)}
                {from_clause} {where_clause}
                ORDER BY earmarks.earmark_no DESC, earmarks.id DESC
                OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """
            cursor.execute(page_query, query_parameters + [offset_rows, page_size])
            earmark_rows = cursor.fetchall()

        include_no_earmark_row = False
        if no_earmark_count > 0:
            if offset_rows + page_size > total_earmark_count:
                include_no_earmark_row = True

        return earmark_rows, include_no_earmark_row, total_item_count, page_number, total_pages
    except Exception as error:
        print("earmarks page error", error)
        return [], False, 0, 0, 1
    finally:
        cursor.close()

def get_obligations_page(app, project_name, uacs_code, division_office, selected_earmark_iid, earmark_allotment_id, earmark_no, search_text, page_number, page_size):
    current_year = datetime.now().year
    year_start_date = datetime(current_year, 1, 1)
    next_year_start_date = datetime(current_year + 1, 1, 1)

    remaining_amount_expression = "(ISNULL(obligations.amount, 0) - ISNULL(disbursement_totals.disbursed_total, 0))"

    select_columns = []
    for db_column, header_text, column_width, column_kind in OBLIGATION_COLUMNS:
        if db_column == TOTAL_COLUMN:
            select_columns.append(remaining_amount_expression)
        else:
            select_columns.append(f"obligations.{db_column}")
    select_columns.append("obligations.id")
    select_columns.append("obligations.allotment_id")

    from_clause = """
        FROM dbo.obligations
        JOIN dbo.allotments ON obligations.allotment_id = allotments.id
        LEFT JOIN (
            SELECT disbursements.obligation_id, SUM(disbursements.amount) AS disbursed_total
            FROM dbo.disbursements
            GROUP BY disbursements.obligation_id
        ) AS disbursement_totals ON disbursement_totals.obligation_id = obligations.id
    """
    where_clause = " WHERE allotments.date_created >= ? AND allotments.date_created < ?"
    query_parameters = [year_start_date, next_year_start_date]

    if division_office == "N/A":
        where_clause += " AND (allotments.division_office IS NULL OR allotments.division_office = '')"
    elif division_office and division_office != "All":
        where_clause += " AND allotments.division_office = ?"
        query_parameters.append(division_office)

    if project_name is None:
        pass
    elif project_name == "N/A":
        where_clause += " AND (allotments.project_description IS NULL OR allotments.project_description = '')"
    else:
        where_clause += " AND allotments.project_description = ?"
        query_parameters.append(project_name)

    if uacs_code is None:
        pass
    elif uacs_code == "N/A":
        where_clause += " AND (allotments.uacs_code IS NULL OR allotments.uacs_code = '')"
    else:
        where_clause += " AND allotments.uacs_code = ?"
        query_parameters.append(uacs_code)

    if selected_earmark_iid == "no_earmark":
        where_clause += """ AND NOT EXISTS (
            SELECT 1 FROM dbo.earmarks
            WHERE earmarks.allotment_id = obligations.allotment_id
            AND LTRIM(RTRIM(earmarks.earmark_no)) = LTRIM(RTRIM(obligations.en_no))
        )"""
    else:
        where_clause += " AND obligations.allotment_id = ? AND LTRIM(RTRIM(obligations.en_no)) = ?"
        query_parameters.append(earmark_allotment_id)
        query_parameters.append(earmark_no)

    if search_text:
        like_text = f"%{search_text}%"
        like_text_without_commas = f"%{search_text.replace(',', '')}%"
        where_clause += """ AND (
            obligations.en_no LIKE ?
            OR obligations.ors_burs_no LIKE ?
            OR obligations.payee LIKE ?
            OR obligations.particulars LIKE ?
            OR CONVERT(VARCHAR(10), obligations.date_created, 23) LIKE ?
            OR CAST(ISNULL(obligations.amount, 0) - ISNULL(disbursement_totals.disbursed_total, 0) AS VARCHAR(50)) LIKE ?
        )"""
        query_parameters.extend([like_text, like_text, like_text, like_text, like_text, like_text_without_commas])

    cursor = app.db_connection.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*), ISNULL(SUM({remaining_amount_expression}), 0) {from_clause} {where_clause}", query_parameters)
        count_row = cursor.fetchone()
        total_count = int(count_row[0] or 0)
        total_amount = float(count_row[1] or 0)

        total_pages = max(1, (total_count + page_size - 1) // page_size)
        if page_number > total_pages - 1:
            page_number = total_pages - 1
        if page_number < 0:
            page_number = 0
        offset_rows = page_number * page_size

        page_query = f"""
            SELECT {", ".join(select_columns)}
            {from_clause} {where_clause}
            ORDER BY obligations.date_created DESC, obligations.id DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
        """
        cursor.execute(page_query, query_parameters + [offset_rows, page_size])
        return cursor.fetchall(), total_count, total_amount, page_number, total_pages
    except Exception as error:
        print("obligations page error", error)
        return [], 0, 0.0, 0, 1
    finally:
        cursor.close()



def export_obligations_to_excel(app, parent_window, header_title, uacs_code, total_allotment, allotment_records, database_rows):
    if not allotment_records:
        messagebox.showinfo("Export", "There are no allotments to export.", parent=parent_window)
        return

    invalid_filename_characters = '\\/:*?"<>|'
    safe_file_name = header_title
    for invalid_character in invalid_filename_characters:
        safe_file_name = safe_file_name.replace(invalid_character, "-")

    save_path = filedialog.asksaveasfilename(
        parent=parent_window,
        defaultextension=".xlsx",
        filetypes=[("Excel files", "*.xlsx")],
        initialfile=f"Allotment Report - {safe_file_name}",
        title="Save Allotment Report",
    )
    if not save_path:
        return

    try:
        obligation_ids = []
        obligations_by_allotment = {}
        for database_row in database_rows:
            obligation_ids.append(database_row[len(OBLIGATION_COLUMNS)])
            row_allotment_id = database_row[len(OBLIGATION_COLUMNS) + 1]
            if row_allotment_id not in obligations_by_allotment:
                obligations_by_allotment[row_allotment_id] = []
            obligations_by_allotment[row_allotment_id].append(database_row)
        disbursements_by_obligation = get_disbursements_by_obligation(app, obligation_ids)

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Allotment Report"

        thin_side = Side(style="thin", color="B0B0B0")
        cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        allotment_fill = PatternFill("solid", fgColor="BDD7EE")
        header_fill = PatternFill("solid", fgColor="DCE6F5")
        total_fill = PatternFill("solid", fgColor="DCE6F5")
        disbursement_header_fill = PatternFill("solid", fgColor="F2F2F2")

        amount_column_number = 1
        for column_position, column_definition in enumerate(OBLIGATION_COLUMNS, start=1):
            if column_definition[0] == TOTAL_COLUMN:
                amount_column_number = column_position

        last_column_number = len(OBLIGATION_COLUMNS) + 1

        disbursement_excel_columns = {
            "dv_no": 2,
            "date_created": 3,
            "particulars": 5,
            "amount": amount_column_number,
            "remarks": last_column_number,
        }

        for column_number, (db_column, header_text, column_width, column_kind) in enumerate(OBLIGATION_COLUMNS, start=1):
            worksheet.column_dimensions[get_column_letter(column_number)].width = max(column_width // 7, 12)
        worksheet.column_dimensions[get_column_letter(last_column_number)].width = 30

        # Title rows
        worksheet.cell(row=1, column=1, value=header_title).font = Font(size=14, bold=True)
        worksheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_column_number)

        worksheet.cell(row=2, column=1, value=f"UACS: {uacs_code}").font = Font(size=10)
        worksheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_column_number)

        worksheet.cell(row=3, column=1, value=f"Total Allotment: ₱{total_allotment:,.2f}").font = Font(size=10, bold=True)
        worksheet.merge_cells(start_row=3, start_column=1, end_row=3, end_column=last_column_number)

        total_obligated = 0.0
        total_disbursed = 0.0
        current_row_number = 5

        for allotment_row in allotment_records:
            allotment_date = allotment_row[0]

            allotment_division = get_division_display_name(allotment_row[1])
            if not allotment_division:
                allotment_division = "N/A"

            allotment_project = allotment_row[2]
            if allotment_project in (None, ""):
                allotment_project = "N/A"

            allotment_uacs = allotment_row[3]
            if allotment_uacs in (None, ""):
                allotment_uacs = "N/A"

            allotment_amount = float(allotment_row[4] or 0)
            allotment_id = allotment_row[5]
            
            for column_number in range(1, last_column_number + 1):
                band_cell = worksheet.cell(row=current_row_number, column=column_number)
                band_cell.fill = allotment_fill
                band_cell.border = cell_border

            allotment_cells = [
                (1, "ALLOTMENT", "left"),
                (2, f"UACS: {allotment_uacs}", "left"),
                (3, allotment_date, "left"),
                (4, f"Division: {allotment_division}", "left"),
                (5, f"Project: {allotment_project}", "left"),
                (amount_column_number, allotment_amount, "right"),
            ]
            for column_number, cell_value, horizontal_alignment in allotment_cells:
                allotment_cell = worksheet.cell(row=current_row_number, column=column_number, value=cell_value)
                allotment_cell.font = Font(size=10, bold=True)
                allotment_cell.alignment = Alignment(horizontal=horizontal_alignment, vertical="top", wrap_text=True)
                if column_number == amount_column_number:
                    allotment_cell.number_format = '"₱"#,##0.00'
                elif hasattr(cell_value, "strftime"):
                    allotment_cell.number_format = "yyyy-mm-dd"
            current_row_number += 1

            allotment_obligations = obligations_by_allotment.get(allotment_id, [])
            if allotment_obligations:

                for column_number, (db_column, header_text, column_width, column_kind) in enumerate(OBLIGATION_COLUMNS, start=1):
                    header_cell = worksheet.cell(row=current_row_number, column=column_number, value=header_text)
                    header_cell.font = Font(size=10, bold=True)
                    header_cell.fill = header_fill
                    header_cell.border = cell_border
                    if column_kind == "money":
                        header_cell.alignment = Alignment(horizontal="right", vertical="center")
                    else:
                        header_cell.alignment = Alignment(horizontal="left", vertical="center")

                remarks_header_cell = worksheet.cell(row=current_row_number, column=last_column_number)
                remarks_header_cell.fill = header_fill
                remarks_header_cell.border = cell_border
                current_row_number += 1

                for database_row in allotment_obligations:

                    # Obligation row
                    for column_number, (db_column, header_text, column_width, column_kind) in enumerate(OBLIGATION_COLUMNS, start=1):
                        raw_value = database_row[column_number - 1]

                        if column_kind == "money":
                            cell_value = float(raw_value or 0)
                            total_obligated += cell_value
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
                        data_cell.font = Font(size=10, bold=True)
                        data_cell.border = cell_border
                        if column_kind == "money":
                            data_cell.alignment = Alignment(horizontal="right", vertical="top")
                            data_cell.number_format = '"₱"#,##0.00'
                        else:
                            data_cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=(column_kind == "text"))
                            if column_kind == "date" and hasattr(cell_value, "strftime"):
                                data_cell.number_format = "yyyy-mm-dd"
                    current_row_number += 1

                    obligation_id = database_row[len(OBLIGATION_COLUMNS)]
                    disbursement_rows = disbursements_by_obligation.get(obligation_id, [])
                    if disbursement_rows:

                        for db_column, header_text, column_width, column_kind in DISBURSEMENT_COLUMNS:
                            target_column_number = disbursement_excel_columns[db_column]
                            sub_header_cell = worksheet.cell(row=current_row_number, column=target_column_number, value=header_text)
                            sub_header_cell.font = Font(size=9, bold=True, italic=True)
                            sub_header_cell.fill = disbursement_header_fill
                            sub_header_cell.border = cell_border
                            if column_kind == "money":
                                sub_header_cell.alignment = Alignment(horizontal="right", vertical="center")
                            else:
                                sub_header_cell.alignment = Alignment(horizontal="left", vertical="center")
                        current_row_number += 1

                        for disbursement_row in disbursement_rows:
                            for column_index, (db_column, header_text, column_width, column_kind) in enumerate(DISBURSEMENT_COLUMNS):
                                raw_value = disbursement_row[column_index]

                                if column_kind == "money":
                                    cell_value = float(raw_value or 0)
                                    total_disbursed += cell_value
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

                                target_column_number = disbursement_excel_columns[db_column]
                                disbursement_cell = worksheet.cell(row=current_row_number, column=target_column_number, value=cell_value)
                                disbursement_cell.font = Font(size=10)
                                disbursement_cell.border = cell_border
                                if column_kind == "money":
                                    disbursement_cell.alignment = Alignment(horizontal="right", vertical="top")
                                    disbursement_cell.number_format = '"₱"#,##0.00'
                                else:
                                    disbursement_cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=(column_kind == "text"))
                                    if column_kind == "date" and hasattr(cell_value, "strftime"):
                                        disbursement_cell.number_format = "yyyy-mm-dd"
                            current_row_number += 1

            current_row_number += 1

        # Total rows
        total_rows = [
            ("TOTAL ALLOTMENT", total_allotment),
            ("TOTAL OBLIGATED", total_obligated),
            ("TOTAL DISBURSED", total_disbursed),
        ]
        for total_label, total_value in total_rows:
            total_label_cell = worksheet.cell(row=current_row_number, column=1, value=total_label)
            total_label_cell.font = Font(size=10, bold=True)
            worksheet.merge_cells(start_row=current_row_number, start_column=1, end_row=current_row_number, end_column=amount_column_number - 1)

            for column_number in range(1, last_column_number + 1):
                total_row_cell = worksheet.cell(row=current_row_number, column=column_number)
                total_row_cell.fill = total_fill
                total_row_cell.border = cell_border

            total_amount_cell = worksheet.cell(row=current_row_number, column=amount_column_number, value=total_value)
            total_amount_cell.font = Font(size=10, bold=True)
            total_amount_cell.alignment = Alignment(horizontal="right")
            total_amount_cell.number_format = '"₱"#,##0.00'
            current_row_number += 1

        workbook.save(save_path)
        messagebox.showinfo("Success", f"Report saved to:\n{save_path}", parent=parent_window)

    except Exception as error:
        messagebox.showerror("Excel Generation Error", str(error), parent=parent_window)

def ask_export_scope(parent_window, selected_label):
    chosen_scope = {"value": None}

    dialog = ctk.CTkToplevel(parent_window)
    dialog.after(100, lambda: dialog.iconbitmap(default=""))
    dialog.title("Export Options")
    dialog.configure(fg_color="white")
    dialog.transient(parent_window)
    dialog.resizable(False, False)

    dialog_width = 460
    dialog_height = 290
    parent_window.update_idletasks()
    dialog_x = parent_window.winfo_x() + (parent_window.winfo_width() - dialog_width) // 2
    dialog_y = parent_window.winfo_y() + (parent_window.winfo_height() - dialog_height) // 2
    dialog.geometry(f"{dialog_width}x{dialog_height}+{max(dialog_x, 0)}+{max(dialog_y, 0)}")

    scope_variable = ctk.StringVar(value="selected")

    ctk.CTkLabel(dialog, text="What do you want to export?", font=("Calibri", 16, "bold"), text_color="#040404", anchor="w").pack(fill="x", padx=20, pady=(18, 10))

    ctk.CTkRadioButton(dialog, text="Selected only", variable=scope_variable, value="selected", font=("Calibri", 14, "bold"), fg_color="#1D9E75", hover_color="#17805e").pack(anchor="w", padx=24, pady=(4, 0))
    ctk.CTkLabel(dialog, text=selected_label, font=("Calibri", 12, "bold"), text_color="#7f8c8d", wraplength=380, justify="left", anchor="w").pack(fill="x", padx=52, pady=(0, 10))

    ctk.CTkRadioButton(dialog, text="All", variable=scope_variable, value="all", font=("Calibri", 14, "bold"), fg_color="#1D9E75", hover_color="#17805e").pack(anchor="w", padx=24, pady=(4, 0))
    ctk.CTkLabel(dialog, text="Export all Allotment, Obligations, Disbursements", font=("Calibri", 12), text_color="#7f8c8d", wraplength=380, justify="left", anchor="w").pack(fill="x", padx=52, pady=(0, 10))

    def confirm_export():
        chosen_scope["value"] = scope_variable.get()
        dialog.destroy()

    def cancel_export():
        dialog.destroy()

    def grab_dialog_focus():
        if dialog.winfo_exists():
            dialog.grab_set()

    button_area = ctk.CTkFrame(dialog, fg_color="transparent")
    button_area.pack(side="bottom", fill="x", padx=20, pady=(0, 16))

    ctk.CTkButton(button_area, text="Export", command=confirm_export, fg_color="#1D9E75", hover_color="#17805e", text_color="white", font=("Segoe UI", 12, "bold"), corner_radius=5, width=100, height=28).pack(side="right")
    ctk.CTkButton(button_area, text="Cancel", command=cancel_export, fg_color="#bdc3c7", hover_color="#95a5a6", text_color="#2c3e50", font=("Segoe UI", 12, "bold"), corner_radius=5, width=100, height=28).pack(side="right", padx=(0, 8))

    dialog.protocol("WM_DELETE_WINDOW", cancel_export)
    dialog.after(150, grab_dialog_focus)
    parent_window.wait_window(dialog)
    return chosen_scope["value"]


def export_with_options(app, parent_window, header_title, uacs_code, total_allotment, allotment_records, database_rows):
    export_scope = ask_export_scope(parent_window, header_title)
    if export_scope is None:
        return

    if export_scope == "all":
        export_header_title = "All Allotments"
        export_uacs_code = "All"
        export_total_allotment = get_total_allotment(app, None, None, "All")
        export_allotment_records = get_allotment_records(app, None, None, "All")
        export_database_rows = get_allotment_obligations(app, None, None, "All")
    else:
        export_header_title = header_title
        export_uacs_code = uacs_code
        export_total_allotment = total_allotment
        export_allotment_records = allotment_records
        export_database_rows = database_rows

    export_obligations_to_excel(app, parent_window, export_header_title, export_uacs_code, export_total_allotment, export_allotment_records, export_database_rows)

def attach_cell_tooltip(tree_widget):
    tooltip_state = {"window": None, "cell": None}
    cell_font = tkfont.Font(font=("Calibri", 13))

    def hide_tooltip(event=None):
        if tooltip_state["window"] is not None:
            tooltip_state["window"].destroy()
            tooltip_state["window"] = None
        tooltip_state["cell"] = None

    def on_cell_hover(motion_event):
        hovered_row = tree_widget.identify_row(motion_event.y)
        hovered_column = tree_widget.identify_column(motion_event.x)
        if not hovered_row or not hovered_column:
            hide_tooltip()
            return

        hovered_cell = (hovered_row, hovered_column)
        if hovered_cell == tooltip_state["cell"]:
            return

        hide_tooltip()

        column_index = int(hovered_column[1:]) - 1
        row_values = tree_widget.item(hovered_row, "values")
        if column_index < 0 or column_index >= len(row_values):
            return

        cell_text = str(row_values[column_index]).strip()
        column_width = tree_widget.column(hovered_column, "width")
        if not cell_text:
            return
        has_line_break = "\n" in cell_text or "\r" in cell_text
        if not has_line_break and cell_font.measure(cell_text) + 30 <= column_width:
            return

        tooltip_window = tk.Toplevel(tree_widget)
        tooltip_window.wm_overrideredirect(True)
        tooltip_window.wm_geometry(f"+{motion_event.x_root + 15}+{motion_event.y_root + 15}")
        tk.Label(
            tooltip_window, text=cell_text, justify="left",
            background="white", foreground="#2c3e50", relief="solid", borderwidth=1,
            font=("Calibri", 12), wraplength=500, padx=8, pady=6
        ).pack()
        tooltip_state["window"] = tooltip_window
        tooltip_state["cell"] = hovered_cell

    tree_widget.bind("<Motion>", on_cell_hover, add="+")
    tree_widget.bind("<Leave>", hide_tooltip, add="+")
    tree_widget.bind("<ButtonPress>", hide_tooltip, add="+")


def show_allotment_obligations_popup(app, project_name, uacs_code, division_office=None):
    existing_popup = getattr(app, "obligations_popup", None)
    if existing_popup is not None and existing_popup.winfo_exists():
        existing_popup.deiconify()
        existing_popup.lift()
        existing_popup.focus_force()
        return

    total_allotment = get_total_allotment(app, project_name, uacs_code, division_office)
    database_rows = get_allotment_obligations(app, project_name, uacs_code, division_office)
    allotment_records = get_allotment_records(app, project_name, uacs_code, division_office)

    allotment_ids = []
    for allotment_row in allotment_records:
        allotment_ids.append(allotment_row[5])
    earmark_database_rows = get_allotment_earmarks(app, allotment_ids)

    obligation_amount_index = 0
    for column_position, column_definition in enumerate(OBLIGATION_COLUMNS):
        if column_definition[0] == TOTAL_COLUMN:
            obligation_amount_index = column_position

    obligation_ids_by_earmark = {"no_earmark": set()}
    earmark_iid_by_key = {}
    earmark_key_by_iid = {}
    for earmark_row in earmark_database_rows:
        earmark_iid = str(earmark_row[len(EARMARK_COLUMNS)])
        earmark_key = (earmark_row[len(EARMARK_COLUMNS) + 1], str(earmark_row[1] or "").strip())
        obligation_ids_by_earmark[earmark_iid] = set()
        earmark_iid_by_key[earmark_key] = earmark_iid
        earmark_key_by_iid[earmark_iid] = earmark_key

    obligation_amount_by_id = {}
    for database_row in database_rows:
        obligation_iid = str(database_row[len(OBLIGATION_COLUMNS)])
        obligation_key = (database_row[len(OBLIGATION_COLUMNS) + 1], str(database_row[0] or "").strip())
        obligation_amount_by_id[obligation_iid] = float(database_row[obligation_amount_index] or 0)
        if obligation_key in earmark_iid_by_key:
            obligation_ids_by_earmark[earmark_iid_by_key[obligation_key]].add(obligation_iid)
        else:
            obligation_ids_by_earmark["no_earmark"].add(obligation_iid)

    division_display_name = get_division_display_name(division_office)

    if not division_display_name:
        found_division_names = get_divisions_for_allotment(app, project_name, uacs_code)
        division_display_name = ", ".join(found_division_names)

    if division_display_name:
        header_title = f"{division_display_name} - {project_name}"
    else:
        header_title = project_name

    total_columns_width = 0
    for db_column, header_text, column_width, column_kind in OBLIGATION_COLUMNS:
        total_columns_width += column_width
    popup_width = max(total_columns_width + ACTION_COLUMN_WIDTH + 35, 600)

    popup_window = ctk.CTkToplevel(app)
    app.obligations_popup = popup_window
    popup_window.after(100, lambda: popup_window.iconbitmap(default=""))
    popup_window.title("Obligations")
    popup_height = 800
    app.update_idletasks()
    popup_x = app.winfo_x() + (app.winfo_width() - popup_width) // 2
    popup_y = app.winfo_y() + (app.winfo_height() - popup_height) // 2
    popup_window.geometry(f"{popup_width}x{popup_height}+{max(popup_x, 0)}+{max(popup_y, 0)}")
    popup_window.configure(fg_color="#F3F4F6")
    popup_window.transient(app)
    popup_window.after(150, popup_window.focus)
    popup_window.after(200, lambda: popup_window.state("zoomed"))

    header_area = ctk.CTkFrame(popup_window, fg_color="transparent")
    header_area.pack(fill="x", padx=16, pady=(14, 8))

    ctk.CTkButton(header_area,
        text="📊 Generate Report",
        command=lambda: export_with_options(app, popup_window, header_title, uacs_code, total_allotment, allotment_records, database_rows),
        fg_color="#1D9E75",
        hover_color="#17805e",
        text_color="white",
        font=("Calibri", 13, "bold"),
        corner_radius=8,
        width=160,
        height=34,
    ).pack(side="right", anchor="n", padx=(12, 0))

    header_text_area = ctk.CTkFrame(header_area, fg_color="transparent")
    header_text_area.pack(side="left", fill="x", expand=True)

    ctk.CTkLabel(header_text_area, text=header_title, font=("Calibri", 22, "bold"), text_color="#111827", wraplength=popup_width - 220, justify="left", anchor="w", height=28).pack(fill="x", pady=0)

    header_chip_area = ctk.CTkFrame(header_text_area, fg_color="transparent")
    header_chip_area.pack(fill="x", pady=(6, 0))
    ctk.CTkLabel(header_chip_area, text=f"UACS: {uacs_code}", font=("Calibri", 12, "bold"), text_color="Black", fg_color="white", corner_radius=6, height=24).pack(side="left", padx=(0, 6))
    ctk.CTkLabel(header_chip_area, text=f"Total Allotment: ₱{total_allotment:,.2f}", font=("Calibri", 12, "bold"), text_color="Black", fg_color="white", corner_radius=6, height=24).pack(side="left")

    def build_summary_card(parent_frame, card_title, card_amount, accent_color):
        card_frame = ctk.CTkFrame(parent_frame, fg_color="white", border_width=1, border_color="#E5E7EB", corner_radius=12)
        card_frame.pack(side="left", fill="x", expand=True, padx=4)
        ctk.CTkFrame(card_frame, fg_color=accent_color, height=4, corner_radius=2).pack(fill="x", padx=14, pady=(8, 0))
        ctk.CTkLabel(card_frame, text=card_title, font=("Calibri", 12), text_color="#6B7280", anchor="w", height=18).pack(fill="x", padx=16, pady=(4, 0))
        ctk.CTkLabel(card_frame, text=f"₱{card_amount:,.2f}", font=("Calibri", 18, "bold"), text_color="#111827", anchor="w", height=26).pack(fill="x", padx=16, pady=(0, 8))

    summary_earmarked = 0.0
    for earmark_row in earmark_database_rows:
        earmark_status = str(earmark_row[5] or "").strip().lower()
        if earmark_status == "on-going":
            earmark_obligated = 0.0
            for linked_obligation_id in obligation_ids_by_earmark[str(earmark_row[len(EARMARK_COLUMNS)])]:
                earmark_obligated += obligation_amount_by_id[linked_obligation_id]
            summary_earmarked += float(earmark_row[4] or 0) - earmark_obligated

    summary_obligated = 0.0
    summary_obligation_ids = []
    for database_row in database_rows:
        for column_index, (db_column, header_text, column_width, column_kind) in enumerate(OBLIGATION_COLUMNS):
            if db_column == TOTAL_COLUMN:
                summary_obligated += float(database_row[column_index] or 0)
        summary_obligation_ids.append(database_row[len(OBLIGATION_COLUMNS)])

    summary_disbursed = get_total_disbursed(app, project_name, uacs_code, division_office)

    step_names = ["Allotment", "Earmarks", "Obligations", "Disbursements"]
    step_labels = []
    step_area = ctk.CTkFrame(popup_window, fg_color="transparent")
    step_area.pack(fill="x", padx=16, pady=(0, 10))
    for step_index, step_name in enumerate(step_names):
        step_label = ctk.CTkLabel(step_area, text=f"{step_index + 1}  {step_name}", font=("Calibri", 13, "bold"), text_color="#9ca3af")
        step_label.pack(side="left")
        step_labels.append(step_label)
        if step_index < len(step_names) - 1:
            ctk.CTkLabel(step_area, text="  ›  ", font=("Calibri", 13), text_color="#9ca3af").pack(side="left")

    def set_active_step(active_step_count):
        for step_index, step_label in enumerate(step_labels):
            if step_index < active_step_count:
                step_label.configure(text_color="#1D9E75")
            else:
                step_label.configure(text_color="#9ca3af")

    set_active_step(2)

    summary_cards_area = ctk.CTkFrame(popup_window, fg_color="transparent")
    summary_cards_area.pack(fill="x", padx=12, pady=(0, 10))
    build_summary_card(summary_cards_area, "Allotment", total_allotment, "#378ADD")
    build_summary_card(summary_cards_area, "Ongoing - Earmarked", summary_earmarked, "#BA7517")
    build_summary_card(summary_cards_area, "Obligated", summary_obligated, "#1D9E75")
    build_summary_card(summary_cards_area, "Disbursed", summary_disbursed, "#7F77DD")

    table_style = ttk.Style()
    table_style.configure("Obligations.Treeview", font=("Calibri", 13), rowheight=36)
    table_style.configure("Obligations.Treeview.Heading", font=("Calibri", 13, "bold"))
    table_style.map("Obligations.Treeview", background=[("selected", "#E1F5EE")], foreground=[("selected", "#085041")])

    # ---------- EARMARKS
    earmarks_frame = ctk.CTkFrame(popup_window, fg_color="white", border_width=1, border_color="#E5E7EB", corner_radius=12)
    earmarks_frame.pack(fill="x", padx=12, pady=(0, 10))

    earmarks_header = ctk.CTkFrame(earmarks_frame, fg_color="transparent")
    earmarks_header.pack(fill="x", padx=14, pady=(10, 6))
    ctk.CTkLabel(earmarks_header, text="Earmarks", font=("Calibri", 17, "bold"), text_color="#111827", anchor="w").pack(side="left")
    ctk.CTkLabel(earmarks_header, text=f"{len(earmark_database_rows)} records", font=("Calibri", 12), text_color="#6B7280", fg_color="#F3F4F6", corner_radius=10, height=22).pack(side="right")

    earmark_column_ids = []
    for db_column, header_text, column_width, column_kind in EARMARK_COLUMNS:
        earmark_column_ids.append(db_column)

    earmark_page_state = {"page_number": 0, "total_pages": 1}
    selected_earmark_state = {"iid": None}

    earmark_pagination_area = ctk.CTkFrame(earmarks_frame, fg_color="transparent")
    earmark_pagination_area.pack(side="bottom", fill="x", padx=10, pady=(0, 10))

    earmark_record_label = ctk.CTkLabel(earmark_pagination_area, text="Showing 0-0 of 0", font=("Calibri", 12), text_color="#6B7280")
    earmark_record_label.pack(side="left")

    ctk.CTkButton(earmark_pagination_area, text="Next ▶", command=lambda: go_to_next_earmark_page(), fg_color="white", hover_color="#F3F4F6", text_color="#111827", border_width=1, border_color="#D1D5DB", font=("Calibri", 12, "bold"), corner_radius=6, width=90, height=28).pack(side="right")
    ctk.CTkButton(earmark_pagination_area, text="◀ Previous", command=lambda: go_to_previous_earmark_page(), fg_color="white", hover_color="#F3F4F6", text_color="#111827", border_width=1, border_color="#D1D5DB", font=("Calibri", 12, "bold"), corner_radius=6, width=90, height=28).pack(side="right", padx=(0, 6))

    earmarks_table = ttk.Treeview(earmarks_frame, columns=earmark_column_ids, show="headings", style="Obligations.Treeview", height=4)

    earmarks_scrollbar = ttk.Scrollbar(earmarks_frame, orient="vertical", command=earmarks_table.yview)
    earmarks_table.configure(yscrollcommand=earmarks_scrollbar.set)
    earmarks_scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=(0, 8))
    earmarks_table.pack(side="left", fill="x", expand=True, padx=(8, 0), pady=(0, 8))

    for db_column, header_text, column_width, column_kind in EARMARK_COLUMNS:
        column_anchor = "w"
        if column_kind == "money":
            column_anchor = "e"
        earmarks_table.heading(db_column, text=header_text, anchor="center")
        earmarks_table.column(db_column, width=column_width, anchor=column_anchor, stretch=False)

    attach_cell_tooltip(earmarks_table)

    no_earmark_count = len(obligation_ids_by_earmark["no_earmark"])

    def load_earmarks_page():
        earmark_page_rows, include_no_earmark_row, total_item_count, current_page_number, total_pages = get_earmarks_page(
            app, project_name, uacs_code, division_office, no_earmark_count,
            earmark_page_state["page_number"], EARMARK_PAGE_SIZE,
        )
        earmark_page_state["page_number"] = current_page_number
        earmark_page_state["total_pages"] = total_pages

        for existing_item_id in earmarks_table.get_children():
            earmarks_table.delete(existing_item_id)

        for earmark_row in earmark_page_rows:
            earmark_display_values = []
            for column_index, (db_column, header_text, column_width, column_kind) in enumerate(EARMARK_COLUMNS):
                earmark_display_values.append(format_obligation_value(earmark_row[column_index], column_kind))
            earmarks_table.insert("", "end", iid=str(earmark_row[len(EARMARK_COLUMNS)]), values=earmark_display_values)

        shown_row_count = len(earmark_page_rows)
        if include_no_earmark_row:
            no_earmark_values = ("N/A", "No earmark", "N/A", f"Obligations without an earmark ({no_earmark_count})", "", "N/A")
            earmarks_table.insert("", "end", iid="no_earmark", values=no_earmark_values)
            shown_row_count += 1

        first_record_number = 0
        if total_item_count > 0:
            first_record_number = current_page_number * EARMARK_PAGE_SIZE + 1
        last_record_number = current_page_number * EARMARK_PAGE_SIZE + shown_row_count
        earmark_record_label.configure(text=f"Showing {first_record_number}-{last_record_number} of {total_item_count}   |   Page {current_page_number + 1} of {total_pages}")

    def go_to_previous_earmark_page():
        if earmark_page_state["page_number"] > 0:
            earmark_page_state["page_number"] -= 1
            load_earmarks_page()

    def go_to_next_earmark_page():
        if earmark_page_state["page_number"] < earmark_page_state["total_pages"] - 1:
            earmark_page_state["page_number"] += 1
            load_earmarks_page()

    load_earmarks_page()

    obligations_hint_text = "Select an earmark above to view its obligations."
    if not database_rows:
        obligations_hint_text = "No Obligations Found"
    obligations_hint_label = ctk.CTkLabel(popup_window, text=obligations_hint_text, font=("Calibri", 14), text_color="#6B7280", fg_color="white", corner_radius=12, height=70)
    obligations_hint_label.pack(fill="x", padx=12, pady=(0, 12))

    table_frame = ctk.CTkFrame(popup_window, fg_color="white", border_width=1, border_color="#E5E7EB", corner_radius=12)

    obligations_header = ctk.CTkFrame(table_frame, fg_color="transparent")
    obligations_header.pack(side="top", fill="x", padx=14, pady=(10, 6))
    ctk.CTkLabel(obligations_header, text="Issued Obligation", font=("Calibri", 17, "bold"), text_color="#111827", anchor="w").pack(side="left")
    issued_obligation_label = ctk.CTkLabel(obligations_header, text="", font=("Calibri", 13, "bold"), text_color="#085041", fg_color="#E1F5EE", corner_radius=8, height=28)
    issued_obligation_label.pack(side="right")

    search_row = ctk.CTkFrame(obligations_header, fg_color="transparent")
    search_row.pack(side="left", fill="x", expand=True, padx=(20, 16))
    ctk.CTkLabel(search_row, text="Search:", font=("Calibri", 13, "bold"), text_color="#6B7280", width=55, anchor="w").pack(side="left")
    obligation_search_entry = ctk.CTkEntry(search_row, placeholder_text="Search earmark no, ors/burs no, date_created, payee, particulars and amount....", text_color="#111827", font=("Calibri", 13), height=34, corner_radius=8, fg_color="white", border_color="#D1D5DB", border_width=1)
    obligation_search_entry.pack(side="left", fill="x", expand=True)

    column_ids = []
    for db_column, header_text, column_width, column_kind in OBLIGATION_COLUMNS:
        column_ids.append(db_column)
    column_ids.append("action")

    obligations_table = ttk.Treeview(table_frame, columns=column_ids, show="headings", style="Obligations.Treeview", height=5)
    horizontal_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=obligations_table.xview)
    obligations_table.configure(xscrollcommand=horizontal_scrollbar.set)

    obligation_page_state = {"page_number": 0, "total_pages": 1}
    obligation_search_timer = {"after_id": None}

    obligation_pagination_area = ctk.CTkFrame(table_frame, fg_color="transparent")
    obligation_pagination_area.pack(side="bottom", fill="x", padx=10, pady=(0, 10))

    obligation_record_label = ctk.CTkLabel(obligation_pagination_area, text="Showing 0-0 of 0", font=("Calibri", 12), text_color="#6B7280")
    obligation_record_label.pack(side="left")

    ctk.CTkButton(obligation_pagination_area, text="Next ▶", command=lambda: go_to_next_obligation_page(), fg_color="white", hover_color="#F3F4F6", text_color="#111827", border_width=1, border_color="#D1D5DB", font=("Calibri", 12, "bold"), corner_radius=6, width=90, height=28).pack(side="right")
    ctk.CTkButton(obligation_pagination_area, text="◀ Previous", command=lambda: go_to_previous_obligation_page(), fg_color="white", hover_color="#F3F4F6", text_color="#111827", border_width=1, border_color="#D1D5DB", font=("Calibri", 12, "bold"), corner_radius=6, width=90, height=28).pack(side="right", padx=(0, 6))

    horizontal_scrollbar.pack(side="bottom", fill="x", padx=8, pady=(0, 8))
    obligations_table.pack(side="left", fill="both", expand=True, padx=8, pady=(0, 8))

    for db_column, header_text, column_width, column_kind in OBLIGATION_COLUMNS:
        column_anchor = "w"
        if column_kind == "money":
            column_anchor = "e"
        obligations_table.heading(db_column, text=header_text, anchor="center")
        obligations_table.column(db_column, width=column_width, anchor=column_anchor, stretch=False)

    obligations_table.heading("action", text="Action", anchor="center")
    obligations_table.column("action", width=ACTION_COLUMN_WIDTH, anchor="center", stretch=False)

    attach_cell_tooltip(obligations_table)

    total_obligated = summary_obligated

    def on_earmark_row_selected(event=None):
        if not earmarks_table.selection():
            return
        selected_earmark_state["iid"] = earmarks_table.selection()[0]
        if not database_rows:
            return
        obligations_hint_label.pack_forget()
        table_frame.pack(fill="x", expand=False, padx=12, pady=(0, 12))
        set_active_step(3)
        load_obligations_page(True)

    earmarks_table.bind("<<TreeviewSelect>>", on_earmark_row_selected)

    def open_selected_obligation_disbursements(event):
        if obligations_table.identify_region(event.x, event.y) != "cell":
            return
        clicked_column_id = obligations_table.identify_column(event.x)
        action_column_id = f"#{len(column_ids)}"
        if clicked_column_id != action_column_id:
            return
        clicked_row_id = obligations_table.identify_row(event.y)
        if not clicked_row_id:
            return
        clicked_values = obligations_table.item(clicked_row_id, "values")
        ors_burs_no = clicked_values[column_ids.index("ors_burs_no")]
        show_obligation_disbursements_popup(app, popup_window, int(clicked_row_id), ors_burs_no)

    obligations_table.bind("<Button-1>", open_selected_obligation_disbursements)

    def load_obligations_page(reset_to_first_page=False):
        selected_earmark_iid = selected_earmark_state["iid"]
        if selected_earmark_iid is None:
            return
        if reset_to_first_page:
            obligation_page_state["page_number"] = 0

        filter_allotment_id = None
        filter_earmark_no = None
        if selected_earmark_iid != "no_earmark":
            filter_allotment_id, filter_earmark_no = earmark_key_by_iid[selected_earmark_iid]

        page_rows, total_count, filtered_total_amount, current_page_number, total_pages = get_obligations_page(
            app, project_name, uacs_code, division_office,
            selected_earmark_iid, filter_allotment_id, filter_earmark_no,
            obligation_search_entry.get().strip(),
            obligation_page_state["page_number"], OBLIGATION_PAGE_SIZE,
        )
        obligation_page_state["page_number"] = current_page_number
        obligation_page_state["total_pages"] = total_pages

        for existing_item_id in obligations_table.get_children():
            obligations_table.delete(existing_item_id)

        for page_row in page_rows:
            display_values = []
            for column_index, (db_column, header_text, column_width, column_kind) in enumerate(OBLIGATION_COLUMNS):
                display_values.append(format_obligation_value(page_row[column_index], column_kind))
            display_values.append("🔍 View Disbursement")
            page_obligation_id = page_row[len(OBLIGATION_COLUMNS)]
            obligations_table.insert("", "end", iid=str(page_obligation_id), values=display_values)

        first_record_number = 0
        if total_count > 0:
            first_record_number = current_page_number * OBLIGATION_PAGE_SIZE + 1
        last_record_number = current_page_number * OBLIGATION_PAGE_SIZE + len(page_rows)
        obligation_record_label.configure(text=f"Showing {first_record_number}-{last_record_number} of {total_count}   |   Page {current_page_number + 1} of {total_pages}")
        issued_obligation_label.configure(text=f"  Total Obligation: ₱{filtered_total_amount:,.2f}  ")

    def go_to_previous_obligation_page():
        if obligation_page_state["page_number"] > 0:
            obligation_page_state["page_number"] -= 1
            load_obligations_page()

    def go_to_next_obligation_page():
        if obligation_page_state["page_number"] < obligation_page_state["total_pages"] - 1:
            obligation_page_state["page_number"] += 1
            load_obligations_page()

    def on_obligation_search_key_release(event=None):
        if obligation_search_timer["after_id"] is not None:
            popup_window.after_cancel(obligation_search_timer["after_id"])
        obligation_search_timer["after_id"] = popup_window.after(300, lambda: load_obligations_page(True))

    obligation_search_entry.bind("<KeyRelease>", on_obligation_search_key_release)

    issued_obligation_label.configure(text=f"  Issued Obligation: ₱{total_obligated:,.2f}  ")