"""
Mission 04: Suspicious Activity Detection Engine (Rules R01 - R07)
Uses direct SQLite SQL queries + simple Python rules to flag unusual activities:
  R01: High-value transaction (> 100,000 Medium Risk; > 250,000 High Risk)
  R02: Multiple transactions within 10 minutes on same account
  R03: More than 10 transactions from the same account in one day
  R04: Distant locations within a short time interval (<= 60 minutes)
  R05: Repeated failed transactions (>= 2) followed by a successful transaction
  R06: Transactions performed on Inactive or Blocked accounts
  R07: Debit activity unusually high (> 3x account's historical average debit)

Note: A flagged transaction is an ALERT for further investigation, NOT proof of fraud.
Exports results to reports/suspicious_activity_report.xlsx
"""

from datetime import datetime
from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "banking_transaction_system.db"
REPORT_PATH = ROOT / "reports" / "suspicious_activity_report.xlsx"


def to_dt(date_str: str, time_str: str) -> datetime:
    return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")


def add_alert(alerts, tx_id, acc_id, amount, rule, risk, reason):
    alerts.append({
        "transaction_id": tx_id,
        "account_id": acc_id,
        "transaction_amount": round(float(amount), 2),
        "detection_rule": rule,
        "risk_category": risk,
        "reason": reason,
    })


