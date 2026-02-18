

import streamlit as st
import pandas as pd
import io
import csv
import os
import sys
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)
from new_project.financials import read_table, compute_three_year_taxpayer_ratios, classify_taxpayer_risk, safe_sum
from new_project.criteria import CRITERIA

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
            # try CSV with robust encoding and delimiter detection
            # First try to decode bytes into text using likely encodings
            text = None
            encoding_used = None
            for enc in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
                try:
                    text = data.decode(enc)
                    encoding_used = enc
                    break
                except Exception:
                    continue

            if text is None:
                # last resort: let pandas try reading bytes directly
                try:
                    return pd.read_csv(io.BytesIO(data))
                except Exception:
                    raise

            # detect delimiter with csv.Sniffer
            try:
                sample = text[:4096]
                sniffer = csv.Sniffer()
                dialect = sniffer.sniff(sample)
                delim = dialect.delimiter
            except Exception:
                delim = ','

            # detect header
            try:
                has_header = csv.Sniffer().has_header(sample)
                header = 0 if has_header else None
            except Exception:
                header = 0

            # attempt to read using detected params
            try:
                df = pd.read_csv(io.StringIO(text), sep=delim, header=header, engine='python', on_bad_lines='skip')
                if encoding_used:
                    st.info(f"Read CSV using encoding '{encoding_used}' for file {uploaded.name}.")
                if delim != ',':
                    st.info(f"Detected delimiter '{delim}' for file {uploaded.name}.")
                # if pandas returned a DataFrame with no columns, try common alternate delimiters
                if df is None or df.shape[1] == 0:
                    for alt in [';', '\t', '|']:
                        try:
                            df_alt = pd.read_csv(io.StringIO(text), sep=alt, header=header, engine='python', on_bad_lines='skip')
                            if df_alt is not None and df_alt.shape[1] > 0:
                                st.info(f"Parsed file using alternate delimiter '{alt}'.")
                                df = df_alt
                                break
                        except Exception:
                            continue
                if df is None or df.shape[1] == 0:
                    raise ValueError("No columns parsed from file")
                return df
            except Exception:
                # fallback: let pandas parse with defaults on the decoded text
                try:
                    df_fallback = pd.read_csv(io.StringIO(text))
                    if df_fallback is None or df_fallback.shape[1] == 0:
                        raise ValueError("No columns parsed from file")
                    return df_fallback
                except Exception:
                    raise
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


def display_profile_ui():
    """Add a simple profile viewer in the sidebar so officers can inspect profile definitions."""
    st.sidebar.header("Profile Viewer")
    profile = st.sidebar.selectbox("Select profile to view", ["All", "high", "medium", "low"], index=0)
    if profile != "All":
        st.sidebar.markdown(f"**Profile: {profile.title()}**")
        # Show which criteria commonly trigger the profile decisions
        if profile == "high":
            st.sidebar.markdown("- tax_to_turnover > 0.25\n- exempt_sales_to_turnover > 0.20\n- inventory_to_turnover > 0.5\n- requested refund > 2 * avg_tax\n- gross_profit_margin_trend_pct <= -20")
        elif profile == "medium":
            st.sidebar.markdown("- tax_to_turnover > 0.15\n- exempt_sales_to_turnover > 0.10\n- inventory_to_turnover > 0.25\n- requested refund > avg_tax\n- gross_profit_margin_trend_pct <= -50")
        else:
            st.sidebar.markdown("- No specific triggers; falls into low risk when none of the above apply")


