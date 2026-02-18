from typing import Optional
import pandas as pd
from new_project.financials import exempt_sales_to_turnover


def description() -> str:
    return (
        "Exempt-sales-to-turnover ratio: share of sales that are tax-exempt. "
        "A large share may indicate revenue not subject to VAT and requires review."
    )


def thresholds() -> dict:
    return {"high": 0.20, "medium": 0.10}


def compute(df: pd.DataFrame, exempt_col: str, turnover_col: str) -> Optional[float]:
    try:
        return exempt_sales_to_turnover(df, exempt_col, turnover_col)
    except Exception:
        return None
