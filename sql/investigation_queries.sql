-- Mission 03: Banking Transaction Investigation Queries (SQLite)
-- All 15 direct SQL queries (Items 21 to 35 from the hackathon brief)
-- Each query is tagged with -- [QUERY: <Sheet_Name>] so mission3_investigate.py
-- can run them directly and export each result to Excel.

-- [QUERY: Q21_Tx_By_Account]
SELECT
    a.account_id,
    c.customer_name,
    a.account_status,
    COUNT(t.transaction_id) AS total_transactions,
    ROUND(COALESCE(SUM(t.transaction_amount), 0), 2) AS total_amount
FROM Accounts a
JOIN Customers c ON a.customer_id = c.customer_id
LEFT JOIN Transactions t ON a.account_id = t.account_id
GROUP BY a.account_id, c.customer_name, a.account_status
ORDER BY total_transactions DESC;

-- [QUERY: Q22_Top10_Accounts]
SELECT
    a.account_id,
    c.customer_name,
    a.branch_name,
    COUNT(t.transaction_id) AS total_transactions,
    ROUND(SUM(t.transaction_amount), 2) AS total_amount
FROM Transactions t
JOIN Accounts a ON t.account_id = a.account_id
JOIN Customers c ON a.customer_id = c.customer_id
GROUP BY a.account_id, c.customer_name, a.branch_name
ORDER BY total_transactions DESC, total_amount DESC
LIMIT 10;

-- [QUERY: Q23_Debit_By_Customer]
SELECT
    c.customer_id,
    c.customer_name,
    COUNT(t.transaction_id) AS debit_count,
    ROUND(SUM(t.transaction_amount), 2) AS total_debit_amount
FROM Customers c
JOIN Accounts a ON c.customer_id = a.customer_id
JOIN Transactions t ON a.account_id = t.account_id
WHERE t.transaction_type = 'Debit'
GROUP BY c.customer_id, c.customer_name
ORDER BY total_debit_amount DESC;

-- [QUERY: Q24_Credit_By_Customer]
SELECT
    c.customer_id,
    c.customer_name,
    COUNT(t.transaction_id) AS credit_count,
    ROUND(SUM(t.transaction_amount), 2) AS total_credit_amount
FROM Customers c
JOIN Accounts a ON c.customer_id = a.customer_id
JOIN Transactions t ON a.account_id = t.account_id
WHERE t.transaction_type = 'Credit'
GROUP BY c.customer_id, c.customer_name
ORDER BY total_credit_amount DESC;

-- [QUERY: Q25_Payment_Modes]
SELECT
    transaction_mode,
    COUNT(*) AS total_transactions,
    ROUND(SUM(transaction_amount), 2) AS total_amount,
    ROUND(AVG(transaction_amount), 2) AS avg_amount,
    SUM(CASE WHEN transaction_status = 'Failed' THEN 1 ELSE 0 END) AS failed_count
FROM Transactions
GROUP BY transaction_mode
ORDER BY total_transactions DESC;

-- [QUERY: Q26_Branch_Activity]
SELECT
    b.branch_id,
    b.branch_name,
    b.city,
    COUNT(DISTINCT a.account_id) AS total_accounts,
    COUNT(t.transaction_id) AS total_transactions,
    ROUND(COALESCE(SUM(t.transaction_amount), 0), 2) AS total_amount,
    SUM(CASE WHEN t.transaction_status = 'Failed' THEN 1 ELSE 0 END) AS failed_transactions
FROM Branches b
LEFT JOIN Accounts a ON b.branch_name = a.branch_name
LEFT JOIN Transactions t ON a.account_id = t.account_id
GROUP BY b.branch_id, b.branch_name, b.city
ORDER BY total_transactions DESC;

-- [QUERY: Q27_Failed_By_Account]
SELECT
    a.account_id,
    c.customer_name,
    COUNT(t.transaction_id) AS failed_transactions,
    ROUND(SUM(t.transaction_amount), 2) AS failed_amount
FROM Transactions t
JOIN Accounts a ON t.account_id = a.account_id
JOIN Customers c ON a.customer_id = c.customer_id
WHERE t.transaction_status = 'Failed'
GROUP BY a.account_id, c.customer_name
ORDER BY failed_transactions DESC, failed_amount DESC;

