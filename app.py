from flask import Flask, render_template, request, jsonify, Response
import sqlite3
from datetime import datetime
import csv
import io

app = Flask(__name__)
DATABASE = 'business.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            origin TEXT DEFAULT 'India',
            cost_price_inr REAL,
            cost_price_usd REAL,
            exchange_rate REAL DEFAULT 1,
            cost_price_ngn REAL,
            selling_price_ngn REAL NOT NULL,
            quantity INTEGER DEFAULT 0,
            min_stock INTEGER DEFAULT 5,
            date_received TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            customer_phone TEXT,
            sale_date TEXT DEFAULT CURRENT_TIMESTAMP,
            total_amount REAL NOT NULL,
            amount_paid REAL DEFAULT 0,
            payment_status TEXT DEFAULT 'Unpaid',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER,
            product_id INTEGER,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            total_price REAL NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES sales(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS debtor_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER,
            customer_name TEXT NOT NULL,
            amount_paid REAL NOT NULL,
            payment_date TEXT DEFAULT CURRENT_TIMESTAMP,
            payment_method TEXT DEFAULT 'Cash',
            notes TEXT,
            FOREIGN KEY (sale_id) REFERENCES sales(id)
        )
    """)

    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/dashboard')
def dashboard():
    conn = get_db()
    cursor = conn.cursor()

    today = datetime.now().strftime('%Y-%m-%d')
    month_start = datetime.now().replace(day=1).strftime('%Y-%m-%d')

    cursor.execute("SELECT COALESCE(SUM(total_amount), 0) FROM sales WHERE date(sale_date) = ?", (today,))
    today_sales = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COALESCE(SUM(total_amount), 0) FROM sales WHERE date(sale_date) >= ?", (month_start,))
    month_sales = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COALESCE(SUM(quantity * cost_price_ngn), 0) FROM products")
    stock_value = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COALESCE(SUM(total_amount - amount_paid), 0) FROM sales WHERE payment_status IN ('Unpaid', 'Partially Paid')")
    money_owed = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COUNT(*) FROM products WHERE quantity < min_stock")
    low_stock_count = cursor.fetchone()[0] or 0

    cursor.execute("SELECT s.*, COALESCE(SUM(p.amount_paid), 0) as total_paid FROM sales s LEFT JOIN debtor_payments p ON s.id = p.sale_id GROUP BY s.id ORDER BY s.sale_date DESC LIMIT 5")
    recent_sales = [dict(row) for row in cursor.fetchall()]

    cursor.execute("SELECT * FROM products WHERE quantity < min_stock ORDER BY quantity ASC")
    low_stock = [dict(row) for row in cursor.fetchall()]

    cursor.execute("SELECT customer_name, SUM(total_amount - amount_paid) as amount_owed, COUNT(*) as invoice_count FROM sales WHERE payment_status IN ('Unpaid', 'Partially Paid') GROUP BY customer_name ORDER BY amount_owed DESC LIMIT 5")
    top_debtors = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return jsonify({
        'today_sales': today_sales,
        'month_sales': month_sales,
        'stock_value': stock_value,
        'money_owed': money_owed,
        'low_stock_count': low_stock_count,
        'recent_sales': recent_sales,
        'low_stock': low_stock,
        'top_debtors': top_debtors
    })

@app.route('/api/products', methods=['GET', 'POST'])
def products():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.json
        cursor.execute("INSERT INTO products (sku, name, origin, cost_price_inr, cost_price_usd, exchange_rate, cost_price_ngn, selling_price_ngn, quantity, min_stock, date_received) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (data['sku'], data['name'], data.get('origin', 'India'), data.get('cost_price_inr'), data.get('cost_price_usd'), data.get('exchange_rate', 1), data.get('cost_price_ngn'), data['selling_price_ngn'], data['quantity'], data.get('min_stock', 5), data.get('date_received', datetime.now().strftime('%Y-%m-%d'))))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Product added'})

    cursor.execute("SELECT * FROM products ORDER BY name")
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(products)

@app.route('/api/products/<int:id>', methods=['PUT', 'DELETE'])
def product_detail(id):
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'PUT':
        data = request.json
        cursor.execute("UPDATE products SET sku=?, name=?, origin=?, cost_price_inr=?, cost_price_usd=?, exchange_rate=?, cost_price_ngn=?, selling_price_ngn=?, quantity=?, min_stock=?, date_received=? WHERE id=?",
            (data['sku'], data['name'], data.get('origin', 'India'), data.get('cost_price_inr'), data.get('cost_price_usd'), data.get('exchange_rate', 1), data.get('cost_price_ngn'), data['selling_price_ngn'], data['quantity'], data.get('min_stock', 5), data.get('date_received'), id))
        conn.commit()
        conn.close()
        return jsonify({'success': True})

    elif request.method == 'DELETE':
        cursor.execute("DELETE FROM products WHERE id=?", (id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})

@app.route('/api/sales', methods=['GET', 'POST'])
def sales():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.json
        invoice = f"INV-{datetime.now().strftime('%Y%m%d')}-{datetime.now().strftime('%H%M%S')}"

        cursor.execute("INSERT INTO sales (invoice_number, customer_name, customer_phone, total_amount, amount_paid, payment_status, sale_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (invoice, data['customer_name'], data.get('customer_phone'), data['total_amount'], data.get('amount_paid', 0), data.get('payment_status', 'Unpaid'), data.get('sale_date', datetime.now().strftime('%Y-%m-%d'))))

        sale_id = cursor.lastrowid

        for item in data['items']:
            cursor.execute("INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, total_price) VALUES (?, ?, ?, ?, ?)",
                (sale_id, item['product_id'], item['quantity'], item['unit_price'], item['total_price']))
            cursor.execute("UPDATE products SET quantity = quantity - ? WHERE id = ?", (item['quantity'], item['product_id']))

        if data.get('amount_paid', 0) > 0:
            cursor.execute("INSERT INTO debtor_payments (sale_id, customer_name, amount_paid, payment_date, payment_method) VALUES (?, ?, ?, ?, ?)",
                (sale_id, data['customer_name'], data['amount_paid'], data.get('sale_date', datetime.now().strftime('%Y-%m-%d')), 'Initial Payment'))

        conn.commit()
        conn.close()
        return jsonify({'success': True, 'invoice': invoice})

    cursor.execute("SELECT s.*, COALESCE(SUM(p.amount_paid), 0) as total_paid, (s.total_amount - COALESCE(SUM(p.amount_paid), 0)) as balance FROM sales s LEFT JOIN debtor_payments p ON s.id = p.sale_id GROUP BY s.id ORDER BY s.sale_date DESC")
    sales = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(sales)

@app.route('/api/sales/<int:id>')
def sale_detail(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sales WHERE id=?", (id,))
    sale = dict(cursor.fetchone())
    cursor.execute("SELECT si.*, p.name as product_name, p.sku FROM sale_items si JOIN products p ON si.product_id = p.id WHERE si.sale_id=?", (id,))
    items = [dict(row) for row in cursor.fetchall()]
    cursor.execute("SELECT * FROM debtor_payments WHERE sale_id=? ORDER BY payment_date DESC", (id,))
    payments = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify({'sale': sale, 'items': items, 'payments': payments})

@app.route('/api/payments', methods=['GET', 'POST'])
def payments():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        data = request.json
        cursor.execute("INSERT INTO debtor_payments (sale_id, customer_name, amount_paid, payment_date, payment_method, notes) VALUES (?, ?, ?, ?, ?, ?)",
            (data['sale_id'], data['customer_name'], data['amount_paid'], data.get('payment_date', datetime.now().strftime('%Y-%m-%d')), data.get('payment_method', 'Cash'), data.get('notes', '')))

        cursor.execute("SELECT total_amount FROM sales WHERE id=?", (data['sale_id'],))
        total = cursor.fetchone()[0]
        cursor.execute("SELECT COALESCE(SUM(amount_paid), 0) FROM debtor_payments WHERE sale_id=?", (data['sale_id'],))
        paid = cursor.fetchone()[0]

        if paid >= total:
            status = 'Fully Paid'
        elif paid > 0:
            status = 'Partially Paid'
        else:
            status = 'Unpaid'

        cursor.execute("UPDATE sales SET amount_paid=?, payment_status=? WHERE id=?", (paid, status, data['sale_id']))
        conn.commit()
        conn.close()
        return jsonify({'success': True})

    cursor.execute("SELECT * FROM debtor_payments ORDER BY payment_date DESC")
    payments = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(payments)

@app.route('/api/debtors')
def debtors():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT s.customer_name, s.customer_phone, COUNT(*) as total_invoices, SUM(s.total_amount) as total_sales, SUM(s.total_amount - COALESCE((SELECT SUM(amount_paid) FROM debtor_payments WHERE sale_id = s.id), 0)) as amount_owed FROM sales s WHERE s.payment_status IN ('Unpaid', 'Partially Paid') GROUP BY s.customer_name ORDER BY amount_owed DESC")
    debtors = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(debtors)

@app.route('/api/debtors/<name>')
def debtor_detail(name):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT s.*, (s.total_amount - COALESCE(SUM(p.amount_paid), 0)) as balance FROM sales s LEFT JOIN debtor_payments p ON s.id = p.sale_id WHERE s.customer_name = ? AND s.payment_status IN ('Unpaid', 'Partially Paid') GROUP BY s.id ORDER BY s.sale_date DESC", (name,))
    invoices = [dict(row) for row in cursor.fetchall()]
    cursor.execute("SELECT p.*, s.invoice_number FROM debtor_payments p JOIN sales s ON p.sale_id = s.id WHERE p.customer_name = ? ORDER BY p.payment_date DESC", (name,))
    payments = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify({'invoices': invoices, 'payments': payments})

@app.route('/api/backup')
def backup():
    conn = get_db()
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(['=== PRODUCTS ==='])
    writer.writerow(['ID', 'SKU', 'Name', 'Origin', 'Cost (INR)', 'Cost (USD)', 'Exchange Rate', 'Cost (NGN)', 'Selling Price (NGN)', 'Quantity', 'Min Stock', 'Date Received'])
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products")
    for row in cursor.fetchall():
        writer.writerow(row)

    writer.writerow([])
    writer.writerow(['=== SALES ==='])
    writer.writerow(['ID', 'Invoice', 'Customer', 'Phone', 'Date', 'Total', 'Paid', 'Status'])
    cursor.execute("SELECT id, invoice_number, customer_name, customer_phone, sale_date, total_amount, amount_paid, payment_status FROM sales")
    for row in cursor.fetchall():
        writer.writerow(row)

    writer.writerow([])
    writer.writerow(['=== SALE ITEMS ==='])
    writer.writerow(['ID', 'Sale ID', 'Product ID', 'Quantity', 'Unit Price', 'Total Price'])
    cursor.execute("SELECT * FROM sale_items")
    for row in cursor.fetchall():
        writer.writerow(row)

    writer.writerow([])
    writer.writerow(['=== PAYMENTS ==='])
    writer.writerow(['ID', 'Sale ID', 'Customer', 'Amount', 'Date', 'Method', 'Notes'])
    cursor.execute("SELECT * FROM debtor_payments")
    for row in cursor.fetchall():
        writer.writerow(row)

    conn.close()
    output.seek(0)
    return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=business_backup.csv'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
