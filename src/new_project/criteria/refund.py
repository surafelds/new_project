from typing import Optional
import pandas as pd


def description() -> str:
    return (
        "Refund request check: compares requested refund amounts to a taxpayer's average tax. "
        "Very large refund requests relative to historical tax payments are a potential red flag."
    )


def thresholds() -> dict:
    return {"high_factor": 2.0, "medium_factor": 1.0}


def compute(refund_amount: float, avg_tax: Optional[float]) -> Optional[str]:
    if avg_tax is None or avg_tax == 0:
        return None
    try:
        if refund_amount > 2.0 * avg_tax:
            return "high"
        if refund_amount > 1.0 * avg_tax:
            return "medium"
        return "low"
    except Exception:
        return None
