def log_audit_event(database_connection, user_account_id, user_full_name,
                    action_name, table_name, record_id=None, details=None):
    database_cursor = database_connection.cursor()
    database_cursor.execute(
        """
        INSERT INTO audit_trail
            (user_account_id, user_full_name, action_name, table_name, record_id, details)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_account_id, user_full_name, action_name, table_name, record_id, details)
    )
    database_connection.commit()
    