"""
Mission 02: Design and Load the Banking Database Using SQLite
- Reads sql/schema.sql and creates db/banking_transaction_system.db
- Loads cleaned .xlsx datasets using direct parameterized SQL INSERTs
- Verifies record counts in every table after loading
"""

from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "data" / "cleaned"
DB_DIR = ROOT / "db"
DB_PATH = DB_DIR / "banking_transaction_system.db"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"


def main():
    DB_DIR.mkdir(parents=True, exist_ok=True)

    # Read cleaned Excel datasets
    branches = pd.read_excel(CLEAN_DIR / "branches_clean.xlsx")
    customers = pd.read_excel(CLEAN_DIR / "customers_clean.xlsx")
    accounts = pd.read_excel(CLEAN_DIR / "accounts_clean.xlsx")
    txns = pd.read_excel(CLEAN_DIR / "transactions_clean.xlsx")

    # Connect to SQLite and apply schema
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)

    cur = conn.cursor()

    # Direct SQL INSERTs (parameterized for safety and simplicity)
    cur.executemany(
        """
        INSERT INTO Branches (branch_id, branch_name, city, state, branch_manager)
        VALUES (?, ?, ?, ?, ?)
        """,
        branches[["branch_id", "branch_name", "city", "state", "branch_manager"]].values.tolist(),
    )

    cur.executemany(
        """
        INSERT INTO Customers (customer_id, customer_name, email, phone_number, city, state, registration_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        customers[["customer_id", "customer_name", "email", "phone_number", "city", "state", "registration_date"]].values.tolist(),
    )

    cur.executemany(
        """
        INSERT INTO Accounts (account_id, customer_id, account_type, branch_name, account_open_date, account_status, available_balance)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        accounts[["account_id", "customer_id", "account_type", "branch_name", "account_open_date", "account_status", "available_balance"]].values.tolist(),
    )

    cur.executemany(
        """
        INSERT INTO Transactions (
            transaction_id, account_id, transaction_date, transaction_time,
            transaction_type, transaction_amount, transaction_mode,
            merchant_name, transaction_location, transaction_status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        txns[[
            "transaction_id", "account_id", "transaction_date", "transaction_time",
            "transaction_type", "transaction_amount", "transaction_mode",
            "merchant_name", "transaction_location", "transaction_status"
        ]].values.tolist(),
    )

    conn.commit()

    # Verify record counts after loading
    print("=== MISSION 02 COMPLETE: SQLITE DB VERIFICATION ===")
    print(f"Database path: {DB_PATH}")
    expected = {
        "Branches": len(branches),
        "Customers": len(customers),
        "Accounts": len(accounts),
        "Transactions": len(txns),
    }
    for table, exp_count in expected.items():
        cur.execute(f"SELECT COUNT(*) FROM {table};")
        actual = cur.fetchone()[0]
        status = "MATCH" if actual == exp_count else "MISMATCH"
        print(f"  {table:13s}: loaded={actual:4d} | expected={exp_count:4d} [{status}]")

    conn.close()


if __name__ == "__main__":
    main()
