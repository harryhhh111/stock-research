"""Reproduce the month-end MU / fiscal-quarter ASP turning-point comparison."""

import csv
from datetime import date
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def month(day):
    return day.year * 12 + day.month


def rows(name):
    with (DATA / f"micron_cycle_{name}.csv").open(newline="") as source:
        return list(csv.DictReader(source))


def asp_turns(quarters, product):
    key = f"{product}_direction"
    return [
        (previous, first, second)
        for previous, first, second in zip(quarters, quarters[1:], quarters[2:])
        if previous[key] in ("up", "flat") and first[key] == second[key] == "down"
    ]


def matched_turn(turn, prices, window):
    previous, first, second = turn
    period_end = date.fromisoformat(first["period_end"])
    release = date.fromisoformat(first["released"])
    peak_day, peak_price = max(
        ((day, close) for day, close in prices if abs(month(day) - month(period_end)) <= window),
        key=lambda point: point[1],
    )
    return {
        "prior_quarter": previous["quarter"],
        "first_down_quarter": first["quarter"],
        "first_down_period_end": period_end.isoformat(),
        "first_down_release": release.isoformat(),
        "confirming_release": second["released"],
        "peak_date": peak_day.isoformat(),
        "peak_close": peak_price,
        "days_to_period_end": (period_end - peak_day).days,
        "days_to_release": (release - peak_day).days,
    }


def drawdown_signals(prices, turns, quarters, threshold):
    signals = []
    prior_drawdown = 0
    for i in range(11, len(prices)):
        day, close = prices[i]
        peak_day, peak = max(prices[i - 11:i + 1], key=lambda point: point[1])
        drawdown = 1 - close / peak
        crossed = prior_drawdown < threshold <= drawdown
        prior_drawdown = drawdown
        if not crossed or (signals and month(day) - month(date.fromisoformat(signals[-1]["date"])) < 6):
            continue
        # The last eligible decline can be confirmed in the following fiscal quarter.
        matured = month(date.fromisoformat(quarters[-1]["period_end"])) - month(day) >= 9
        upcoming = {
            product: [
                first["quarter"] for _, first, _ in events
                if day < date.fromisoformat(first["period_end"])
                and month(date.fromisoformat(first["period_end"])) - month(day) <= 6
            ]
            for product, events in turns.items()
        }
        forward = prices[i + 1:i + 4]
        outcome = None
        if len(forward) == 3:
            outcome = next(
                ("down_15" if price <= close * 0.85 else "up_15"
                 for _, price in forward if price <= close * 0.85 or price >= close * 1.15),
                "neither",
            )
        signals.append({
            "date": day.isoformat(),
            "close": close,
            "peak_date": peak_day.isoformat(),
            "drawdown_pct": round(drawdown * 100, 2),
            "next_six_months_asp_turns": upcoming if matured else None,
            "next_three_months_price_first_barrier": outcome,
        })
    return signals


def main():
    quarters = rows("quarters")
    stock = rows("stock_monthly")
    prices = [
        (date.fromisoformat(row["date"]), float(row["close_usd"]))
        for row in stock if row["status"] == "complete"
    ]
    partial = stock[-1]
    assert partial["status"] == "partial"
    peak_day, peak = max(prices[-12:], key=lambda point: point[1])
    turns = {product: asp_turns(quarters, product) for product in ("dram", "nand")}
    result = {
        "matched_turns_by_window_months": {
            window: {
                product: [matched_turn(turn, prices, window) for turn in events]
                for product, events in turns.items()
            }
            for window in (4, 6)
        },
        "drawdown_signals_by_threshold_pct": {
            threshold: drawdown_signals(prices, turns, quarters, threshold / 100)
            for threshold in (20, 25, 30)
        },
        "current_drawdown": {
            "peak_month_end": peak_day.isoformat(),
            "peak_close": peak,
            "snapshot_date": partial["date"],
            "snapshot_close": float(partial["close_usd"]),
            "return_pct": round((float(partial["close_usd"]) / peak - 1) * 100, 2),
        },
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
