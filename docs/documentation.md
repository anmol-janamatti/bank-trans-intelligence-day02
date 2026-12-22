# Banking Transaction Intelligence System — Documentation

## 1. System Overview
Pipeline flow:
`Raw Excel (.xlsx) -> Mission 01 Clean & Validate (Python/Pandas) -> Mission 02 Load into SQLite -> Mission 03 SQL Investigation (15 queries) -> Mission 04 Suspicious Activity Detection (R01–R07) -> Mission 05 Excel Monitoring Dashboard`

---

## 2. Detection Rules & Threshold Logic (Mission 04)
> **Important:** A flagged transaction is an **alert for further investigation**, NOT proof of fraud.

| Rule | Condition | Threshold & Risk Logic |
|---|---|---|
| **R01** | High-value transaction | `> 100,000` = Medium Risk; `> 250,000` = High Risk |
| **R02** | Rapid consecutive transactions | Multiple tx on same account within `<= 10 minutes` = Medium Risk |
| **R03** | Daily volume spike | `> 10` tx/day = Medium Risk; `>= 15` tx/day = High Risk |
| **R04** | Distant locations in short time | Different city on same account within `<= 60 minutes` = High Risk |
| **R05** | Repeated failures → success | `2` consecutive fails before success = Medium Risk; `>= 3` = High Risk |
| **R06** | Inactive/Blocked account activity | `Inactive` = Medium Risk; `Blocked` = High Risk |
| **R07** | Abnormal debit vs history | Debit `> 3x` account's historical avg & `>= 20,000` (`3x–4x` Low, `4x–5x` Medium, `>=5x` High) |

---

## 3. Live Incident Challenges (01–07)

### Incident 01 – Duplicate Transaction
- **Identify:** Use `df.duplicated(subset=["transaction_id"], keep=False)` in Python (`mission1_etl.py`).
- **Duplicate vs legitimate:** Compare all columns (`account_id`, `date`, `time`, `amount`, `merchant_name`, `location`). Identical rows are true duplicates; differing values with the same ID require manual review.
- **Prevent in DB:** `transaction_id TEXT PRIMARY KEY` in SQLite rejects duplicate IDs automatically.

### Incident 02 – Missing Account Reference
- **Delete?** No — never silently delete financial records.
- **Handle:** Quarantine into `Invalid_And_Incomplete` and `Missing_Account_Refs` sheets in `reports/data_quality_report.xlsx` and exclude from core `Transactions` table so `FOREIGN KEY (account_id)` stays intact.
- **Record:** Logged with exact `account_id` and reason `Missing account_id reference`.

### Incident 03 – Negative Transaction Amount
- **Always invalid?** No — a negative amount may be a valid refund or reversal.
- **Distinguish:** Check `merchant_name` / description (e.g. `REFUND`, `REVERSAL`) and `transaction_type`. In `mission1_etl.py`, negative refunds are classified as `Incomplete` (needs review) while unexplained negative amounts are `Invalid`.

### Incident 04 – Unusual Account Behaviour (2–3/day → 25/day)
- **Identify:** Group transactions by `(account_id, transaction_date)` and count daily transactions.
- **Rule:** **R03** (`> 10` transactions/day, `>= 15` = High Risk).
- **Alert:** Generates rows in `suspicious_activity_report.xlsx` with `risk_category = High Risk` and the exact daily count.

### Incident 05 – ETL Pipeline Failure
- **Last processed record:** Track loaded `transaction_id` values (or batch checkpoints) in a small SQLite log table / checkpoint file.
- **Restart safely:** Query already-loaded IDs or use `INSERT OR IGNORE INTO Transactions ...` so re-running never creates duplicate rows.

### Incident 06 – Transaction Count Mismatch (25,000 vs 23,800)
- **Possible causes:** Dashboard filters left active (date/status/branch), `Pending`/`Failed` rows excluded, or missing/invalid rows dropped during ETL without reconciliation.
- **Investigate:** Run `SELECT transaction_status, COUNT(*) FROM Transactions GROUP BY transaction_status;` and compare against `data_quality_report.xlsx` (`Processing_Summary`).
- **Verify:** `Raw Count = Valid Loaded + Invalid + Incomplete`.

### Incident 07 – Incorrect Risk Classification (Too Many High-Risk Alerts)
- **Why:** Thresholds too strict or applied globally instead of per-account/segment (e.g., corporate accounts vs student accounts).
- **Fix:** Review alert volumes by rule (`Summary_By_Rule`), tune thresholds using historical percentiles (e.g., 95th/99th percentile per account type), and require higher ratios or combined rules for `High Risk`.

---

## 4. Investigation Questions (46–55)

46. **Identify duplicates without deleting legitimate tx:** Inspect all columns on duplicate `transaction_id` groups; quarantine extras in the data-quality report rather than deleting raw files.
47. **Distinguish refund/reversal vs invalid negative:** Check merchant/description keywords (`REFUND`, `REVERSAL`), `transaction_type`, and link back to an earlier debit transaction.
48. **SQL window functions for short intervals:** Use `LAG(transaction_time) OVER (PARTITION BY account_id ORDER BY transaction_date, transaction_time)` to compute time gap between consecutive transactions.
49. **Average transaction amount per account:** `SELECT account_id, AVG(transaction_amount) FROM Transactions GROUP BY account_id;`
50. **Historical patterns for unusual behaviour:** Compare current transaction/daily totals against each account's own historical average (as in **R07** and **Q35** using `LAG()`).
51. **Repeated failed → successful:** Sort per account by timestamp and count consecutive `Failed` rows immediately preceding a `Success` row (implemented in **R05**).
52. **Prevent inactive account tx from looking normal:** Join `Transactions` with `Accounts` on `account_id` and flag every row where `account_status IN ('Inactive', 'Blocked')` (**R06**).
53. **Suspicious alert vs confirmed fraud:** An alert is a rule-based flag requiring human review; confirmed fraud is verified after customer/bank investigation.
54. **Scaling ETL to millions of records:** Read in chunks (`chunksize`), use vectorized Pandas/SQL operations instead of Python loops, add batch checkpoints, and move from SQLite to PostgreSQL/MySQL/Spark.
55. **Validate final report accuracy:** Cross-check row counts and debit/credit totals across raw `.xlsx` → cleaned `.xlsx` → SQLite DB → SQL investigation report → Excel dashboard.
