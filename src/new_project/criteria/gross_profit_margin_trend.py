from typing import Optional
import pandas as pd
from new_project.financials import gross_profit_margin_trend


def description() -> str:
    return (
        "Gross profit margin trend (%): the percentage change in gross profit margin between the first and last periods. "
        "Negative trends indicate shrinking margins and potential revenue/cost issues."
    )


def thresholds() -> dict:
    return {"high": -20, "very_high": -80, "medium": -50}


def compute(df: pd.DataFrame, gp_col: str, turnover_col: str) -> Optional[float]:
    try:
        return gross_profit_margin_trend(df, gp_col, turnover_col)
    except Exception:
        return None
