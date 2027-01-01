import sqlite3
import random
import json

from pathlib import Path
from datetime import date, timedelta
from contextlib import closing


ROOT = Path(__file__).resolve().parent.parent

DB_PATH = ROOT / "database" / "agentbridge.db"
REPORT_PATH = ROOT / "reports" / "database_validation.json"

rng = random.Random(42)

PRODUCTS = [
    (1, "Laptop", "Computers", 65000),
    (2, "Keyboard", "Accessories", 1500),
    (3, "Mouse", "Accessories", 600),
    (4, "Monitor", "Displays", 12000),
    (5, "Headphones", "Audio", 2500),
    (6, "Smartphone", "Mobiles", 35000),
    (7, "Tablet", "Mobiles", 22000),
    (8, "Printer", "Office", 8500),
    (9, "Webcam", "Accessories", 3200),
    (10, "Speaker", "Audio", 4500)
]

REGIONS = [
    "Chennai",
    "Bengaluru",
    "Hyderabad",
    "Mumbai",
    "Delhi",
    "Pune",
    "Kolkata",
    "Kochi"
]


def heading(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


def create_database(conn):

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL,
            unit_price INTEGER NOT NULL
                CHECK(unit_price > 0)
        );

        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY,
            customer_name TEXT NOT NULL,
            region TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sales (
            sale_id INTEGER PRIMARY KEY,
            product_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL
                CHECK(quantity > 0),
            unit_price INTEGER NOT NULL
                CHECK(unit_price > 0),
            sale_date TEXT NOT NULL,

            FOREIGN KEY(product_id)
                REFERENCES products(product_id),

            FOREIGN KEY(customer_id)
                REFERENCES customers(customer_id)
        );

        CREATE INDEX IF NOT EXISTS idx_sales_date
        ON sales(sale_date);

        CREATE INDEX IF NOT EXISTS idx_sales_product
        ON sales(product_id);

        CREATE INDEX IF NOT EXISTS idx_sales_customer
        ON sales(customer_id);
    """)

    print("Database tables created successfully")
    print("SQL indexes created successfully")


def insert_data(conn):

    existing = sum(
        conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]
        for table in ("products", "customers", "sales")
    )

    if existing:
        print("Existing database detected")
        print("Data preserved. Skipping demo insertion.")
        return

    conn.executemany(
        """
        INSERT INTO products
        VALUES (?, ?, ?, ?)
        """,
        PRODUCTS
    )

    customers = [
        (
            i,
            f"Customer_{i:03d}",
            rng.choice(REGIONS)
        )
        for i in range(1, 201)
    ]

    conn.executemany(
        """
        INSERT INTO customers
        VALUES (?, ?, ?)
        """,
        customers
    )

    transactions = []

    start_date = date(2025, 1, 1)

    for sale_id in range(1, 1001):

        product = rng.choice(PRODUCTS)

        customer_id = rng.randint(1, 200)
        quantity = rng.randint(1, 5)

        sale_date = start_date + timedelta(
            days=rng.randint(0, 364)
        )

        transactions.append(
            (
                sale_id,
                product[0],
                customer_id,
                quantity,
                product[3],
                sale_date.isoformat()
            )
        )

    conn.executemany(
        """
        INSERT INTO sales
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        transactions
    )

    print("Synthetic products inserted")
    print("Synthetic customers inserted")
    print("Synthetic sales transactions inserted")


def validate_database(conn):

    heading("DATABASE VALIDATION")

    checks = {}

    expected_counts = {
        "products": 10,
        "customers": 200,
        "sales": 1000
    }

    for table, expected in expected_counts.items():

        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"{table.title()}: {count}")

        checks[table] = count

        if count != expected:
            raise ValueError(
                f"Unexpected record count in {table}"
            )

    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    if integrity != "ok":
        raise ValueError("Database integrity failed")

    checks["integrity"] = integrity

    print("Database Integrity: PASSED")

    foreign_errors = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if foreign_errors:
        raise ValueError("Foreign key validation failed")

    checks["foreign_key_errors"] = len(foreign_errors)

    print("Foreign Key Validation: PASSED")

    invalid = conn.execute("""
        SELECT COUNT(*)
        FROM sales
        WHERE quantity <= 0
           OR unit_price <= 0
           OR date(sale_date) IS NULL
    """).fetchone()[0]

    if invalid:
        raise ValueError("Invalid transactions detected")

    checks["invalid_transactions"] = invalid

    print("Transaction Validation: PASSED")

    return checks


