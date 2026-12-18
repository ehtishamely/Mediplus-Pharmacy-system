import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).with_name("Pharmacy.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_medicines():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM Medicines ORDER BY medicine_id DESC")
    medicines = cursor.fetchall()

    conn.close()
    return medicines


def add_medicine(name, category, manufacturer, price, quantity, expiry_date):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO Medicines
        (name, category, manufacturer, price, quantity, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (name, category, manufacturer, price, quantity, expiry_date))

    conn.commit()
    conn.close()


def search_medicine(search_name):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM Medicines
        WHERE name LIKE ?
        ORDER BY name
    """, ('%' + search_name + '%',))

    medicines = cursor.fetchall()
    conn.close()
    return medicines


def update_medicine(medicine_id, name, category, manufacturer,
                    price, quantity, expiry_date):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE Medicines
        SET name = ?, category = ?, manufacturer = ?,
            price = ?, quantity = ?, expiry_date = ?
        WHERE medicine_id = ?
    """, (name, category, manufacturer, price, quantity,
          expiry_date, medicine_id))

    conn.commit()
    conn.close()


def delete_medicine(medicine_id):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM Medicines WHERE medicine_id = ?",
            (medicine_id,)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        conn.close()
        raise ValueError(
            "This medicine has sales history and cannot be deleted."
        )

    conn.close()


def get_expiry_alerts():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name, quantity, expiry_date
        FROM Medicines
        WHERE expiry_date <= date('now', '+30 days')
        ORDER BY expiry_date ASC
    """)

    alerts = cursor.fetchall()
    conn.close()
    return alerts


def get_daily_sales():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT date(sale_date), COUNT(*), SUM(total_amount)
        FROM Sales
        WHERE date(sale_date) = date('now')
        GROUP BY date(sale_date)
    """)

    sales = cursor.fetchall()
    conn.close()
    return sales


def create_sale(cart):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        total_amount = 0
        sale_items = []

        for item in cart:
            medicine_id = item["medicine_id"]
            quantity_sold = int(item["quantity"])

            cursor.execute("""
                SELECT name, price, quantity
                FROM Medicines
                WHERE medicine_id = ?
            """, (medicine_id,))

            medicine = cursor.fetchone()

            if medicine is None:
                raise ValueError("Medicine not found!")

            name, price, stock = medicine

            if quantity_sold <= 0 or quantity_sold > stock:
                raise ValueError(f"Insufficient stock for {name}!")

            subtotal = price * quantity_sold
            total_amount += subtotal

            sale_items.append({
                "medicine_id": medicine_id,
                "name": name,
                "quantity": quantity_sold,
                "price": price,
                "subtotal": subtotal
            })

        sale_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO Sales (sale_date, total_amount)
            VALUES (?, ?)
        """, (sale_date, total_amount))

        sale_id = cursor.lastrowid

        for item in sale_items:
            cursor.execute("""
                INSERT INTO Sale_Items
                (sale_id, medicine_id, quantity_sold, unit_price, subtotal)
                VALUES (?, ?, ?, ?, ?)
            """, (
                sale_id,
                item["medicine_id"],
                item["quantity"],
                item["price"],
                item["subtotal"]
            ))

            cursor.execute("""
                UPDATE Medicines
                SET quantity = quantity - ?
                WHERE medicine_id = ?
            """, (item["quantity"], item["medicine_id"]))

        conn.commit()

        return {
            "sale_id": sale_id,
            "sale_date": sale_date,
            "items": sale_items,
            "total_amount": total_amount
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_sales_history():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT sale_id, sale_date, total_amount
        FROM Sales
        ORDER BY sale_id DESC
    """)

    sales = cursor.fetchall()
    conn.close()
    return sales


def get_sale_details(sale_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            Medicines.name,
            Sale_Items.quantity_sold,
            Sale_Items.unit_price,
            Sale_Items.subtotal
        FROM Sale_Items
        JOIN Medicines
        ON Sale_Items.medicine_id = Medicines.medicine_id
        WHERE Sale_Items.sale_id = ?
    """, (sale_id,))

    details = cursor.fetchall()
    conn.close()
    return details