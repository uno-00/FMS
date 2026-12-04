from datetime import datetime
import json
import re


AUDIT_ROW_LIMIT = 100
AUDIT_PAGE_SIZE = 50
AUDIT_DISPLAY_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ALL_ACTIONS_FILTER_TEXT = "All actions"
ALL_USERS_FILTER_TEXT = "All users"

AUDIT_COLUMNS = [
    {"field": "created_at", "heading": "Date/Time", "width": 140},
    {"field": "user_full_name", "heading": "User", "width": 150},
    {"field": "user_account_id", "heading": "User ID", "width": 80, "hidden": True},
    {"field": "table_name", "heading": "Table", "width": 130},
    {"field": "action_name", "heading": "Action", "width": 110},
    {"field": "record_id", "heading": "Record ID", "width": 90, "hidden": True},
    {"field": "details", "heading": "Details", "width": 350, "hidden": True},
]


def format_datetime_value(datetime_value):
    return datetime_value.strftime(AUDIT_DISPLAY_DATETIME_FORMAT)


def format_field_value(field_value):
    if field_value is None:
        return ""

    if isinstance(field_value, datetime):
        return format_datetime_value(field_value)

    return str(field_value)


def format_audit_row(audit_row):
    formatted_values = []

    for audit_column in AUDIT_COLUMNS:
        field_name = audit_column["field"]
        raw_value = getattr(audit_row, field_name)
        formatted_value = format_field_value(raw_value)
        formatted_values.append(formatted_value)

    return formatted_values


def format_audit_rows(audit_rows):
    formatted_rows = []

    for audit_row in audit_rows:
        formatted_row = format_audit_row(audit_row)
        formatted_rows.append(formatted_row)

    return formatted_rows


def escape_like_text(search_text):
    escaped_text = search_text.replace("[", "[[]")
    escaped_text = escaped_text.replace("%", "[%]")
    escaped_text = escaped_text.replace("_", "[_]")
    return escaped_text


def build_audit_where_clause(action_name=None, user_name=None, search_text=None):
    where_clause = ""
    query_parameters = []
    where_conditions = []

    if action_name:
        where_conditions.append("action_name = ?")
        query_parameters.append(action_name)

    if user_name:
        where_conditions.append("user_full_name = ?")
        query_parameters.append(user_name)

    if search_text:
        search_pattern = "%" + escape_like_text(search_text) + "%"
        where_conditions.append(
            "(CONVERT(VARCHAR(19), created_at, 120) LIKE ?"
            " OR user_full_name LIKE ?"
            " OR table_name LIKE ?"
            " OR action_name LIKE ?"
            " OR CAST(record_id AS NVARCHAR(100)) LIKE ?"
            " OR CAST(details AS NVARCHAR(MAX)) LIKE ?)"
        )
        for search_column_index in range(6):
            query_parameters.append(search_pattern)

    if where_conditions:
        where_clause = "WHERE " + " AND ".join(where_conditions)

    return where_clause, query_parameters


def fetch_audit_rows(database_connection, page_number, page_size, action_name=None, user_name=None, search_text=None):
    where_clause, query_parameters = build_audit_where_clause(action_name, user_name, search_text)

    page_offset = (page_number - 1) * page_size
    query_parameters.append(page_offset)
    query_parameters.append(page_size)

    audit_log_query = f"""
        SELECT
            audit_trail_id,
            created_at,
            user_full_name,
            user_account_id,
            table_name,
            action_name,
            record_id,
            details
        FROM dbo.audit_trail
        {where_clause}
        ORDER BY created_at DESC, audit_trail_id DESC
        OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
    """
    database_cursor = database_connection.cursor()

    try:
        database_cursor.execute(audit_log_query, query_parameters)
        audit_rows = database_cursor.fetchall()
        return audit_rows
    finally:
        database_cursor.close()


def count_audit_rows(database_connection, action_name=None, user_name=None, search_text=None):
    where_clause, query_parameters = build_audit_where_clause(action_name, user_name, search_text)

    count_query = f"SELECT COUNT(*) FROM dbo.audit_trail {where_clause}"
    database_cursor = database_connection.cursor()

    try:
        database_cursor.execute(count_query, query_parameters)
        count_row = database_cursor.fetchone()
        return int(count_row[0])
    finally:
        database_cursor.close()


