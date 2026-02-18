from . import tax_to_turnover, exempt_sales_to_turnover, inventory_to_turnover, gross_profit_margin_trend, refund

CRITERIA = {
    "tax_to_turnover": tax_to_turnover,
    "exempt_sales_to_turnover": exempt_sales_to_turnover,
    "inventory_to_turnover": inventory_to_turnover,
    "gross_profit_margin_trend": gross_profit_margin_trend,
    "refund": refund,
}

__all__ = ["CRITERIA"]
