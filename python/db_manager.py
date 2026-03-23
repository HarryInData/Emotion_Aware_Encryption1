import mysql.connector
from mysql.connector import Error

class DatabaseManager:
    def __init__(self, host="localhost", user="root", password="9V5<USJ6", database="opticrypt_db"):
        self.host = host
        self.user = user
        self.password = password
        self.database = database

    def connect(self):
        """Creates and returns a connection to the MySQL database."""
        try:
            conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            if conn.is_connected():
                return conn
        except Error as e:
            print(f"Error connecting to MySQL: {e}")
            return None

    def get_all_users(self):
        """Fetches all users for our Streamlit dropdown."""
        conn = self.connect()
        if not conn:
            return []
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT user_id, username, role_id FROM users;")
        users = cursor.fetchall()
        
        cursor.close()
        conn.close()
        return users