def get_audit_logs(database_connection, page_number=1, page_size=AUDIT_PAGE_SIZE, action_name=None, user_name=None, search_text=None):
    audit_rows = fetch_audit_rows(database_connection, page_number, page_size, action_name, user_name, search_text)
    formatted_rows = format_audit_rows(audit_rows)
    return formatted_rows


def get_audit_action_names(database_connection):
    action_query = "SELECT DISTINCT action_name FROM dbo.audit_trail ORDER BY action_name"
    database_cursor = database_connection.cursor()

    try:
        database_cursor.execute(action_query)
        action_rows = database_cursor.fetchall()
        return [action_row.action_name for action_row in action_rows]
    finally:
        database_cursor.close()
        
def get_audit_user_names(database_connection):
    user_query = "SELECT DISTINCT user_full_name FROM dbo.audit_trail WHERE user_full_name IS NOT NULL ORDER BY user_full_name"
    database_cursor = database_connection.cursor()

    try:
        database_cursor.execute(user_query)
        user_rows = database_cursor.fetchall()
        return [user_row.user_full_name for user_row in user_rows]
    finally:
        database_cursor.close()


def get_visible_column_fields():
    visible_column_fields = []

    for audit_column in AUDIT_COLUMNS:
        is_hidden = audit_column.get("hidden", False)
        if not is_hidden:
            visible_column_fields.append(audit_column["field"])

    return visible_column_fields

def get_column_heading_by_field(field_name):
    for audit_column in AUDIT_COLUMNS:
        if audit_column["field"] == field_name:
            return audit_column["heading"]
    return field_name


def build_audit_detail_lines(row_values):
    detail_lines = []

    for column_index, audit_column in enumerate(AUDIT_COLUMNS):
        heading_text = audit_column["heading"]
        value_text = row_values[column_index]
        detail_lines.append((heading_text, value_text))

    return detail_lines




EMPTY_VALUE_TEXT = "(empty)"


def build_audit_record(row_values):
    audit_record = {}

    for column_index, audit_column in enumerate(AUDIT_COLUMNS):
        audit_record[audit_column["field"]] = str(row_values[column_index])

    return audit_record


def format_change_value(change_value):
    if change_value is None or change_value == "":
        return EMPTY_VALUE_TEXT

    return str(change_value)


def parse_audit_change_rows(details_text):
    try:
        details_data = json.loads(details_text)
    except (TypeError, ValueError):
        return None

    if not isinstance(details_data, dict):
        return None

    change_rows = []

    has_old_and_new_blocks = (
        isinstance(details_data.get("old"), dict)
        and isinstance(details_data.get("new"), dict)
    )

    if has_old_and_new_blocks:
        old_values = details_data["old"]
        new_values = details_data["new"]

        field_names = list(old_values.keys())
        for field_name in new_values.keys():
            if field_name not in field_names:
                field_names.append(field_name)

        for field_name in field_names:
            old_text = format_change_value(old_values.get(field_name))
            new_text = format_change_value(new_values.get(field_name))
            change_rows.append((field_name, old_text, new_text))
    else:
        for field_name, change_value in details_data.items():
            is_change_pair = (
                isinstance(change_value, dict)
                and "old" in change_value
                and "new" in change_value
            )
            if not is_change_pair:
                return None

            old_text = format_change_value(change_value["old"])
            new_text = format_change_value(change_value["new"])
            change_rows.append((field_name, old_text, new_text))

    if not change_rows:
        return None

    return change_rows



def strip_value_quotes(value_text):
    value_text = value_text.strip()

    if len(value_text) >= 2 and value_text.startswith("'") and value_text.endswith("'"):
        value_text = value_text[1:-1]

    return value_text


