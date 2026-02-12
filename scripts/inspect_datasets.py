"""Inspect dataset column names and attempt to compute requested metrics.

Usage (from project root):
    .venv\Scripts\activate.bat
    python scripts\inspect_datasets.py \
      "C:\\Users\\Seya\\Downloads\\Compressed\\Vat Rufund\\New folder\\MTO1\\MTO1 tax_payers_list (1).csv" \
      "C:\\Users\\Seya\\Downloads\\Compressed\\Vat Rufund\\New folder\\MTO1\\MTO1 3 New (Version2) VAT Details(1).xlsx" \
      "C:\\Users\\Seya\\Downloads\\Compressed\\Vat Rufund\\New folder\\MTO1\\MTO1 4 List of Filers - late filer.csv" \
      "C:\\Users\\Seya\\Downloads\\Compressed\\Vat Rufund\\New folder\\MTO1\\MTO1 4 List of Non Filers.csv" \
      "C:\\Users\\eya\\Downloads\\Compressed\\Vat Rufund\\New folder\\MTO1\\MTO1 4 nill filer.xlsx" \
      "C:\\Users\\Seya\\Downloads\\Compressed\\Vat Rufund\\New folder\\MTO1\\MTO1 5 Refund 2014-2016.xlsx" \
      "C:\\Users\\Seya\\Downloads\\Compressed\\Vat Rufund\\New folder\\MTO1\\MTO1 Balance Sheet Sch C.csv" \
      "C:\\Users\\Seya\\Downloads\\Compressed\\Vat Rufund\\New folder\\MTO1\\MTO1 Income Statement.csv"

The script will:
- Load each file and print its columns.
- Attempt to auto-detect common columns (TIN, tax, sales, gross profit, inventory, VAT, refund).
- If both an income and balance file are provided, attempt to compute ratios per-TIN
  using the project's `compute_three_year_taxpayer_ratios` function and save results
  to `output/inspected_ratios.csv`.

Note: If your files are on a different machine or path, run this script where the
files are accessible.
"""

import sys
import os
import argparse
from pathlib import Path
import pandas as pd

# Ensure project src is importable
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from new_project.financials import compute_three_year_taxpayer_ratios, classify_taxpayer_risk, read_table

LIKELY_COLUMNS = {
    'tin': ['tin', 'tin_no', 'taxpayer_id', 'tax_payer_id', 'tin_number', 'tin_no.'],
    'tax': ['tax', 'tax_to_pay', 'tax to pay', 'tax_amount', 'taxpaid'],
    'turnover': ['sales', 'turnover', 'total_sales', 'gross_sales', 'sales_income'],
    'gross_profit': ['gross_profit', 'gross profit', 'gross_profit_margin', 'gp'],
    'inventory': ['inventory', 'closing_inventory', 'stock'],
    'vat': ['vat', 'collected_vat', 'vat_collected', 'vat_output', 'vat_amount'],
    'refund': ['refund', 'refund_amount', 'vat_refund', 'refunds_claimed']
}


def try_read(path: str):
    path = str(path)
    try:
        df = read_table(path)
        return df
    except Exception:
        try:
            if path.lower().endswith('.xlsx') or path.lower().endswith('.xls'):
                return pd.read_excel(path)
            else:
                return pd.read_csv(path)
        except Exception as e:
            print(f"Failed to read {path}: {e}")
            return None


def find_likely_columns(columns):
    cols = {c.lower(): c for c in columns}
    found = {}
    for key, patterns in LIKELY_COLUMNS.items():
        for p in patterns:
            for c_lower, c_orig in cols.items():
                if p in c_lower:
                    found.setdefault(key, []).append(c_orig)
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('files', nargs='+', help='Paths to dataset files')
    args = parser.parse_args()

    inputs = args.files
    print('\nInspecting files:')
    loaded = {}
    for p in inputs:
        p = os.path.expanduser(p)
        print(f"\n-- {p}")
        if not os.path.exists(p):
            print("   -> File does not exist or not accessible from this environment.")
            continue
        df = try_read(p)
        if df is None:
            print("   -> Could not read file.")
            continue
        loaded[p] = df
        print(f"   -> {len(df)} rows, {len(df.columns)} cols")
        for c in df.columns:
            print(f"      - {c}")
        found = find_likely_columns(df.columns)
        print("   Likely columns:")
        for k, v in found.items():
            print(f"      {k}: {v}")

    # Attempt to find income and balance files
    income_path = None
    balance_path = None
    for p in loaded:
        name = os.path.basename(p).lower()
        if 'income' in name or 'income statement' in name or 'income_statement' in name:
            income_path = p
        if 'balance' in name or 'balance sheet' in name:
            balance_path = p

    if income_path and balance_path:
        print('\nFound income and balance files; attempting per-TIN computations...')
        income_df = loaded[income_path]
        balance_df = loaded[balance_path]

        # Find TIN column in income or balance
        tin_col = None
        for col in list(income_df.columns) + list(balance_df.columns):
            if str(col).lower() in LIKELY_COLUMNS['tin'] or 'tin' in str(col).lower():
                tin_col = col
                break
        if tin_col is None:
            print('Unable to find TIN column automatically. Please re-run with explicit mapping.')
            return

        # Build list of TINs
        tins = pd.Series(income_df.get(tin_col, pd.Series())).dropna().astype(str).unique().tolist()
        if len(tins) == 0:
            tins = pd.Series(balance_df.get(tin_col, pd.Series())).dropna().astype(str).unique().tolist()

        print(f'Computing ratios for {len(tins)} TIN(s) (showing up to 20)')
        results = []
        for tin in tins[:200]:
            try:
                agg = compute_three_year_taxpayer_ratios(income_df, None, balance_df, tin)
                row = {
                    'TIN': tin,
                    'tax_to_turnover_avg': agg.get('tax_to_turnover_avg'),
                    'gross_profit_margin_trend_pct': agg.get('gross_profit_margin_trend_pct'),
                    'exempt_sales_to_turnover_avg': agg.get('exempt_sales_to_turnover_avg'),
                    'inventory_to_turnover_avg': agg.get('inventory_to_turnover_avg'),
                    'risk_profile': classify_taxpayer_risk(agg, 0.0)
                }
                results.append(row)
            except Exception as e:
                print(f'  Error computing for {tin}: {e}')

        outdir = ROOT / 'output'
        outdir.mkdir(exist_ok=True)
        out_csv = outdir / 'inspected_ratios.csv'
        pd.DataFrame(results).to_csv(out_csv, index=False)
        print(f'Wrote results to {out_csv}')
    else:
        print('\nIncome and/or balance files not found among provided files. No ratio computations performed.')


if __name__ == '__main__':
    main()
