import mysql.connector

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'billing_system'
}

def upgrade():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)
        
        print("Starting Database Upgrade for Multi-Shop Support...")

        # 1. Update Users Table (Add shop_id and update roles)
        print("- Updating 'users' table...")
        cursor.execute("ALTER TABLE users MODIFY COLUMN role ENUM('developer', 'owner', 'cashier') DEFAULT 'cashier'")
        
        cursor.execute("SHOW COLUMNS FROM users LIKE 'shop_id'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE users ADD COLUMN shop_id INT AFTER id")

        # 2. Update Products Table
        print("- Updating 'products' table...")
        cursor.execute("SHOW COLUMNS FROM products LIKE 'shop_id'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE products ADD COLUMN shop_id INT AFTER id")

        # 3. Update Bills Table
        print("- Updating 'bills' table...")
        cursor.execute("SHOW COLUMNS FROM bills LIKE 'shop_id'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE bills ADD COLUMN shop_id INT AFTER id")
        
        cursor.execute("SHOW COLUMNS FROM bills LIKE 'cashier_id'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE bills ADD COLUMN cashier_id INT AFTER shop_id")

        # 4. Migrate existing data (Legacy support)
        # Find the first shop if any exists
        cursor.execute("SELECT id FROM shop_details LIMIT 1")
        primary_shop = cursor.fetchone()
        
        if primary_shop:
            shop_id = primary_shop['id']
            print(f"- Assigning legacy data to Shop ID: {shop_id}")
            cursor.execute("UPDATE users SET shop_id = %s WHERE role != 'developer'", (shop_id,))
            cursor.execute("UPDATE products SET shop_id = %s WHERE shop_id IS NULL", (shop_id,))
            cursor.execute("UPDATE bills SET shop_id = %s WHERE shop_id IS NULL", (shop_id,))
            # Update the existing admin to 'owner'
            cursor.execute("UPDATE users SET role = 'owner' WHERE role = 'admin'")
        
        conn.commit()
        print("Upgrade Successful!")
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Upgrade Failed: {e}")

if __name__ == '__main__':
    upgrade()
