import pandas as pd
import pytest
from new_project.financials import (
    tax_to_turnover,
    exempt_sales_to_turnover,
    inventory_to_turnover,
    gross_profit_margin_trend,
)


def test_tax_to_turnover_basic():
    df = pd.DataFrame({"Tax": [10, 20], "Turnover": [100, 200]})
    assert tax_to_turnover(df, "Tax", "Turnover") == pytest.approx((10 + 20) / (100 + 200))


def test_tax_to_turnover_zero_turnover():
    df = pd.DataFrame({"Tax": [10], "Turnover": [0]})
    assert tax_to_turnover(df, "Tax", "Turnover") is None


def test_exempt_sales_to_turnover():
    df = pd.DataFrame({"ExemptSales": [0, 50], "Turnover": [100, 100]})
    assert exempt_sales_to_turnover(df, "ExemptSales", "Turnover") == pytest.approx((0 + 50) / (100 + 100))


def test_inventory_to_turnover():
    df = pd.DataFrame({"Inventory": [10, 20], "Turnover": [100, 100]})
    assert inventory_to_turnover(df, "Inventory", "Turnover") == pytest.approx(((10 + 20) / 2) / (100 + 100))


def test_inventory_no_data():
    df = pd.DataFrame({"Inventory": [None], "Turnover": [100]})
    assert inventory_to_turnover(df, "Inventory", "Turnover") is None


def test_gross_profit_margin_trend():
    df = pd.DataFrame({"GrossProfit": [30, 28, 25], "Turnover": [100, 100, 100]})
    # first gpm = 30/100*100 = 30, last = 25 => trend = (25-30)/30 * 100 = -16.666...
    assert gross_profit_margin_trend(df, "GrossProfit", "Turnover") == pytest.approx(-16.6666, rel=1e-3)


def test_gpm_insufficient_data():
    df = pd.DataFrame({"GrossProfit": [30], "Turnover": [100]})
    assert gross_profit_margin_trend(df, "GrossProfit", "Turnover") is None


def test_missing_columns_raises():
    df = pd.DataFrame({"A": [1], "B": [2]})
    with pytest.raises(KeyError):
        tax_to_turnover(df, "Tax", "Turnover")
