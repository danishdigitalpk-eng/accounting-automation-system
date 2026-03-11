"""
utils.py — Shared utilities for LedgerAI Accounting System
"""
import pandas as pd
import sqlite3
import os
from datetime import datetime

DB_PATH = "ledgerai.db"

# ─────────────────────────────────────────────
# CHART OF ACCOUNTS
# ─────────────────────────────────────────────
DEFAULT_CHART = [
    # Assets
    ("1001", "Cash",                        "Asset"),
    ("1100", "Petty Cash",                  "Asset"),
    ("1200", "Accounts Receivable",         "Asset"),
    ("1300", "Inventory",                   "Asset"),
    ("1400", "Prepaid Expenses",            "Asset"),
    ("1500", "Equipment",                   "Asset"),
    ("1600", "Accumulated Depreciation",    "Asset"),
    # Liabilities
    ("2001", "Accounts Payable",            "Liability"),
    ("2100", "Salaries Payable",            "Liability"),
    ("2200", "Taxes Payable",               "Liability"),
    ("2300", "Notes Payable",               "Liability"),
    ("2400", "Unearned Revenue",            "Liability"),
    # Equity
    ("3001", "Common Stock",                "Equity"),
    ("3100", "Retained Earnings",           "Equity"),
    ("3200", "Dividends",                   "Equity"),
    # Revenue
    ("4001", "Sales Revenue",               "Revenue"),
    ("4100", "Service Revenue",             "Revenue"),
    ("4200", "Interest Income",             "Revenue"),
    # Expenses
    ("5001", "Cost of Goods Sold",          "Expense"),
    ("5100", "Salaries Expense",            "Expense"),
    ("5200", "Rent Expense",                "Expense"),
    ("5300", "Utilities Expense",           "Expense"),
    ("5400", "Advertising Expense",         "Expense"),
    ("5500", "Depreciation Expense",        "Expense"),
    ("5600", "Interest Expense",            "Expense"),
    ("5700", "Insurance Expense",           "Expense"),
    ("5800", "Office Supplies Expense",     "Expense"),
]

ACCOUNT_TYPES = ["Asset", "Liability", "Equity", "Revenue", "Expense"]
NORMAL_BALANCE = {
    "Asset":     "Debit",
    "Liability": "Credit",
    "Equity":    "Credit",
    "Revenue":   "Credit",
    "Expense":   "Debit",
}

# ─────────────────────────────────────────────
# DATABASE
# ─────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS chart_of_accounts (
            account_code TEXT PRIMARY KEY,
            account_name TEXT NOT NULL,
            account_type TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS journal_entries (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_date  TEXT,
            account_code TEXT,
            account_name TEXT,
            debit       REAL DEFAULT 0,
            credit      REAL DEFAULT 0,
            description TEXT,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # Seed chart of accounts if empty
    c.execute("SELECT COUNT(*) FROM chart_of_accounts")
    if c.fetchone()[0] == 0:
        c.executemany(
            "INSERT OR IGNORE INTO chart_of_accounts VALUES (?,?,?)",
            DEFAULT_CHART
        )
    conn.commit()
    conn.close()


def get_chart_of_accounts() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM chart_of_accounts ORDER BY account_code", conn)
    conn.close()
    return df


def save_chart_of_accounts(df: pd.DataFrame):
    conn = sqlite3.connect(DB_PATH)
    df.to_sql("chart_of_accounts", conn, if_exists="replace", index=False)
    conn.close()


def get_journal_entries() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        "SELECT * FROM journal_entries ORDER BY entry_date, id", conn
    )
    conn.close()
    if df.empty:
        df = pd.DataFrame(columns=[
            "id","entry_date","account_code","account_name",
            "debit","credit","description","created_at"
        ])
    df["debit"]  = pd.to_numeric(df["debit"],  errors="coerce").fillna(0)
    df["credit"] = pd.to_numeric(df["credit"], errors="coerce").fillna(0)
    return df


def save_journal_entries(df: pd.DataFrame):
    conn = sqlite3.connect(DB_PATH)
    cols = ["entry_date","account_code","account_name","debit","credit","description"]
    df[cols].to_sql("journal_entries", conn, if_exists="append", index=False)
    conn.commit()
    conn.close()


