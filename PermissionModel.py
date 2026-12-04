from database.database_connection import get_connection


class PermissionModel:
    def __init__(self):
        self.conn = get_connection()
    
    def get_all_permissions(self):
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT permission_id, permission_name FROM permissions ORDER BY permission_name")
            return cursor.fetchall()
        except Exception as e:
            print(f"Error fetching permissions: {e}")
            return []