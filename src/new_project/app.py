

import streamlit as st
import pandas as pd
import io
import os
import sys
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)
from new_project.financials import read_table, compute_three_year_taxpayer_ratios, classify_taxpayer_risk, safe_sum

# Likely column name patterns for auto-detection
LIKELY_COLUMNS = {
    'tin': ['tin', 'tin_no', 'taxpayer_id', 'tax_payer_id', 'tin_number', 'tin no', 'tin_no.'],
    'tax': ['tax', 'tax_to_pay', 'tax to pay', 'tax_amount', 'taxpaid'],
    'turnover': ['sales', 'turnover', 'total_sales', 'gross_sales', 'sales_income'],
    'gross_profit': ['gross_profit', 'gross profit', 'gross_profit_margin', 'gp', 'gross profit margin'],
    'inventory': ['inventory', 'closing_inventory', 'stock'],
    'vat': ['vat', 'collected_vat', 'vat_collected', 'vat_output', 'vat_amount'],
    'refund': ['refund', 'refund_amount', 'vat_refund', 'refunds_claimed']
}


def find_likely_columns(columns):
    cols = {c.lower(): c for c in columns}
    found = {}
    for key, patterns in LIKELY_COLUMNS.items():
        for p in patterns:
            for c_lower, c_orig in cols.items():
                if p in c_lower:
                    found.setdefault(key, []).append(c_orig)
    return found


def read_uploaded_dataframe(uploaded):
    """Read a Streamlit UploadedFile into a pandas DataFrame."""
    try:
        data = uploaded.read()
        name = uploaded.name.lower()
        if name.endswith('.xlsx') or name.endswith('.xls'):
            return pd.read_excel(io.BytesIO(data))
        else:
            # try CSV
            return pd.read_csv(io.BytesIO(data))
    except Exception as e:
        st.error(f"Failed to read {uploaded.name}: {e}")
        return None

# Path to logo (ensure this matches the actual location)
LOGO_PATH = os.path.join(os.path.dirname(__file__), "static", "ministry_logo.png")


# Simple user management (in-memory, for demo)
USERS = {
    "admin": {"password": "admin123", "role": "admin"},
    "user": {"password": "user123", "role": "user"}
}

def register_form():
    st.subheader("Register New User")
    new_username = st.text_input("New Username")
    new_password = st.text_input("New Password", type="password")
    # Only admins can create admin users
    current_role = st.session_state.get("role", None)
    if current_role == "admin":
        role = st.selectbox("Role", ["user", "admin"])
    else:
        role = "user"
        st.info("Only admins can create admin users. You will be registered as a regular user.")
    if st.button("Register"):
        if new_username in USERS:
            st.error("Username already exists.")
        elif not new_username or not new_password:
            st.error("Username and password required.")
        elif role == "admin" and current_role != "admin":
            st.error("Only admins can create admin users.")
        else:
            USERS[new_username] = {"password": new_password, "role": role}
            st.success(f"User '{new_username}' registered as {role}.")

def password_reset_form():
    st.subheader("Reset Password")
    username = st.text_input("Username for reset")
    new_password = st.text_input("New Password", type="password")
    if st.button("Reset Password"):
        if username not in USERS:
            st.error("Username not found.")
        elif not new_password:
            st.error("New password required.")
        else:
            USERS[username]["password"] = new_password
            st.success(f"Password reset for '{username}'.")

def login_form():
    st.image(LOGO_PATH, width=100)
    st.title("Ministry of Revenue — Risk Analysis System")
    st.subheader("Login Required")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    login_clicked = st.button("Login")
    register_clicked = st.button("Register New User")
    reset_clicked = st.button("Reset Password")

    if login_clicked:
        if username in USERS and USERS[username]["password"] == password:
            st.session_state["authenticated"] = True
            st.session_state["username"] = username
            st.session_state["role"] = USERS[username]["role"]
            st.success(f"Welcome, {username}! Role: {USERS[username]['role']}")
        else:
            st.error("Invalid username or password.")
    if register_clicked:
        register_form()
    if reset_clicked:
        password_reset_form()

def logout_button():
    if st.button("Logout"):
        st.session_state["authenticated"] = False
        st.session_state["username"] = None
        st.session_state["role"] = None

def load_df(path: str):
    try:
        df = read_table(path)
        return df
    except Exception as e:
        st.error(f"Error reading {path}: {e}")
        return None

