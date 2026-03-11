"""
journal_module.py — Journal Entry input, upload, and validation
"""
import pandas as pd
import streamlit as st
from datetime import date
from utils import (
    get_chart_of_accounts, get_journal_entries, save_journal_entries,
    clear_journal_entries, validate_entries, load_sample_data,
    to_excel_bytes, to_csv_bytes,
)


def parse_upload(uploaded_file) -> pd.DataFrame | None:
    """Parse an uploaded CSV or Excel file into a standardised DataFrame."""
    try:
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
    except Exception as e:
        st.error(f"Could not read file: {e}")
        return None

    # Normalise column names
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    rename_map = {
        "date":         "entry_date",
        "account":      "account_name",
        "account_code": "account_code",
        "debit":        "debit",
        "credit":       "credit",
        "description":  "description",
        "desc":         "description",
        "memo":         "description",
    }
    df = df.rename(columns=rename_map)

    required = {"entry_date", "account_name", "debit", "credit"}
    missing = required - set(df.columns)
    if missing:
        st.error(f"Missing columns: {missing}. Required: date, account_name, debit, credit")
        return None

    df["debit"]  = pd.to_numeric(df["debit"],  errors="coerce").fillna(0)
    df["credit"] = pd.to_numeric(df["credit"], errors="coerce").fillna(0)
    df["description"] = df.get("description", pd.Series([""] * len(df)))
    df["entry_date"]  = pd.to_datetime(df["entry_date"], errors="coerce").dt.strftime("%Y-%m-%d")

    # Try to map account codes from COA if not provided
    coa = get_chart_of_accounts()
    code_map = dict(zip(coa["account_name"], coa["account_code"]))
    if "account_code" not in df.columns:
        df["account_code"] = df["account_name"].map(code_map).fillna("")

    return df[["entry_date","account_code","account_name","debit","credit","description"]]


