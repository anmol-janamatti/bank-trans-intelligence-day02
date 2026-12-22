"""
Mission 01: Transaction Processing Pipeline Using Python
- Imports all 4 raw .xlsx datasets
- Explores structure and data quality
- Identifies duplicate transaction IDs and missing customer/account references
- Standardises branch names, dates, and times
- Validates transaction amounts, types, modes, and statuses
- Classifies each transaction as Valid, Invalid, or Incomplete
- Saves cleaned .xlsx datasets and reports/data_quality_report.xlsx
"""

from datetime import datetime
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "cleaned"
REPORTS_DIR = ROOT / "reports"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

VALID_TX_TYPES = {"Credit", "Debit"}
VALID_TX_MODES = {"UPI", "ATM", "NEFT", "IMPS", "Card"}
VALID_TX_STATUS = {"Success", "Failed", "Pending"}


def parse_date_safe(val):
    if pd.isna(val) or str(val).strip() == "":
        return None
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y.%m.%d", "%d-%m-%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    dt = pd.to_datetime(s, errors="coerce")
    return None if pd.isna(dt) else dt.strftime("%Y-%m-%d")


def parse_time_safe(val):
    if pd.isna(val) or str(val).strip() == "":
        return None
    s = str(val).strip()
    for fmt in ("%H:%M:%S", "%H:%M", "%I:%M %p", "%I:%M:%S %p", "%H.%M.%S"):
        try:
            return datetime.strptime(s, fmt).strftime("%H:%M:%S")
        except ValueError:
            continue
    dt = pd.to_datetime(s, errors="coerce")
    return None if pd.isna(dt) else dt.strftime("%H:%M:%S")