def parse_audit_text_details(details_text):
    segment_separator = re.compile(r"(?<=');\s+|(?<=changed);\s+|(?<=\d);\s+(?=[^:;]+:\s)")
    change_separator = "' -> '"

    segment_texts = segment_separator.split(str(details_text).strip())

    info_rows = []
    change_rows = []

    for segment_text in segment_texts:
        if ":" in segment_text:
            field_name, value_text = segment_text.split(":", 1)
        else:
            segment_words = segment_text.strip().rsplit(None, 1)
            if len(segment_words) == 2:
                field_name, value_text = segment_words
            else:
                field_name, value_text = "Details", segment_text

        field_name = field_name.strip()

        if change_separator in value_text:
            old_text, new_text = value_text.split(change_separator, 1)
            old_text = format_change_value(strip_value_quotes(old_text + "'"))
            new_text = format_change_value(strip_value_quotes("'" + new_text))
            change_rows.append((field_name, old_text, new_text))
        else:
            info_text = format_change_value(strip_value_quotes(value_text))
            info_rows.append((field_name, info_text))

    if not info_rows and not change_rows:
        return None

    return info_rows, change_rows


CREATE_ACTION_NAMES = ("CREATE", "INSERT", "ADD")
DELETE_ACTION_NAMES = ("DELETE", "REMOVE")


def build_change_rows_from_info(action_name, info_rows):
    action_key = str(action_name).strip().upper()
    change_rows = []

    if action_key in CREATE_ACTION_NAMES:
        for field_name, info_text in info_rows:
            change_rows.append((field_name, EMPTY_VALUE_TEXT, info_text))
        return change_rows

    if action_key in DELETE_ACTION_NAMES:
        for field_name, info_text in info_rows:
            change_rows.append((field_name, info_text, EMPTY_VALUE_TEXT))
        return change_rows

    return None


def find_ors_number(details_text):
    details_text = str(details_text or "")

    reference_match = re.search(r"Reference ORS Number: '(.*?)'(?:; |$)", details_text)
    if reference_match:
        return reference_match.group(1).strip()

    changed_match = re.search(r"ORS/BURS No: '.*?' -> '(.*?)'(?:; |$)", details_text)
    if changed_match:
        return changed_match.group(1).strip()

    snapshot_match = re.search(r"ORS/BURS No: '(.*?)'(?:; |$)", details_text)
    if snapshot_match:
        return snapshot_match.group(1).strip()

    reference_match = re.search(r"Reference ORS Number: '(.*?)'(?:; |$)", details_text)
    if reference_match:
        return reference_match.group(1).strip()

    return ""


def lookup_obligation_ors(database_connection, record_id):
    try:
        obligation_id = int(str(record_id).strip())
    except ValueError:
        return ""

    database_cursor = database_connection.cursor()
    try:
        database_cursor.execute("SELECT ors_burs_no FROM dbo.obligations WHERE id = ?", (obligation_id,))
        obligation_row = database_cursor.fetchone()
        if obligation_row is None or obligation_row[0] is None:
            return ""
        return str(obligation_row[0]).strip()
    finally:
        database_cursor.close()
        
        
def find_project_description(details_text):
    details_text = str(details_text or "")
    next_field = r"(?=; (?:UACS Code|UACS Description|Amount|Remarks): '|$)"

    reference_match = re.search(
        r"Reference Project Description: '(.*?)'(?=; [A-Za-z /_]+: '|; No field changes|$)",
        details_text, re.S
    )
    if reference_match:
        return reference_match.group(1).strip()

    changed_match = re.search(r"(?<!Reference )Project Description: '.*?' -> '(.*?)'" + next_field, details_text, re.S)
    if changed_match:
        return changed_match.group(1).strip()

    snapshot_match = re.search(r"(?<!Reference )Project Description: '(.*?)'" + next_field, details_text, re.S)
    if snapshot_match:
        return snapshot_match.group(1).strip()

    reference_match = re.search(r"Reference Project Description: '(.*?)'" + next_field, details_text, re.S)
    if reference_match:
        return reference_match.group(1).strip()

    return ""


def lookup_allotment_project_description(database_connection, record_id):
    try:
        allotment_id = int(str(record_id).strip())
    except ValueError:
        return ""

    database_cursor = database_connection.cursor()
    try:
        database_cursor.execute("SELECT project_description FROM dbo.allotments WHERE id = ?", (allotment_id,))
        allotment_row = database_cursor.fetchone()
        if allotment_row is None or allotment_row[0] is None:
            return ""
        return str(allotment_row[0]).strip()
    finally:
        database_cursor.close()
        
        
def find_earmark_allotment_id(details_text):
    details_text = str(details_text or "")
    allotment_match = re.search(r"Allotment ID: '(.*?)'", details_text)
    if allotment_match:
        return allotment_match.group(1).strip()
    return ""

