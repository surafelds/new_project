from new_project.mapping import suggest_column_mapping, choose_mapping


def test_suggest_basic():
    cols = ["Tax", "Turnover", "Exempt Sales", "Gross Profit", "Inventory"]
    expected = ["Tax", "Turnover", "ExemptSales", "GrossProfit", "Inventory"]
    mapping = suggest_column_mapping(cols, expected)
    assert mapping["Tax"][0] == "Tax"
    assert mapping["Turnover"][0] == "Turnover"


def test_choose_threshold():
    cols = ["TaxValue", "SalesTurnover"]
    expected = ["Tax", "Turnover"]
    mapping = suggest_column_mapping(cols, expected)
    chosen = choose_mapping(mapping, threshold=50)
    # With low threshold, expect matches
    assert chosen["Tax"] is not None or chosen["Turnover"] is not None
