"""Recompute Strategy research metrics and the SOP cash-flow audit input."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
EXTRACT = BASE / "data/2026-12-07-filing-extract.json"
YEARS = ("2023", "2024", "2025")
QUARTERS = ("2025Q4", "2026Q1", "2026Q2", "2026Q3")
PRIOR_YEAR = dict(zip(QUARTERS, ("2024Q4", "2025Q1", "2025Q2", "2025Q3")))


def unpack(raw, key, columns):
    return {period: dict(zip(raw[columns], row)) for period, row in raw[key].items()}


def difference(later, earlier):
    return {key: later[key] - earlier[key] for key in later}


def valuation():
    shares = 433.8e6
    btc_count = 852_500
    cash = 4.526e9
    senior = (6.714 + 12.251) * 1e9
    market_btc = 48_707.17
    price = 64.40
    carrying_cost = 1.38e9
    discount = 0.12
    basic = 35.09e9 / 81.62
    scenarios = []
    for label, year, btc, multiple in (
        ("BTC 横盘", 2027, market_btc, 1.0),
        ("BTC 回到 6 万", 2027, 60_000, 1.0),
        ("同价延迟一年", 2028, 60_000, 1.0),
        ("估值折价", 2028, 60_000, 0.8),
        ("BTC 跌到 3.5 万", 2027, 35_000, 0.8),
    ):
        years = year - 2026
        equity = btc_count * btc + cash - senior - years * carrying_cost
        pv = max(equity, 0) * multiple / shares / (1 + discount) ** years
        scenarios.append({"label": label, "year": year, "btc": btc, "multiple": multiple,
                          "pv": pv, "vs_market": pv / price - 1})
    hurdle = [
        {"year": year, "multiple": multiple,
         "btc": (price * shares * (1 + discount) ** (year - 2026) / multiple
                 + senior - cash + (year - 2026) * carrying_cost) / btc_count}
        for year, multiple in ((2027, 1.0), (2028, 1.0), (2028, 0.8))
    ]
    assets = btc_count * market_btc + cash
    net = assets - senior
    return {"market_cap": price * basic, "gross_assets": assets, "net_assets": net,
            "net_per_share": net / shares, "mnav": price * shares / net,
            "spot_hurdle": (price * shares + senior - cash) / btc_count,
            "hurdles": hurdle, "scenarios": scenarios}


def build():
    raw = json.loads(EXTRACT.read_text())
    income = unpack(raw, "income", "income_labels")
    income["2025Q4"] = difference(income["2025"], income["2025YTD"])
    income["TTM"] = {
        key: income["2025Q4"][key] + income["2026YTD"][key] for key in income["2026YTD"]
    }
    for y in ("2025", "2026"):
        for key, amount in income[y + "YTD"].items():
            direct_quarters = sum(income[y + f"Q{q}"][key] for q in (1, 2, 3))
            reported_difference = 1_616 if (y, key) == ("2025", "common_net") else 0
            assert amount - direct_quarters == reported_difference, (y, key)
    for period, row in income.items():
        assert row["revenue"] == sum(row[k] for k in ("license", "subscription", "support", "other_services"))
        if "gross" not in row:
            continue
        row["cost_revenue"] = row["revenue"] - row["gross"]
        row["pre_btc_operating"] = row["gross"] - row["sales"] - row["rd"] - row["ga"]
        assert row["operating"] == row["pre_btc_operating"] + row["btc_gain"], period

    cash = unpack(raw, "cash_cumulative", "cash_labels")
    cash["2025Q4"] = difference(cash["2025"], cash["2025YTD"])
    cash["2026Q2"] = difference(cash["2026H1"], cash["2026Q1"])
    cash["2026Q3"] = difference(cash["2026YTD"], cash["2026H1"])
    for row in cash.values():
        row["cash_capex"] = row["ppe_cash"] + row["ppe_deposit"]
        row["fcf"] = row["cfo"] - row["cash_capex"]
    bridge = raw["cash_bridge_2026_ytd"]
    totals = {role: sum(value for _, value in lines) for role, lines in bridge.items()}
    assert totals["investing"] == -17_228_318 and totals["financing"] == 17_418_053
    assert sum(value for role, value in totals.items() if role != "closing") == totals["closing"]
    valuation_data = valuation()
    for match in valuation_data["hurdles"]:
        years = match["year"] - 2026
        present = (852_500 * match["btc"] + (4.526 - 6.714 - 12.251 - 1.38 * years) * 1e9)
        present *= match["multiple"] / 433.8e6 / 1.12 ** years
        assert abs(present - 64.4) < 1e-10
    return raw, income, cash, valuation_data


def cash_audit(raw, cash):
    rows = {"cfo": "经营现金流 CFO", "cash_capex": "现金资本开支", "fcf": "自由现金流 FCF"}
    audit = {"entity": "Strategy Inc", "unit": "M美元", "latest_annual": 2025, "latest_period": "2026Q3"}
    for name, periods, link in (("annual", YEARS, "2025FY"), ("interim", QUARTERS, "2026Q3")):
        audit[name] = {"table": {"id": f"{name if name == 'annual' else 'quarter'}-cash-flow"},
                       "source": raw["sources"][link] + "；合并现金流量表；累计差分及现金购建预付见底表",
                       "rows": rows, "capex_basis": "cash_paid", "values": {
                           period: {key: cash[period][key] / 1000 for key in rows} for period in periods
                       }}
    original = raw["cash_bridge_2026_ytd"]
    audit["bridge"] = {"table": {"id": "cash-bridge"}, "period": "2026 9M",
                       "cash_scope": "现金、现金等价物和受限现金",
                       "source": raw["sources"]["2026Q3"] + "；合并现金流量表",
                       "required_roles": list(original),
                       "items": [{"role": role, "label": name, "expected": value / 1000}
                                 for role, entries in original.items() for name, value in entries]}
    return audit


if __name__ == "__main__":
    source, earnings, cash_flows, estimates = build()
    result = {"income": earnings, "cash": cash_flows, "valuation": estimates,
              "cash_audit_input": cash_audit(source, cash_flows)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