def find_earmark_no(details_text):
    details_text = str(details_text or "")
    earmark_no_match = re.search(r"Earmark No: '(.*?)'", details_text)
    if earmark_no_match:
        return earmark_no_match.group(1).strip()
    return ""


def lookup_earmark_allotment_project(database_connection, record_id, allotment_id=""):
    database_cursor = database_connection.cursor()
    try:
        if allotment_id == "":
            try:
                earmark_id = int(str(record_id).strip())
            except ValueError:
                return ""
            database_cursor.execute("SELECT allotment_id FROM dbo.earmarks WHERE id = ?", (earmark_id,))
            earmark_row = database_cursor.fetchone()
            if earmark_row is None or earmark_row[0] is None:
                return ""
            allotment_id = str(earmark_row[0]).strip()

        try:
            allotment_id_number = int(allotment_id)
        except ValueError:
            return ""

        database_cursor.execute("SELECT project_description FROM dbo.allotments WHERE id = ?", (allotment_id_number,))
        allotment_row = database_cursor.fetchone()
        if allotment_row is None or allotment_row[0] is None:
            return ""
        return str(allotment_row[0]).strip()
    finally:
        database_cursor.close()
        



def lookup_obligation_allotment_project(database_connection, record_id, allotment_id=""):
    database_cursor = database_connection.cursor()
    try:
        if allotment_id == "":
            try:
                obligation_id = int(str(record_id).strip())
            except ValueError:
                return ""
            database_cursor.execute("SELECT allotment_id FROM dbo.obligations WHERE id = ?", (obligation_id,))
            obligation_row = database_cursor.fetchone()
            if obligation_row is None or obligation_row[0] is None:
                return ""
            allotment_id = str(obligation_row[0]).strip()

        try:
            allotment_id_number = int(allotment_id)
        except ValueError:
            return ""

        database_cursor.execute("SELECT project_description FROM dbo.allotments WHERE id = ?", (allotment_id_number,))
        allotment_row = database_cursor.fetchone()
        if allotment_row is None or allotment_row[0] is None:
            return ""
        return str(allotment_row[0]).strip()
    finally:
        database_cursor.close()



def lookup_earmark_summary(database_connection, record_id):
    try:
        earmark_id = int(str(record_id).strip())
    except ValueError:
        return {}

    database_cursor = database_connection.cursor()
    try:
        database_cursor.execute("""
            SELECT earmark_no, requisitionist, amount, status, allotment_id
            FROM dbo.earmarks WHERE id = ?
        """, (earmark_id,))
        earmark_row = database_cursor.fetchone()
        if earmark_row is None:
            return {}

        earmark_no = str(earmark_row[0] or "").strip()
        summary = {
            "earmark_no": earmark_no,
            "requisitionist": str(earmark_row[1] or "").strip(),
            "amount": f"{float(earmark_row[2] or 0):,.2f}",
            "status": str(earmark_row[3] or "").strip(),
        }

        database_cursor.execute("""
            SELECT ISNULL(SUM(amount), 0), COUNT(*)
            FROM dbo.obligations
            WHERE allotment_id = ? AND en_no = ?
        """, (earmark_row[4], earmark_no))
        obligation_row = database_cursor.fetchone()
        summary["obligation_total"] = f"{float(obligation_row[0] or 0):,.2f}"
        summary["obligation_count"] = str(obligation_row[1] or 0)
        return summary
    finally:
        database_cursor.close()
        
