"""Fit historical ASP and inventory regimes, then score FY2025 Q4 onward.

Run: python MU/factcheck/fit_memory_cycle_regimes.py
"""
import json
from math import expm1, log1p

import numpy as np

from backtest_memory_cycle import PRODUCTS, asp_value, load_quarters

HOLDOUT = "2025Q4"


def feature_rows(quarters, product, window, bound):
    rows = []
    for i in range(window, len(quarters)):
        today, before = quarters[i], quarters[i - window]
        prices = [asp_value(row, product, bound) for row in quarters[i - window + 1:i + 1]]
        inventory = today["inventory_days"]
        old_inventory = before["inventory_days"]
        if None in (*prices, inventory, old_inventory):
            continue
        # Keep the ASP measure chain-linked and inventory in days.
        rows.append((today["quarter"], sum(log1p(p / 100) for p in prices), inventory - old_inventory))
    return rows


def kmeans(values, clusters):
    rng = np.random.default_rng(42)
    best_loss = np.inf
    best_centers = None
    for _ in range(64):
        centers = values[rng.choice(len(values), size=clusters, replace=False)].copy()
        for _ in range(100):
            distances = ((values[:, None] - centers) ** 2).sum(axis=2)
            labels = distances.argmin(axis=1)
            updated = np.array([
                values[labels == j].mean(axis=0) if (labels == j).any() else centers[j]
                for j in range(clusters)
            ])
            if np.allclose(updated, centers, atol=1e-10, rtol=0):
                centers = updated
                break
            centers = updated
        loss = ((values[:, None] - centers) ** 2).sum(axis=2).min(axis=1).sum()
        if loss < best_loss:
            best_loss, best_centers = loss, centers
    return best_centers[best_centers[:, 0].argsort()]


def fit(quarters, product, window=4, clusters=3, bound="mid"):
    rows = feature_rows(quarters, product, window, bound)
    historical = np.array([r[1:] for r in rows if r[0] < HOLDOUT])
    median = np.median(historical, axis=0)
    scale = np.subtract(*np.percentile(historical, [75, 25], axis=0))
    assert np.all(scale > 0)
    prior = (historical - median) / scale
    centers = kmeans(prior, clusters)
    all_values = np.array([r[1:] for r in rows])
    distances = np.linalg.norm(((all_values - median) / scale)[:, None] - centers, axis=2)
    group = distances.argmin(axis=1)
    nearest = distances.min(axis=1)
    historical_max_distance = float(nearest[:len(historical)].max())
    center_rows = []
    for i, (price, inventory) in enumerate(centers * scale + median):
        center_rows.append({
            "asp_pct": round(100 * expm1(price), 2),
            "inventory_change_days": round(float(inventory), 2),
            "historical_count": int((group[:len(historical)] == i).sum()),
        })
    return {
        "historical_count": len(historical),
        "historical_max_asp_pct": round(100 * expm1(historical[:, 0].max()), 2),
        "historical_max_distance": round(historical_max_distance, 3),
        "centers_sorted_by_asp": center_rows,
        "states": [
            {
                "quarter": q,
                "asp_pct": round(100 * expm1(price), 2),
                "inventory_change_days": round(inventory, 2),
                "cluster": int(group[i]) + 1,
                "distance": round(float(nearest[i]), 3),
                "beyond_historical_distance": bool(nearest[i] > historical_max_distance),
            }
            for i, (q, price, inventory) in enumerate(rows)
        ],
    }


if __name__ == "__main__":
    quarterly = load_quarters()
    output = {}
    for product in PRODUCTS:
        output[product] = fit(quarterly, product)
        output[product]["sensitivity"] = {
            f"{window}q_k{k}_{bound}": {
                "latest": variant["states"][-1],
                "historical_max_asp_pct": variant["historical_max_asp_pct"],
                "historical_max_distance": variant["historical_max_distance"],
            }
            for window, k, bound in ((3, 3, "mid"), (4, 4, "mid"),
                                     (4, 3, "low"), (4, 3, "high"))
            for variant in [fit(quarterly, product, window, k, bound)]
        }
    # The only one-sided historical ASP observation is NAND FY2024 Q2 (>30%).
    # Test two assumed values to see whether skipping those windows drives the result.
    output["nand"]["one_sided_sensitivity"] = {}
    for assumed in (30, 50):
        alternative = [
            {**row, "nand_asp_low": str(assumed), "nand_asp_high": str(assumed)}
            if row["quarter"] == "2024Q2" else row
            for row in quarterly
        ]
        result = fit(alternative, "nand")
        output["nand"]["one_sided_sensitivity"][str(assumed)] = {
            "historical_count": result["historical_count"],
            "historical_max_asp_pct": result["historical_max_asp_pct"],
            "historical_max_distance": result["historical_max_distance"],
            "latest": result["states"][-1],
        }
    print(json.dumps(output, indent=2))
