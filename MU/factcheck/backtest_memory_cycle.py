"""Walk-forward test of two consecutive declines in Micron's published ASP.

Run with Python 3.10+ and NumPy:
    python MU/factcheck/backtest_memory_cycle.py > /tmp/mu-cycle-backtest.json
"""
import csv
import json
from datetime import date
from pathlib import Path

import numpy as np

DATA = Path(__file__).parent / "data" / "micron_cycle_quarters.csv"
PRODUCTS = ("dram", "nand")
METHODS = ("persistence", "momentum_inventory", "logistic")
MIN_TRAIN = 12
FISCAL_QUARTERS = [f"{year}Q{quarter}" for year in range(2017, 2027) for quarter in range(1, 5)]


def number(value):
    return float(value) if value else None


def load_quarters():
    with DATA.open(newline="") as source:
        quarters = list(csv.DictReader(source))
    assert [row["quarter"] for row in quarters] == FISCAL_QUARTERS
    previous_end = date(2016, 9, 1)
    previous_inventory = 2889.0
    previous_release = previous_end
    for row in quarters:
        end = date.fromisoformat(row["period_end"])
        release = date.fromisoformat(row["released"])
        days = (end - previous_end).days
        assert days in (91, 98) and previous_release < end < release
        inventory = number(row["inventory_musd"])
        cost = number(row["cogs_musd"])
        opening_inventory = number(row["opening_inventory_musd"]) or previous_inventory
        if inventory is not None and opening_inventory is not None and cost:
            row["inventory_days"] = (inventory + opening_inventory) / 2 / cost * days
        else:
            row["inventory_days"] = None
        previous_end, previous_release, previous_inventory = end, release, inventory
    return quarters


def asp_value(row, product, bound):
    low = number(row[f"{product}_asp_low"])
    high = number(row[f"{product}_asp_high"])
    if low is None or high is None:
        return None
    assert low <= high
    return {"low": low, "mid": (low + high) / 2, "high": high}[bound]


def observations(quarters, product, bound, exclude_write_downs=False):
    obs = []
    for i, row in enumerate(quarters):
        price = asp_value(row, product, bound)
        prior = quarters[i - 1] if i else None
        prev_price = asp_value(prior, product, bound) if prior else None
        dio = row["inventory_days"]
        prev_dio = prior["inventory_days"] if prior else None
        features = None
        write_down_change = prior and any(
            "Inventory write-down" in item["notes"] for item in (prior, row)
        )
        if (None not in (price, prev_price, dio, prev_dio) and not row["feature_break"]
                and not (exclude_write_downs and write_down_change)):
            features = [price, price - prev_price, dio - prev_dio]
        future = quarters[i + 1:i + 3]
        directions = [next_row[f"{product}_direction"] for next_row in future]
        observed = len(future) == 2 and all(d in ("up", "flat", "down") for d in directions)
        obs.append({
            "quarter": row["quarter"],
            "published": row["released"],
            "direction": row[f"{product}_direction"],
            "features": features,
            "target": int(directions == ["down", "down"]) if observed else None,
            "known_at": future[-1]["released"] if observed else None,
        })
    return obs


def logistic(train, feature):
    x = np.asarray([row["features"] for row in train], dtype=float)
    y = np.asarray([row["target"] for row in train], dtype=float)
    scale = x.std(axis=0)
    scale[scale == 0] = 1
    center = x.mean(axis=0)
    x = np.column_stack((np.ones(len(x)), (x - center) / scale))
    penalty = np.diag([0.0, 1.0, 1.0, 1.0])
    coefficients = np.zeros(x.shape[1])
    for _ in range(30):
        probability = 1 / (1 + np.exp(-np.clip(x @ coefficients, -30, 30)))
        information = x.T @ (x * (probability * (1 - probability))[:, None]) + penalty
        step = np.linalg.solve(information, x.T @ (probability - y) + penalty @ coefficients)
        coefficients -= step
        if np.max(np.abs(step)) < 1e-9:
            break
    score = coefficients @ np.r_[1.0, (np.asarray(feature) - center) / scale]
    return float(1 / (1 + np.exp(-np.clip(score, -30, 30))))