def parse_comparison_audit_details(details_text):
    text = str(details_text or "").strip()
    if not text:
        return None

    field_pattern = r"(?:Year|Division/Office|Links)"
    key_value_regex = (
        r"(" + field_pattern + r"): '(.*?)'"
        r"(?=; " + field_pattern + r": '|$)"
    )

    if text.startswith("Edited") or text.startswith("No field changes"):
        changed_regex = (
            r"(" + field_pattern + r") changed from '(.*?)' to '(.*?)'"
            r"(?=; " + field_pattern + r" changed from|\. Unchanged:|$)"
        )
        change_rows = []
        for field_name, old_text, new_text in re.findall(changed_regex, text, re.S):
            change_rows.append((field_name, format_change_value(old_text), format_change_value(new_text)))

        if "Unchanged:" in text:
            unchanged_part = text.split("Unchanged:", 1)[1]
        elif text.startswith("No field changes"):
            unchanged_part = text.split("Record -", 1)[-1]
        else:
            unchanged_part = ""

        info_rows = []
        for field_name, value_text in re.findall(key_value_regex, unchanged_part.strip(), re.S):
            info_rows.append((field_name, format_change_value(value_text)))

        return info_rows, change_rows

    found_rows = re.findall(key_value_regex, text, re.S)
    if not found_rows:
        return None

    change_rows = []
    for field_name, value_text in found_rows:
        shown_text = format_change_value(value_text)
        change_rows.append((field_name, shown_text, shown_text))

    return [], change_rows

def lookup_obligation_allotment_summary(database_connection, record_id, allotment_id=""):
    database_cursor = database_connection.cursor()
    try:
        if allotment_id == "":
            try:
                obligation_id = int(str(record_id).strip())
            except ValueError:
                return {}
            database_cursor.execute("SELECT allotment_id FROM dbo.obligations WHERE id = ?", (obligation_id,))
            obligation_row = database_cursor.fetchone()
            if obligation_row is None or obligation_row[0] is None:
                return {}
            allotment_id = str(obligation_row[0]).strip()

        try:
            allotment_id_number = int(allotment_id)
        except ValueError:
            return {}

        database_cursor.execute("""
            SELECT date_created, division_office, funding_source, project_description,
                   uacs_code, uacs_description, allotment_amount, remarks
            FROM dbo.allotments WHERE id = ?
        """, (allotment_id_number,))
        allotment_row = database_cursor.fetchone()
        if allotment_row is None:
            return {}

        return {
            "date_created": str(allotment_row[0] or "").strip(),
            "division": str(allotment_row[1] or "").strip(),
            "funding_source": str(allotment_row[2] or "").strip(),
            "project_description": str(allotment_row[3] or "").strip(),
            "uacs_code": str(allotment_row[4] or "").strip(),
            "uacs_description": str(allotment_row[5] or "").strip(),
            "amount": f"{float(allotment_row[6] or 0):,.2f}",
            "remarks": str(allotment_row[7] or "").strip(),
        }
    finally:
        database_cursor.close()


def lookup_obligation_full_record(database_connection, record_id):
    try:
        obligation_id = int(str(record_id).strip())
    except ValueError:
        return {}

    database_cursor = database_connection.cursor()
    try:
        database_cursor.execute("""
            SELECT id, allotment_id, date_created, en_no, ors_burs_no,
                   payee, particulars, amount, remarks, centrally_managed
            FROM dbo.obligations WHERE id = ?
        """, (obligation_id,))
        obligation_row = database_cursor.fetchone()
        if obligation_row is None:
            return {}

        return {
            "id": str(obligation_row[0] or "").strip(),
            "allotment_id": str(obligation_row[1] or "").strip(),
            "date_created": str(obligation_row[2] or "").strip(),
            "en_no": str(obligation_row[3] or "").strip(),
            "ors_burs_no": str(obligation_row[4] or "").strip(),
            "payee": str(obligation_row[5] or "").strip(),
            "particulars": str(obligation_row[6] or "").strip(),
            "amount": f"{float(obligation_row[7] or 0):,.2f}",
            "remarks": str(obligation_row[8] or "").strip(),
            "centrally_managed": str(obligation_row[9] or "").strip(),
        }
    finally:
        database_cursor.close()


def lookup_earmark_full_record(database_connection, record_id):
    try:
        earmark_id = int(str(record_id).strip())
    except ValueError:
        return {}

    database_cursor = database_connection.cursor()
    try:
        database_cursor.execute("""
            SELECT id, allotment_id, date_created, earmark_no, requisitionist,
                   particulars, amount, remarks, status
            FROM dbo.earmarks WHERE id = ?
        """, (earmark_id,))
        earmark_row = database_cursor.fetchone()
        if earmark_row is None:
            return {}

        return {
            "id": str(earmark_row[0] or "").strip(),
            "allotment_id": str(earmark_row[1] or "").strip(),
            "date_created": str(earmark_row[2] or "").strip(),
            "earmark_no": str(earmark_row[3] or "").strip(),
            "requisitionist": str(earmark_row[4] or "").strip(),
            "particulars": str(earmark_row[5] or "").strip(),
            "amount": f"{float(earmark_row[6] or 0):,.2f}",
            "remarks": str(earmark_row[7] or "").strip(),
            "status": str(earmark_row[8] or "").strip(),
        }
    finally:
        database_cursor.close()
        
        
