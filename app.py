from flask import Flask, render_template, redirect, url_for, session, flash, request, jsonify
import mysql.connector
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import secrets
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(16))

# Database Configuration (XAMPP Defaults)
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'billing_system'
}

def get_db():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        return None

def get_current_shop_id():
    return getattr(current_user, 'shop_id', None) or session.get('shop_id')

def parse_positive_int(value, default=1):
    try:
        parsed = int(value)
        return parsed if parsed > 0 else default
    except (ValueError, TypeError):
        return default

bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# User Model for Flask-Login
class User(UserMixin):
    def __init__(self, id, username, role, shop_id=None):
        self.id = id
        self.username = username
        self.role = role
        self.shop_id = shop_id

@login_manager.user_loader
def load_user(user_id):
    conn = get_db()
    if not conn: return None
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, username, role, shop_id FROM users WHERE id = %s", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    if user:
        return User(user['id'], user['username'], user['role'], user['shop_id'])
    return None

# Role Requirement Decorator
from functools import wraps
def role_required(roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            if current_user.role not in roles:
                flash("Access denied: Insufficient permissions.", "danger")
                # Redirect to their specific home
                if current_user.role == 'developer': return redirect(url_for('developer_dashboard'))
                if current_user.role == 'owner': return redirect(url_for('owner_dashboard'))
                return redirect(url_for('pos_billing'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Context Processor to make shop details available in all templates
@app.context_processor
def inject_shop_details():
    try:
        conn = get_db()
        if not conn: return dict(shop_info=None)
        cursor = conn.cursor(dictionary=True)
        shop_id = get_current_shop_id()
        if shop_id:
            cursor.execute("SELECT * FROM shops WHERE id = %s", (shop_id,))
        else:
            cursor.execute("SELECT * FROM shops LIMIT 1")
        shop = cursor.fetchone()
        cursor.close()
        conn.close()
        return dict(shop_info=shop)
    except:
        return dict(shop_info=None)

# Basic Routes
@app.route('/')
def index():
    # Check if shop is setup
    try:
        conn = get_db()
        if not conn:
            return "Could not connect to database. Please ensure MySQL is running."
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM shops")
        count = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        if count == 0:
            return redirect(url_for('setup'))
    except Exception as e:
        return f"Database Error: {e}. Please ensure MySQL is running and database 'billing_system' is created using database.sql"

    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('dashboard'))

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    # Check if already setup
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM shops")
    count = cursor.fetchone()[0]
    if count > 0:
        cursor.close()
        conn.close()
        return redirect(url_for('login'))

    if request.method == 'POST':
        shop_name = request.form['shop_name']
        owner_name = request.form['owner_name']
        address = request.form['address']
        phone = request.form['phone']
        gst = request.form.get('gst_number', '')
        
        admin_username = request.form['admin_username']
        admin_password = bcrypt.generate_password_hash(request.form['admin_password']).decode('utf-8')

        cursor.execute("INSERT INTO shops (shop_name, owner_name, address, phone, gst_number) VALUES (%s, %s, %s, %s, %s)",
                       (shop_name, owner_name, address, phone, gst))
        shop_id = cursor.lastrowid
        cursor.execute("INSERT INTO users (shop_id, username, password, role) VALUES (%s, %s, %s, 'owner')", (shop_id, admin_username, admin_password))
        conn.commit()
        cursor.close()
        conn.close()
        
        flash("Setup completed successfully! Please login.", "success")
        return redirect(url_for('login'))
    
    cursor.close()
    conn.close()
    return render_template('setup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        password_ok = False
        if user:
            try:
                password_ok = bcrypt.check_password_hash(user['password'], password)
            except ValueError:
                # Backward compatibility for very old plain-text dev records.
                password_ok = user['password'] == password

        if user and password_ok:
            user_obj = User(user['id'], user['username'], user['role'], user['shop_id'])
            login_user(user_obj)
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['shop_id'] = user['shop_id']
            
            # Multi-Role Redirection
            if user['role'] == 'developer':
                return redirect(url_for('developer_dashboard'))
            elif user['role'] == 'owner':
                return redirect(url_for('owner_dashboard'))
            else:
                return redirect(url_for('pos_billing'))
        else:
            flash("Invalid username or password", "danger")
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Helper to redirect to specific dashboard
    if current_user.role == 'developer': return redirect(url_for('developer_dashboard'))
    return redirect(url_for('owner_dashboard'))

# --- DEVELOPER SECTION ---
@app.route('/developer/dashboard')
@role_required(['developer'])
def developer_dashboard():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) as total_shops FROM shops")
    stats = cursor.fetchone()
    cursor.execute("SELECT COUNT(*) as total_users FROM users WHERE role='owner'")
    stats['total_owners'] = cursor.fetchone()['total_users']
    cursor.execute("SELECT SUM(net_amount) as total_revenue FROM bills")
    stats['total_revenue'] = cursor.fetchone()['total_revenue'] or 0
    
    cursor.execute("SELECT * FROM shops ORDER BY created_at DESC")
    shops = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('developer_dashboard.html', stats=stats, shops=shops)

@app.route('/developer/add_shop', methods=['POST'])
@role_required(['developer'])
def add_shop():
    shop_name = request.form['shop_name']
    owner_name = request.form['owner_name']
    address = request.form['address']
    phone = request.form['phone']
    gst = request.form.get('gst_number', '')
    
    username = request.form['username']
    password = bcrypt.generate_password_hash(request.form['password']).decode('utf-8')

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO shops (shop_name, owner_name, address, phone, gst_number) VALUES (%s, %s, %s, %s, %s)", 
                   (shop_name, owner_name, address, phone, gst))
    shop_id = cursor.lastrowid
    cursor.execute("INSERT INTO users (shop_id, username, password, role) VALUES (%s, %s, %s, 'owner')", (shop_id, username, password))
    conn.commit()
    cursor.close()
    conn.close()
    flash("Shop and Owner account created!", "success")
    return redirect(url_for('developer_dashboard'))

# --- OWNER SECTION ---
@app.route('/owner/dashboard')
@role_required(['owner'])
def owner_dashboard():
    shop_id = current_user.shop_id
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    # Shop-specific stats
    cursor.execute("""
        SELECT SUM(total_amount) as today_sales, SUM(profit) as today_profit, COUNT(*) as today_bills
        FROM bills WHERE shop_id = %s AND DATE(created_at) = CURDATE()
    """, (shop_id,))
    stats = cursor.fetchone()
    
    cursor.execute("SELECT COUNT(*) as total_products FROM products WHERE shop_id = %s", (shop_id,))
    stats['total_products'] = cursor.fetchone()['total_products']
    
    cursor.execute("SELECT product_name, stock_quantity FROM products WHERE shop_id = %s AND stock_quantity <= 5 LIMIT 10", (shop_id,))
    low_stock = cursor.fetchall()

    # Chart Data (Last 7 Days)
    cursor.execute("""
        SELECT DATE(created_at) as date, SUM(total_amount) as total 
        FROM bills WHERE shop_id = %s GROUP BY DATE(created_at) ORDER BY DATE(created_at) DESC LIMIT 7
    """, (shop_id,))
    chart_res = cursor.fetchall()
    chart_res.reverse()
    chart_data = {'labels': [r['date'].strftime('%d %b') for r in chart_res], 'values': [float(r['total']) for r in chart_res]}

    cursor.close()
    conn.close()
    return render_template('owner_dashboard.html', stats=stats, low_stock=low_stock, chart_data=chart_data)

@app.route('/owner/staff', methods=['GET', 'POST'])
@role_required(['owner'])
def manage_staff():
    shop_id = current_user.shop_id
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        username = request.form['username']
        password = bcrypt.generate_password_hash(request.form['password']).decode('utf-8')
        try:
            cursor.execute("INSERT INTO users (shop_id, username, password, role) VALUES (%s, %s, %s, 'cashier')", (shop_id, username, password))
            conn.commit()
            flash("Cashier account created!", "success")
        except mysql.connector.Error:
            conn.rollback()
            flash("Could not create cashier. Username may already exist.", "danger")
        return redirect(url_for('manage_staff'))

    cursor.execute("SELECT id, username, created_at FROM users WHERE shop_id = %s AND role = 'cashier'", (shop_id,))
    staff = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('manage_staff.html', staff=staff)

# --- PRODUCT MANAGEMENT ---
@app.route('/products', methods=['GET', 'POST'])
@role_required(['owner'])
def manage_products():
    shop_id = current_user.shop_id
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        # Add product logic
        name = request.form['name']
        unit = request.form['unit']
        category = request.form['category']
        barcode = request.form['barcode'] if request.form['barcode'].strip() != "" else None
        try:
            cost = float(request.form['cost_price'])
            selling = float(request.form['selling_price'])
            stock = parse_positive_int(request.form['stock'], default=0)
            if cost < 0 or selling < 0:
                raise ValueError("Invalid price")
            cursor.execute("""
                INSERT INTO products (shop_id, product_name, unit, category, barcode, cost_price, selling_price, stock_quantity)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (shop_id, name, unit, category, barcode, cost, selling, stock))
            conn.commit()
            flash("Product added successfully", "success")
        except (ValueError, mysql.connector.Error):
            conn.rollback()
            flash("Failed to add product. Check inputs / barcode uniqueness.", "danger")
        cursor.close()
        conn.close()
        return redirect(url_for('manage_products'))

    cursor.execute("SELECT * FROM products WHERE shop_id = %s ORDER BY id DESC", (shop_id,))
    products = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('products.html', products=products)

@app.route('/edit_product/<int:id>', methods=['POST'])
@role_required(['owner'])
def edit_product(id):
    shop_id = current_user.shop_id
    conn = get_db()
    cursor = conn.cursor()
    name = request.form['name']
    unit = request.form['unit']
    category = request.form['category']
    barcode = request.form['barcode'] if request.form['barcode'].strip() != "" else None
    try:
        cost = float(request.form['cost_price'])
        selling = float(request.form['selling_price'])
        stock = parse_positive_int(request.form['stock'], default=0)
        cursor.execute("""
            UPDATE products 
            SET product_name=%s, unit=%s, category=%s, barcode=%s, cost_price=%s, selling_price=%s, stock_quantity=%s
            WHERE id=%s AND shop_id=%s
        """, (name, unit, category, barcode, cost, selling, stock, id, shop_id))
        conn.commit()
        flash("Product updated", "success")
    except (ValueError, mysql.connector.Error):
        conn.rollback()
        flash("Failed to update product. Check inputs / barcode uniqueness.", "danger")
    cursor.close()
    conn.close()
    return redirect(url_for('manage_products'))

@app.route('/delete_product/<int:id>')
@role_required(['owner'])
def delete_product(id):
    shop_id = current_user.shop_id
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id=%s AND shop_id=%s", (id, shop_id))
    conn.commit()
    cursor.close()
    conn.close()
    flash("Product deleted", "danger")
    return redirect(url_for('manage_products'))

# --- POS BILLING ---
@app.route('/billing')
@role_required(['owner', 'cashier'])
def pos_billing():
    return render_template('billing.html')

@app.route('/api/search_product')
@role_required(['owner', 'cashier'])
def search_product():
    query = request.args.get('query', '')
    shop_id = get_current_shop_id()
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT * FROM products 
        WHERE shop_id = %s AND stock_quantity > 0 AND (product_name LIKE %s OR barcode = %s)
        ORDER BY product_name ASC
        LIMIT 20
    """, (shop_id, f"%{query}%", query))
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return {'products': results}

@app.route('/api/generate_bill', methods=['POST'])
@role_required(['owner', 'cashier'])
def generate_bill():
    data = request.json or {}
    items = data.get('items', [])
    
    shop_id = get_current_shop_id()
    cashier_id = current_user.id

    if not items:
        return jsonify({'success': False, 'message': 'Bill is empty'}), 400

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    try:
        subtotal = 0.0
        total_profit = 0.0
        normalized_items = []

        for item in items:
            cursor.execute("""
                SELECT id, cost_price, selling_price, stock_quantity
                FROM products
                WHERE id = %s AND shop_id = %s
                FOR UPDATE
            """, (item['id'], shop_id))
            prod = cursor.fetchone()
            qty = parse_positive_int(item.get('quantity'), default=0)
            if not prod or qty <= 0:
                raise ValueError("Invalid bill item")
            if qty > int(prod['stock_quantity']):
                return jsonify({
                    'success': False,
                    'message': f"Insufficient stock for product ID {prod['id']}"
                }), 400

            price = float(prod['selling_price'])
            line_subtotal = price * qty
            subtotal += line_subtotal
            total_profit += (price - float(prod['cost_price'])) * qty
            normalized_items.append({
                'id': prod['id'],
                'quantity': qty,
                'price': price,
                'subtotal': line_subtotal
            })

        tax = round(subtotal * 0.18, 2)
        net_total = round(subtotal + tax, 2)
        subtotal = round(subtotal, 2)
        total_profit = round(total_profit, 2)

        bill_no = f"BILL-{secrets.token_hex(4).upper()}"
        cursor.execute("""
            INSERT INTO bills (shop_id, cashier_id, bill_no, total_amount, tax, net_amount, profit)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (shop_id, cashier_id, bill_no, subtotal, tax, net_total, total_profit))
        bill_id = cursor.lastrowid

        for item in normalized_items:
            cursor.execute("""
                INSERT INTO bill_items (bill_id, product_id, quantity, price, subtotal)
                VALUES (%s, %s, %s, %s, %s)
            """, (bill_id, item['id'], item['quantity'], item['price'], item['subtotal']))
            cursor.execute(
                "UPDATE products SET stock_quantity = stock_quantity - %s WHERE id = %s AND shop_id = %s",
                (item['quantity'], item['id'], shop_id)
            )

        conn.commit()
        return jsonify({'success': True, 'bill_no': bill_no, 'bill_id': bill_id})
    except ValueError as exc:
        conn.rollback()
        return jsonify({'success': False, 'message': str(exc)}), 400
    except mysql.connector.Error:
        conn.rollback()
        return jsonify({'success': False, 'message': 'Bill generation failed'}), 500
    finally:
        cursor.close()
        conn.close()

# --- REPORTS & ANALYTICS ---
@app.route('/reports')
@role_required(['owner'])
def sales_reports():
    shop_id = current_user.shop_id
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM bills WHERE shop_id = %s ORDER BY created_at DESC", (shop_id,))
    bills = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('reports.html', bills=bills)

@app.route('/analytics')
@login_required
def analytics_view():
    return render_template('analytics.html')

@app.route('/settings', methods=['GET', 'POST'])
@role_required(['owner'])
def settings():
    shop_id = current_user.shop_id
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        shop_name = request.form['shop_name']
        owner_name = request.form['owner_name']
        address = request.form['address']
        phone = request.form['phone']
        gst = request.form['gst_number']
        
        cursor.execute("""
            UPDATE shops
            SET shop_name=%s, owner_name=%s, address=%s, phone=%s, gst_number=%s
            WHERE id = %s
        """, (shop_name, owner_name, address, phone, gst, shop_id))
        conn.commit()
        flash("Shop details updated successfully!", "success")
        return redirect(url_for('settings'))

    cursor.close()
    conn.close()
    return render_template('settings.html')

if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG', '1') == '1')