def display_risk_criteria():
    st.sidebar.header("Risk Categorization Criteria")
    st.sidebar.markdown("**High Risk:**")
    st.sidebar.markdown("- tax_to_turnover_avg > 0.25")
    st.sidebar.markdown("- exempt_sales_to_turnover_avg > 0.20")
    st.sidebar.markdown("- inventory_to_turnover_avg > 0.5")
    st.sidebar.markdown("- requested_refund > 2 * avg_tax (if avg_tax available)")
    st.sidebar.markdown("- gross_profit_margin_trend_pct <= -20 or <= -80")
    st.sidebar.markdown("")
    st.sidebar.markdown("**Medium Risk:**")
    st.sidebar.markdown("- tax_to_turnover_avg > 0.15")
    st.sidebar.markdown("- exempt_sales_to_turnover_avg > 0.10")
    st.sidebar.markdown("- inventory_to_turnover_avg > 0.25")
    st.sidebar.markdown("- requested_refund > avg_tax (if avg_tax available)")
    st.sidebar.markdown("- gross_profit_margin_trend_pct <= -50")
    st.sidebar.markdown("")
    st.sidebar.markdown("**Low Risk:**")
    st.sidebar.markdown("- All others")

def main():

    # --- Login enforcement ---
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
        st.session_state["username"] = None
        st.session_state["role"] = None

    if not st.session_state["authenticated"]:
        login_form()
        return

    # Show logout, username, and role
    st.sidebar.write(f"Logged in as: {st.session_state['username']} ({st.session_state['role']})")
    logout_button()

    # Example: restrict admin-only features
    if st.session_state["role"] == "admin":
        st.sidebar.success("Admin features enabled.")

    st.title("MOR Taxpayer Risk Analysis System")
    display_risk_criteria()

    # --- Dataset inspection UI ---
    with st.expander("Inspect uploaded datasets"):
        uploaded_files = st.file_uploader("Upload dataset files (CSV/XLSX)", accept_multiple_files=True, type=["csv", "xlsx", "xls"])
        if uploaded_files:
            if st.button("Inspect files"):
                uploaded_map = {}
                for f in uploaded_files:
                    st.write(f"**{f.name}**")
                    df = read_uploaded_dataframe(f)
                    if df is None:
                        st.write("Could not read file.")
        # Minimal compute-only flow retained below.

    # --- Compute risk scores from uploaded datasets (vectorized, faster) ---
    st.header("Compute risk scores from uploaded datasets")
    st.markdown("Upload the datasets listed (VAT Details, Income Statement, Balance Sheet, Refunds). The app will compute Business Profile metrics per TIN and assign a risk profile.")
    vat_file = st.file_uploader("Upload VAT Details (MTO1 3)", type=["csv", "xlsx", "xls"], key="vat_upload")
    income_file = st.file_uploader("Upload Income Statement (MTO1 Income Statement)", type=["csv", "xlsx", "xls"], key="inc_upload")
    balance_file = st.file_uploader("Upload Balance Sheet (MTO1 Balance Sheet Sch C)", type=["csv", "xlsx", "xls"], key="bal_upload")
    refund_file = st.file_uploader("Upload Refunds (MTO1 5 Refund 2014-2016)", type=["csv", "xlsx", "xls"], key="ref_upload")

    if st.button("Compute risk scores"):
        vat_df = read_uploaded_dataframe(vat_file) if vat_file else None
        income_df = read_uploaded_dataframe(income_file) if income_file else None
        balance_df = read_uploaded_dataframe(balance_file) if balance_file else None
        refund_df = read_uploaded_dataframe(refund_file) if refund_file else None

        if income_df is None and vat_df is None and balance_df is None:
            st.error("Please upload at least one of the required datasets (income, VAT details, or balance).")
        else:
            # Column names as per your instructions
            TAXABLE_SALES_COL = "Taxable_Sales(5)"
            GROSS_INCOME_COL = "Gross Income(15)"
            GROSS_PROFIT_COL = "Gross Profit Or Loss(25)"
            EXEMPT_SALES_COL = "Tax Exempt Sales(20)"
            INVENTORY_COL = "Inventory"
            PURCHASE_COL = "Purchase NoVAT or Unclaim Inputs2(130)"
            SALES_INCOME_COL = "Sales Income(5)"
            VAT_ON_TOTAL_SALES_COL = "VAT on Total Sales(60)"
            PROFIT_TAX_PAYABLE_COL = "Proft Tax Payable(130)"

            # helper to detect tin column in a df
            def detect_tin_col(df):
                if df is None:
                    return None
                for c in df.columns:
                    if 'tin' in str(c).lower() or 'taxpayer' in str(c).lower():
                        return c
                return None

            tin_vat = detect_tin_col(vat_df)
            tin_inc = detect_tin_col(income_df)
            tin_bal = detect_tin_col(balance_df)
            tin_ref = detect_tin_col(refund_df)

            # Aggregate VAT details by TIN
            vat_agg = None
            if vat_df is not None and tin_vat is not None:
                agg_cols = {}
                if TAXABLE_SALES_COL in vat_df.columns:
                    agg_cols[TAXABLE_SALES_COL] = lambda s: safe_sum(s)
                if EXEMPT_SALES_COL in vat_df.columns:
                    agg_cols[EXEMPT_SALES_COL] = lambda s: safe_sum(s)
                if PURCHASE_COL in vat_df.columns:
                    agg_cols[PURCHASE_COL] = lambda s: safe_sum(s)
                if VAT_ON_TOTAL_SALES_COL in vat_df.columns:
                    agg_cols[VAT_ON_TOTAL_SALES_COL] = lambda s: safe_sum(s)
                if agg_cols:
                    vat_agg = vat_df.groupby(tin_vat).agg(agg_cols)
                    vat_agg.columns = [str(c) for c in vat_agg.columns]
                    vat_agg = vat_agg.reset_index().rename(columns={tin_vat: 'TIN'})
                    # normalize TIN to string to avoid merge dtype issues
                    vat_agg['TIN'] = vat_agg['TIN'].astype(str).str.strip()

            # Aggregate income by TIN
            inc_agg = None
            if income_df is not None and tin_inc is not None:
                agg_cols = {}
                if GROSS_INCOME_COL in income_df.columns:
                    agg_cols[GROSS_INCOME_COL] = lambda s: safe_sum(s)
                if GROSS_PROFIT_COL in income_df.columns:
                    agg_cols[GROSS_PROFIT_COL] = lambda s: safe_sum(s)
                if SALES_INCOME_COL in income_df.columns:
                    agg_cols[SALES_INCOME_COL] = lambda s: safe_sum(s)
                if PROFIT_TAX_PAYABLE_COL in income_df.columns:
                    agg_cols[PROFIT_TAX_PAYABLE_COL] = lambda s: safe_sum(s)
                if agg_cols:
                    inc_agg = income_df.groupby(tin_inc).agg(agg_cols)
                    inc_agg.columns = [str(c) for c in inc_agg.columns]
                    inc_agg = inc_agg.reset_index().rename(columns={tin_inc: 'TIN'})
                    inc_agg['TIN'] = inc_agg['TIN'].astype(str).str.strip()

            # Inventory avg from balance
            bal_agg = None
            if balance_df is not None and tin_bal is not None and INVENTORY_COL in balance_df.columns:
                bal_agg = balance_df.groupby(tin_bal)[INVENTORY_COL].apply(lambda s: float(pd.to_numeric(s, errors='coerce').mean())).reset_index().rename(columns={tin_bal: 'TIN', INVENTORY_COL: 'avg_inventory'})
                bal_agg['TIN'] = bal_agg['TIN'].astype(str).str.strip()

            # Refund sums
            ref_agg = None
            if refund_df is not None and tin_ref is not None:
                # find refund amount column heuristically
                refund_col = None
                for c in refund_df.columns:
                    if 'refund' in str(c).lower() or 'requested' in str(c).lower():
                        refund_col = c
                        break
                if refund_col is not None:
                    ref_agg = refund_df.groupby(tin_ref)[refund_col].apply(lambda s: safe_sum(s)).reset_index().rename(columns={tin_ref: 'TIN', refund_col: 'refund_sum'})
                    ref_agg['TIN'] = ref_agg['TIN'].astype(str).str.strip()

            # Merge aggregates
                parts = [df for df in (vat_agg, inc_agg, bal_agg, ref_agg) if df is not None]
                # ensure all TIN columns are strings
                for p in parts:
                    if 'TIN' in p.columns:
                        p['TIN'] = p['TIN'].astype(str).str.strip()
            if not parts:
                st.error('Uploaded files do not contain the expected columns.')
            else:
                merged = parts[0]
                for p in parts[1:]:
                    merged = merged.merge(p, on='TIN', how='outer')

                # Compute vectorized ratios safely
                def safe_div(a, b):
                    try:
                        return a / b if b not in (0, None, 0.0) and pd.notna(b) else None
                    except Exception:
                        return None

                merged['tax_to_turnover'] = merged.apply(lambda r: safe_div(r.get(TAXABLE_SALES_COL, 0.0), r.get(GROSS_INCOME_COL, 0.0)), axis=1)
                merged['exempt_sales_to_turnover'] = merged.apply(lambda r: safe_div(r.get(EXEMPT_SALES_COL, 0.0), r.get(GROSS_INCOME_COL, 0.0)), axis=1)
                merged['inventory_to_turnover'] = merged.apply(lambda r: safe_div(r.get('avg_inventory', None), r.get(GROSS_INCOME_COL, 0.0)), axis=1)
                merged['purchase_to_sales'] = merged.apply(lambda r: safe_div(r.get(PURCHASE_COL, 0.0), r.get(SALES_INCOME_COL, 0.0)), axis=1)
                merged['collected_vat_to_profit_tax'] = merged.apply(lambda r: safe_div(r.get(VAT_ON_TOTAL_SALES_COL, 0.0), r.get(PROFIT_TAX_PAYABLE_COL, 0.0)), axis=1)
                merged['collected_vat_to_vat_refund'] = merged.apply(lambda r: safe_div(r.get(VAT_ON_TOTAL_SALES_COL, 0.0), r.get('refund_sum', 0.0)), axis=1)

                # Gross profit margin trend: compute per-TIN using income_df time ordering if possible
                merged['gross_profit_margin_trend_pct'] = None
                if income_df is not None and tin_inc is not None and GROSS_PROFIT_COL in income_df.columns and GROSS_INCOME_COL in income_df.columns:
                    # try to find a time column
                    time_col = None
                    for c in ['Year', 'year', 'Period', 'period', 'Date', 'date']:
                        if c in income_df.columns:
                            time_col = c
                            break
                    if time_col is not None:
                        # compute gpm per row
                        inc_copy = income_df[[tin_inc, time_col, GROSS_PROFIT_COL, GROSS_INCOME_COL]].copy()
                        inc_copy["gpm"] = inc_copy.apply(lambda r: (safe_sum(pd.Series([r[GROSS_PROFIT_COL]])) / safe_sum(pd.Series([r[GROSS_INCOME_COL]])) * 100) if pd.notna(r[GROSS_PROFIT_COL]) and pd.notna(r[GROSS_INCOME_COL]) and safe_sum(pd.Series([r[GROSS_INCOME_COL]])) != 0 else None, axis=1)
                        # convert time to sortable
                        try:
                            inc_copy[time_col] = pd.to_datetime(inc_copy[time_col], errors='coerce')
                        except Exception:
                            pass
                        # for each TIN find first and last gpm
                        first_last = inc_copy.dropna(subset=['gpm']).sort_values(time_col).groupby(tin_inc).agg(first_gpm=('gpm', 'first'), last_gpm=('gpm', 'last')).reset_index().rename(columns={tin_inc: 'TIN'})
                        # compute trend
                        first_last['gpm_trend_pct'] = first_last.apply(lambda r: (r['last_gpm'] - r['first_gpm']) / abs(r['first_gpm']) * 100 if r['first_gpm'] not in (0, None) else None, axis=1)
                        merged = merged.merge(first_last[['TIN', 'gpm_trend_pct']], on='TIN', how='left')
                        merged['gross_profit_margin_trend_pct'] = merged['gpm_trend_pct']
                        merged.drop(columns=['gpm_trend_pct'], inplace=True, errors='ignore')

                # Classify risk per TIN
                def classify_row(r):
                    agg = {
                        'tax_to_turnover_avg': r.get('tax_to_turnover'),
                        'exempt_sales_to_turnover_avg': r.get('exempt_sales_to_turnover'),
                        'inventory_to_turnover_avg': r.get('inventory_to_turnover'),
                        'gross_profit_margin_trend_pct': r.get('gross_profit_margin_trend_pct'),
                        'avg_tax': None
                    }
                    requested_refund = r.get('refund_sum', 0.0) if pd.notna(r.get('refund_sum', None)) else 0.0
                    return classify_taxpayer_risk(agg, requested_refund)

                merged['risk_profile'] = merged.apply(classify_row, axis=1)

                st.subheader('Risk scores and business profile metrics')
                st.dataframe(merged, use_container_width=True)
                csv = merged.to_csv(index=False).encode('utf-8')
                st.download_button('Download risk scores CSV', csv, 'risk_scores.csv', 'text/csv')

if __name__ == "__main__":
    main()