def find_obligation_en_no(details_text):
    details_text = str(details_text or "")
    en_no_match = re.search(r"EN No: '(.*?)'", details_text)
    if en_no_match:
        return en_no_match.group(1).strip()
    return ""


def lookup_obligation_earmark_record(database_connection, record_id, allotment_id="", en_no_hint=""):
    allotment_id_text = str(allotment_id).strip()
    en_no_text = str(en_no_hint).strip()

    database_cursor = database_connection.cursor()
    try:
        try:
            obligation_id = int(str(record_id).strip())
        except ValueError:
            obligation_id = None

        if obligation_id is not None:
            database_cursor.execute("SELECT allotment_id, en_no FROM dbo.obligations WHERE id = ?", (obligation_id,))
            obligation_row = database_cursor.fetchone()
            if obligation_row is not None:
                if allotment_id_text == "" and obligation_row[0] is not None:
                    allotment_id_text = str(obligation_row[0]).strip()
                if obligation_row[1] is not None:
                    en_no_text = str(obligation_row[1]).strip()

        if allotment_id_text == "" or en_no_text == "":
            return {}

        try:
            allotment_id_number = int(allotment_id_text)
        except ValueError:
            return {}

        database_cursor.execute("""
            SELECT id, allotment_id, date_created, earmark_no, requisitionist,
                   particulars, amount, remarks, status
            FROM dbo.earmarks WHERE allotment_id = ? AND earmark_no = ?
        """, (allotment_id_number, en_no_text))
        earmark_row = database_cursor.fetchone()
        if earmark_row is None:
            return {}

        return {
            "id": str(earmark_row[0] or "").strip(),
            "allotment_id": str(earmark_row[1] or "").strip(),
            "date_created": str(earmark_row[2] or "").strip(),
            "earmark_no": str(earmark_row[3] or "").strip(),
            "requisitionist": str(earmark_row[4] or "").strip(),
            "particulars": str(earmark_row[5] or "").strip(),
            "amount": f"{float(earmark_row[6] or 0):,.2f}",
            "remarks": str(earmark_row[7] or "").strip(),
            "status": str(earmark_row[8] or "").strip(),
        }
    finally:
        database_cursor.close()
        
        

def lookup_allotment_full_record(database_connection, record_id):
    try:
        allotment_id = int(str(record_id).strip())
    except ValueError:
        return {}

    database_cursor = database_connection.cursor()
    try:
        database_cursor.execute("""
            SELECT id, date_created, division_office, funding_source, project_description,
                   uacs_code, uacs_description, allotment_amount, remarks
            FROM dbo.allotments WHERE id = ?
        """, (allotment_id,))
        allotment_row = database_cursor.fetchone()
        if allotment_row is None:
            return {}

        return {
            "id": str(allotment_row[0] or "").strip(),
            "date_created": str(allotment_row[1] or "").strip(),
            "division": str(allotment_row[2] or "").strip(),
            "funding_source": str(allotment_row[3] or "").strip(),
            "project_description": str(allotment_row[4] or "").strip(),
            "uacs_code": str(allotment_row[5] or "").strip(),
            "uacs_description": str(allotment_row[6] or "").strip(),
            "amount": f"{float(allotment_row[7] or 0):,.2f}",
            "remarks": str(allotment_row[8] or "").strip(),
        }
    finally:
        database_cursor.close()
        
        

        
        
