from new_project.risk import risk_level


def test_low_risk():
    assert risk_level(50000, 0, False) == "low"


def test_medium_due_to_income():
    assert risk_level(250000, 0, False) == "medium"


def test_medium_due_to_late():
    assert risk_level(50000, 1, False) == "medium"


def test_high_due_to_audit():
    assert risk_level(50000, 0, True) == "high"


def test_high_due_to_late_count():
    assert risk_level(50000, 3, False) == "high"


def test_high_due_to_income():
    assert risk_level(1_500_000, 0, False) == "high"
