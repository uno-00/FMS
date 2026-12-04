from database.database_connection import get_connection


class RoleModel:
    def __init__(self):
        self.conn = get_connection()


    def fetchRoles(self):
        try:
            cursor = self.conn.cursor()
            cursor.execute("""SELECT role_id, role_name FROM roles ORDER BY role_id""")
            return cursor.fetchall()
        except Exception as e:
            print(f"Error fetching roles: {e}")
            return []

    def fetchRolebyId(self, role_id):
        try:
            cursor = self.conn.cursor()
            cursor.execute(""" SELECT role_id, role_name FROM roles WHERE role_id=? ORDER BY role_id """, (role_id,))
            return cursor.fetchone()
        except Exception as e:
            print(f"Error fetching role: {e}")
            return None

    # CREATE
    def insertRole(self, role_name):
        try:
            cursor = self.conn.cursor()
            cursor.execute(""" INSERT INTO roles (role_name) VALUES (?) """, (role_name,))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error adding role: {e}")
            return False

    # UPDATE
    def updateRole(self, role_id, role_name):
        try:
            cursor = self.conn.cursor()
            cursor.execute(""" UPDATE roles SET role_name=? WHERE role_id=? """, (role_name, role_id))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error updating role: {e}")
            return False

    def deleteRole(self, role_id):
        try:
            cursor = self.conn.cursor()

            #role permission table
            cursor.execute("""DELETE FROM RolePermissions WHERE role_id=? """, (role_id,))

            #Roles table
            cursor.execute("""DELETE FROM roles WHERE role_id=?""", (role_id,))

            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error deleting role: {e}")
            return False

    def get_permissions_by_role(self, role_id):
        try:
            cursor = self.conn.cursor()
            cursor.execute("""SELECT permission_id FROM RolePermissions  WHERE role_id=? ORDER BY permission_id """, (role_id,))
            return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error fetching role permissions: {e}")
            return []

    def assign_permission_to_role(self, role_id, permission_id):
        try:
            cursor = self.conn.cursor()
            cursor.execute(""" INSERT INTO RolePermissions (role_id, permission_id) VALUES (?, ?)""", (role_id, permission_id))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error assigning permission: {e}")
            return False

    def remove_permission_from_role(self, role_id, permission_id):
        try:
            cursor = self.conn.cursor()
            cursor.execute(""" DELETE FROM RolePermissions WHERE role_id=? AND permission_id=? """, (role_id, permission_id))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error removing permission: {e}")
            return False

    def clear_role_permissions(self, role_id):
        try:
            cursor = self.conn.cursor()
            cursor.execute(""" DELETE FROM RolePermissions WHERE role_id=? """, (role_id,))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error clearing permissions: {e}")
            return False
        
        
    def get_all_permissions(self):
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, permission_name FROM permissions")
            return cursor.fetchall()
        