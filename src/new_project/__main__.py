from .sample import add
from .risk import risk_level


def demo_risks():
    taxpayers = [
        {
            "name": "Alice",
            "income": 50000,
            "late_filing_count": 0,
            "has_audit_history": False,
        },
        {
            "name": "Bob",
            "income": 250000,
            "late_filing_count": 0,
            "has_audit_history": False,
        },
        {
            "name": "Carlos",
            "income": 1500000,
            "late_filing_count": 0,
            "has_audit_history": False,
        },
        {
            "name": "Dana",
            "income": 80000,
            "late_filing_count": 2,
            "has_audit_history": False,
        },
        {
            "name": "Eve",
            "income": 60000,
            "late_filing_count": 0,
            "has_audit_history": True,
        },
    ]
    for t in taxpayers:
        level = risk_level(
            t["income"], t["late_filing_count"], t["has_audit_history"]
        )
        print(f"{t['name']}: {level}")


def main():
    print("Sample add:", add(2, 3))
    print("\nRisk demo:")
    demo_risks()


if __name__ == "__main__":
    main()