def main():
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    alerts = []

    # R01: High-value transaction (>100,000 Medium, >250,000 High)
    cur.execute("""
        SELECT transaction_id, account_id, transaction_amount
        FROM Transactions
        WHERE transaction_amount > 100000
    """)
    for r in cur.fetchall():
        amt = r["transaction_amount"]
        risk = "High Risk" if amt > 250000 else "Medium Risk"
        add_alert(
            alerts, r["transaction_id"], r["account_id"], amt, "R01", risk,
            f"Transaction amount {amt:,.2f} exceeds high-value threshold (100,000 / 250,000)."
        )

    # R02: Multiple transactions within 10 minutes on the same account (using SQL window logic in Python)
    cur.execute("""
        SELECT transaction_id, account_id, transaction_date, transaction_time, transaction_amount
        FROM Transactions
        ORDER BY account_id, transaction_date, transaction_time
    """)
    all_tx = cur.fetchall()

    prev_by_acc = {}
    for r in all_tx:
        acc = r["account_id"]
        dt = to_dt(r["transaction_date"], r["transaction_time"])
        if acc in prev_by_acc:
            prev_dt = prev_by_acc[acc]
            diff_min = (dt - prev_dt).total_seconds() / 60.0
            if 0 <= diff_min <= 10:
                add_alert(
                    alerts, r["transaction_id"], acc, r["transaction_amount"], "R02", "Medium Risk",
                    f"Occurred {diff_min:.1f} minutes after previous transaction on same account."
                )
        prev_by_acc[acc] = dt

    # R03: More than 10 transactions from the same account in one day
    cur.execute("""
        SELECT account_id, transaction_date, COUNT(*) AS daily_count
        FROM Transactions
        GROUP BY account_id, transaction_date
        HAVING COUNT(*) > 10
    """)
    high_days = {(r["account_id"], r["transaction_date"]): r["daily_count"] for r in cur.fetchall()}
    if high_days:
        cur.execute("""
            SELECT transaction_id, account_id, transaction_date, transaction_amount
            FROM Transactions
        """)
        for r in cur.fetchall():
            key = (r["account_id"], r["transaction_date"])
            if key in high_days:
                cnt = high_days[key]
                risk = "High Risk" if cnt >= 15 else "Medium Risk"
                add_alert(
                    alerts, r["transaction_id"], r["account_id"], r["transaction_amount"], "R03", risk,
                    f"Account performed {cnt} transactions on {r['transaction_date']} (threshold: >10/day)."
                )

    # R04: Distant locations within a short time interval (<= 60 minutes)
    prev_loc_by_acc = {}
    cur.execute("""
        SELECT transaction_id, account_id, transaction_date, transaction_time,
               transaction_amount, transaction_location
        FROM Transactions
        ORDER BY account_id, transaction_date, transaction_time
    """)
    for r in cur.fetchall():
        acc = r["account_id"]
        dt = to_dt(r["transaction_date"], r["transaction_time"])
        loc = r["transaction_location"]
        if acc in prev_loc_by_acc:
            prev_dt, prev_loc = prev_loc_by_acc[acc]
            diff_min = (dt - prev_dt).total_seconds() / 60.0
            if loc != prev_loc and 0 <= diff_min <= 60:
                add_alert(
                    alerts, r["transaction_id"], acc, r["transaction_amount"], "R04", "High Risk",
                    f"Location changed from {prev_loc} to {loc} within {diff_min:.1f} minutes."
                )
        prev_loc_by_acc[acc] = (dt, loc)

    # R05: Repeated failed transactions (>=2) followed by a successful transaction
    cur.execute("""
        SELECT transaction_id, account_id, transaction_date, transaction_time,
               transaction_amount, transaction_status
        FROM Transactions
        ORDER BY account_id, transaction_date, transaction_time
    """)
    fail_streak = {}
    for r in cur.fetchall():
        acc = r["account_id"]
        status = r["transaction_status"]
        if status == "Failed":
            fail_streak[acc] = fail_streak.get(acc, 0) + 1
        elif status == "Success":
            streak = fail_streak.get(acc, 0)
            if streak >= 2:
                risk = "High Risk" if streak >= 3 else "Medium Risk"
                add_alert(
                    alerts, r["transaction_id"], acc, r["transaction_amount"], "R05", risk,
                    f"Successful transaction immediately followed {streak} consecutive failed attempts."
                )
            fail_streak[acc] = 0

    # R06: Transactions performed on Inactive or Blocked accounts (direct SQL JOIN)
    cur.execute("""
        SELECT t.transaction_id, t.account_id, t.transaction_amount, a.account_status
        FROM Transactions t
        JOIN Accounts a ON t.account_id = a.account_id
        WHERE a.account_status IN ('Inactive', 'Blocked')
    """)
    for r in cur.fetchall():
        status = r["account_status"]
        risk = "High Risk" if status == "Blocked" else "Medium Risk"
        add_alert(
            alerts, r["transaction_id"], r["account_id"], r["transaction_amount"], "R06", risk,
            f"Transaction performed on {status} account."
        )

    # R07: Debit activity unusually high compared with account's historical average (>3x average & >=20,000)
    cur.execute("""
        SELECT
            t.transaction_id,
            t.account_id,
            t.transaction_amount,
            ROUND(avg_tbl.avg_debit, 2) AS avg_debit
        FROM Transactions t
        JOIN (
            SELECT account_id, AVG(transaction_amount) AS avg_debit, COUNT(*) AS cnt
            FROM Transactions
            WHERE transaction_type = 'Debit'
            GROUP BY account_id
            HAVING COUNT(*) >= 3
        ) avg_tbl ON t.account_id = avg_tbl.account_id
        WHERE t.transaction_type = 'Debit'
          AND t.transaction_amount > avg_tbl.avg_debit * 3
          AND t.transaction_amount >= 20000
    """)
    for r in cur.fetchall():
        ratio = r["transaction_amount"] / r["avg_debit"]
        risk = "High Risk" if ratio >= 5 else ("Medium Risk" if ratio >= 4 else "Low Risk")
        add_alert(
            alerts, r["transaction_id"], r["account_id"], r["transaction_amount"], "R07", risk,
            f"Debit of {r['transaction_amount']:,.2f} is {ratio:.1f}x account's avg debit ({r['avg_debit']:,.2f})."
        )

    conn.close()

    alerts_df = pd.DataFrame(alerts)
    if alerts_df.empty:
        alerts_df = pd.DataFrame(columns=[
            "transaction_id", "account_id", "transaction_amount",
            "detection_rule", "risk_category", "reason"
        ])
    else:
        alerts_df = alerts_df.sort_values(
            by=["risk_category", "detection_rule", "transaction_amount"],
            ascending=[True, True, False]
        )

    # Summary sheets
    rule_summary = alerts_df.groupby("detection_rule").size().reset_index(name="alert_count")
    risk_summary = alerts_df.groupby("risk_category").size().reset_index(name="alert_count")

    note_df = pd.DataFrame([{
        "important_note": (
            "A flagged transaction is an alert for further investigation, NOT proof of fraud."
        )
    }])

    with pd.ExcelWriter(REPORT_PATH, engine="openpyxl") as writer:
        alerts_df.to_excel(writer, sheet_name="Suspicious_Alerts", index=False)
        rule_summary.to_excel(writer, sheet_name="Summary_By_Rule", index=False)
        risk_summary.to_excel(writer, sheet_name="Summary_By_Risk", index=False)
        note_df.to_excel(writer, sheet_name="Important_Note", index=False)

    print("=== MISSION 04 COMPLETE: SUSPICIOUS ACTIVITY DETECTION ===")
    print(f"Total alerts flagged: {len(alerts_df)}")
    print(risk_summary.to_string(index=False))
    print(f"\nReport saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
