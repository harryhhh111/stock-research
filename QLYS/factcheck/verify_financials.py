"""Read filing transcriptions, derive cash flow quarters and reconcile statements."""
import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
ANNUAL = ("2023", "2024", "2025")
QUARTERS = ("2025Q4", "2026Q1", "2026Q2", "2026Q3")
CASH_KEYS = ("cfo", "capex", "sbc", "repurchases")


def rows(filename):
    with (DATA / filename).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def subtract(current, prior):
    return {key: value - prior[key] for key, value in current.items() if key in prior}


def financials():
    raw = {
        row["period"]: {
            key: int(value) for key, value in row.items()
            if key not in {"period", "source"} and value
        }
        for row in rows("statements-2026q3.csv")
    }
    periods = dict(raw)
    for year in ("2024", "2025"):
        periods[year + "Q4"] = subtract(raw[year], raw[year + "-9M"])
    for year in ("2025", "2026"):
        for quarter, current, prior in (("Q2", "H1", "Q1"), ("Q3", "-9M", "H1")):
            derived = subtract(raw[year + current], raw[year + prior])
            period = raw[year + quarter]
            assert all(period[key] == value for key, value in derived.items() if key in period)
            periods[year + quarter] = period | {key: derived[key] for key in CASH_KEYS}
    for period in periods.values():
        if "rd" in period:
            assert period["gross"] - period["rd"] - period["sales"] - period["admin"] == period["operating"]
        if "capex" in period:
            period["fcf"] = period["cfo"] - period["capex"]
    ttm = {key: sum(periods[q][key] for q in QUARTERS) for key in periods["2025Q4"]}
    for key, value in ttm.items():
        if key != "fcf":
            assert value == raw["2025"][key] + raw["2026-9M"][key] - raw["2025-9M"][key]
    return periods, ttm


if __name__ == "__main__":
    data, ttm = financials()
    for item in rows("balance-2026q3.csv"):
        if item["assets"]:
            assert int(item["assets"]) == int(item["liabilities"]) + int(item["equity"])
    bridge = rows("cash-bridge-2026q3.csv")
    assert sum(int(row["amount"]) for row in bridge[:-1]) == int(bridge[-1]["amount"])
    print(json.dumps({"periods": {key: data[key] for key in ANNUAL + QUARTERS}, "ttm": ttm,
                      "cash_bridge_residual_usd_thousands": 0}, indent=2))
