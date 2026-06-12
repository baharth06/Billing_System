import mysql.connector
from flask_bcrypt import Bcrypt
from flask import Flask

app = Flask(__name__)
bcrypt = Bcrypt(app)

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'billing_system'
}

def create_dev():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        username = 'developer'
        password = bcrypt.generate_password_hash('dev123').decode('utf-8')
        
        # Check if exists
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            print("Developer account already exists.")
        else:
            cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, 'developer')", (username, password))
            conn.commit()
            print("Developer account created!")
            print(f"Username: {username}")
            print(f"Password: dev123")
            
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    create_dev()
