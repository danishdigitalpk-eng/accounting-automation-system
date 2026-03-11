"""
financial_statements.py — Income Statement and Balance Sheet
"""
import pandas as pd
import streamlit as st
from utils import (
    get_journal_entries, get_chart_of_accounts,
    fmt_currency, to_excel_bytes, to_csv_bytes
)
from ledger_module import build_general_ledger


# ─────────────────────────────────────────────────────────
# INCOME STATEMENT
# ─────────────────────────────────────────────────────────
def build_income_statement(ledger: pd.DataFrame):
    """Returns (revenue_df, expense_df, total_revenue, total_expenses, net_income)."""
    rev = ledger[ledger["account_type"] == "Revenue"].copy()
    exp = ledger[ledger["account_type"] == "Expense"].copy()
    total_rev = rev["balance"].sum()
    total_exp = exp["balance"].sum()
    net_income = total_rev - total_exp
    return rev, exp, total_rev, total_exp, net_income


def render_income_statement():
    st.header("📈 Income Statement")
    entries = get_journal_entries()
    coa     = get_chart_of_accounts()

    if entries.empty:
        st.info("No journal entries found. Go to Journal Entries to add or upload data.")
        return

    ledger = build_general_ledger(entries, coa)
    rev_df, exp_df, total_rev, total_exp, net_income = build_income_statement(ledger)

    # ── KPI METRICS ───────────────────────────────────────────
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Revenue",  fmt_currency(total_rev),  delta=None)
    c2.metric("Total Expenses", fmt_currency(total_exp),  delta=None)
    ni_delta = "Profit" if net_income >= 0 else "Loss"
    c3.metric("Net Income",     fmt_currency(net_income), delta=ni_delta,
              delta_color="normal" if net_income >= 0 else "inverse")

    st.markdown("---")

    # ── FORMATTED STATEMENT ───────────────────────────────────
    st.markdown("""
<div style="max-width:640px;margin:0 auto">
  <div style="text-align:center;margin-bottom:1.5rem">
    <h3 style="font-family:'Georgia',serif;margin:0;font-size:1.4rem">LedgerAI</h3>
    <p style="font-weight:700;margin:.2rem 0;font-size:1.05rem">INCOME STATEMENT</p>
    <p style="color:#888;font-size:.85rem">For the Reporting Period</p>
    <hr style="border:none;border-top:2px solid #0a0a0f">
  </div>
</div>
""", unsafe_allow_html=True)

    # Revenue Section
    st.markdown("#### 📊 Revenue")
    if rev_df.empty:
        st.info("No revenue accounts found.")
    else:
        for _, row in rev_df.iterrows():
            cols = st.columns([3, 1])
            cols[0].write(f"  {row['account_name']}")
            cols[1].write(f"**{fmt_currency(row['balance'])}**")

    st.markdown(f"""
<div style="display:flex;justify-content:space-between;
            border-top:1px solid #ccc;border-bottom:1px solid #ccc;
            padding:.6rem 0;font-weight:700;font-size:1rem;margin:.5rem 0">
  <span>Total Revenue</span>
  <span style="color:#1a7f6e">{fmt_currency(total_rev)}</span>
</div>
""", unsafe_allow_html=True)

    st.markdown("#### 💸 Expenses")
    if exp_df.empty:
        st.info("No expense accounts found.")
    else:
        for _, row in exp_df.iterrows():
            cols = st.columns([3, 1])
            cols[0].write(f"  {row['account_name']}")
            cols[1].write(f"**({fmt_currency(row['balance'])})**")

    st.markdown(f"""
<div style="display:flex;justify-content:space-between;
            border-top:1px solid #ccc;border-bottom:1px solid #ccc;
            padding:.6rem 0;font-weight:700;font-size:1rem;margin:.5rem 0">
  <span>Total Expenses</span>
  <span style="color:#b84a2f">({fmt_currency(total_exp)})</span>
</div>
""", unsafe_allow_html=True)

    # Net Income line
    ni_color = "#1a7f6e" if net_income >= 0 else "#b84a2f"
    ni_label = "NET INCOME" if net_income >= 0 else "NET LOSS"
    st.markdown(f"""
<div style="display:flex;justify-content:space-between;
            border-top:3px double #0a0a0f;
            padding:.8rem 0;font-weight:800;font-size:1.2rem;margin:.5rem 0">
  <span>{ni_label}</span>
  <span style="color:{ni_color}">{fmt_currency(net_income)}</span>
</div>
""", unsafe_allow_html=True)

    st.markdown("---")
    # ── EXPORT ────────────────────────────────────────────────
    export_rows = []
    export_rows.append({"Section": "Revenue", "Account": "", "Amount": ""})
    for _, row in rev_df.iterrows():
        export_rows.append({"Section": "Revenue", "Account": row["account_name"], "Amount": row["balance"]})
    export_rows.append({"Section": "Revenue", "Account": "TOTAL REVENUE", "Amount": total_rev})
    export_rows.append({"Section": "Expenses", "Account": "", "Amount": ""})
    for _, row in exp_df.iterrows():
        export_rows.append({"Section": "Expenses", "Account": row["account_name"], "Amount": row["balance"]})
    export_rows.append({"Section": "Expenses", "Account": "TOTAL EXPENSES", "Amount": total_exp})
    export_rows.append({"Section": "Net", "Account": ni_label, "Amount": net_income})

    export_df = pd.DataFrame(export_rows)
    c1, c2 = st.columns(2)
    c1.download_button("📥 Export Excel", to_excel_bytes(export_df, "Income Statement"), "income_statement.xlsx")
    c2.download_button("📥 Export CSV",   to_csv_bytes(export_df),                       "income_statement.csv")


