"""
ledger_module.py — General Ledger generation and display
"""
import pandas as pd
import streamlit as st
from utils import (
    get_journal_entries, get_chart_of_accounts,
    fmt_currency, to_excel_bytes, to_csv_bytes, NORMAL_BALANCE
)


def build_general_ledger(entries: pd.DataFrame, coa: pd.DataFrame) -> pd.DataFrame:
    """Aggregate journal entries into a General Ledger DataFrame."""
    if entries.empty:
        return pd.DataFrame()

    # Merge account type from COA
    merged = entries.merge(
        coa[["account_name","account_type","account_code"]],
        on="account_name", how="left", suffixes=("","_coa")
    )
    if "account_type" not in merged.columns:
        merged["account_type"] = "Unknown"
    merged["account_type"] = merged["account_type"].fillna("Unknown")

    # Use account_code from entries if available, else from COA
    if "account_code_coa" in merged.columns:
        merged["account_code"] = merged["account_code"].fillna(merged["account_code_coa"])

    grouped = merged.groupby(
        ["account_code","account_name","account_type"], as_index=False
    ).agg(total_debit=("debit","sum"), total_credit=("credit","sum"))

    # Compute balance based on normal balance side
    def compute_balance(row):
        nb = NORMAL_BALANCE.get(row["account_type"], "Debit")
        if nb == "Debit":
            return row["total_debit"] - row["total_credit"]
        else:
            return row["total_credit"] - row["total_debit"]

    grouped["balance"] = grouped.apply(compute_balance, axis=1)
    grouped = grouped.sort_values(["account_code","account_name"])
    return grouped


def build_ledger_detail(entries: pd.DataFrame, account_name: str) -> pd.DataFrame:
    """Return all transactions for a single account with running balance."""
    df = entries[entries["account_name"] == account_name].copy()
    df = df.sort_values("entry_date").reset_index(drop=True)
    df["running_balance"] = (df["debit"] - df["credit"]).cumsum()
    return df[["entry_date","description","debit","credit","running_balance"]]


def render_general_ledger():
    st.header("📚 General Ledger")
    entries = get_journal_entries()
    coa     = get_chart_of_accounts()

    if entries.empty:
        st.info("No journal entries found. Go to Journal Entries to add or upload data.")
        return

    ledger = build_general_ledger(entries, coa)

    # ── SUMMARY TABLE ──────────────────────────────────────────
    st.subheader("Ledger Summary — All Accounts")

    # Group by account type for coloured sections
    type_order = ["Asset","Liability","Equity","Revenue","Expense"]
    type_colors = {
        "Asset":     "#e8f5e9",
        "Liability": "#fce4ec",
        "Equity":    "#fff8e1",
        "Revenue":   "#e3f2fd",
        "Expense":   "#fbe9e7",
    }

    display_rows = []
    for atype in type_order:
        subset = ledger[ledger["account_type"] == atype]
        if subset.empty:
            continue
        for _, row in subset.iterrows():
            display_rows.append({
                "Code":         row["account_code"],
                "Account":      row["account_name"],
                "Type":         row["account_type"],
                "Total Debit":  row["total_debit"],
                "Total Credit": row["total_credit"],
                "Balance":      row["balance"],
            })

    disp_df = pd.DataFrame(display_rows)

    # Format for display
    disp_fmt = disp_df.copy()
    for col in ["Total Debit","Total Credit","Balance"]:
        disp_fmt[col] = disp_fmt[col].apply(fmt_currency)

    st.dataframe(disp_fmt, use_container_width=True, height=460)

    # Totals row
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Accounts",      len(ledger))
    c2.metric("Total Debits",  fmt_currency(ledger["total_debit"].sum()))
    c3.metric("Total Credits", fmt_currency(ledger["total_credit"].sum()))
    net = ledger["total_debit"].sum() - ledger["total_credit"].sum()
    c4.metric("Net",           fmt_currency(net), delta="Balanced ✓" if abs(net) < 0.01 else "⚠ Imbalance")

    st.markdown("---")

    # ── DETAILED LEDGER (T-accounts) ──────────────────────────
    st.subheader("Account Detail")
    account_list = sorted(entries["account_name"].unique())
    selected_account = st.selectbox("Select an account", account_list)

    if selected_account:
        detail = build_ledger_detail(entries, selected_account)

        # T-account style header
        acct_info = coa[coa["account_name"] == selected_account]
        if not acct_info.empty:
            row = acct_info.iloc[0]
            st.markdown(f"""
<div style="display:flex;gap:1rem;align-items:center;margin-bottom:.5rem">
  <span style="font-size:1.1rem;font-weight:700">{row['account_name']}</span>
  <span style="background:#1a7f6e;color:#fff;padding:.2rem .7rem;border-radius:4px;font-size:.75rem;font-weight:700">{row['account_type']}</span>
  <span style="background:#0a0a0f;color:#f5f2eb;padding:.2rem .7rem;border-radius:4px;font-size:.75rem;font-family:monospace">{row['account_code']}</span>
</div>
""", unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Debit",  fmt_currency(detail["debit"].sum()))
        c2.metric("Total Credit", fmt_currency(detail["credit"].sum()))
        c3.metric("Net Balance",  fmt_currency(detail["debit"].sum() - detail["credit"].sum()))

        fmt_detail = detail.copy()
        for col in ["debit","credit","running_balance"]:
            fmt_detail[col] = fmt_detail[col].apply(fmt_currency)
        fmt_detail.columns = ["Date","Description","Debit","Credit","Running Balance"]
        st.dataframe(fmt_detail, use_container_width=True, height=300)

    st.markdown("---")
    # ── EXPORT ────────────────────────────────────────────────
    st.subheader("Export General Ledger")
    c1, c2 = st.columns(2)
    c1.download_button("📥 Export Excel", to_excel_bytes(disp_df, "General Ledger"), "general_ledger.xlsx")
    c2.download_button("📥 Export CSV",   to_csv_bytes(disp_df),                     "general_ledger.csv")