def lookup_bfar_allotment_full_record(database_connection, record_id):
    try:
        allotment_id = int(str(record_id).strip())
    except ValueError:
        return []

    database_cursor = database_connection.cursor()
    try:
        database_cursor.execute("""
            SELECT [Date], [Reference ID], [Allotment Class], [Funding Source],
                   [PAP/MFO], [UACS Code], [UACS Description], [Amount], [Status]
            FROM BudgetAllotments WHERE ID = ?
        """, (allotment_id,))
        allotment_row = database_cursor.fetchone()
        if allotment_row is None:
            return []

        date_value = allotment_row[0]
        if hasattr(date_value, "strftime"):
            date_text = date_value.strftime("%Y-%m-%d")
        else:
            date_text = str(date_value or "").strip()

        return [
            ("Date", date_text),
            ("Reference ID", str(allotment_row[1] or "").strip()),
            ("Allotment Class", str(allotment_row[2] or "").strip()),
            ("Funding Source", str(allotment_row[3] or "").strip()),
            ("PAP/MFO", str(allotment_row[4] or "").strip()),
            ("UACS Code", str(allotment_row[5] or "").strip()),
            ("UACS Description", str(allotment_row[6] or "").strip()),
            ("Amount", f"{float(allotment_row[7] or 0):,.2f}"),
            ("Status", str(allotment_row[8] or "").strip()),
        ]
    finally:
        database_cursor.close()
        
def lookup_bfar_obligation_full_record(connection, obligation_id):
    cursor = connection.cursor()
    cursor.execute("""
        SELECT
            a.division_office,
            a.funding_source,
            a.uacs_code,
            a.uacs_description,
            m.MFO_PAP,
            o.date_created,
            o.en_no,
            o.ors_burs_no,
            o.payee,
            o.particulars,
            o.amount
        FROM obligations o
        INNER JOIN allotments a ON a.id = o.allotment_id
        LEFT JOIN obligation_mfo m ON m.obligation_id = o.id
        WHERE o.id = ?
    """, (obligation_id,))
    record_row = cursor.fetchone()
    cursor.close()

    if record_row is None:
        return []

    amount_text = ""
    if record_row[10] is not None:
        amount_text = f"{float(record_row[10]):,.2f}"

    def clean_text(raw_value):
        if raw_value is None:
            return ""
        return " ".join(str(raw_value).split())

    return [
        ("Division Office", clean_text(record_row[0])),
        ("Funding Source", clean_text(record_row[1])),
        ("UACS Code", clean_text(record_row[2])),
        ("UACS Description", clean_text(record_row[3])),
        ("MFO_PAP", clean_text(record_row[4])),
        ("Obligation Date", clean_text(record_row[5])),
        ("EN No", clean_text(record_row[6])),
        ("ORS/BURS No", clean_text(record_row[7])),
        ("Payee", clean_text(record_row[8])),
        ("Obligation Particulars", clean_text(record_row[9])),
        ("Obligation Amount", amount_text),
    ]
        
        
def lookup_disbursement_obligation_id(database_connection, record_id, ors_number=""):
    database_cursor = database_connection.cursor()
    try:
        try:
            disbursement_id = int(str(record_id).strip())
        except ValueError:
            disbursement_id = None

        if disbursement_id is not None:
            database_cursor.execute("SELECT obligation_id FROM dbo.disbursements WHERE id = ?", (disbursement_id,))
            disbursement_row = database_cursor.fetchone()
            if disbursement_row is not None and disbursement_row[0] is not None:
                return str(disbursement_row[0]).strip()

        # Disbursement may already be deleted, so fall back to the ORS number saved in the log
        ors_number_text = str(ors_number or "").strip()
        if ors_number_text == "":
            return ""

        database_cursor.execute("SELECT id FROM dbo.obligations WHERE ors_burs_no = ?", (ors_number_text,))
        obligation_row = database_cursor.fetchone()
        if obligation_row is None or obligation_row[0] is None:
            return ""
        return str(obligation_row[0]).strip()
    finally:
        database_cursor.close()


def lookup_disbursement_full_record(database_connection, record_id):
    try:
        disbursement_id = int(str(record_id).strip())
    except ValueError:
        return {}

    database_cursor = database_connection.cursor()
    try:
        database_cursor.execute("""
            SELECT id, obligation_id, date_created, dv_no, particulars, amount, remarks
            FROM dbo.disbursements WHERE id = ?
        """, (disbursement_id,))
        disbursement_row = database_cursor.fetchone()
        if disbursement_row is None:
            return {}

        date_value = disbursement_row[2]
        if hasattr(date_value, "strftime"):
            date_text = date_value.strftime("%Y-%m-%d")
        else:
            date_text = str(date_value or "").strip()

        return {
            "id": str(disbursement_row[0] or "").strip(),
            "obligation_id": str(disbursement_row[1] or "").strip(),
            "date_created": date_text,
            "dv_no": str(disbursement_row[3] or "").strip(),
            "particulars": str(disbursement_row[4] or "").strip(),
            "amount": f"{float(disbursement_row[5] or 0):,.2f}",
            "remarks": str(disbursement_row[6] or "").strip(),
        }
    finally:
        database_cursor.close()
        
        
