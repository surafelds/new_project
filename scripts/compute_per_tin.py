
from new_project.financials import read_table, compute_three_year_taxpayer_ratios

INCOME = r"C:\Users\Seya\Downloads\Compressed\Vat Rufund\New folder\MTO1\MTO1 Income Statement.csv"
BAL = r"C:\Users\Seya\Downloads\Compressed\Vat Rufund\New folder\MTO1\MTO1 Balance Sheet Sch C.csv"

# Explicit column mapping
INCOME_TIN = "Tin"
INCOME_TAX = "Tax To Pay(126)(125*rate)"
INCOME_TURNOVER = "Sales Income(5)"
INCOME_GROSSPROFIT = "Gross Profit(26)"
BAL_TIN = "TIN"
BAL_INVENTORY = "Inventory"

def main():
    print(f"Reading income: {INCOME}")
    inc = None
    try:
        inc = read_table(INCOME)
    except Exception as e:
        print("Failed to read income file:", e)

    print(f"Reading balance: {BAL}")
    bal = None
    try:
        bal = read_table(BAL)
    except Exception as e:
        print("Failed to read balance file:", e)

    if inc is None and bal is None:
        print("No files read. Exiting.")
        return

    # Build list of TINs from both tables
    tins = set()
    if inc is not None and INCOME_TIN in inc.columns:
        tins.update(map(str, inc[INCOME_TIN].dropna().unique()))
    if bal is not None and BAL_TIN in bal.columns:
        tins.update(map(str, bal[BAL_TIN].dropna().unique()))
    tins = sorted([t for t in tins if str(t).strip() != ""])
    print(f"\nFound {len(tins)} unique TIN(s)")
    if len(tins) == 0:
        print("No TINs found automatically. Try opening files to see TIN column names.")
        return

    print("\nComputing 3-year ratios per TIN (using explicit columns)")
    rows = []
    for tin in tins:
        agg = compute_three_year_taxpayer_ratios(
            inc, None, bal, tin,
            tax_col=INCOME_TAX,
            turnover_col=INCOME_TURNOVER,
            exempt_col=None,
            gp_col=INCOME_GROSSPROFIT,
            inventory_col=BAL_INVENTORY,
        )
        rows.append((tin, agg))

    # Pretty print results
    for tin, agg in rows:
        print(f"\nTIN: {tin}")
        for k, v in agg.items():
            print(f"  {k:30s}: {v}")

    # Optionally write to CSV
    out_lines = ["TIN,tax_to_turnover_avg,inventory_to_turnover_avg,gross_profit_margin_trend_pct,avg_tax,years_used"]
    for tin, agg in rows:
        out_lines.append(
            ",".join([
                tin,
                str(agg.get("tax_to_turnover_avg")),
                str(agg.get("inventory_to_turnover_avg")),
                str(agg.get("gross_profit_margin_trend_pct")),
                str(agg.get("avg_tax")),
                str(agg.get("years_used")),
            ])
        )
    out_path = "scripts/ratios_per_tin.csv"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines))
    print(f"\nWrote results to {out_path}")


if __name__ == "__main__":
    main()