-- [QUERY: Q28_High_Daily_Debits]
SELECT
    account_id,
    transaction_date,
    COUNT(*) AS debit_count,
    ROUND(SUM(transaction_amount), 2) AS daily_debit_total
FROM Transactions
WHERE transaction_type = 'Debit'
GROUP BY account_id, transaction_date
HAVING SUM(transaction_amount) > 50000
ORDER BY daily_debit_total DESC;

-- [QUERY: Q29_Zero_Tx_Accounts]
SELECT
    a.account_id,
    c.customer_name,
    a.branch_name,
    a.account_type,
    a.account_status,
    a.available_balance
FROM Accounts a
JOIN Customers c ON a.customer_id = c.customer_id
LEFT JOIN Transactions t ON a.account_id = t.account_id
WHERE t.transaction_id IS NULL
ORDER BY a.account_id;

-- [QUERY: Q30_Daily_Trends]
SELECT
    transaction_date,
    COUNT(*) AS total_transactions,
    ROUND(SUM(CASE WHEN transaction_type = 'Debit' THEN transaction_amount ELSE 0 END), 2) AS total_debit,
    ROUND(SUM(CASE WHEN transaction_type = 'Credit' THEN transaction_amount ELSE 0 END), 2) AS total_credit,
    SUM(CASE WHEN transaction_status = 'Failed' THEN 1 ELSE 0 END) AS failed_count
FROM Transactions
GROUP BY transaction_date
ORDER BY transaction_date;

-- [QUERY: Q31_Monthly_Trends]
SELECT
    strftime('%Y-%m', transaction_date) AS year_month,
    COUNT(*) AS total_transactions,
    ROUND(SUM(CASE WHEN transaction_type = 'Debit' THEN transaction_amount ELSE 0 END), 2) AS total_debit,
    ROUND(SUM(CASE WHEN transaction_type = 'Credit' THEN transaction_amount ELSE 0 END), 2) AS total_credit,
    SUM(CASE WHEN transaction_status = 'Failed' THEN 1 ELSE 0 END) AS failed_count
FROM Transactions
GROUP BY year_month
ORDER BY year_month;

-- [QUERY: Q32_Top_Customers]
SELECT
    c.customer_id,
    c.customer_name,
    COUNT(DISTINCT a.account_id) AS num_accounts,
    COUNT(t.transaction_id) AS total_transactions,
    ROUND(SUM(t.transaction_amount), 2) AS total_amount
FROM Customers c
JOIN Accounts a ON c.customer_id = a.customer_id
JOIN Transactions t ON a.account_id = t.account_id
GROUP BY c.customer_id, c.customer_name
ORDER BY total_transactions DESC, total_amount DESC
LIMIT 10;

-- [QUERY: Q33_Multi_Location_Tx]
SELECT
    account_id,
    COUNT(DISTINCT transaction_location) AS distinct_locations,
    GROUP_CONCAT(DISTINCT transaction_location) AS locations_used,
    COUNT(*) AS total_transactions
FROM Transactions
GROUP BY account_id
HAVING COUNT(DISTINCT transaction_location) > 1
ORDER BY distinct_locations DESC, total_transactions DESC;

-- [QUERY: Q34_Repeated_Failures]
SELECT
    account_id,
    COUNT(*) AS failed_count,
    MIN(transaction_date) AS first_failed_date,
    MAX(transaction_date) AS last_failed_date,
    ROUND(SUM(transaction_amount), 2) AS total_failed_amount
FROM Transactions
WHERE transaction_status = 'Failed'
GROUP BY account_id
HAVING COUNT(*) >= 2
ORDER BY failed_count DESC;

-- [QUERY: Q35_MoM_Tx_Increase]
WITH monthly AS (
    SELECT
        account_id,
        strftime('%Y-%m', transaction_date) AS year_month,
        COUNT(*) AS tx_count
    FROM Transactions
    GROUP BY account_id, year_month
),
with_prev AS (
    SELECT
        account_id,
        year_month,
        tx_count,
        LAG(tx_count) OVER (PARTITION BY account_id ORDER BY year_month) AS prev_month_count
    FROM monthly
)
SELECT
    account_id,
    year_month,
    prev_month_count,
    tx_count AS current_month_count,
    (tx_count - prev_month_count) AS tx_increase
FROM with_prev
WHERE prev_month_count IS NOT NULL AND tx_count > prev_month_count
ORDER BY tx_increase DESC, account_id;
