from typing import Optional
import pandas as pd
from new_project.financials import tax_to_turnover


def description() -> str:
    return (
        "Tax-to-turnover ratio: sum(tax) / sum(turnover). "
        "High values may indicate disproportionate tax relative to declared sales or mis-reporting."
    )


def thresholds() -> dict:
    return {"high": 0.25, "medium": 0.15}


def compute(df: pd.DataFrame, tax_col: str, turnover_col: str) -> Optional[float]:
    try:
        return tax_to_turnover(df, tax_col, turnover_col)
    except Exception:
        return None