def analytics(conn):

    heading("BUSINESS ANALYTICS")

    summary = conn.execute("""
        SELECT
            COUNT(*),
            SUM(quantity),
            SUM(quantity * unit_price),
            ROUND(AVG(quantity * unit_price), 2),
            COUNT(DISTINCT customer_id)
        FROM sales
    """).fetchone()

    results = {
        "transactions": summary[0],
        "units_sold": summary[1],
        "total_revenue_inr": summary[2],
        "average_transaction_value": summary[3],
        "active_customers": summary[4]
    }

    print(f"Total Transactions: {summary[0]:,}")
    print(f"Units Sold: {summary[1]:,}")
    print(f"Total Revenue: INR {summary[2]:,}")
    print(f"Average Transaction: INR {summary[3]:,.2f}")
    print(f"Active Customers: {summary[4]}")

    heading("TOP 5 PRODUCTS BY REVENUE")

    products = conn.execute("""
        SELECT
            p.product_name,
            SUM(s.quantity) AS units,
            SUM(s.quantity * s.unit_price) AS revenue
        FROM sales s
        JOIN products p
            ON s.product_id = p.product_id
        GROUP BY p.product_id, p.product_name
        ORDER BY revenue DESC, p.product_id
        LIMIT 5
    """).fetchall()

    for index, row in enumerate(products, 1):

        print(
            f"{index}. {row[0]:15}"
            f" Units: {row[1]:5}"
            f" Revenue: INR {row[2]:,}"
        )

    results["top_products"] = [
        {
            "product": row[0],
            "units": row[1],
            "revenue": row[2]
        }
        for row in products
    ]

    heading("REGIONAL SALES PERFORMANCE")

    regions = conn.execute("""
        SELECT
            c.region,
            COUNT(*) AS transactions,
            SUM(s.quantity * s.unit_price) AS revenue
        FROM sales s
        JOIN customers c
            ON s.customer_id = c.customer_id
        GROUP BY c.region
        ORDER BY revenue DESC, c.region
    """).fetchall()

    for row in regions:
        print(
            f"{row[0]:15}"
            f" Transactions: {row[1]:4}"
            f" Revenue: INR {row[2]:,}"
        )

    results["regional_sales"] = [
        {
            "region": row[0],
            "transactions": row[1],
            "revenue": row[2]
        }
        for row in regions
    ]

    heading("MONTHLY REVENUE ANALYSIS")

    months = conn.execute("""
        SELECT
            strftime('%Y-%m', sale_date) AS month,
            SUM(quantity * unit_price) AS revenue
        FROM sales
        GROUP BY month
        ORDER BY month
    """).fetchall()

    for month, revenue in months:
        print(f"{month}  |  INR {revenue:,}")

    results["monthly_revenue"] = dict(months)

    if len(months) != 12:
        raise ValueError("Expected 12 months of sales")

    if sum(row[1] for row in months) != summary[2]:
        raise ValueError("Monthly revenue mismatch")

    if sum(row[2] for row in regions) != summary[2]:
        raise ValueError("Regional revenue mismatch")

    print("\nRevenue Reconciliation: PASSED")

    return results


def main():

    heading("AGENTBRIDGE AI - DATABASE ENGINEERING")

    with closing(sqlite3.connect(DB_PATH)) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        create_database(conn)

        with conn:
            insert_data(conn)
            validation = validate_database(conn)
            business = analytics(conn)

    report = {
        "project": "AgentBridge-AI",
        "phase": "4.1",
        "database": "SQLite",
        "dataset_type": "Synthetic",
        "validation": validation,
        "analytics": business
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_PATH.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    heading("FINAL DATABASE VALIDATION")

    print("Database Creation       : PASSED")
    print("Relational Schema       : PASSED")
    print("Foreign Key Validation  : PASSED")
    print("Database Integrity      : PASSED")
    print("Revenue Reconciliation  : PASSED")
    print("Products                : 10")
    print("Customers               : 200")
    print("Sales Transactions      : 1000")
    print("Monthly Coverage        : 12 months")

    print(
        f"Database Size           : "
        f"{DB_PATH.stat().st_size / 1024:.2f} KB"
    )

    print("Database:", DB_PATH)
    print("Report:", REPORT_PATH)

    print("\nPHASE 4.1 COMPLETED SUCCESSFULLY")
    print("READY FOR SQL MCP SERVER INTEGRATION")


if __name__ == "__main__":
    main()
