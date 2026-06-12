import mysql.connector

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': ''
}

def reset():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        print("Recreating database from scratch...")
        
        with open('database.sql', 'r') as f:
            sql_file = f.read()
            # Split by semicolon to run individual commands
            commands = sql_file.split(';')
            for command in commands:
                if command.strip():
                    cursor.execute(command)
        
        conn.commit()
        print("Database recreated successfully!")
        print("Default Login: developer / dev123")
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    reset()
