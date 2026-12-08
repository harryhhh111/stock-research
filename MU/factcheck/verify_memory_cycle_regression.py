"""Reproduce the descriptive slopes in the Micron memory-cycle report."""
import json
from datetime import date
from math import expm1, log
from pathlib import Path
from statistics import linear_regression

# Counterpoint Memory Price Tracker, 2026-11-06, Q1 through Q3 contract QoQ (%).
contracts = {
    "64GB DDR5 RDIMM": [106.0, 45.9, 18.3],
    "96GB DDR5 RDIMM": [112.4, 43.2, 16.2],
    "128GB DDR5 RDIMM": [96.6, 41.8, 11.9],
    "3.84TB enterprise SSD": [110.0, 40.5, 19.8],
    "7.68TB enterprise SSD": [109.1, 49.5, 20.0],
    "1TB client SSD": [126.1, 44.2, 29.5],
}

# TrendForce spot quotes. Memory Price Tracker archives the 11-02/11-09 RDIMM readings.
latest = {
    "DDR5 RDIMM 32GB spot module": [
        ("2026-11-02", 2025), ("2026-11-09", 1950), ("2026-11-16", 1865)
    ],
    "512Gb TLC wafer quotation item, not entire wafer": [("2026-11-16", 14.238)],
    "256Gb TLC wafer quotation item, not entire wafer": [("2026-11-16", 18.142)],
}


def weekly_change(quotes):
    first_day = date.fromisoformat(quotes[0][0])
    weeks = [(date.fromisoformat(day) - first_day).days / 7 for day, _ in quotes]
    log_prices = [log(price) for _, price in quotes]
    return 100 * expm1(linear_regression(weeks, log_prices).slope)


if __name__ == "__main__":
    source = Path(__file__).parent / "data" / "price_snapshot_2026-10-27.json"
    archived = json.loads(source.read_text())
    for product, rates in contracts.items():
        slope = linear_regression(range(len(rates)), rates).slope
        print(f"{product}: {slope:+.2f} percentage points per quarter")
    for item, new_quotes in latest.items():
        entry = next(row for row in archived["rows"] if row["item"] == item)
        quotes = [
            (entry["old_quote"], entry["old_average"]),
            (entry["quote_at"][:10], entry["average"]),
            *new_quotes,
        ]
        print(f"{item}: full sample n={len(quotes)}, {weekly_change(quotes):+.2f}% per week")
        if len(new_quotes) > 1:
            print(f"  since October: n={len(quotes)-1}, {weekly_change(quotes[1:]):+.2f}% per week")
        else:
            print(f"  since October: two-point price change {(quotes[-1][1]/quotes[-2][1]-1)*100:+.2f}%")
