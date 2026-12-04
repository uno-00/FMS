import configparser 
import os
import sys
import pyodbc

def get_connection():
        config = configparser.ConfigParser()

        if not os.path.exists("config.ini"):
            raise FileNotFoundError("Missing config.ini")

        config.read("config.ini")

        server = config["database"]["server"]
        database = config["database"]["database"]

        # print("SERVER:", server)
        # print("DATABASE:", database)    
            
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

def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)