"""Recompute Strategy's financing sensitivity and dated cash stress in USD millions."""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "data/2026-12-07-bubble-risk-input.json"
CHECKS = ("2026-12-29", "2027-02-27", "2027-05-28", "2027-09-15", "2027-11-29",
          "2028-03-01", "2028-06-01", "2028-09-15")


def cash_scenario(data, opening, annual_carry, use_puts, extra_cash_use, check_dates=CHECKS):
    snapshot = data["snapshot"]
    payments = data["known_payments_and_option_dates"]
    notes = payments["notes"]
    anchor = date.fromisoformat(data["opening_date"])
    end = date.fromisoformat(data["assumptions"]["end"])
    coupons_per_year = sum(note["principal"] * note["rate"] for note in notes)
    daily_pref_estimate = (annual_carry - coupons_per_year) / 365
    balance = opening
    points = {}
    first_buffer_week = None
    first_shortfall = None
    for day_index in range(1, (end - anchor).days + 1):
        day = anchor + timedelta(days=day_index)
        key = day.isoformat()
        interest = 0
        principal = 0
        for note in notes:
            cutoff = note["put"] if use_puts else note["maturity"]
            if key <= cutoff and key[5:] in note["coupon_days"]:
                interest += note["principal"] * note["rate"] / 2
            if key == cutoff:
                principal += note["principal"]
        # Q4 2026 and June 2027 dates and allocation are proxies for disclosed windows.
        secured = {"2026-12-31": payments["secured_parent_proxy"],
                   "2027-06-30": payments["secured_sep30_principal"] - payments["secured_parent_proxy"]
                   + payments["secured_interest_reserve"]}.get(key, 0)
        extra = extra_cash_use if key == "2027-09-15" else 0
        balance -= daily_pref_estimate + interest + principal + secured + extra
        if balance < annual_carry and first_buffer_week is None:
            first_buffer_week = str(day - timedelta(days=day.weekday()))
        if balance < 0 and first_shortfall is None:
            first_shortfall = key
        if key in check_dates:
            points[key] = round(balance, 3)
    assert points["2027-09-15"] < opening
    return {"opening": opening, "buffer": annual_carry, "dates": points,
            "first_buffer_week_start": first_buffer_week, "first_shortfall": first_shortfall}


def calculate(data):
    s = data["snapshot"]
    m = data["market"]
    a = data["assumptions"]
    capital_claims = s["debt_notional"] + s["preferred_notional"]
    opening = s["reserve"] + s["flexible_cash"]
    btc_assets = s["btc"] * m["btc"] / 1e6
    residual = btc_assets + opening - capital_claims
    nav_per_share = residual / s["diluted_shares_m"]
    financing = data["funding_observation"]
    face_retired = financing["strc_repurchase_shares"] * 100 / 1e6
    scenarios = {
        "base": cash_scenario(data, opening, s["expected_annual_carry"], False, 0),
        "no_refinancing": cash_scenario(data, opening, s["expected_annual_carry"], True, 0),
        "pressure": cash_scenario(data, opening, a["higher_annual_carry"], True, a["additional_cash_use"]),
    }
    stress_sale = {}
    for price in a["stress_btc_prices"]:
        stress_sale[price] = {
            key: round(max(0, -scenarios["no_refinancing"]["dates"][key]) * 1e6 /
                       (price * (1 - a["btc_sale_haircut"])))
            for key in ("2028-03-01", "2028-09-15")
        }
    return {
        "net_reserve_per_share": nav_per_share, "mnav": m["mstr"] / nav_per_share,
        "btc_reserve_value_m": btc_assets, "btc_vs_average_cost_pct": (btc_assets / s["btc_cost"] - 1) * 100,
        "btc_price_zero_residual": (capital_claims - opening) * 1e6 / s["btc"],
        "equity_issuance_1000m_nav_by_net_price": {
            price: (residual + 1000) / (s["diluted_shares_m"] + 1000 / price) for price in (50, 64.4, 80)
        },
        "strc_cash_dividend_yield_pct": {
            "2026-11-27": 1200 / m["strc_start"], "2026-12-04": 1200 / m["strc_end"]
        },
        "strc_adjusted_week_pct": (m["strc_adj_end"] / m["strc_adj_start"] - 1) * 100,
        "hyg_price_week_pct": (m["hyg_end"] / m["hyg_start"] - 1) * 100,
        "strc_face_retired_m": face_retired,
        "strc_face_less_cash_m": face_retired - financing["strc_repurchase_cash"],
        "strc_annual_dividend_saved_m_at_12pct": face_retired * s["strc_rate"],
        "reserve_policy_coverage_months": s["reserve"] / s["expected_annual_carry"] * 12,
        "reserve_plus_cash_coverage_months": opening / s["expected_annual_carry"] * 12,
        "scenarios": scenarios, "estimated_btc_units_to_cover_deficit": stress_sale,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--coverage-input", type=Path)
    args = parser.parse_args()
    data = json.loads(INPUT.read_text())
    if args.coverage_input:
        snapshot = json.loads(args.coverage_input.read_text())
        data["opening_date"] = snapshot["cash_as_of"]
        anchor = date.fromisoformat(snapshot["cash_as_of"])
        rolling_dates = tuple((anchor + timedelta(days=days)).isoformat() for days in (30, 90, 180, 365))
        payment_dates = ("2027-09-15", "2028-03-01", "2028-06-01", "2028-09-15")
        dates = (*rolling_dates, *payment_dates, *snapshot["chart_dates"])
        opening = snapshot["reserve_m"] + snapshot["flexible_cash_m"]
        btc_value = snapshot["btc_count"] * snapshot["btc_price"] / 1e6
        results = {
            "btc_value_m": btc_value,
            "combined_assets_m": btc_value + opening,
            "principal_coverage": (btc_value + opening) / snapshot["debt_principal_m"],
            "flexible_cash_gap_m": data["known_payments_and_option_dates"]["notes"][0]["principal"] - snapshot["flexible_cash_m"],
            "cash_scenario": cash_scenario(data, opening, snapshot["annual_carry_m"], True, 0, dates),
        }
    else:
        results = calculate(data)
    print(json.dumps(results, ensure_ascii=False, indent=2))
