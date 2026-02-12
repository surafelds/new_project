import pandas as pd
import pytest
from new_project.financials import (
    compute_three_year_taxpayer_ratios,
    classify_taxpayer_risk,
)


def make_income_df():
    return pd.DataFrame(
        {
            "TIN": ["T1", "T1", "T1"],
            "Year": [2018, 2019, 2020],
            "Tax": [10, 12, 15],
            "Turnover": [100, 120, 150],
            "GrossProfit": [30, 28, 25],
        }
    )


def make_sales_df():
    return pd.DataFrame(
        {
            "TIN": ["T1", "T1", "T1"],
            "Year": [2018, 2019, 2020],
            "ExemptSales": [5, 10, 10],
            "Turnover": [100, 120, 150],
        }
    )


def make_balance_df():
    return pd.DataFrame(
        {
            "TIN": ["T1", "T1", "T1"],
            "Year": [2018, 2019, 2020],
            "Inventory": [20, 22, 25],
            "Turnover": [100, 120, 150],
        }
    )


def test_three_year_aggregation_and_classify_low():
    inc = make_income_df()
    sal = make_sales_df()
    bal = make_balance_df()

    agg = compute_three_year_taxpayer_ratios(inc, sal, bal, "T1")
    assert agg["years_used"] == 3
    assert pytest.approx(agg["tax_to_turnover_avg"], rel=1e-3) == ((10 / 100) + (12 / 120) + (15 / 150)) / 3

    risk = classify_taxpayer_risk(agg, requested_refund=5)
    assert risk == "low"


def test_classify_high_due_to_refund():
    inc = make_income_df()
    sal = make_sales_df()
    bal = make_balance_df()
    # set high avg tax so refund > 2*avg_tax triggers high
    agg = compute_three_year_taxpayer_ratios(inc, sal, bal, "T1")
    # avg tax is (10+12+15)/3 = 12.333
    risk = classify_taxpayer_risk(agg, requested_refund=30)
    assert risk == "high"


def test_missing_taxpayer_returns_empty_agg():
    inc = make_income_df()
    agg = compute_three_year_taxpayer_ratios(inc, None, None, "X")
    # no data for X
    assert agg["years_used"] == 0
    assert agg["tax_to_turnover_avg"] is None
    risk = classify_taxpayer_risk(agg, requested_refund=10)
    assert risk == "low"
