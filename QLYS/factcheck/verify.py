"""Recalculate peer revenue growth and GAAP operating margins from filings."""
import csv
from pathlib import Path


def main():
    source = Path(__file__).parent / "data" / "2026-q3-peer-filings.csv"
    with source.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            current = int(row["revenue_usd_thousands"])
            prior = int(row["prior_revenue_usd_thousands"])
            margin = int(row["operating_income_usd_thousands"]) / current
            prior_margin = int(row["prior_operating_income_usd_thousands"]) / prior
            print(
                f'{row["ticker"]}: revenue growth {current / prior - 1:+.1%}, '
                f'GAAP operating margin {margin:.1%} vs {prior_margin:.1%}, '
                f'change {(margin - prior_margin) * 100:+.2f} pp'
            )


if __name__ == "__main__":
    main()
