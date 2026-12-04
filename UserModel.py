from database.database_connection import get_connection


class UserModel:
    def __init__(self):
        self.conn = get_connection()

    def get_user_by_id(self, user_id):
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT name, user_type,
                    User_Management, Data_Lists, Fund_Monitoring,
                    Budget_Staff_Interface, Accounting_Staff_Interface,
                    Client_User_Interface, About_Us, Allotment_List, Chief_Administrative_Officer
                FROM dbo.users
                WHERE id=?
            """, (user_id,))
            return cursor.fetchone()
        except Exception as e:
            print(e)
            return None

    def update_user_permissions(self, user_id, values):
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                UPDATE dbo.users
                SET 
                    User_Management=?,
                    Data_Lists=?,
                    Fund_Monitoring=?,
                    Budget_Staff_Interface=?,
                    Accounting_Staff_Interface=?,
                    Client_User_Interface=?,
                    About_Us=?, 
                    Allotment_LIst=?,
                    Chief_Administrative_Officer=?
                WHERE id=?
            """, (*values, user_id))

            self.conn.commit()
            return True
        except Exception as e:
            print(e)
            return False

    def load_users_table(self):
        try:
            cursor = self.conn.cursor()

            cursor.execute("""
                SELECT id, name, user_id, user_type, office,
                       User_Management, Data_Lists, Fund_Monitoring,
                       Budget_Staff_Interface, Accounting_Staff_Interface,
                       Client_User_Interface, About_Us, Allotment_List, Chief_Administrative_Officer
                FROM dbo.users
                ORDER BY name
            """)

            return cursor.fetchall()

        except Exception as e:
            print(e)
            return []
        
        
        
    def update_user_with_role(self, user_id, role_name, values):
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                UPDATE dbo.users
                SET user_type = ?, User_Management = ?, Data_Lists = ?, 
                Fund_Monitoring = ?, Budget_Staff_Interface = ?, 
                Accounting_Staff_Interface = ?, 
                Client_User_Interface = ?, About_Us = ?, Allotment_List = ?, Chief_Administrative_Officer=?
                WHERE id = ?
            """, (role_name, *values, user_id))

            self.conn.commit()
            return True
        except Exception as e:
            print(e)
            return False
        
        
    def insert_user(self, name, user_id, password, role_name, office, bits):
        try:
            cursor = self.conn.cursor()

            cursor.execute("""
                INSERT INTO users (
                    name, user_id, password, user_type, office,
                    User_Management, Data_Lists, Fund_Monitoring,
                    Budget_Staff_Interface, Accounting_Staff_Interface,
                    Client_User_Interface, About_Us, Allotment_List, Chief_Administrative_Officer
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                name, user_id, password, role_name, office,
                bits[0], bits[1], bits[2],
                bits[3], bits[4], bits[5], bits[6], bits[7], bits[8]
            ))

            self.conn.commit()
            return True

        except Exception as e:
            print("Insert error:", e)
            return False