def display_criteria_library():
    """Allow officers to open a small help panel describing each criterion module."""
    st.sidebar.header("Criteria Library")
    criteria_keys = sorted(list(CRITERIA.keys()))
    sel = st.sidebar.selectbox("Select criterion", ["-- choose --"] + criteria_keys)
    if sel and sel != "-- choose --":
        mod = CRITERIA.get(sel)
        if mod:
            st.subheader(f"Criterion: {sel}")
            try:
                st.markdown(mod.description())
            except Exception:
                st.markdown("No description available.")
            try:
                th = mod.thresholds()
                st.markdown("**Thresholds / guidance:**")
                st.json(th)
            except Exception:
                pass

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
    # profile viewer and criteria library for officers
    display_profile_ui()
    display_criteria_library()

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
    taxpayer_file = st.file_uploader("Upload Taxpayers list (master)", type=["csv", "xlsx", "xls"], key="taxpayers_upload")
    fill_missing = st.checkbox("Fill missing numeric values with 0 (treat proportionally)", value=False)

    # Preview taxpayers and allow explicit selection of TIN column
    taxpayers_preview = None
    selected_taxp_col = None
    if taxpayer_file:
        taxpayers_preview = read_uploaded_dataframe(taxpayer_file)

        def detect_tin_candidates(df):
            if df is None or df.empty:
                return []
            cols = list(df.columns)
            common = [
                'tin', 'tin_no', 'tin no', 'taxpayer', 'taxpayer_id', 'tax_payer', 'tax id', 'tax_id',
                'taxpayerid', 'taxpayer tin', 'taxpayer_tin', 'tax_payer_id'
            ]
            candidates = []
            for c in cols:
                low = str(c).lower()
                for pat in common:
                    if pat in low and c not in candidates:
                        candidates.append(c)

            # score remaining columns by digit-like content / length consistency
            import re
            scored = []
            for c in cols:
                if c in candidates:
                    continue
                try:
                    ser = df[c].dropna().astype(str).str.strip()
                    if ser.empty:
                        continue
                    digit_prop = ser.str.match(r'^\d+$').mean()
                    sep_prop = ser.str.match(r'^[\d\s\-\/\.]+$').mean()
                    lengths = ser.str.len()
                    length_consistency = 1.0 - (lengths.std() / (lengths.mean() + 1e-6)) if len(lengths) > 1 else 1.0
                    score = max(digit_prop, sep_prop) * 0.6 + max(0.0, min(1.0, length_consistency)) * 0.4
                    scored.append((c, float(score)))
                except Exception:
                    continue
            scored.sort(key=lambda x: x[1], reverse=True)
            for c, s in scored:
                if s > 0.3 and c not in candidates:
                    candidates.append(c)

            # fallback: return all columns if none found
            return candidates if candidates else cols

        candidates = detect_tin_candidates(taxpayers_preview)
        # default selection: first candidate
        try:
            default_index = 0
        except Exception:
            default_index = 0
        selected_taxp_col = st.sidebar.selectbox("TIN column in taxpayers file (override)", options=candidates, index=default_index, key="taxp_tin_select")

        # detect possible date columns and allow selection for 'Enter Date'
        def detect_date_candidates(df):
            if df is None or df.empty:
                return []
            cols = list(df.columns)
            common = ['enter date', 'enter_date', 'enterdate', 'date', 'entered_date', 'registration_date', 'reg_date', 'created_at']
            candidates = []
            for c in cols:
                low = str(c).lower()
                for pat in common:
                    if pat in low and c not in candidates:
                        candidates.append(c)
            # if none, add columns that parse well as dates
            if not candidates:
                for c in cols:
                    try:
                        ser = taxpayers_preview[c].dropna().astype(str)
                        # try parse a few values
                        sample = ser.head(5).tolist()
                        parsed = pd.to_datetime(sample, errors='coerce')
                        if parsed.notna().sum() >= 1:
                            candidates.append(c)
                    except Exception:
                        continue
            return candidates if candidates else cols

        date_candidates = detect_date_candidates(taxpayers_preview)
        selected_date_col = None
        if date_candidates:
            sel_idx = 0
            selected_date_col = st.sidebar.selectbox("Enter Date column in taxpayers file (override)", options=date_candidates, index=sel_idx, key="taxp_date_select")

        # Show a small preview and validation metrics for the selected TIN column
        try:
            if selected_taxp_col and taxpayers_preview is not None:
                ser = taxpayers_preview[selected_taxp_col].astype(str).str.strip()
                preview_vals = ser.dropna().head(10).tolist()
                nulls = int(ser.isna().sum()) if hasattr(ser, 'isna') else 0
                uniques = int(ser.nunique(dropna=True)) if hasattr(ser, 'nunique') else 0
                st.sidebar.markdown("**Selected TIN preview (first non-empty values):**")
                st.sidebar.write(preview_vals)
                st.sidebar.markdown(f"- Unique (non-empty) values: **{uniques}**")
                st.sidebar.markdown(f"- Empty / missing values: **{nulls}**")
                if uniques < 5:
                    st.sidebar.warning("Selected column has very few unique values — please confirm this is the TIN column.")
        except Exception:
            pass

        # Show preview and validation for selected date column
        try:
            if selected_date_col and taxpayers_preview is not None:
                ser_date = taxpayers_preview[selected_date_col]
                parsed = pd.to_datetime(ser_date, errors='coerce')
                preview_dates = parsed.dropna().head(10).dt.strftime('%Y-%m-%d').tolist()
                nulls_d = int(parsed.isna().sum()) if hasattr(parsed, 'isna') else 0
                uniques_d = int(parsed.nunique(dropna=True)) if hasattr(parsed, 'nunique') else 0
                st.sidebar.markdown("**Selected Enter Date preview (first parsed values):**")
                st.sidebar.write(preview_dates)
                st.sidebar.markdown(f"- Parsed dates: **{len(parsed.dropna())}**")
                st.sidebar.markdown(f"- Empty / unparsed values: **{nulls_d}**")
                if len(parsed.dropna()) == 0:
                    st.sidebar.warning("Selected date column could not be parsed to dates — please choose another column.")
        except Exception:
            pass
        except Exception:
            pass

    if st.button("Compute risk scores"):
        vat_df = read_uploaded_dataframe(vat_file) if vat_file else None
        income_df = read_uploaded_dataframe(income_file) if income_file else None
        balance_df = read_uploaded_dataframe(balance_file) if balance_file else None
        refund_df = read_uploaded_dataframe(refund_file) if refund_file else None
        taxpayers_df = read_uploaded_dataframe(taxpayer_file) if taxpayer_file else None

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

            # helper to detect tin column in a df (more robust heuristics)
            def detect_tin_col(df):
                if df is None or df.empty:
                    return None
                cols = list(df.columns)
                # Common column name substrings to match first
                common = [
                    'tin', 'tin_no', 'tin no', 'taxpayer', 'taxpayer_id', 'tax_payer', 'tax id', 'tax_id',
                    'taxpayerid', 'taxpayer tin', 'taxpayer_tin', 'tax_payer_id'
                ]
                for c in cols:
                    low = str(c).lower()
                    for pat in common:
                        if pat in low:
                            return c

                # If no name match, try to find a column where the majority of values look like TINs (digits, consistent length)
                import re
                best_candidate = None
                best_score = 0.0
                for c in cols:
                    try:
                        ser = df[c].dropna().astype(str).str.strip()
                        if ser.empty:
                            continue
                        # proportion that are purely digits
                        digit_prop = ser.str.match(r'^\d+$').mean()
                        # proportion that are digit groups with separators (e.g., 123-45-678)
                        sep_prop = ser.str.match(r'^[\d\s\-\/\.]+$').mean()
                        # typical length consistency score
                        lengths = ser.str.len()
                        length_consistency = 1.0 - (lengths.std() / (lengths.mean() + 1e-6)) if len(lengths) > 1 else 1.0
                        score = max(digit_prop, sep_prop) * 0.6 + max(0.0, min(1.0, length_consistency)) * 0.4
                        if score > best_score and score > 0.5:
                            best_score = score
                            best_candidate = c
                    except Exception:
                        continue

                return best_candidate

            tin_vat = detect_tin_col(vat_df)
            tin_inc = detect_tin_col(income_df)
            tin_bal = detect_tin_col(balance_df)
            tin_ref = detect_tin_col(refund_df)
            # Use the user-selected taxpayers TIN column when available
            if taxpayers_df is not None and 'taxp_tin_select' in st.session_state:
                tin_taxp = st.session_state.get('taxp_tin_select')
            else:
                tin_taxp = detect_tin_col(taxpayers_df)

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

            # Build master TIN list from uploaded taxpayers list if provided
            master_df = None
            if taxpayers_df is not None and tin_taxp is not None:
                try:
                    # build master with TIN and optional enter date
                    tins = taxpayers_df[tin_taxp].astype(str).str.strip()
                    master_df = pd.DataFrame({"TIN": tins}).drop_duplicates().reset_index(drop=True)
                    # attach Enter Date if user selected one
                    date_col = st.session_state.get('taxp_date_select') if 'taxp_date_select' in st.session_state else None
                    if date_col and date_col in taxpayers_df.columns:
                        try:
                            dates = pd.to_datetime(taxpayers_df[date_col], errors='coerce')
                            master_df = master_df.merge(
                                pd.DataFrame({"TIN": tins, "enter_date": dates}).drop_duplicates(subset=['TIN']),
                                on='TIN', how='left'
                            )
                        except Exception:
                            # ignore date attach errors and continue with TIN-only master
                            pass
                except Exception:
                    master_df = None

            if not parts and master_df is None:
                st.error('Uploaded files do not contain the expected columns or no taxpayer master provided.')
            else:
                if master_df is not None:
                    merged = master_df.copy()
                    # left-join each aggregate onto master list so every taxpayer appears
                    for p in parts:
                        merged = merged.merge(p, on='TIN', how='left')
                else:
                    merged = parts[0]
                    for p in parts[1:]:
                        merged = merged.merge(p, on='TIN', how='outer')

                # optional: fill missing numeric columns with zeros to 'treat proportionally'
                if fill_missing:
                    num_cols = merged.select_dtypes(include=['number']).columns.tolist()
                    merged[num_cols] = merged[num_cols].fillna(0)

                # Add simple data coverage indicator (how many datasets contributed)
                has_vat = merged[TAXABLE_SALES_COL].notna() if TAXABLE_SALES_COL in merged.columns else False
                has_inc = merged[GROSS_INCOME_COL].notna() if GROSS_INCOME_COL in merged.columns else False
                has_bal = merged['avg_inventory'].notna() if 'avg_inventory' in merged.columns else False
                has_ref = merged['refund_sum'].notna() if 'refund_sum' in merged.columns else False
                try:
                    merged['data_coverage'] = (has_vat.astype(int) if hasattr(has_vat, 'astype') else int(has_vat)) + \
                                              (has_inc.astype(int) if hasattr(has_inc, 'astype') else int(has_inc)) + \
                                              (has_bal.astype(int) if hasattr(has_bal, 'astype') else int(has_bal)) + \
                                              (has_ref.astype(int) if hasattr(has_ref, 'astype') else int(has_ref))
                except Exception:
                    # fallback: set to zero if something went wrong
                    merged['data_coverage'] = 0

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
