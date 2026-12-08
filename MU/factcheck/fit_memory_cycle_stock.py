"""Test whether memory fundamentals add to Micron price-return forecasts.

Run with Python 3.10+ and NumPy. Use --snapshot with Nasdaq MU and QQQ
historical endpoint JSON to print the event-price CSV to stdout.
"""
import argparse
from bisect import bisect_right
import csv
from datetime import datetime
import json
from math import expm1, log
from pathlib import Path
import sys

import numpy as np

from backtest_memory_cycle import load_quarters
from fit_memory_cycle_regimes import feature_rows

PRICE_FILE = Path(__file__).parent / "data" / "micron_cycle_event_prices.csv"
HORIZONS = (63, 126)
MIN_TRAIN = 12
PENALTY = 4.0
METHODS = ("flat", "historical_mean", "stock_momentum", "memory_cycle", "combined")


def closes(path):
    data = json.loads(path.read_text())["data"]["tradesTable"]["rows"]
    return {
        datetime.strptime(row["date"], "%m/%d/%Y").date().isoformat():
        float(row["close"].replace("$", "").replace(",", ""))
        for row in data
    }


def snapshot(quarters, market_files):
    mu, qqq = [closes(path) for path in market_files]
    assert set(mu) == set(qqq)
    days = sorted(mu)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    fields = ["quarter", "released"]
    for name in ("entry", "lookback", "exit63", "exit126"):
        fields.extend([f"{name}_date", f"{name}_mu", f"{name}_qqq"])
    writer.writerow(fields)
    for quarter in quarters:
        release = quarter["released"]
        entry = bisect_right(days, release)
        row = [quarter["quarter"], release]
        for index in (entry, entry - 63, *(entry + step for step in HORIZONS)):
            if 0 <= index < len(days):
                day = days[index]
                row.extend([day, f"{mu[day]:.2f}", f"{qqq[day]:.2f}"])
            else:
                row.extend(["", "", ""])
        writer.writerow(row)


def log_return(row, symbol, start, end):
    return log(float(row[f"{end}_{symbol}"]) / float(row[f"{start}_{symbol}"]))


def records(quarters, horizon, target, nand_assumption=None):
    with PRICE_FILE.open(newline="") as source:
        prices = list(csv.DictReader(source))
    assert [(q["quarter"], q["released"]) for q in quarters] == [
        (p["quarter"], p["released"]) for p in prices
    ]
    nand_data = quarters
    if nand_assumption is not None:
        nand_data = [
            {**q, "nand_asp_low": str(nand_assumption), "nand_asp_high": str(nand_assumption)}
            if q["quarter"] == "2024Q2" else q for q in quarters
        ]
    dram = {q: (asp, dio) for q, asp, dio in feature_rows(quarters, "dram", 4, "mid")}
    nand = {q: asp for q, asp, _ in feature_rows(nand_data, "nand", 4, "mid")}
    exit_key = f"exit{horizon}"
    result = []
    for row in prices:
        quarter = row["quarter"]
        if quarter not in dram or quarter not in nand or not row["lookback_date"]:
            continue
        assert row["lookback_date"] < row["released"] < row["entry_date"]
        momentum = log_return(row, "mu", "lookback", "entry")
        if target == "relative":
            momentum -= log_return(row, "qqq", "lookback", "entry")
        if row[f"{exit_key}_date"]:
            realized = log_return(row, "mu", "entry", exit_key)
            if target == "relative":
                realized -= log_return(row, "qqq", "entry", exit_key)
        else:
            realized = None
        asp, inventory = dram[quarter]
        result.append({
            "quarter": quarter,
            "entry": row["entry_date"],
            "end": row[f"{exit_key}_date"],
            "realized": realized,
            "features": {
                "stock_momentum": [momentum],
                "memory_cycle": [asp, nand[quarter], inventory],
                "combined": [momentum, asp, nand[quarter], inventory],
            },
        })
    return result


def ridge(features, targets, query):
    x = np.asarray(features)
    center = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale == 0] = 1
    x = (x - center) / scale
    y = np.asarray(targets)
    mean = y.mean()
    coefficients = np.linalg.solve(
        x.T @ x + PENALTY * np.eye(x.shape[1]),
        x.T @ (y - mean),
    )
    return float(mean + ((query - center) / scale) @ coefficients)


def evaluate(rows):
    predictions = []
    for i, row in enumerate(rows):
        if row["realized"] is None:
            continue
        train = [q for q in rows[:i] if q["end"] and q["end"] <= row["entry"]]
        if len(train) < MIN_TRAIN:
            continue
        y = [q["realized"] for q in train]
        estimates = {"flat": 0.0, "historical_mean": float(np.mean(y))}
        for name, query in row["features"].items():
            estimates[name] = ridge([q["features"][name] for q in train], y, query)
        predictions.append({
            "quarter": row["quarter"], "entry": row["entry"], "end": row["end"],
            "latest_training_end": max(q["end"] for q in train), "n_train": len(train),
            "actual_pct": 100 * expm1(row["realized"]),
            "forecast_pct": {key: 100 * expm1(value) for key, value in estimates.items()},
        })
    metrics = {}
    for name in METHODS:
        misses = [abs(q["forecast_pct"][name] - q["actual_pct"]) for q in predictions]
        correct = sum(
            np.sign(q["forecast_pct"][name]) == np.sign(q["actual_pct"])
            for q in predictions
        )
        metrics[name] = {
            "mae_pp": round(float(np.mean(misses)), 2),
            "direction_hits": int(correct),
        }
    return {"scored": len(predictions), "metrics": metrics, "predictions": predictions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, nargs=2, metavar=("MU_JSON", "QQQ_JSON"))
    args = parser.parse_args()
    quarters = load_quarters()
    if args.snapshot:
        snapshot(quarters, args.snapshot)
        return
    output = {
        f"{target}_{horizon}": evaluate(records(quarters, horizon, target))
        for target in ("absolute", "relative") for horizon in HORIZONS
    }
    output["nand_2024q2_sensitivity"] = {}
    for assumed in (30, 50):
        tested = evaluate(records(quarters, 63, "absolute", nand_assumption=assumed))
        output["nand_2024q2_sensitivity"][str(assumed)] = {
            "scored": tested["scored"], "metrics": tested["metrics"],
        }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
