from new_project.financials import read_table
from new_project.mapping import suggest_column_mapping

INCOME = r"C:\Users\Seya\Downloads\Compressed\Vat Rufund\New folder\MTO1\MTO1 Income Statement.csv"
BAL = r"C:\Users\Seya\Downloads\Compressed\Vat Rufund\New folder\MTO1\MTO1 Balance Sheet Sch C.csv"

EXPECTED_INCOME = ["TIN", "Tax", "Turnover", "ExemptSales", "GrossProfit"]
EXPECTED_BAL = ["TIN", "Inventory", "Turnover"]


def print_info(path, expected):
    print(f"\n== File: {path}")
    try:
        df = read_table(path)
    except Exception as e:
        print("Failed to read:", e)
        return None
    cols = list(df.columns)
    print("Columns:")
    for c in cols:
        print("  ", c)
    print("\nSuggested mapping scores:")
    mapping = suggest_column_mapping(cols, expected)
    for k, v in mapping.items():
        print(f"  {k:12s} -> {v[0]!s:30s}  score={v[1]}")
    print("\nSample rows for columns that match expected:")
    for k, v in mapping.items():
        if v[0] in cols:
            print(f"\n-- {v[0]} (as {k}) sample:")
            print(df[v[0]].dropna().head(5).to_string())
    return df, mapping


def main():
    inc, map_inc = print_info(INCOME, EXPECTED_INCOME)
    bal, map_bal = print_info(BAL, EXPECTED_BAL)

    # Try to find a TIN column name
    tin_cols = []
    for df, mapping in [(inc, map_inc), (bal, map_bal)]:
        if mapping and mapping.get('TIN') and mapping.get('TIN')[0] is not None:
            tin_cols.append(mapping.get('TIN')[0])
    print('\nDetected TIN columns (suggested):', set(tin_cols))

    # If both files read, show counts per TIN for suggested TIN column(s)
    for name, (df, mapping) in [('Income', (inc, map_inc)), ('Balance', (bal, map_bal))]:
        if df is None or mapping is None:
            continue
        tin_col = mapping.get('TIN')[0]
        if tin_col and tin_col in df.columns:
            print(f"\n{name} TIN value counts (top 10) for column '{tin_col}':")
            print(df[tin_col].astype(str).value_counts().head(10).to_string())

if __name__ == '__main__':
    main()
