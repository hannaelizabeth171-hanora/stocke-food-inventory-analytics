
import sqlite3
from datetime import date, timedelta

DB_NAME = "food_expiry.db"


def connect():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT UNIQUE NOT NULL,
            category TEXT,
            unit TEXT,
            selling_price REAL,
            cost_price REAL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS batches (
            batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            batch_code TEXT,
            quantity INTEGER,
            received_date TEXT,
            expiry_date TEXT,
            FOREIGN KEY(product_id) REFERENCES products(product_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            quantity INTEGER,
            sale_date TEXT,
            unit_price REAL,
            FOREIGN KEY(product_id) REFERENCES products(product_id)
        )
    """)

    conn.commit()
    conn.close()


def add_product(name, category, unit, selling_price, cost_price):
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO products
        (product_name, category, unit, selling_price, cost_price)
        VALUES (?, ?, ?, ?, ?)
    """, (name, category, unit, selling_price, cost_price))

    conn.commit()
    conn.close()


def get_products():
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM products")
    rows = cursor.fetchall()

    conn.close()
    return rows


def add_batch(product_id, batch_code, quantity,
              received_date, expiry_date):

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO batches
        (product_id, batch_code, quantity,
         received_date, expiry_date)
        VALUES (?, ?, ?, ?, ?)
    """, (
        product_id, batch_code, quantity,
        received_date, expiry_date
    ))

    conn.commit()
    conn.close()


def get_inventory():
    conn = connect()

    query = """
        SELECT
            b.batch_id,
            p.product_name,
            p.category,
            p.unit,
            p.selling_price,
            p.cost_price,
            b.batch_code,
            b.quantity,
            b.received_date,
            b.expiry_date
        FROM batches b
        JOIN products p ON b.product_id = p.product_id
        ORDER BY b.expiry_date
    """

    import pandas as pd
    df = pd.read_sql_query(query, conn)

    conn.close()
    return df


def get_sales():
    conn = connect()

    query = """
        SELECT
            p.product_name,
            s.quantity,
            s.sale_date,
            s.unit_price,
            s.quantity * s.unit_price AS revenue
        FROM sales s
        JOIN products p ON s.product_id = p.product_id
        ORDER BY s.sale_date
    """

    import pandas as pd
    df = pd.read_sql_query(query, conn)

    conn.close()
    return df


def record_sale(product_id, quantity, sale_date, unit_price):
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT batch_id, quantity
        FROM batches
        WHERE product_id = ? AND quantity > 0
        ORDER BY expiry_date ASC
    """, (product_id,))

    batches = cursor.fetchall()

    available = sum(batch[1] for batch in batches)

    if quantity <= 0 or quantity > available:
        conn.close()
        raise ValueError("Invalid sale quantity or insufficient stock.")

    remaining = quantity

    # FEFO: First Expiry, First Out
    for batch_id, stock in batches:
        if remaining == 0:
            break

        deducted = min(stock, remaining)

        cursor.execute("""
            UPDATE batches
            SET quantity = quantity - ?
            WHERE batch_id = ?
        """, (deducted, batch_id))

        remaining -= deducted

    cursor.execute("""
        INSERT INTO sales
        (product_id, quantity, sale_date, unit_price)
        VALUES (?, ?, ?, ?)
    """, (product_id, quantity, sale_date, unit_price))

    conn.commit()
    conn.close()


def load_demo_data():
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]

    if count > 0:
        conn.close()
        return

    products = [
        ("Fresh Milk", "Dairy", "Cartons", 32, 24),
        ("Bread", "Bakery", "Loaves", 45, 30),
        ("Yogurt", "Dairy", "Cups", 28, 18),
        ("Orange Juice", "Beverages", "Bottles", 65, 42),
        ("Cheese", "Dairy", "Packs", 90, 65),
        ("Apples", "Fruits", "Kg", 120, 80),
        ("Eggs", "Dairy", "Dozens", 85, 60)
    ]

    cursor.executemany("""
        INSERT INTO products
        (product_name, category, unit, selling_price, cost_price)
        VALUES (?, ?, ?, ?, ?)
    """, products)

    cursor.execute("SELECT product_id FROM products")
    product_ids = [row[0] for row in cursor.fetchall()]

    today = date.today()

    for index, product_id in enumerate(product_ids):
        for batch_no in range(2):
            received = today - timedelta(days=5 + batch_no * 3)
            expiry = today + timedelta(days=3 + index * 5 + batch_no * 7)
            quantity = 20 + index * 5 + batch_no * 10

            cursor.execute("""
                INSERT INTO batches
                (product_id, batch_code, quantity,
                 received_date, expiry_date)
                VALUES (?, ?, ?, ?, ?)
            """, (
                product_id,
                f"B{index + 1}{batch_no + 1}",
                quantity,
                received.isoformat(),
                expiry.isoformat()
            ))

    conn.commit()
    conn.close()


initialize_database()