def lookup_user_reference_record(database_connection, record_id, details_text=""):
    record_id_text = str(record_id or "").strip()
    details_text = str(details_text or "")

    database_cursor = database_connection.cursor()
    try:
        user_row = None

        try:
            user_table_id = int(record_id_text)
        except ValueError:
            user_table_id = None

        if user_table_id is not None:
            database_cursor.execute(
                "SELECT name, user_id, user_type, office FROM dbo.users WHERE id = ?",
                (user_table_id,)
            )
            user_row = database_cursor.fetchone()

        if user_row is None and record_id_text != "":
            database_cursor.execute(
                "SELECT name, user_id, user_type, office FROM dbo.users WHERE user_id = ?",
                (record_id_text,)
            )
            user_row = database_cursor.fetchone()

        if user_row is not None:
            return {
                "name": str(user_row[0] or "").strip(),
                "user_id": str(user_row[1] or "").strip(),
                "user_type": str(user_row[2] or "").strip(),
                "office": str(user_row[3] or "").strip(),
            }

        # User may already be deleted, so fall back to what was saved in the log
        name_match = re.search(r"Name: '(.*?)'", details_text)
        user_id_match = re.search(r"User ID: '(.*?)'", details_text)
        if name_match is None and user_id_match is None:
            return {}

        fallback_name = ""
        if name_match:
            fallback_name = name_match.group(1).strip()
        fallback_user_id = ""
        if user_id_match:
            fallback_user_id = user_id_match.group(1).strip()

        return {
            "name": fallback_name,
            "user_id": fallback_user_id,
            "user_type": "",
            "office": "",
        }
    finally:
        database_cursor.close()
        
        
def lookup_staff_directory_full_record(database_connection, record_id):
    try:
        staff_id = int(str(record_id).strip())
    except ValueError:
        print("STAFF LOOKUP: record_id is not a number:", repr(record_id))
        return []

    database_cursor = database_connection.cursor()
    try:
        database_cursor.execute("SELECT * FROM dbo.staff_directory WHERE id = ?", (staff_id,))
        staff_row = database_cursor.fetchone()
        if staff_row is None:
            print("STAFF LOOKUP: no row found for id", staff_id)
            return []

        skip_columns = {"id", "photo", "image", "image_path", "created_at", "updated_at"}
        full_record = []
        for column_info, column_value in zip(database_cursor.description, staff_row):
            column_name = column_info[0]
            if column_name.lower() in skip_columns:
                continue
            label_text = column_name.replace("_", " ").title()
            value_text = "" if column_value is None else " ".join(str(column_value).split())
            full_record.append((label_text, value_text))
        return full_record
    finally:
        database_cursor.close()
        
        
def lookup_division_office_full_record(database_connection, record_id):
    try:
        division_office_id = int(str(record_id).strip())
    except ValueError:
        print("DIVISION OFFICE LOOKUP: record_id is not a number:", repr(record_id))
        return []

    database_cursor = database_connection.cursor()
    try:
        # PALITAN ang table name kung iba
        database_cursor.execute("SELECT * FROM dbo.division_offices WHERE id = ?", (division_office_id,))
        division_office_row = database_cursor.fetchone()
        if division_office_row is None:
            print("DIVISION OFFICE LOOKUP: no row found for id", division_office_id)
            return []

        skip_columns = {"id", "created_at", "updated_at"}
        full_record = []
        for column_info, column_value in zip(database_cursor.description, division_office_row):
            column_name = column_info[0]
            if column_name.lower() in skip_columns:
                continue
            label_text = column_name.replace("_", " ").title()
            value_text = "" if column_value is None else " ".join(str(column_value).split())
            full_record.append((label_text, value_text))
        return full_record
    finally:
        database_cursor.close()