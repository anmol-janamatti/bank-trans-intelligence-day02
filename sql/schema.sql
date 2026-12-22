-- Mission 02: Banking Transaction System Schema (SQLite)
-- Equivalent to MySQL database: Banking_Transaction_System

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS Transactions;
DROP TABLE IF EXISTS Accounts;
DROP TABLE IF EXISTS Customers;
DROP TABLE IF EXISTS Branches;

-- 1. Branches Table
CREATE TABLE Branches (
    branch_id       TEXT PRIMARY KEY,
    branch_name     TEXT NOT NULL UNIQUE,
    city            TEXT NOT NULL,
    state           TEXT NOT NULL,
    branch_manager  TEXT NOT NULL
);

-- 2. Customers Table
CREATE TABLE Customers (
    customer_id       TEXT PRIMARY KEY,
    customer_name     TEXT NOT NULL,
    email             TEXT NOT NULL,
    phone_number      TEXT NOT NULL,
    city              TEXT NOT NULL,
    state             TEXT NOT NULL,
    registration_date TEXT NOT NULL
);

-- 3. Accounts Table (linked to Customers and Branches)
CREATE TABLE Accounts (
    account_id        TEXT PRIMARY KEY,
    customer_id       TEXT NOT NULL,
    account_type      TEXT NOT NULL CHECK (account_type IN ('Savings', 'Current')),
    branch_name       TEXT NOT NULL,
    account_open_date TEXT NOT NULL,
    account_status    TEXT NOT NULL CHECK (account_status IN ('Active', 'Inactive', 'Blocked')),
    available_balance REAL NOT NULL CHECK (available_balance >= 0),
    FOREIGN KEY (customer_id) REFERENCES Customers(customer_id),
    FOREIGN KEY (branch_name) REFERENCES Branches(branch_name)
);

-- 4. Transactions Table (linked to Accounts)
CREATE TABLE Transactions (
    transaction_id       TEXT PRIMARY KEY,
    account_id           TEXT NOT NULL,
    transaction_date     TEXT NOT NULL,
    transaction_time     TEXT NOT NULL,
    transaction_type     TEXT NOT NULL CHECK (transaction_type IN ('Credit', 'Debit')),
    transaction_amount   REAL NOT NULL CHECK (transaction_amount > 0),
    transaction_mode     TEXT NOT NULL CHECK (transaction_mode IN ('UPI', 'ATM', 'NEFT', 'IMPS', 'Card')),
    merchant_name        TEXT NOT NULL,
    transaction_location TEXT NOT NULL,
    transaction_status   TEXT NOT NULL CHECK (transaction_status IN ('Success', 'Failed', 'Pending')),
    FOREIGN KEY (account_id) REFERENCES Accounts(account_id)
);

-- Indexes for fast investigation and dashboard queries
CREATE INDEX idx_accounts_customer   ON Accounts(customer_id);
CREATE INDEX idx_accounts_branch     ON Accounts(branch_name);
CREATE INDEX idx_tx_account          ON Transactions(account_id);
CREATE INDEX idx_tx_date             ON Transactions(transaction_date);
CREATE INDEX idx_tx_status           ON Transactions(transaction_status);
CREATE INDEX idx_tx_mode             ON Transactions(transaction_mode);
CREATE INDEX idx_tx_acc_date         ON Transactions(account_id, transaction_date);
