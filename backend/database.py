
import sqlite3

# Database connection
DB_NAME = "ecommerce.db"


# 1. Create database and table
def init_db():

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            product_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            status TEXT DEFAULT 'Booked',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()

    print("E-commerce database is ready!")


# 2. Save new order
def add_order(customer_name, product_name, price, quantity):

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO orders
        (customer_name, product_name, price, quantity)
        VALUES (?, ?, ?, ?)
    """, (customer_name, product_name, price, quantity))

    order_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return order_id


# 3. View all orders
def get_orders():

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM orders")

    orders = cursor.fetchall()

    conn.close()

    return orders


# 4. Cancel an order
def cancel_order(order_id):

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE orders
        SET status = 'Cancelled'
        WHERE order_id = ?
        AND status = 'Booked'
    """, (order_id,))

    updated = cursor.rowcount

    conn.commit()
    conn.close()

    return updated > 0


# 5. Initialize database
if __name__ == "__main__":
    init_db()