def predict(rows, start):
    predictions = []
    for i, row in enumerate(rows):
        if row["quarter"] < start or row["features"] is None:
            continue
        eligible = [
            prior for prior in rows[:i]
            if prior["features"] is not None and prior["known_at"]
            and prior["known_at"] <= row["published"]
        ]
        if len(eligible) < MIN_TRAIN or len({r["target"] for r in eligible}) < 2:
            continue
        price, momentum, inventory = row["features"]
        score = logistic(eligible, row["features"])
        predictions.append({
            "quarter": row["quarter"],
            "published": row["published"],
            "train_n": len(eligible),
            "training_labels_latest": max(r["known_at"] for r in eligible),
            "target": row["target"],
            "persistence": row["direction"] == "down",
            "momentum_inventory": bool(momentum < 0 and inventory > 0),
            "logistic": score >= 0.5,
            "logistic_score": round(score, 6) if row["target"] is not None else None,
        })
    return predictions


def independent_onsets(rows):
    return [
        (rows[i - 1]["quarter"], row["quarter"])
        for i, row in enumerate(rows[1:-1], start=1)
        if row["direction"] == rows[i + 1]["direction"] == "down"
        and rows[i - 1]["direction"] in ("up", "flat")
    ]


def results(rows, predictions, include_predictions=False):
    known = {row["quarter"]: row for row in predictions if row["target"] is not None}
    candidates = [(pre, onset) for pre, onset in independent_onsets(rows) if pre in known]
    summary = {}
    for method in METHODS:
        hits = [onset for pre, onset in candidates if known[pre][method]]
        summary[method] = {
            "quarter_hits": sum(r[method] and r["target"] == 1 for r in known.values()),
            "quarter_false_alarms": sum(r[method] and r["target"] == 0 for r in known.values()),
            "quarter_misses": sum(not r[method] and r["target"] == 1 for r in known.values()),
            "early_event_hits": hits,
            "early_event_misses": [onset for _, onset in candidates if onset not in hits],
            "false_alarm_quarters": [q for q, r in known.items() if r[method] and r["target"] == 0],
        }
    return {
        "n": len(known), "positives": sum(r["target"] for r in known.values()),
        "evaluable_onsets": [onset for _, onset in candidates],
        "methods": summary,
        **({"predictions": predictions} if include_predictions else {}),
    }


def main():
    quarters = load_quarters()
    output = {}
    for product in PRODUCTS:
        rows = observations(quarters, product, "mid")
        no_write_downs = observations(quarters, product, "mid", exclude_write_downs=True)
        output[product] = {
            "asp_direction_count": sum(r["direction"] in ("up", "flat", "down") for r in rows),
            "asp_numeric_count": sum(asp_value(q, product, "mid") is not None for q in quarters),
            "bits_covered": sum(bool(q[f"{product}_bits_disclosure"]) for q in quarters),
            "target_count": sum(r["target"] is not None for r in rows),
            "historical_onsets": [onset for _, onset in independent_onsets(rows)],
            "main": results(rows, predict(rows, "2021Q1"), include_predictions=True),
            "sensitivity": {
                "2021Q1_exclude_write_downs": results(no_write_downs, predict(no_write_downs, "2021Q1")),
                **{f"{start}_{bound}": results(variant, predict(variant, start))
                for start, bound in (("2020Q1", "mid"), ("2022Q1", "mid"),
                                     ("2021Q1", "low"), ("2021Q1", "high"))
                for variant in [observations(quarters, product, bound)]},
            },
        }
    output["source_cutoff"] = quarters[-1]["released"]
    output["inventory_days_count"] = sum(q["inventory_days"] is not None for q in quarters)
    output["inventory_days_by_quarter"] = {q["quarter"]: q["inventory_days"] for q in quarters}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
