# test_connection.py
import configparser
import os
import mysql.connector
import pyodbc
import bcrypt
import sys

def get_connection():
        config = configparser.ConfigParser()

        if not os.path.exists("config.ini"):
            raise FileNotFoundError("Missing config.ini")

        config.read("config.ini")

        server = config["database"]["server"]
        database = config["database"]["database"]
            
        conn_str = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={server};"
            f"DATABASE={database};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
            "Encrypt=yes;"
            "Connection Timeout=5;"
        )

        return pyodbc.connect(conn_str)

# config_path = os.path.join(os.path.dirname(__file__), "config.ini")

base_path = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(base_path, "config.ini")
print("Looking for config at:", config_path)
print("File exists?", os.path.exists(config_path))

config = configparser.ConfigParser()
read_files = config.read(config_path)
print("Files actually read:", read_files)
print("Sections found:", config.sections())

MYSQL_CONFIG = {
    "host": config["mysql"]["host"],
    "port": int(config["mysql"]["port"]),
    "user": config["mysql"]["user"],
    "password": config["mysql"]["password"],
    "database": config["mysql"]["database"],
}

try:
    conn = mysql.connector.connect(**MYSQL_CONFIG)
    print("✅ Connected successfully to:", MYSQL_CONFIG["database"])

    cursor = conn.cursor()
    cursor.execute("SHOW TABLES;")
    tables = cursor.fetchall()
    print("Tables found:", tables)

    conn.close()

except mysql.connector.Error as e:
    print("❌ Connection failed:", e)
    
    

def get_fms_profile(username):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
                       SELECT id, name, user_id, pamana_username, user_type, office, User_Management, Data_Lists,
                       Fund_Monitoring, Budget_Staff_Interface, Accounting_Staff_Interface, Client_User_Interface, About_Us
                       FROM users 
                       WHERE pamana_username = ? 
                       """, username)
        row = cursor.fetchone()
        columns = [col[0] for col in cursor.description]
        conn.close()
        
        if not row:
            return None
        return dict(zip(columns, row))
    
    except pyodbc.Error as e:
        print(f"Sql Server connection error {e}")
        return None
    
    
def authenticate_user(username, password):
    try:
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, username, password_hash, email, status FROM user WHERE username = %s",
            (username,)
        )
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if not user:
            return False, "Username not found", None
        if user["status"] != 10:
            return False, "Account is inactive", None

        stored_hash = user["password_hash"]
        if stored_hash.startswith("$2y$"):
            stored_hash = "$2b$" + stored_hash[4:]
        if not bcrypt.checkpw(password.encode(), stored_hash.encode()):
            return False, "Incorrect password", None

        return True, "Success", user

    except mysql.connector.Error as e:
        return False, f"MySQL connection error: {e}", None
    
    
if __name__ == "__main__":
    success, message, user = authenticate_user("nm.admin", "nationalmuseum")
    print("Success:", success)
    print("Message:", message)
    print("User:", user)