# ─────────────────────────────────────────────────────────
# BALANCE SHEET
# ─────────────────────────────────────────────────────────
def build_balance_sheet(ledger: pd.DataFrame, net_income: float):
    """Returns (assets_df, liabilities_df, equity_df, totals dict)."""
    assets      = ledger[ledger["account_type"] == "Asset"].copy()
    liabilities = ledger[ledger["account_type"] == "Liability"].copy()
    equity      = ledger[ledger["account_type"] == "Equity"].copy()

    total_assets      = assets["balance"].sum()
    total_liabilities = liabilities["balance"].sum()
    total_equity      = equity["balance"].sum() + net_income  # Include current period net income
    total_l_e         = total_liabilities + total_equity

    return assets, liabilities, equity, {
        "total_assets":      total_assets,
        "total_liabilities": total_liabilities,
        "total_equity":      total_equity,
        "total_l_e":         total_l_e,
        "balanced":          abs(total_assets - total_l_e) < 0.01,
    }


def render_balance_sheet():
    st.header("🏦 Balance Sheet")
    entries = get_journal_entries()
    coa     = get_chart_of_accounts()

    if entries.empty:
        st.info("No journal entries found. Go to Journal Entries to add or upload data.")
        return

    ledger = build_general_ledger(entries, coa)

    # Get net income from Income Statement
    from financial_statements import build_income_statement
    _, _, total_rev, total_exp, net_income = build_income_statement(ledger)

    assets, liabilities, equity, totals = build_balance_sheet(ledger, net_income)

    # ── KPI METRICS ───────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Assets",      fmt_currency(totals["total_assets"]))
    c2.metric("Total Liabilities", fmt_currency(totals["total_liabilities"]))
    c3.metric("Total Equity",      fmt_currency(totals["total_equity"]))
    diff = abs(totals["total_assets"] - totals["total_l_e"])
    c4.metric("A = L + E",
              "✅ Balanced" if totals["balanced"] else f"⚠ ${diff:,.2f} off",
              delta_color="normal" if totals["balanced"] else "inverse")

    st.markdown("---")

    if totals["balanced"]:
        st.success("✅ **Accounting equation holds: Assets = Liabilities + Equity**")
    else:
        st.error(f"⚠️ Accounting equation imbalance: Assets={fmt_currency(totals['total_assets'])} vs L+E={fmt_currency(totals['total_l_e'])}")

    # ── FORMATTED STATEMENT ───────────────────────────────────
    st.markdown("""
<div style="text-align:center;margin:1rem 0">
  <h3 style="font-family:'Georgia',serif;margin:0;font-size:1.4rem">LedgerAI</h3>
  <p style="font-weight:700;margin:.2rem 0;font-size:1.05rem">BALANCE SHEET</p>
  <p style="color:#888;font-size:.85rem">As of the End of Reporting Period</p>
  <hr style="border:none;border-top:2px solid #0a0a0f">
</div>
""", unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    # ── ASSETS ────────────────────────────────────────────────
    with col1:
        st.markdown("#### 🏢 Assets")
        for _, row in assets.iterrows():
            c = st.columns([3, 1])
            c[0].write(f"  {row['account_name']}")
            c[1].write(f"**{fmt_currency(row['balance'])}**")
        st.markdown(f"""
<div style="display:flex;justify-content:space-between;
            border-top:2px solid #0a0a0f;padding:.5rem 0;font-weight:700">
  <span>Total Assets</span>
  <span style="color:#1a7f6e">{fmt_currency(totals['total_assets'])}</span>
</div>""", unsafe_allow_html=True)

    # ── LIABILITIES + EQUITY ──────────────────────────────────
    with col2:
        st.markdown("#### 📋 Liabilities")
        for _, row in liabilities.iterrows():
            c = st.columns([3, 1])
            c[0].write(f"  {row['account_name']}")
            c[1].write(f"**{fmt_currency(row['balance'])}**")
        st.markdown(f"""
<div style="display:flex;justify-content:space-between;
            border-top:1px solid #ccc;padding:.5rem 0;font-weight:600;margin:.3rem 0">
  <span>Total Liabilities</span>
  <span style="color:#b84a2f">{fmt_currency(totals['total_liabilities'])}</span>
</div>""", unsafe_allow_html=True)

        st.markdown("#### 💼 Equity")
        for _, row in equity.iterrows():
            c = st.columns([3, 1])
            c[0].write(f"  {row['account_name']}")
            c[1].write(f"**{fmt_currency(row['balance'])}**")

        # Net Income line in Equity
        c = st.columns([3, 1])
        c[0].write(f"  Net Income (current period)")
        ni_color = "#1a7f6e" if net_income >= 0 else "#b84a2f"
        c[1].markdown(f"<span style='color:{ni_color};font-weight:700'>{fmt_currency(net_income)}</span>", unsafe_allow_html=True)

        st.markdown(f"""
<div style="display:flex;justify-content:space-between;
            border-top:1px solid #ccc;padding:.5rem 0;font-weight:600;margin:.3rem 0">
  <span>Total Equity</span>
  <span style="color:#1a7f6e">{fmt_currency(totals['total_equity'])}</span>
</div>""", unsafe_allow_html=True)

        st.markdown(f"""
<div style="display:flex;justify-content:space-between;
            border-top:3px double #0a0a0f;padding:.6rem 0;font-weight:800;font-size:1.1rem">
  <span>Total Liabilities + Equity</span>
  <span style="color:#1a7f6e">{fmt_currency(totals['total_l_e'])}</span>
</div>""", unsafe_allow_html=True)

    st.markdown("---")
    # ── EXPORT ────────────────────────────────────────────────
    export_rows = []
    export_rows.append({"Section":"ASSETS","Account":"","Balance":""})
    for _,row in assets.iterrows():
        export_rows.append({"Section":"Asset","Account":row["account_name"],"Balance":row["balance"]})
    export_rows.append({"Section":"TOTAL ASSETS","Account":"","Balance":totals["total_assets"]})
    export_rows.append({"Section":"LIABILITIES","Account":"","Balance":""})
    for _,row in liabilities.iterrows():
        export_rows.append({"Section":"Liability","Account":row["account_name"],"Balance":row["balance"]})
    export_rows.append({"Section":"EQUITY","Account":"","Balance":""})
    for _,row in equity.iterrows():
        export_rows.append({"Section":"Equity","Account":row["account_name"],"Balance":row["balance"]})
    export_rows.append({"Section":"Equity","Account":"Net Income","Balance":net_income})
    export_rows.append({"Section":"TOTAL L+E","Account":"","Balance":totals["total_l_e"]})

    export_df = pd.DataFrame(export_rows)
    c1, c2 = st.columns(2)
    c1.download_button("📥 Export Excel", to_excel_bytes(export_df, "Balance Sheet"), "balance_sheet.xlsx")
    c2.download_button("📥 Export CSV",   to_csv_bytes(export_df),                    "balance_sheet.csv")
