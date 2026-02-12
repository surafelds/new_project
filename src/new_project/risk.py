def risk_level(
    income: float,
    late_filing_count: int = 0,
    has_audit_history: bool = False,
) -> str:
    """Return a simple risk classification for a taxpayer.

    Rules:
    - High risk: has_audit_history is True OR late_filing_count >= 3
      OR income > 1_000_000
    - Medium risk: late_filing_count >= 1 OR income > 200_000
    - Low risk: otherwise
    """
    if (
        has_audit_history
        or late_filing_count >= 3
        or income > 1_000_000
    ):
        return "high"

    if late_filing_count >= 1 or income > 200_000:
        return "medium"

    return "low"