def main():
    # 1. Import all 4 datasets
    branches = pd.read_excel(RAW_DIR / "branches.xlsx")
    customers = pd.read_excel(RAW_DIR / "customers.xlsx")
    accounts = pd.read_excel(RAW_DIR / "accounts.xlsx")
    txns = pd.read_excel(RAW_DIR / "transactions.xlsx")

    print("=== RAW DATASET OVERVIEW ===")
    for name, df in [("branches", branches), ("customers", customers),
                     ("accounts", accounts), ("transactions", txns)]:
        print(f"  {name:12s}: {len(df)} rows, {len(df.columns)} cols, nulls={int(df.isna().sum().sum())}")

    # 2. Clean Branches, Customers, Accounts
    branches["branch_name"] = branches["branch_name"].astype(str).str.strip()
    branch_lookup = {b.lower(): b for b in branches["branch_name"]}

    customers["customer_id"] = customers["customer_id"].astype(str).str.strip()
    customers["registration_date"] = customers["registration_date"].apply(parse_date_safe)
    valid_customers = set(customers["customer_id"])

    accounts["account_id"] = accounts["account_id"].astype(str).str.strip()
    accounts["customer_id"] = accounts["customer_id"].astype(str).str.strip()
    accounts["branch_name_raw"] = accounts["branch_name"].astype(str)
    accounts["branch_name"] = accounts["branch_name"].astype(str).str.strip().apply(
        lambda x: branch_lookup.get(x.lower(), x)
    )
    accounts["account_open_date"] = accounts["account_open_date"].apply(parse_date_safe)

    # Identify missing customer references in Accounts
    missing_cust_accounts = accounts[~accounts["customer_id"].isin(valid_customers)].copy()
    accounts_clean = accounts[accounts["customer_id"].isin(valid_customers)].drop(columns=["branch_name_raw"]).copy()
    valid_accounts = set(accounts_clean["account_id"])

    # Inconsistent branch names corrected
    inconsistent_branches = accounts[accounts["branch_name_raw"] != accounts["branch_name"]].copy()

    # 3. Explore & Identify Duplicate Transactions
    txns["transaction_id"] = txns["transaction_id"].astype(str).str.strip()
    txns["account_id"] = txns["account_id"].astype(str).str.strip()
    txns["std_date"] = txns["transaction_date"].apply(parse_date_safe)
    txns["std_time"] = txns["transaction_time"].apply(parse_time_safe)
    txns["transaction_amount"] = pd.to_numeric(txns["transaction_amount"], errors="coerce")
    txns["transaction_type"] = txns["transaction_type"].astype(str).str.strip()
    txns["transaction_mode"] = txns["transaction_mode"].astype(str).str.strip()
    txns["transaction_status"] = txns["transaction_status"].astype(str).str.strip()
    txns["merchant_name"] = txns["merchant_name"].fillna("Unknown").astype(str).str.strip()
    txns["transaction_location"] = txns["transaction_location"].fillna("Unknown").astype(str).str.strip()

    dup_mask = txns.duplicated(subset=["transaction_id"], keep=False)
    duplicate_rows = txns[dup_mask].copy()

    # Keep exact first occurrence for duplicate IDs; flag extra rows as Invalid
    extra_dup_mask = txns.duplicated(subset=["transaction_id"], keep="first")

    # 4. Classify every transaction as Valid / Invalid / Incomplete
    classifications = []
    issues = []

    for idx, row in txns.iterrows():
        row_issues = []
        status = "Valid"

        if extra_dup_mask.loc[idx]:
            row_issues.append("Duplicate transaction_id")
            status = "Invalid"

        if row["std_date"] is None or row["std_time"] is None or pd.isna(row["transaction_amount"]):
            row_issues.append("Missing date/time/amount")
            if status != "Invalid":
                status = "Incomplete"

        if row["account_id"] not in valid_accounts:
            row_issues.append(f"Missing account_id reference ({row['account_id']})")
            status = "Invalid"

        amt = row["transaction_amount"]
        if pd.notna(amt):
            if amt < 0:
                if "refund" in row["merchant_name"].lower():
                    row_issues.append("Negative amount flagged as potential REFUND/REVERSAL (needs review)")
                    if status == "Valid":
                        status = "Incomplete"
                else:
                    row_issues.append("Invalid negative transaction amount")
                    status = "Invalid"
            elif amt == 0:
                row_issues.append("Zero transaction amount")
                status = "Invalid"

        if row["transaction_type"] not in VALID_TX_TYPES:
            row_issues.append(f"Invalid transaction_type ({row['transaction_type']})")
            status = "Invalid"

        if row["transaction_mode"] not in VALID_TX_MODES:
            row_issues.append(f"Invalid transaction_mode ({row['transaction_mode']})")
            status = "Invalid"

        if row["transaction_status"] not in VALID_TX_STATUS:
            row_issues.append(f"Invalid transaction_status ({row['transaction_status']})")
            status = "Invalid"

        classifications.append(status)
        issues.append("; ".join(row_issues) if row_issues else "OK")

    txns["record_classification"] = classifications
    txns["quality_issue"] = issues

    # Build cleaned transactions table (only Valid rows go into SQLite DB)
    txns_clean = txns[txns["record_classification"] == "Valid"].copy()
    txns_clean["transaction_date"] = txns_clean["std_date"]
    txns_clean["transaction_time"] = txns_clean["std_time"]
    txns_clean = txns_clean[[
        "transaction_id", "account_id", "transaction_date", "transaction_time",
        "transaction_type", "transaction_amount", "transaction_mode",
        "merchant_name", "transaction_location", "transaction_status"
    ]]

    # 5. Processing summary table
    summary_rows = [
        {"metric": "Raw Branches", "count": len(branches)},
        {"metric": "Raw Customers", "count": len(customers)},
        {"metric": "Raw Accounts", "count": len(accounts)},
        {"metric": "Accounts Missing Customer Ref", "count": len(missing_cust_accounts)},
        {"metric": "Accounts With Branch Name Standardized", "count": len(inconsistent_branches)},
        {"metric": "Cleaned Accounts", "count": len(accounts_clean)},
        {"metric": "Raw Transactions", "count": len(txns)},
        {"metric": "Duplicate Transaction Rows Found", "count": len(duplicate_rows)},
        {"metric": "Valid Transactions (Loaded to DB)", "count": int((txns["record_classification"] == "Valid").sum())},
        {"metric": "Invalid Transactions", "count": int((txns["record_classification"] == "Invalid").sum())},
        {"metric": "Incomplete / Needs Review Transactions", "count": int((txns["record_classification"] == "Incomplete").sum())},
    ]
    summary_df = pd.DataFrame(summary_rows)

    missing_acc_refs = txns[~txns["account_id"].isin(valid_accounts)].copy()
    flagged_issues = txns[txns["record_classification"] != "Valid"].copy()

    # 6. Save cleaned datasets (.xlsx)
    branches.to_excel(CLEAN_DIR / "branches_clean.xlsx", index=False)
    customers.to_excel(CLEAN_DIR / "customers_clean.xlsx", index=False)
    accounts_clean.to_excel(CLEAN_DIR / "accounts_clean.xlsx", index=False)
    txns_clean.to_excel(CLEAN_DIR / "transactions_clean.xlsx", index=False)

    # 7. Save Data Quality Report (.xlsx)
    report_path = REPORTS_DIR / "data_quality_report.xlsx"
    with pd.ExcelWriter(report_path, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Processing_Summary", index=False)
        flagged_issues.to_excel(writer, sheet_name="Invalid_And_Incomplete", index=False)
        duplicate_rows.to_excel(writer, sheet_name="Duplicate_Transactions", index=False)
        missing_acc_refs.to_excel(writer, sheet_name="Missing_Account_Refs", index=False)
        missing_cust_accounts.to_excel(writer, sheet_name="Missing_Customer_Refs", index=False)
        inconsistent_branches.to_excel(writer, sheet_name="Standardized_Branches", index=False)

    print("\n=== MISSION 01 COMPLETE ===")
    print(summary_df.to_string(index=False))
    print(f"\nCleaned files saved to: {CLEAN_DIR}")
    print(f"Quality report saved to: {report_path}")


if __name__ == "__main__":
    main()
