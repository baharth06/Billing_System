import mysql.connector

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'billing_system'
}

def fix():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Check if shops exists
        cursor.execute("SHOW TABLES LIKE 'shops'")
        if not cursor.fetchone():
            print("Renaming shop_details to shops...")
            cursor.execute("RENAME TABLE shop_details TO shops")
            conn.commit()
            print("Renamed successfully!")
        else:
            print("Table 'shops' already exists.")
            
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    fix()
