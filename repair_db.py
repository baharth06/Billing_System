import mysql.connector

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'billing_system'
}

def repair():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        print("Repairing Database...")

        # 1. Fix Users Table roles and shop_id
        cursor.execute("ALTER TABLE users MODIFY COLUMN role ENUM('developer', 'owner', 'cashier')")
        
        cursor.execute("SHOW COLUMNS FROM users LIKE 'shop_id'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN shop_id INT AFTER id")
            print("- Added shop_id to users")

        # 2. Fix Products Table
        cursor.execute("SHOW COLUMNS FROM products LIKE 'shop_id'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE products ADD COLUMN shop_id INT AFTER id")
            print("- Added shop_id to products")

        # 3. Fix Bills Table
        cursor.execute("SHOW COLUMNS FROM bills LIKE 'shop_id'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE bills ADD COLUMN shop_id INT AFTER id")
            print("- Added shop_id to bills")

        cursor.execute("SHOW COLUMNS FROM bills LIKE 'cashier_id'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE bills ADD COLUMN cashier_id INT AFTER shop_id")
            print("- Added cashier_id to bills")

        conn.commit()
        print("Repair Complete!")
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    repair()
