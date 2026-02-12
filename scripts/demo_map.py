from new_project.mapping import suggest_column_mapping, choose_mapping
from new_project.financials import read_table, compute_financial_ratios

INCOME = r"C:\Users\Seya\Downloads\Compressed\Vat Rufund\New folder\MTO1\MTO1 Income Statement.csv"
REFUND = r"C:\Users\Seya\Downloads\Compressed\Vat Rufund\New folder\MTO1\MTO1 5 Refund 2014-2016.xlsx"
BAL = r"C:\Users\Seya\Downloads\Compressed\Vat Rufund\New folder\MTO1\MTO1 Balance Sheet Sch C.csv"

paths = {"income": INCOME, "refund": REFUND, "balance": BAL}

for name, path in paths.items():
    print(f"\n---\nReading {name} from {path}")
    try:
        df = read_table(path)
    except Exception as e:
        print("Error reading:", e)
        continue
    cols = list(df.columns)
    print("Columns:", cols)
    mapping = suggest_column_mapping(cols, ["Tax", "Turnover", "ExemptSales", "GrossProfit", "Inventory"]) 
    print("Suggested mapping:")
    for k, v in mapping.items():
        print(f"  {k} -> {v[0]} (score={v[1]})")

print("\nAttempt compute_financial_ratios with defaults (will pick columns automatically if present)")
try:
    ratios = compute_financial_ratios(sales_path=INCOME, income_path=INCOME, balance_path=BAL)
    print("Ratios:", ratios)
except Exception as e:
    print("Compute failed:", e)
