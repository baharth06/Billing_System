import mysql.connector

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'billing_system'
}

def migrate():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Check if column already exists
        cursor.execute("SHOW COLUMNS FROM products LIKE 'unit'")
        result = cursor.fetchone()
        
        if not result:
            print("Adding 'unit' column to 'products' table...")
            cursor.execute("ALTER TABLE products ADD COLUMN unit VARCHAR(20) DEFAULT 'pcs' AFTER product_name")
            conn.commit()
            print("Migration successful!")
        else:
            print("Column 'unit' already exists.")
            
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Migration failed: {e}")

if __name__ == '__main__':
    migrate()
