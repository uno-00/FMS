import pyodbc
from database.database_connection import  get_connection

class RoleModels:
    def __init__(self):
        self.db_connection = get_connection()
        
        
    def getRoles(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT id, role_name FROM roles")
        
        return cursor.fetchall()
    
    def addRole(self, role_name):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            Insert into roles (role_name) VALUES (?)               
        """, (role_name,))
        self.db_connection.commit()

    def deleteRoles(self,role_id):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            DELETE from roles where id = ?
        """, (role_id,))
        self.db_connection.commit()
    
    def editRoles(self, role_id):
        cursor = self.db_connection.cursor()
        cursor.execute("""SELECT id, role_name from roles where id = ?""", (role_id,))
        return cursor.fetchone()  

    def getPermissionsByRole(self, role_id):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            SELECT permissions.id
            FROM role_permissions role_permissions
            JOIN permissions p ON role_permissions.permission_id = permissions.id
            WHERE role_permissions.role_id = ?
        """, (role_id,))
        
        return [row[0] for row in cursor.fetchall()]

    def assignPermissionToRole(self, role_id, permission_id):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            INSERT INTO role_permissions (role_id, permission_id)
            VALUES (?, ?)
        """, (role_id, permission_id))
        self.db_connection.commit()
        
    def getPermissionsByUser(self, user_id):
        cursor = self.db_connection.cursor()

        cursor.execute("""
            SELECT permissions.permission_name FROM users
            JOIN role_permissions ON users.role_id = role_permissions.role_id
            JOIN permissions 
            ON role_permissions.permission_id = permissions.id
            WHERE users.id = ?
        """, (user_id,))

        permission_rows = cursor.fetchall()

        user_permissions = [row[0]for row in permission_rows]

        return user_permissions
    
    
    def clearRolePermissions(self, role_id):
        cursor = self.db_connection.cursor()
        cursor.execute("DELETE FROM role_permissions WHERE role_id = ?",(role_id,))
        self.db_connection.commit()
    
    
# if __name__ == "__main__":
#     role = RoleModels()
#     print(role.Testing)        