"""
trial_balance.py — Trial Balance generation and display
"""
import pandas as pd
import streamlit as st
from utils import (
    get_journal_entries, get_chart_of_accounts,
    fmt_currency, to_excel_bytes, to_csv_bytes, NORMAL_BALANCE
)
from ledger_module import build_general_ledger


def build_trial_balance(entries: pd.DataFrame, coa: pd.DataFrame) -> pd.DataFrame:
    """
    Build a trial balance DataFrame.
    Debit accounts show balance in Debit column; Credit accounts in Credit column.
    """
    ledger = build_general_ledger(entries, coa)
    if ledger.empty:
        return pd.DataFrame()

    rows = []
    for _, row in ledger.iterrows():
        nb = NORMAL_BALANCE.get(row["account_type"], "Debit")
        balance = abs(row["balance"])
        tb_debit  = balance if nb == "Debit"  else 0.0
        tb_credit = balance if nb == "Credit" else 0.0
        rows.append({
            "account_code": row["account_code"],
            "account_name": row["account_name"],
            "account_type": row["account_type"],
            "debit":        tb_debit,
            "credit":       tb_credit,
        })

    tb = pd.DataFrame(rows)
    return tb


def render_trial_balance():
    st.header("⚖️ Trial Balance")
    entries = get_journal_entries()
    coa     = get_chart_of_accounts()

    if entries.empty:
        st.info("No journal entries found. Go to Journal Entries to add or upload data.")
        return

    tb = build_trial_balance(entries, coa)
    if tb.empty:
        st.warning("Could not build trial balance.")
        return

    total_dr = round(tb["debit"].sum(), 2)
    total_cr = round(tb["credit"].sum(), 2)
    balanced = abs(total_dr - total_cr) < 0.01

    # Status banner
    if balanced:
        st.success(f"✅ Trial Balance is **balanced** — Total Debits = Total Credits = **{fmt_currency(total_dr)}**")
    else:
        st.error(f"❌ Trial Balance is **NOT balanced** — Debits: {fmt_currency(total_dr)} | Credits: {fmt_currency(total_cr)}")

    # ── HEADER ────────────────────────────────────────────────
    st.markdown("""
<div style="text-align:center;margin:1.5rem 0">
  <h3 style="font-family:'Georgia',serif;margin:0">LedgerAI — Trial Balance</h3>
  <p style="color:#888;font-size:.85rem;margin:.3rem 0">As of the reporting period</p>
  <hr style="border:none;border-top:2px solid #0a0a0f;margin:.8rem 0 0">
</div>
""", unsafe_allow_html=True)

    # ── TABLE ─────────────────────────────────────────────────
    type_order = ["Asset","Liability","Equity","Revenue","Expense"]
    disp_rows  = []

    for atype in type_order:
        subset = tb[tb["account_type"] == atype]
        if subset.empty:
            continue
        for _, row in subset.iterrows():
            disp_rows.append({
                "Code":    row["account_code"],
                "Account": row["account_name"],
                "Type":    row["account_type"],
                "Debit":   fmt_currency(row["debit"])  if row["debit"]  > 0 else "—",
                "Credit":  fmt_currency(row["credit"]) if row["credit"] > 0 else "—",
            })

    disp_df = pd.DataFrame(disp_rows)
    st.dataframe(disp_df, use_container_width=True, height=460)

    # ── TOTALS ROW ─────────────────────────────────────────────
    st.markdown(f"""
<div style="display:flex;justify-content:flex-end;gap:4rem;
            border-top:3px double #0a0a0f;padding:1rem 0;margin-top:.5rem;font-weight:700;font-size:1.05rem">
  <span>TOTALS</span>
  <span style="color:#1a7f6e">{fmt_currency(total_dr)}</span>
  <span style="color:#1a7f6e">{fmt_currency(total_cr)}</span>
  {'<span style="color:#1a7f6e">✓ Balanced</span>' if balanced else '<span style="color:#b84a2f">✗ Imbalanced</span>'}
</div>
""", unsafe_allow_html=True)

    # ── SUMMARY METRICS ───────────────────────────────────────
    st.markdown("---")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Accounts", len(tb))
    c2.metric("Total Debits",   fmt_currency(total_dr))
    c3.metric("Total Credits",  fmt_currency(total_cr))
    diff = abs(total_dr - total_cr)
    c4.metric("Difference",     fmt_currency(diff), delta="Balanced ✓" if balanced else f"⚠ ${diff:,.2f}")

    # ── EXPORT ────────────────────────────────────────────────
    st.markdown("---")
    export_df = tb.copy()
    export_df.columns = ["Account Code","Account Name","Account Type","Debit","Credit"]
    c1, c2 = st.columns(2)
    c1.download_button("📥 Export Excel", to_excel_bytes(export_df, "Trial Balance"), "trial_balance.xlsx")
    c2.download_button("📥 Export CSV",   to_csv_bytes(export_df),                    "trial_balance.csv")
