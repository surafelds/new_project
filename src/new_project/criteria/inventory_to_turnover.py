from typing import Optional
import pandas as pd
from new_project.financials import inventory_to_turnover


def description() -> str:
    return (
        "Inventory-to-turnover: average inventory relative to reported turnover. "
        "Very high inventory relative to turnover can indicate stockpiling or mis-stated sales."
    )


def thresholds() -> dict:
    return {"high": 0.5, "medium": 0.25}


def compute(df: pd.DataFrame, inventory_col: str, turnover_col: str) -> Optional[float]:
    try:
        return inventory_to_turnover(df, inventory_col, turnover_col)
    except Exception:
        return None
