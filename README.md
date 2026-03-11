# 📒 LedgerAI — Accounting Automation System

> Convert journal entries into complete financial statements automatically.  
> Built with Python, Streamlit, Pandas, SQLite, and Plotly.

---

## 🗂 Project Structure

```
accounting_system/
│
├── index.html              ← Front-page landing (open in browser)
├── app.py                  ← Main Streamlit application (entry point)
├── journal_module.py       ← Journal entry input, upload & validation
├── ledger_module.py        ← General Ledger generation
├── trial_balance.py        ← Trial Balance generation
├── financial_statements.py ← Income Statement & Balance Sheet
├── utils.py                ← Shared utilities, DB, chart of accounts
├── requirements.txt        ← Python dependencies
└── README.md               ← This file
```

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the application

```bash
streamlit run app.py
```

### 3. Open in browser

Streamlit will automatically open `http://localhost:8501`

### 4. Load sample data

- Go to **Journal Entries** → **Sample Data** tab
- Click **Load Sample Data**
- Navigate to any report page

---

## 📋 Features

| Feature                | Description                                      |
|------------------------|--------------------------------------------------|
| 📒 Journal Entries     | Manual form + Excel/CSV upload with validation   |
| 📚 General Ledger      | Grouped by account, shows debit/credit/balance   |
| ⚖️ Trial Balance       | Verified debit = credit with balance check       |
| 📈 Income Statement    | Revenue – Expenses = Net Income                  |
| 🏦 Balance Sheet       | Assets = Liabilities + Equity verified           |
| 🏠 Dashboard           | KPIs + Plotly charts for trends & breakdowns     |
| 🗂️ Chart of Accounts  | 25 default accounts, add custom accounts         |
| 📥 Export             | All reports exportable to Excel (.xlsx) or CSV   |

---

## 📁 Upload Format

Your CSV or Excel file needs these columns:

| Column        | Required | Example          |
|---------------|----------|------------------|
| `date`        | ✅       | 2024-01-15       |
| `account_name`| ✅       | Cash             |
| `debit`       | ✅       | 5000             |
| `credit`      | ✅       | 0                |
| `description` | Optional | Owner investment |
| `account_code`| Optional | 1001             |

**Rule:** Total debits must equal total credits in every upload.

---

## ☁️ Deploy to Streamlit Cloud

1. Push this folder to a **GitHub repository**
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repo and set **Main file path** to `app.py`
4. Click **Deploy** — done!

> **Note:** SQLite data resets on each Streamlit Cloud restart.  
> For persistent cloud storage, swap SQLite for a hosted PostgreSQL.

---

## 🏗 Accounting Logic

### Normal Balances
| Type       | Normal Balance | Increases With |
|------------|---------------|----------------|
| Asset      | Debit         | Debit          |
| Liability  | Credit        | Credit         |
| Equity     | Credit        | Credit         |
| Revenue    | Credit        | Credit         |
| Expense    | Debit         | Debit          |

### Accounting Equation
```
Assets = Liabilities + Equity
```
The Balance Sheet verifies this equation automatically.

### Trial Balance
```
Σ All Debits = Σ All Credits
```
Validated automatically on every report generation.

---

## 🧪 Default Chart of Accounts

| Code | Account                    | Type       |
|------|----------------------------|------------|
| 1001 | Cash                       | Asset      |
| 1200 | Accounts Receivable        | Asset      |
| 1300 | Inventory                  | Asset      |
| 1500 | Equipment                  | Asset      |
| 2001 | Accounts Payable           | Liability  |
| 2100 | Salaries Payable           | Liability  |
| 3001 | Common Stock               | Equity     |
| 3100 | Retained Earnings          | Equity     |
| 4001 | Sales Revenue              | Revenue    |
| 4100 | Service Revenue            | Revenue    |
| 5001 | Cost of Goods Sold         | Expense    |
| 5100 | Salaries Expense           | Expense    |
| 5200 | Rent Expense               | Expense    |
| ...  | *(25 accounts total)*      | ...        |

---

## 📦 Tech Stack

- **Python 3.10+**
- **Streamlit** — UI framework
- **Pandas** — Accounting calculations
- **SQLite** — Local data storage
- **Openpyxl** — Excel read/write
- **Plotly** — Interactive charts

---

Built with ❤️ as a complete accounting automation system.
