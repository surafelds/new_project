from __future__ import annotations

import os
from typing import Dict, Iterable, Optional

import pandas as pd
import numpy as np


def read_table(path: str) -> pd.DataFrame:
    """Read CSV or Excel file into a DataFrame based on file extension."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext in {".csv"}:
        return pd.read_csv(path)
    if ext in {".xls", ".xlsx"}:
        return pd.read_excel(path)
    raise ValueError("Unsupported file type: " + ext)


def safe_sum(series: pd.Series) -> float:
    # Convert strings with commas to floats
    def parse_num(val):
        if isinstance(val, str):
            try:
                return float(val.replace(",", ""))
            except Exception:
                return 0.0
        return val if pd.notna(val) else 0.0
    cleaned = series.dropna().map(parse_num)
    return float(cleaned.sum()) if len(cleaned) else 0.0


def tax_to_turnover(df: pd.DataFrame, tax_col: str, turnover_col: str) -> Optional[float]:
    """Compute tax-to-turnover ratio as sum(tax) / sum(turnover).

    Returns None when denominator is zero or missing.
    """
    if tax_col not in df.columns or turnover_col not in df.columns:
        raise KeyError("Missing required columns for tax_to_turnover")
    tax = safe_sum(df[tax_col])
    turnover = safe_sum(df[turnover_col])
    if turnover == 0:
        return None
    return tax / turnover


def exempt_sales_to_turnover(df: pd.DataFrame, exempt_col: str, turnover_col: str) -> Optional[float]:
    if exempt_col not in df.columns or turnover_col not in df.columns:
        raise KeyError("Missing required columns for exempt_sales_to_turnover")
    exempt = safe_sum(df[exempt_col])
    turnover = safe_sum(df[turnover_col])
    if turnover == 0:
        return None
    return exempt / turnover


def inventory_to_turnover(df: pd.DataFrame, inventory_col: str, turnover_col: str) -> Optional[float]:
    """Compute inventory to turnover ratio as avg(inventory) / sum(turnover).

    If there are multiple inventory observations (e.g., balance sheet snapshots), use their mean.
    """
    if inventory_col not in df.columns or turnover_col not in df.columns:
        raise KeyError("Missing required columns for inventory_to_turnover")
    inv_series = df[inventory_col].dropna()
    turnover = safe_sum(df[turnover_col])
    if turnover == 0 or len(inv_series) == 0:
        return None
    avg_inv = float(inv_series.mean())
    return avg_inv / turnover


def gross_profit_margin_trend(df: pd.DataFrame, gp_col: str, turnover_col: str) -> Optional[float]:
    """Compute trend (%) of gross profit margin across ordered periods.

    For example, if gross profit margin (GPM) series is [30, 28, 25] -> trend = (last - first) / first * 100 = -16.66
    Returns None when insufficient data or division by zero.
    """
    if gp_col not in df.columns or turnover_col not in df.columns:
        raise KeyError("Missing required columns for gross_profit_margin_trend")

    # Compute GPM per row: (gp_col / turnover_col) * 100
    turnover = df[turnover_col].replace({np.nan: None})
    valid = (df[gp_col].notna()) & (turnover.notna()) & (turnover != 0)
    if valid.sum() < 2:
        return None
    gpm = (df.loc[valid, gp_col] / df.loc[valid, turnover_col]) * 100
    first = gpm.iloc[0]
    last = gpm.iloc[-1]
    if first == 0:
        return None
    return float((last - first) / abs(first) * 100)


def compute_financial_ratios(
    sales_path: Optional[str] = None,
    income_path: Optional[str] = None,
    balance_path: Optional[str] = None,
    *,
    tax_col: str = "Tax",
    turnover_col: str = "Turnover",
    exempt_col: str = "ExemptSales",
    gp_col: str = "GrossProfit",
    inventory_col: str = "Inventory",
) -> Dict[str, Optional[float]]:
    """High level helper that reads the provided files and computes key ratios.

    All paths are optional; function will compute available ratios depending on columns present.
    """
    ratios: Dict[str, Optional[float]] = {
        "tax_to_turnover": None,
        "gross_profit_margin_trend_pct": None,
        "exempt_sales_to_turnover": None,
        "inventory_to_turnover": None,
    }

    if income_path:
        df_income = read_table(income_path)
        # try to compute tax_to_turnover and gross profit margin trend
        if tax_col in df_income.columns and turnover_col in df_income.columns:
            ratios["tax_to_turnover"] = tax_to_turnover(df_income, tax_col, turnover_col)
        if gp_col in df_income.columns and turnover_col in df_income.columns:
            ratios["gross_profit_margin_trend_pct"] = gross_profit_margin_trend(
                df_income, gp_col, turnover_col
            )

    if sales_path:
        df_sales = read_table(sales_path)
        if exempt_col in df_sales.columns and turnover_col in df_sales.columns:
            ratios["exempt_sales_to_turnover"] = exempt_sales_to_turnover(
                df_sales, exempt_col, turnover_col
            )

    if balance_path:
        df_balance = read_table(balance_path)
        if inventory_col in df_balance.columns and turnover_col in df_balance.columns:
            ratios["inventory_to_turnover"] = inventory_to_turnover(
                df_balance, inventory_col, turnover_col
            )

    return ratios


# --- Helpers for taxpayer-level, multi-year analysis and risk classification ---

def _find_time_column(df):
    candidates = ["Year", "year", "Period", "period", "Date", "date"]
    for c in candidates:
        if c in df.columns:
            return c
    return None


def _extract_years(df):
    c = _find_time_column(df)
    if c is None:
        # no explicit time column; use integer index ordering
        # return last 3 indices as pseudo-years
        return list(df.index[-3:])
    if "date" in c.lower() or df[c].dtype.kind in "OSU":
        # try to parse datelike
        try:
            ser = pd.to_datetime(df[c], errors="coerce")
            yrs = ser.dt.year
            unique_years = yrs.dropna().unique()
            unique_years.sort()
            return list(unique_years[-3:])
        except Exception:
            return list(df[c].dropna().unique()[-3:])
    else:
        vals = df[c].dropna().unique()
        vals.sort()
        return list(vals[-3:])


def select_taxpayer_records(df: pd.DataFrame, tin_value: str, tin_columns: Iterable[str] = ("TIN", "TaxpayerTIN", "TaxpayerID", "TINNo", "TIN Number")) -> pd.DataFrame:
    """Return rows in df matching tin_value on first matching tin_column.

    Searches for any of tin_columns (case-sensitive) and uses the first match.
    """
    for col in tin_columns:
        if col in df.columns:
            return df[df[col].astype(str).str.strip() == str(tin_value).strip()]
    # fallback: try fuzzy match of column names
    for col in df.columns:
        if str(col).lower() in [c.lower() for c in tin_columns]:
            return df[df[col].astype(str).str.strip() == str(tin_value).strip()]
    # nothing matched
    return pd.DataFrame(columns=df.columns)


def compute_three_year_taxpayer_ratios(
    income_df: Optional[pd.DataFrame],
    sales_df: Optional[pd.DataFrame],
    balance_df: Optional[pd.DataFrame],
    tin_value: str,
    *,
    tax_col: str = "Tax",
    turnover_col: str = "Turnover",
    exempt_col: str = "ExemptSales",
    gp_col: str = "GrossProfit",
    inventory_col: str = "Inventory",
) -> Dict[str, Optional[float]]:
    """Compute aggregated ratios for the last up to 3 periods for a single taxpayer.

    Returns averaged ratios across available years and also returns auxiliary values used by the classifier.
    """
    ratios = {
        "tax_to_turnover_avg": None,
        "exempt_sales_to_turnover_avg": None,
        "inventory_to_turnover_avg": None,
        "gross_profit_margin_trend_pct": None,
        "avg_tax": None,
        "years_used": 0,
    }

    per_year_tax_to_turnover = []
    per_year_exempt = []
    per_year_inventory = []
    per_year_gpm = []
    tax_values = []

    # Income: group by year and select taxpayer
    if income_df is not None and not income_df.empty:
        tdf = select_taxpayer_records(income_df, tin_value)
        if not tdf.empty:
            years = _extract_years(tdf)
            years = years[-3:]
            ratios["years_used"] = max(ratios["years_used"], len(years))
            for y in years:
                if _find_time_column(tdf) is None:
                    subset = tdf
                else:
                    c = _find_time_column(tdf)
                    subset = tdf[tdf[c].astype(str).str.contains(str(y))]
                if subset.empty:
                    continue
                tax_values.append(float(safe_sum(subset[tax_col])) if tax_col in subset.columns else 0.0)
                if tax_col in subset.columns and turnover_col in subset.columns:
                    val = tax_to_turnover(subset, tax_col, turnover_col)
                    if val is not None:
                        per_year_tax_to_turnover.append(val)
                if gp_col in subset.columns and turnover_col in subset.columns:
                    # compute gpm for this year
                    try:
                        gpm = float(safe_sum(subset[gp_col]) / safe_sum(subset[turnover_col]) * 100)
                        per_year_gpm.append(gpm)
                    except Exception:
                        pass

    # Sales/exempt
    if sales_df is not None and not sales_df.empty:
        sdf = select_taxpayer_records(sales_df, tin_value)
        if not sdf.empty:
            years = _extract_years(sdf)
            years = years[-3:]
            ratios["years_used"] = max(ratios["years_used"], len(years))
            for y in years:
                if _find_time_column(sdf) is None:
                    subset = sdf
                else:
                    c = _find_time_column(sdf)
                    subset = sdf[sdf[c].astype(str).str.contains(str(y))]
                if subset.empty:
                    continue
                if exempt_col in subset.columns and turnover_col in subset.columns:
                    val = exempt_sales_to_turnover(subset, exempt_col, turnover_col)
                    if val is not None:
                        per_year_exempt.append(val)

    # Balance/inventory
    if balance_df is not None and not balance_df.empty:
        bdf = select_taxpayer_records(balance_df, tin_value)
        if not bdf.empty:
            years = _extract_years(bdf)
            years = years[-3:]
            ratios["years_used"] = max(ratios["years_used"], len(years))
            for y in years:
                if _find_time_column(bdf) is None:
                    subset = bdf
                else:
                    c = _find_time_column(bdf)
                    subset = bdf[bdf[c].astype(str).str.contains(str(y))]
                if subset.empty:
                    continue
                if inventory_col in subset.columns and turnover_col in subset.columns:
                    val = inventory_to_turnover(subset, inventory_col, turnover_col)
                    if val is not None:
                        per_year_inventory.append(val)

    # aggregate
    ratios["tax_to_turnover_avg"] = float(sum(per_year_tax_to_turnover) / len(per_year_tax_to_turnover)) if per_year_tax_to_turnover else None
    ratios["exempt_sales_to_turnover_avg"] = float(sum(per_year_exempt) / len(per_year_exempt)) if per_year_exempt else None
    ratios["inventory_to_turnover_avg"] = float(sum(per_year_inventory) / len(per_year_inventory)) if per_year_inventory else None
    ratios["avg_tax"] = float(sum(tax_values) / len(tax_values)) if tax_values else None

    # gpm trend
    if len(per_year_gpm) >= 2:
        first = per_year_gpm[0]
        last = per_year_gpm[-1]
        if first != 0:
            ratios["gross_profit_margin_trend_pct"] = float((last - first) / abs(first) * 100)
        else:
            ratios["gross_profit_margin_trend_pct"] = None
    else:
        ratios["gross_profit_margin_trend_pct"] = None

    return ratios


def classify_taxpayer_risk(aggregated: Dict[str, Optional[float]], requested_refund: float) -> str:
    """Classify taxpayer risk as 'low','medium','high' based on aggregated ratios and refund request.

    Rule-based classifier (explainable):
    - High risk if any of:
        - tax_to_turnover_avg > 0.10
        - exempt_sales_to_turnover_avg > 0.20
        - inventory_to_turnover_avg > 0.5
        - requested_refund > 2 * avg_tax (if avg_tax available)
        - gross_profit_margin_trend_pct <= -20
    - Medium if any of moderate conditions:
        - tax_to_turnover_avg > 0.05
        - exempt_sales_to_turnover_avg > 0.10
        - inventory_to_turnover_avg > 0.25
        - requested_refund > avg_tax (if avg_tax available)
    - Otherwise low
    """
    if aggregated is None:
        return "low"
    t = aggregated.get("tax_to_turnover_avg")
    e = aggregated.get("exempt_sales_to_turnover_avg")
    i = aggregated.get("inventory_to_turnover_avg")
    g = aggregated.get("gross_profit_margin_trend_pct")
    avg_tax = aggregated.get("avg_tax")

    # normalize small floating errors by rounding
    def _r(x):
        return round(x, 6) if isinstance(x, float) else x

    t = _r(t)
    e = _r(e)
    i = _r(i)
    g = _r(g)
    avg_tax = _r(avg_tax)

    # High checks
    if t is not None and t > 0.25:
        return "high"
    if e is not None and e > 0.20:
        return "high"
    if i is not None and i > 0.5:
        return "high"

    # Medium checks
    if t is not None and t > 0.15:
        return "medium"
    if avg_tax is not None and requested_refund > 2 * avg_tax:
        return "high"
    if g is not None and g <= -80:
        return "high"

    if e is not None and e > 0.10:
        return "medium"
    if i is not None and i > 0.25:
        return "medium"
    if avg_tax is not None and requested_refund > avg_tax:
        return "medium"
    if g is not None and g <= -50:
        return "medium"

    return "low"
