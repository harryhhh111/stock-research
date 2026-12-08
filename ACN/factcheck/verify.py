"""Reconcile the ACN filing extracts used in the 2026-12-02 report."""
import json
from pathlib import Path


def main():
    evidence = Path(__file__).resolve().parent
    raw = json.loads((evidence / "data/2026-12-02-financial-source-extract.json").read_text())
    annual = raw["annual"]
    current = raw["quarter"]
    prior = raw["prior_quarter"]
    for index, quarter in ((2, current), (1, prior)):
        for metric in ("rev", "cost", "op", "net", "c", "m", "cfo", "capex", "fcf"):
            assert sum(quarter[metric]) == annual[metric][index], metric

    for series in (annual, current, prior):
        for rev, consulting, managed in zip(series["rev"], series["c"], series["m"]):
            assert rev == consulting + managed
        for cfo, capex, fcf in zip(series["cfo"], series["capex"], series["fcf"]):
            assert cfo - capex == fcf

    for metric, cumulative in raw["cash_ytd_comparisons"].items():
        for column, quarter in enumerate((current, prior)):
            previous = 0
            for index, observation in enumerate(cumulative):
                assert observation[column] - previous == quarter[metric][index], metric
                previous = observation[column]

    regions = raw["geographic_segments"].values()
    for field, series, metric in (
        ("annual_revenue", annual, "rev"), ("annual_op", annual, "op"),
        ("q_revenue", current, "rev"), ("q_op", current, "op"), ("q_prior", prior, "rev"),
    ):
        assert [sum(values) for values in zip(*(region[field] for region in regions))] == series[metric], field

    bridge = raw["Q4_cash_bridge"]
    closing_difference = sum(amount for _, _, amount in bridge[:-1]) - bridge[-1][2]
    assert closing_difference == 0
    print("Annual and quarterly revenue, regional segment sums, cash-flow differences and Q4 cash bridge reconcile.")


if __name__ == "__main__":
    main()
