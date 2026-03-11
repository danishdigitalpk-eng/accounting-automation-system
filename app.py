"""
app.py — LedgerAI Accounting Automation System
Main Streamlit application entry point.
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from utils import (
    init_db, get_journal_entries, get_chart_of_accounts,
    fmt_currency, to_excel_bytes, to_csv_bytes,
    save_chart_of_accounts, ACCOUNT_TYPES
)
from ledger_module        import build_general_ledger, render_general_ledger
from trial_balance        import build_trial_balance, render_trial_balance
from financial_statements import (
    build_income_statement, render_income_statement,
    build_balance_sheet,   render_balance_sheet,
)
from journal_module import render_journal_entries

# ─────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LedgerAI — Accounting Automation",
    page_icon="📒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Mono:wght@400;500&family=Syne:wght@400;600;700;800&display=swap');

  html, body, [class*="css"] { font-family: 'Syne', sans-serif; }
  h1,h2,h3 { font-family: 'DM Serif Display', serif; }
  code, .stCodeBlock { font-family: 'DM Mono', monospace; }

  /* Sidebar */
  section[data-testid="stSidebar"] {
    background: #0a0a0f;
  }
  section[data-testid="stSidebar"] * { color: rgba(245,242,235,.85) !important; }
  section[data-testid="stSidebar"] .stRadio label { 
    font-size: .9rem; font-weight: 600; letter-spacing: .04em;
  }
  section[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.12) !important; }

  /* Metric cards */
  [data-testid="metric-container"] {
    background: #fff;
    border: 1.5px solid rgba(10,10,15,.08);
    border-radius: 10px;
    padding: 1rem;
    box-shadow: 0 2px 8px rgba(10,10,15,.06);
  }
  [data-testid="stMetricValue"] { font-family: 'DM Mono', monospace !important; }

  /* DataFrame */
  .stDataFrame { border-radius: 10px; overflow: hidden; }

  /* Buttons */
  .stButton > button {
    font-family: 'Syne', sans-serif;
    font-weight: 700; letter-spacing: .04em;
    border-radius: 6px;
  }
  .stDownloadButton > button {
    font-family: 'Syne', sans-serif;
    font-weight: 600; letter-spacing: .04em;
  }

  /* Tabs */
  .stTabs [role="tab"] { font-weight: 600; letter-spacing: .04em; }

  /* Page header accent */
  .page-header {
    border-left: 4px solid #1a7f6e;
    padding: .4rem 0 .4rem 1rem;
    margin-bottom: 1.5rem;
  }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────
# INIT
# ─────────────────────────────────────────────────────────
init_db()

# ─────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
<div style="display:flex;align-items:center;gap:.6rem;margin-bottom:1rem">
  <div style="background:#1a7f6e;border-radius:6px;width:34px;height:34px;display:grid;place-items:center;flex-shrink:0">
    <span style="font-size:1.2rem">📒</span>
  </div>
  <div>
    <div style="font-family:'DM Serif Display',serif;font-size:1.3rem;line-height:1.1">LedgerAI</div>
    <div style="font-size:.65rem;opacity:.5;letter-spacing:.1em">ACCOUNTING AUTOMATION</div>
  </div>
</div>
<hr>
""", unsafe_allow_html=True)

    page = st.radio(
        "Navigate",
        [
            "🏠 Dashboard",
            "📒 Journal Entries",
            "📚 General Ledger",
            "⚖️ Trial Balance",
            "📈 Income Statement",
            "🏦 Balance Sheet",
            "🗂️ Chart of Accounts",
        ],
        label_visibility="collapsed",
    )

    st.markdown("<hr>", unsafe_allow_html=True)
    entries_count = len(get_journal_entries())
    st.markdown(f"""
<div style="font-size:.78rem;opacity:.6;line-height:1.8">
  <div>📝 Entries: <strong>{entries_count}</strong></div>
  <div>🗄️ Storage: SQLite</div>
  <div>🐍 Python + Streamlit</div>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────────────────
def render_dashboard():
    st.markdown('<div class="page-header"><h1 style="margin:0;font-size:2rem">Dashboard</h1></div>', unsafe_allow_html=True)

    entries = get_journal_entries()
    coa     = get_chart_of_accounts()

    if entries.empty:
        st.info("👋 Welcome to **LedgerAI**! No data yet — go to **Journal Entries** to load sample data or upload your own.")
        st.markdown("""
### Quick Start
1. Navigate to **📒 Journal Entries** in the sidebar
2. Click **🔬 Sample Data** → **Load Sample Data**  
3. Come back here to see your dashboard!

Or upload your own Excel/CSV file.
        """)
        return

    ledger = build_general_ledger(entries, coa)
    _, _, total_rev, total_exp, net_income = build_income_statement(ledger)
    _, _, _, totals = build_balance_sheet(ledger, net_income)

    # ── KPI ROW ───────────────────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Revenue",     fmt_currency(total_rev))
    c2.metric("Total Expenses",    fmt_currency(total_exp))
    c3.metric("Net Income",        fmt_currency(net_income),
              delta="Profit" if net_income >= 0 else "Loss",
              delta_color="normal" if net_income >= 0 else "inverse")
    c4.metric("Total Assets",      fmt_currency(totals["total_assets"]))
    c5.metric("Accounting Eq.",    "✅ Balanced" if totals["balanced"] else "⚠ Check")

    st.markdown("---")

    # ── CHARTS ROW ────────────────────────────────────────────
    c_left, c_right = st.columns([1.4, 1])

    with c_left:
        st.subheader("Revenue vs Expenses by Month")
        entries["entry_date"] = pd.to_datetime(entries["entry_date"], errors="coerce")
        entries["month"] = entries["entry_date"].dt.to_period("M").astype(str)

        rev_accts = coa[coa["account_type"] == "Revenue"]["account_name"].tolist()
        exp_accts = coa[coa["account_type"] == "Expense"]["account_name"].tolist()

        monthly_rev = entries[entries["account_name"].isin(rev_accts)].groupby("month")["credit"].sum()
        monthly_exp = entries[entries["account_name"].isin(exp_accts)].groupby("month")["debit"].sum()

        months = sorted(set(monthly_rev.index) | set(monthly_exp.index))
        fig = go.Figure()
        fig.add_bar(
            x=months,
            y=[monthly_rev.get(m, 0) for m in months],
            name="Revenue",
            marker_color="#2fb89e",
        )
        fig.add_bar(
            x=months,
            y=[monthly_exp.get(m, 0) for m in months],
            name="Expenses",
            marker_color="#f87a60",
        )
        fig.update_layout(
            barmode="group",
            plot_bgcolor="white",
            paper_bgcolor="white",
            font_family="Syne",
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=10,r=10,t=30,b=10),
            height=320,
        )
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(showgrid=True, gridcolor="#f0f0f0", tickprefix="$")
        st.plotly_chart(fig, use_container_width=True)

    with c_right:
        st.subheader("Assets Breakdown")
        asset_data = ledger[ledger["account_type"] == "Asset"]
        asset_data = asset_data[asset_data["balance"] > 0]
        if not asset_data.empty:
            fig2 = px.pie(
                asset_data,
                values="balance",
                names="account_name",
                color_discrete_sequence=["#1a7f6e","#2fb89e","#c8a94a","#e8d48a","#0a0a0f","#444"],
                hole=0.45,
            )
            fig2.update_layout(
                showlegend=True,
                legend=dict(font_size=11),
                margin=dict(l=10,r=10,t=10,b=10),
                height=320,
                font_family="Syne",
                paper_bgcolor="white",
            )
            fig2.update_traces(textinfo="percent", textfont_size=11)
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No asset balances to chart.")

    st.markdown("---")

    # ── ACCOUNT TYPE BREAKDOWN ────────────────────────────────
    c_left2, c_right2 = st.columns(2)

    with c_left2:
        st.subheader("Expense Breakdown")
        exp_data = ledger[ledger["account_type"] == "Expense"]
        exp_data = exp_data[exp_data["balance"] > 0]
        if not exp_data.empty:
            fig3 = px.bar(
                exp_data.sort_values("balance", ascending=True),
                x="balance", y="account_name",
                orientation="h",
                color_discrete_sequence=["#f87a60"],
            )
            fig3.update_layout(
                plot_bgcolor="white", paper_bgcolor="white",
                margin=dict(l=10,r=10,t=10,b=10),
                height=280, font_family="Syne",
                xaxis_title="", yaxis_title="",
            )
            fig3.update_xaxes(tickprefix="$", showgrid=True, gridcolor="#f0f0f0")
            fig3.update_yaxes(showgrid=False)
            st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("No expense data.")

    with c_right2:
        st.subheader("Balance Sheet Summary")
        bs_labels = ["Assets", "Liabilities", "Equity"]
        bs_values = [
            totals["total_assets"],
            totals["total_liabilities"],
            totals["total_equity"],
        ]
        bs_colors = ["#1a7f6e", "#f87a60", "#c8a94a"]
        fig4 = go.Figure(go.Bar(
            x=bs_labels, y=bs_values,
            marker_color=bs_colors,
            text=[fmt_currency(v) for v in bs_values],
            textposition="outside",
        ))
        fig4.update_layout(
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10,r=10,t=10,b=10),
            height=280, font_family="Syne",
            yaxis_tickprefix="$", showlegend=False,
        )
        fig4.update_yaxes(showgrid=True, gridcolor="#f0f0f0")
        st.plotly_chart(fig4, use_container_width=True)

    st.markdown("---")

    # ── RECENT ENTRIES ────────────────────────────────────────
    st.subheader("Recent Journal Entries")
    recent = entries.sort_values("entry_date", ascending=False).head(10)
    disp = recent[["entry_date","account_name","debit","credit","description"]].copy()
    disp.columns = ["Date","Account","Debit","Credit","Description"]
    disp["Debit"]  = disp["Debit"].apply(lambda x: fmt_currency(x) if x > 0 else "—")
    disp["Credit"] = disp["Credit"].apply(lambda x: fmt_currency(x) if x > 0 else "—")
    st.dataframe(disp, use_container_width=True, height=280)


# ─────────────────────────────────────────────────────────
# CHART OF ACCOUNTS
# ─────────────────────────────────────────────────────────
def render_chart_of_accounts():
    st.header("🗂️ Chart of Accounts")
    coa = get_chart_of_accounts()

    tab_view, tab_add = st.tabs(["📋 View Accounts", "➕ Add Account"])

    with tab_view:
        for atype in ACCOUNT_TYPES:
            subset = coa[coa["account_type"] == atype]
            if subset.empty:
                continue
            color_map = {
                "Asset": "#e8f5e9", "Liability": "#fce4ec",
                "Equity": "#fff8e1", "Revenue": "#e3f2fd", "Expense": "#fbe9e7"
            }
            st.markdown(f"""
<div style="background:{color_map.get(atype,'#f5f5f5')};
     border-radius:8px;padding:.5rem 1rem;margin:.5rem 0;font-weight:700;font-size:.9rem">
  {atype} Accounts ({len(subset)})
</div>
""", unsafe_allow_html=True)
            disp = subset[["account_code","account_name","account_type"]].copy()
            disp.columns = ["Code","Name","Type"]
            st.dataframe(disp, use_container_width=True, hide_index=True)

        st.markdown("---")
        c1, c2 = st.columns(2)
        c1.download_button("📥 Export Excel", to_excel_bytes(coa, "Chart of Accounts"), "chart_of_accounts.xlsx")
        c2.download_button("📥 Export CSV",   to_csv_bytes(coa),                         "chart_of_accounts.csv")

    with tab_add:
        st.subheader("Add New Account")
        with st.form("add_account"):
            col1, col2, col3 = st.columns(3)
            new_code = col1.text_input("Account Code", placeholder="e.g. 1050")
            new_name = col2.text_input("Account Name", placeholder="e.g. Petty Cash")
            new_type = col3.selectbox("Account Type", ACCOUNT_TYPES)
            if st.form_submit_button("➕ Add Account", type="primary"):
                if not new_code or not new_name:
                    st.error("Code and Name are required.")
                elif new_code in coa["account_code"].values:
                    st.error(f"Code {new_code} already exists.")
                else:
                    new_row = pd.DataFrame([{
                        "account_code": new_code,
                        "account_name": new_name,
                        "account_type": new_type,
                    }])
                    updated = pd.concat([coa, new_row], ignore_index=True)
                    save_chart_of_accounts(updated)
                    st.success(f"✅ Added: {new_name} ({new_code})")
                    st.rerun()


# ─────────────────────────────────────────────────────────
# ROUTER
# ─────────────────────────────────────────────────────────
if   page == "🏠 Dashboard":          render_dashboard()
elif page == "📒 Journal Entries":    render_journal_entries()
elif page == "📚 General Ledger":     render_general_ledger()
elif page == "⚖️ Trial Balance":      render_trial_balance()
elif page == "📈 Income Statement":   render_income_statement()
elif page == "🏦 Balance Sheet":      render_balance_sheet()
elif page == "🗂️ Chart of Accounts":  render_chart_of_accounts()