def render_journal_entries():
    st.header("📒 Journal Entries")
    coa = get_chart_of_accounts()
    account_names = coa["account_name"].tolist()

    tab_manual, tab_upload, tab_view, tab_sample = st.tabs([
        "✏️ Manual Entry", "📁 Upload File", "📋 View Entries", "🔬 Sample Data"
    ])

    # ── MANUAL ENTRY ──────────────────────────────────────────
    with tab_manual:
        st.subheader("New Journal Entry")
        st.info("A journal entry must have equal total debits and credits.")

        with st.form("journal_form", clear_on_submit=True):
            num_lines = st.number_input("Number of lines", min_value=2, max_value=20, value=2, step=1)
            entry_date = st.date_input("Entry Date", value=date.today())
            description = st.text_input("Description / Memo")

            st.markdown("---")
            rows = []
            cols = st.columns([2, 1, 1])
            cols[0].markdown("**Account**")
            cols[1].markdown("**Debit ($)**")
            cols[2].markdown("**Credit ($)**")

            for i in range(int(num_lines)):
                c1, c2, c3 = st.columns([2, 1, 1])
                acct = c1.selectbox(f"Account {i+1}", [""] + account_names, key=f"acct_{i}")
                dr   = c2.number_input("Dr", min_value=0.0, step=0.01, key=f"dr_{i}", label_visibility="collapsed")
                cr   = c3.number_input("Cr", min_value=0.0, step=0.01, key=f"cr_{i}", label_visibility="collapsed")
                rows.append((acct, dr, cr))

            submitted = st.form_submit_button("💾 Save Entry", use_container_width=True, type="primary")

        if submitted:
            lines = [(a, d, c) for (a, d, c) in rows if a]
            if not lines:
                st.warning("Please enter at least one account line.")
            else:
                total_dr = sum(d for _, d, _ in lines)
                total_cr = sum(c for _, _, c in lines)
                if round(total_dr, 2) != round(total_cr, 2):
                    st.error(f"Debits (${total_dr:,.2f}) ≠ Credits (${total_cr:,.2f}). Entry not saved.")
                else:
                    code_map = dict(zip(coa["account_name"], coa["account_code"]))
                    new_rows = []
                    for (acct, dr, cr) in lines:
                        new_rows.append({
                            "entry_date":   str(entry_date),
                            "account_code": code_map.get(acct, ""),
                            "account_name": acct,
                            "debit":        dr,
                            "credit":       cr,
                            "description":  description,
                        })
                    save_journal_entries(pd.DataFrame(new_rows))
                    st.success(f"✅ Journal entry saved — {len(new_rows)} lines, ${total_dr:,.2f} each side.")

    # ── UPLOAD FILE ───────────────────────────────────────────
    with tab_upload:
        st.subheader("Upload Journal Entries")
        st.markdown("""
**Required columns:** `date`, `account_name`, `debit`, `credit`  
**Optional columns:** `account_code`, `description`

Download a template to get started:
        """)

        template_df = pd.DataFrame([
            {"date": "2024-01-01", "account_name": "Cash",           "debit": 50000, "credit": 0,     "description": "Example"},
            {"date": "2024-01-01", "account_name": "Common Stock",   "debit": 0,     "credit": 50000, "description": "Example"},
        ])
        c1, c2 = st.columns(2)
        c1.download_button("📥 Download Excel Template", to_excel_bytes(template_df, "Journal"), "template.xlsx")
        c2.download_button("📥 Download CSV Template",   to_csv_bytes(template_df),              "template.csv")

        uploaded = st.file_uploader("Choose file", type=["csv","xlsx","xls"])
        if uploaded:
            df = parse_upload(uploaded)
            if df is not None:
                st.write(f"**Preview** — {len(df)} rows")
                st.dataframe(df, use_container_width=True, height=300)

                errors = validate_entries(df, coa)
                if errors:
                    for e in errors:
                        st.warning(e)
                else:
                    st.success("✅ Validation passed — debits equal credits, all accounts recognised.")

                c1, c2 = st.columns(2)
                if c1.button("➕ Append to existing entries", use_container_width=True):
                    save_journal_entries(df)
                    st.success(f"Appended {len(df)} entries.")
                    st.rerun()
                if c2.button("🔄 Replace all entries", use_container_width=True, type="primary"):
                    clear_journal_entries()
                    save_journal_entries(df)
                    st.success(f"Replaced with {len(df)} entries.")
                    st.rerun()

    # ── VIEW ENTRIES ──────────────────────────────────────────
    with tab_view:
        st.subheader("All Journal Entries")
        df = get_journal_entries()
        if df.empty:
            st.info("No entries yet. Use Manual Entry or Upload a file.")
        else:
            # Summary metrics
            c1, c2, c3 = st.columns(3)
            c1.metric("Total Entries",  len(df))
            c2.metric("Total Debits",  f"${df['debit'].sum():,.2f}")
            c3.metric("Total Credits", f"${df['credit'].sum():,.2f}")

            st.dataframe(
                df[["entry_date","account_code","account_name","debit","credit","description"]],
                use_container_width=True, height=420
            )
            c1, c2, c3 = st.columns(3)
            c1.download_button("📥 Export Excel", to_excel_bytes(df, "Journal"), "journal_entries.xlsx")
            c2.download_button("📥 Export CSV",   to_csv_bytes(df),              "journal_entries.csv")
            if c3.button("🗑️ Clear All Entries", type="secondary"):
                clear_journal_entries()
                st.warning("All journal entries cleared.")
                st.rerun()

    # ── SAMPLE DATA ───────────────────────────────────────────
    with tab_sample:
        st.subheader("Load Sample Data")
        st.markdown("""
This loads **26 sample journal entries** covering Q1 2024, including:
- Owner equity injection
- Equipment purchase
- Sales revenue (cash & credit)
- Cost of goods sold
- Payroll, rent, utilities, advertising
- Depreciation

Use this to explore all reports instantly.
        """)
        if st.button("🚀 Load Sample Data", type="primary", use_container_width=True):
            load_sample_data()
            st.success("✅ Sample data loaded! Navigate to any report page.")
            st.rerun()
