"""
Generates 4 realistic sample Excel (.xlsx) datasets for the
Banking Transaction Intelligence System with deliberate data issues
and suspicious activity patterns described in the hackathon brief.
"""

from datetime import datetime, timedelta
from pathlib import Path
import random
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def main():
    rng = random.Random(42)

    # 1. Branch Master
    branches = [
        {"branch_id": "BR001", "branch_name": "Mumbai Main", "city": "Mumbai", "state": "Maharashtra", "branch_manager": "Rajesh Kulkarni"},
        {"branch_id": "BR002", "branch_name": "Delhi CP", "city": "Delhi", "state": "Delhi", "branch_manager": "Meera Sharma"},
        {"branch_id": "BR003", "branch_name": "Bengaluru MG Road", "city": "Bengaluru", "state": "Karnataka", "branch_manager": "Karthik Rao"},
        {"branch_id": "BR004", "branch_name": "Hyderabad Banjara", "city": "Hyderabad", "state": "Telangana", "branch_manager": "Sunita Reddy"},
        {"branch_id": "BR005", "branch_name": "Chennai T Nagar", "city": "Chennai", "state": "Tamil Nadu", "branch_manager": "Arjun Nair"},
        {"branch_id": "BR006", "branch_name": "Pune FC Road", "city": "Pune", "state": "Maharashtra", "branch_manager": "Sneha Joshi"},
    ]
    branches_df = pd.DataFrame(branches)

    # 2. Customer Master (25 customers)
    names = [
        "Aarav Mehta", "Diya Patel", "Rohan Verma", "Ananya Singh", "Vikram Desai",
        "Priya Iyer", "Kabir Malhotra", "Neha Kapoor", "Siddharth Joshi", "Ishita Gupta",
        "Arjun Chatterjee", "Kavya Nair", "Rahul Bansal", "Tanvi Kulkarni", "Nikhil Reddy",
        "Pooja Mishra", "Aditya Tiwari", "Riya Agarwal", "Manish Yadav", "Shreya Menon",
        "Devansh Jain", "Sanya Bhatia", "Varun Khanna", "Aditi Saxena", "Karan Choudhary",
    ]
    cities = [
        ("Mumbai", "Maharashtra"),
        ("Delhi", "Delhi"),
        ("Bengaluru", "Karnataka"),
        ("Hyderabad", "Telangana"),
        ("Chennai", "Tamil Nadu"),
        ("Pune", "Maharashtra"),
    ]
    customers = []
    for i, name in enumerate(names, start=1):
        city, state = cities[i % len(cities)]
        first = name.split()[0].lower()
        reg_date = datetime(2023, 1, 10) + timedelta(days=i * 35)
        customers.append({
            "customer_id": f"CUST{i:03d}",
            "customer_name": name,
            "email": f"{first}.{i}@examplebank.in",
            "phone_number": f"98{i:02d}{rng.randint(100000, 999999)}",
            "city": city,
            "state": state,
            "registration_date": reg_date.strftime("%Y-%m-%d"),
        })
    customers_df = pd.DataFrame(customers)

    # 3. Account Master (35 accounts)
    branch_names = [b["branch_name"] for b in branches]
    accounts = []
    for i in range(1, 36):
        cust_id = f"CUST{((i - 1) % 25) + 1:03d}"
        branch_name = branch_names[(i - 1) % len(branch_names)]
        status = "Active"
        if i in (28, 29, 30):
            status = "Inactive"
        elif i in (31, 32):
            status = "Blocked"
        open_date = datetime(2023, 3, 1) + timedelta(days=i * 22)
        accounts.append({
            "account_id": f"ACC{i:03d}",
            "customer_id": cust_id,
            "account_type": "Current" if i % 4 == 0 else "Savings",
            "branch_name": branch_name,
            "account_open_date": open_date.strftime("%Y-%m-%d"),
            "account_status": status,
            "available_balance": round(rng.uniform(25000, 650000), 2),
        })

    # Data complications in Account Master:
    # - Missing customer reference (ACC036)
    accounts.append({
        "account_id": "ACC036",
        "customer_id": "CUST999",
        "account_type": "Savings",
        "branch_name": "Mumbai Main",
        "account_open_date": "2024-02-15",
        "account_status": "Active",
        "available_balance": 15000.00,
    })
    # - Inconsistent branch casing/spacing on ACC005
    accounts[4]["branch_name"] = "  chennai t nagar "
    accounts_df = pd.DataFrame(accounts)

    # 4. Transaction Logs
    modes = ["UPI", "ATM", "NEFT", "IMPS", "Card"]
    merchants = [
        "Amazon India", "Flipkart", "Swiggy", "Zomato", "BigBasket",
        "Reliance Smart", "DMart", "Uber India", "MakeMyTrip", "Apollo Pharmacy",
        "Salary Credit", "Client Payment", "Electricity Board", "ATM Cash Withdrawal",
    ]
    locations = ["Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai", "Pune"]

    txns = []
    txn_counter = 1

    def add_txn(account_id, dt, tx_type, amount, mode, merchant, location, status="Success",
                tx_id=None, date_fmt="%Y-%m-%d", time_fmt="%H:%M:%S"):
        nonlocal txn_counter
        tid = tx_id if tx_id else f"TXN{txn_counter:05d}"
        if tx_id is None:
            txn_counter += 1
        txns.append({
            "transaction_id": tid,
            "account_id": account_id,
            "transaction_date": dt.strftime(date_fmt) if isinstance(dt, datetime) else dt,
            "transaction_time": dt.strftime(time_fmt) if isinstance(dt, datetime) else "",
            "transaction_type": tx_type,
            "transaction_amount": amount,
            "transaction_mode": mode,
            "merchant_name": merchant,
            "transaction_location": location,
            "transaction_status": status,
        })

    # Normal baseline transactions for ACC001..ACC027 (Oct - Dec 2026)
    # ACC033, ACC034, ACC035 intentionally have ZERO transactions (for Q29)
    start_date = datetime(2026, 10, 1)
    for acc_num in range(1, 28):
        acc_id = f"ACC{acc_num:03d}"
        home_city = locations[(acc_num - 1) % len(locations)]
        # Give higher volume in Dec for several accounts (Month-over-Month increase Q35)
        counts_by_month = [(10, 3), (11, 4), (12, 7 if acc_num <= 10 else 4)]
        for month, count in counts_by_month:
            for _ in range(count):
                day = rng.randint(1, 22 if month == 12 else 28)
                hour = rng.randint(8, 21)
                minute = rng.randint(0, 59)
                second = rng.randint(0, 59)
                dt = datetime(2026, month, day, hour, minute, second)
                tx_type = "Credit" if rng.random() < 0.30 else "Debit"
                amount = round(rng.uniform(500, 12000), 2) if tx_type == "Debit" else round(rng.uniform(8000, 45000), 2)
                mode = rng.choice(modes)
                merchant = "Salary Credit" if tx_type == "Credit" else rng.choice(merchants[:10] + merchants[12:])
                status = rng.choices(["Success", "Failed", "Pending"], weights=[86, 10, 4])[0]
                loc = home_city if rng.random() < 0.88 else rng.choice(locations)
                add_txn(acc_id, dt, tx_type, amount, mode, merchant, loc, status)

    # Deliberate R01: High-value transactions (>100,000 Medium, >250,000 High)
    add_txn("ACC001", datetime(2026, 12, 10, 11, 20, 0), "Debit", 185000.00, "NEFT", "Client Payment", "Mumbai", "Success")
    add_txn("ACC002", datetime(2026, 12, 12, 14, 15, 0), "Debit", 320000.00, "IMPS", "Luxury Jewellery", "Delhi", "Success")
    add_txn("ACC003", datetime(2026, 11, 18, 16, 40, 0), "Debit", 410000.00, "NEFT", "Overseas Wire", "Bengaluru", "Success")

    # Deliberate R02: Multiple transactions within 10 minutes (ACC004)
    base = datetime(2026, 12, 14, 10, 0, 0)
    add_txn("ACC004", base, "Debit", 4500.00, "UPI", "Amazon India", "Hyderabad", "Success")
    add_txn("ACC004", base + timedelta(minutes=3), "Debit", 5200.00, "UPI", "Flipkart", "Hyderabad", "Success")
    add_txn("ACC004", base + timedelta(minutes=6), "Debit", 3900.00, "Card", "Swiggy", "Hyderabad", "Success")

    # Deliberate R03: More than 10 transactions in ONE day (ACC005 - 14 txns on 2026-12-15)
    burst_day = datetime(2026, 12, 15, 9, 0, 0)
    for k in range(14):
        add_txn("ACC005", burst_day + timedelta(minutes=k * 25), "Debit", round(1200 + k * 150, 2),
                "UPI" if k % 2 == 0 else "Card", rng.choice(merchants[:8]), "Chennai", "Success")

    # Deliberate R04: Distant locations within a short time interval (ACC006 & ACC007)
    add_txn("ACC006", datetime(2026, 12, 16, 12, 0, 0), "Debit", 15000.00, "Card", "Airport Lounge", "Mumbai", "Success")
    add_txn("ACC006", datetime(2026, 12, 16, 12, 35, 0), "Debit", 18000.00, "ATM", "ATM Cash Withdrawal", "Delhi", "Success")
    add_txn("ACC007", datetime(2026, 12, 17, 18, 10, 0), "Debit", 9500.00, "Card", "Metro Mart", "Bengaluru", "Success")
    add_txn("ACC007", datetime(2026, 12, 17, 18, 40, 0), "Debit", 11200.00, "Card", "City Plaza", "Chennai", "Success")

    # Deliberate R05: Repeated failed transactions followed by a successful transaction (ACC008 & ACC009)
    fbase = datetime(2026, 12, 18, 15, 0, 0)
    add_txn("ACC008", fbase, "Debit", 22000.00, "Card", "Electronics Hub", "Delhi", "Failed")
    add_txn("ACC008", fbase + timedelta(minutes=5), "Debit", 22000.00, "Card", "Electronics Hub", "Delhi", "Failed")
    add_txn("ACC008", fbase + timedelta(minutes=9), "Debit", 22000.00, "Card", "Electronics Hub", "Delhi", "Failed")
    add_txn("ACC008", fbase + timedelta(minutes=14), "Debit", 22000.00, "IMPS", "Electronics Hub", "Delhi", "Success")

    fbase2 = datetime(2026, 12, 19, 11, 0, 0)
    add_txn("ACC009", fbase2, "Debit", 14500.00, "UPI", "MakeMyTrip", "Bengaluru", "Failed")
    add_txn("ACC009", fbase2 + timedelta(minutes=6), "Debit", 14500.00, "UPI", "MakeMyTrip", "Bengaluru", "Failed")
    add_txn("ACC009", fbase2 + timedelta(minutes=12), "Debit", 14500.00, "UPI", "MakeMyTrip", "Bengaluru", "Success")

    # Deliberate R06: Transactions on Inactive (ACC028, ACC029) & Blocked (ACC031, ACC032) accounts
    add_txn("ACC028", datetime(2026, 12, 11, 13, 15, 0), "Debit", 9800.00, "UPI", "Unknown Vendor", "Hyderabad", "Success")
    add_txn("ACC029", datetime(2026, 12, 12, 17, 45, 0), "Debit", 16400.00, "ATM", "ATM Cash Withdrawal", "Chennai", "Success")
    add_txn("ACC031", datetime(2026, 12, 13, 21, 10, 0), "Debit", 45000.00, "IMPS", "Fast Transfer", "Mumbai", "Success")
    add_txn("ACC032", datetime(2026, 12, 14, 22, 5, 0), "Debit", 62000.00, "NEFT", "Crypto Desk", "Delhi", "Success")

    # Deliberate R07: Unusually high debit vs account's historical average (ACC010)
    add_txn("ACC010", datetime(2026, 12, 20, 10, 30, 0), "Debit", 95000.00, "NEFT", "Sudden Vendor Payout", "Hyderabad", "Success")

    # ---- Deliberate Data Quality Issues ----
    # 1. Exact duplicate transaction ID (appears 3 times -> Incident 01)
    dup_dt = datetime(2026, 12, 5, 14, 20, 0)
    for _ in range(3):
        add_txn("ACC011", dup_dt, "Debit", 3400.00, "UPI", "Swiggy", "Chennai", "Success", tx_id="TXN90001")

    # 2. Same transaction ID with conflicting details (needs manual review)
    add_txn("ACC012", datetime(2026, 12, 6, 10, 0, 0), "Debit", 5000.00, "Card", "Amazon India", "Pune", "Success", tx_id="TXN90002")
    add_txn("ACC012", datetime(2026, 12, 6, 10, 5, 0), "Debit", 7500.00, "Card", "Flipkart", "Pune", "Success", tx_id="TXN90002")

    # 3. Missing / orphan account references (Incident 02)
    add_txn("ACC999", datetime(2026, 12, 7, 9, 15, 0), "Debit", 2800.00, "UPI", "Zomato", "Mumbai", "Success")
    add_txn("ACC888", datetime(2026, 12, 8, 16, 30, 0), "Credit", 12000.00, "NEFT", "Client Payment", "Delhi", "Success")

    # 4. Negative / zero amounts (Incident 03)
    add_txn("ACC013", datetime(2026, 12, 9, 11, 0, 0), "Credit", -1500.00, "Card", "Amazon REFUND", "Mumbai", "Success")
    add_txn("ACC014", datetime(2026, 12, 9, 12, 0, 0), "Debit", -4200.00, "UPI", "Mystery Merchant", "Delhi", "Success")
    add_txn("ACC015", datetime(2026, 12, 9, 13, 0, 0), "Debit", 0.00, "UPI", "Test Entry", "Bengaluru", "Failed")

    # 5. Inconsistent date and time formats
    add_txn("ACC016", datetime(2026, 12, 4, 14, 30, 0), "Debit", 2100.00, "UPI", "BigBasket", "Hyderabad", "Success",
            date_fmt="%d/%m/%Y", time_fmt="%I:%M %p")
    add_txn("ACC017", datetime(2026, 11, 25, 9, 5, 12), "Debit", 3300.00, "Card", "DMart", "Chennai", "Success",
            date_fmt="%Y.%m.%d", time_fmt="%H.%M.%S")

    # 6. Invalid transaction_type & incomplete row (missing date)
    add_txn("ACC018", datetime(2026, 12, 2, 10, 10, 0), "Transfer", 1800.00, "IMPS", "Self", "Pune", "Success")
    txns.append({
        "transaction_id": f"TXN{txn_counter:05d}",
        "account_id": "ACC019",
        "transaction_date": None,
        "transaction_time": "11:15:00",
        "transaction_type": "Debit",
        "transaction_amount": 2500.00,
        "transaction_mode": "UPI",
        "merchant_name": "Uber India",
        "transaction_location": "Mumbai",
        "transaction_status": "Pending",
    })
    txn_counter += 1

    transactions_df = pd.DataFrame(txns)

    # Save all 4 raw Excel files
    branches_df.to_excel(RAW_DIR / "branches.xlsx", index=False)
    customers_df.to_excel(RAW_DIR / "customers.xlsx", index=False)
    accounts_df.to_excel(RAW_DIR / "accounts.xlsx", index=False)
    transactions_df.to_excel(RAW_DIR / "transactions.xlsx", index=False)

    print("Sample raw Excel datasets created in:", RAW_DIR)
    print(f"  branches.xlsx     : {len(branches_df)} rows")
    print(f"  customers.xlsx    : {len(customers_df)} rows")
    print(f"  accounts.xlsx     : {len(accounts_df)} rows")
    print(f"  transactions.xlsx : {len(transactions_df)} rows")


if __name__ == "__main__":
    main()