def clear_journal_entries():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM journal_entries")
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# SAMPLE DATA
# ─────────────────────────────────────────────
SAMPLE_ENTRIES = [
    # Jan — Owner invests cash
    ("2024-01-01", "1001", "Cash",               50000, 0,     "Owner capital contribution"),
    ("2024-01-01", "3001", "Common Stock",        0,     50000, "Owner capital contribution"),
    # Jan — Buy equipment
    ("2024-01-05", "1500", "Equipment",           12000, 0,     "Purchase office equipment"),
    ("2024-01-05", "1001", "Cash",                0,     12000, "Purchase office equipment"),
    # Jan — Sales revenue
    ("2024-01-10", "1001", "Cash",                28000, 0,     "Cash sales"),
    ("2024-01-10", "4001", "Sales Revenue",       0,     28000, "Cash sales"),
    # Jan — COGS
    ("2024-01-10", "5001", "Cost of Goods Sold",  14000, 0,     "Cost of goods sold"),
    ("2024-01-10", "1300", "Inventory",           0,     14000, "Cost of goods sold"),
    # Jan — Salaries
    ("2024-01-31", "5100", "Salaries Expense",    6000,  0,     "January salaries"),
    ("2024-01-31", "1001", "Cash",                0,     6000,  "January salaries"),
    # Feb — Service revenue on credit
    ("2024-02-05", "1200", "Accounts Receivable", 8500,  0,     "Service revenue on credit"),
    ("2024-02-05", "4100", "Service Revenue",     0,     8500,  "Service revenue on credit"),
    # Feb — Rent expense
    ("2024-02-10", "5200", "Rent Expense",        2400,  0,     "February rent"),
    ("2024-02-10", "1001", "Cash",                0,     2400,  "February rent"),
    # Feb — Utilities
    ("2024-02-15", "5300", "Utilities Expense",   850,   0,     "February utilities"),
    ("2024-02-15", "2001", "Accounts Payable",    0,     850,   "February utilities"),
    # Feb — Collect receivable
    ("2024-02-28", "1001", "Cash",                8500,  0,     "Collected receivable"),
    ("2024-02-28", "1200", "Accounts Receivable", 0,     8500,  "Collected receivable"),
    # Mar — Advertising
    ("2024-03-01", "5400", "Advertising Expense", 1200,  0,     "March advertising"),
    ("2024-03-01", "1001", "Cash",                0,     1200,  "March advertising"),
    # Mar — Sales revenue
    ("2024-03-15", "1001", "Cash",                18000, 0,     "March cash sales"),
    ("2024-03-15", "4001", "Sales Revenue",       0,     18000, "March cash sales"),
    # Mar — COGS for March
    ("2024-03-15", "5001", "Cost of Goods Sold",  9000,  0,     "March COGS"),
    ("2024-03-15", "1300", "Inventory",           0,     9000,  "March COGS"),
    # Mar — Depreciation
    ("2024-03-31", "5500", "Depreciation Expense",200,   0,     "Q1 depreciation"),
    ("2024-03-31", "1600", "Accumulated Depreciation", 0, 200,  "Q1 depreciation"),
]


def load_sample_data():
    clear_journal_entries()
    df = pd.DataFrame(SAMPLE_ENTRIES, columns=[
        "entry_date","account_code","account_name","debit","credit","description"
    ])
    save_journal_entries(df)


# ─────────────────────────────────────────────
# VALIDATION
# ─────────────────────────────────────────────
def validate_entries(df: pd.DataFrame, coa: pd.DataFrame) -> list[str]:
    errors = []
    valid_names = set(coa["account_name"].str.strip().str.lower())

    total_debit  = round(df["debit"].sum(), 2)
    total_credit = round(df["credit"].sum(), 2)
    if total_debit != total_credit:
        errors.append(
            f"❌ Total Debits (${total_debit:,.2f}) ≠ Total Credits (${total_credit:,.2f})"
        )

    for _, row in df.iterrows():
        name = str(row.get("account_name","")).strip().lower()
        if name and name not in valid_names:
            errors.append(f"⚠️ Unknown account: '{row['account_name']}'")

    return errors


# ─────────────────────────────────────────────
# FORMATTING
# ─────────────────────────────────────────────
def fmt_currency(value: float) -> str:
    if value < 0:
        return f"(${abs(value):,.2f})"
    return f"${value:,.2f}"


def to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Report") -> bytes:
    from io import BytesIO
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name=sheet_name, index=False)
    return buf.getvalue()


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode()
