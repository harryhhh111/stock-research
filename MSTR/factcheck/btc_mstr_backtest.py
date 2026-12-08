"""Reproduce the BTC spot / MSTR short backtest from local Massive snapshots."""
import csv
import datetime as dt
import gzip
import hashlib
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parents[1] / "量化研究工具"))
from pair_lib import ANN_STOCK, relative_metrics, standing_pair_dollar

DATA = BASE / "data"
OUTPUT = BASE / "results"
START = dt.date(2025, 12, 4)
END = dt.date(2026, 12, 4)
WARMUP = dt.date(2025, 9, 2)
BTC_DATA = BASE / "cache" / "market-data" / "massive" / str(END)
EASTERN = ZoneInfo("America/New_York")
HOUR_MS = 3_600_000
BETA_WINDOW = 60
BTC_FEE = 0.001
MSTR_FEE = 0.0002
HALF_DAYS = {
    dt.date.fromisoformat(day) for day in ("2025-11-28", "2025-12-24", "2026-11-27")
}
HOLIDAYS = {
    dt.date.fromisoformat(day)
    for day in (
        "2025-11-27", "2025-12-25", "2026-01-01", "2026-01-19",
        "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
        "2026-07-03", "2026-09-07", "2026-11-26",
    )
}


def read_snapshot(path):
    with gzip.open(path, "rt") as source:
        document = json.load(source)
    if document["status"] not in {"OK", "DELAYED"} or "next_url" in document:
        raise ValueError(f"Incomplete snapshot: {path.name}")
    return document.get("results", [])


def load_prices():
    for kind in ("dividends", "splits"):
        if read_snapshot(DATA / f"{END}-mstr-{kind}.json.gz"):
            raise ValueError("Update corporate action handling for this sample")

    stock = read_snapshot(DATA / f"{END}-mstr-1d.json.gz")
    dates = [dt.datetime.fromtimestamp(bar["t"] / 1000, EASTERN).date() for bar in stock]
    calendar_days = (WARMUP + dt.timedelta(days=i) for i in range((END - WARMUP).days + 1))
    expected = [day for day in calendar_days if day.weekday() < 5 and day not in HOLIDAYS]
    if dates != expected:
        raise ValueError(f"Trading calendar mismatch: {sorted(set(dates) ^ set(expected))}")

    crypto = {}
    for path in sorted(BTC_DATA.glob("btcusd-1h-*.json.gz")):
        for bar in read_snapshot(path):
            if bar["t"] in crypto:
                raise ValueError(f"Duplicate BTC candle: {bar['t']}")
            crypto[bar["t"]] = bar["c"]
    first_hour = int(dt.datetime.combine(WARMUP, dt.time(), dt.timezone.utc).timestamp() * 1000)
    next_day = int(dt.datetime.combine(END + dt.timedelta(days=1), dt.time(), dt.timezone.utc)
                   .timestamp() * 1000)
    if sorted(crypto) != list(range(first_hour, next_day, HOUR_MS)):
        raise ValueError("BTC hourly coverage is incomplete")
    timestamp = np.array([
        int(dt.datetime.combine(day, dt.time(13 if day in HALF_DAYS else 16), EASTERN)
            .timestamp() * 1000)
        for day in dates
    ])
    prices = np.array([
        [crypto[close - HOUR_MS], bar["c"]]
        for close, bar in zip(timestamp, stock)
    ])
    if not (np.all(np.isfinite(prices)) and np.all(prices > 0)):
        raise ValueError("Invalid closing price")
    return dates, timestamp, prices


def beta_targets(prices, first):
    returns = prices[1:] / prices[:-1] - 1
    beta = []
    for i in range(first, len(prices)):
        sample = returns[i - BETA_WINDOW:i]
        if len(sample) != BETA_WINDOW:
            raise ValueError("Insufficient data for rolling beta")
        beta.append(relative_metrics(sample[:, 1], sample[:, 0], ANN_STOCK)["beta"])
    if not np.all(np.array(beta) > 0):
        raise ValueError("Nonpositive beta requires an explicit position policy")
    return np.asarray(beta)


def simulate(prices, days, ratios, threshold, borrow_rate, legs=(1, 1), costs=True):
    """Set exposure per $1 initial equity and preserve current gross on a rebalance."""
    long_share = ratios / (1 + ratios)
    if legs == (1, 1):
        notionals = np.array([long_share[0], 1 - long_share[0]]) * 2
    else:
        notionals = np.array(legs, dtype=float)
    fee_rates = np.array([BTC_FEE, MSTR_FEE]) if costs else np.zeros(2)
    signed = np.array([1, -1])
    leg_pnl = np.zeros(2)
    fee = notionals @ fee_rates
    borrow = 0.0
    count = 0
    equity = [float(1 - fee)]
    net_exposure = [notionals.copy()]
    returns = prices[1:] / prices[:-1] - 1

    for i, returns_i in enumerate(returns, 1):
        days_elapsed = (days[i] - days[i - 1]).days
        borrow += borrow_rate * days_elapsed / 365 * notionals[1]
        changes = notionals * returns_i
        leg_pnl += changes * signed
        notionals += changes
        if i == len(days) - 1:
            fee += notionals @ fee_rates
            notionals[:] = 0
        elif legs == (1, 1):
            gross = notionals.sum()
            target = gross * np.array([long_share[i], 1 - long_share[i]])
            turnover = np.abs(target - notionals)
            if turnover.sum() / (gross / 2) > threshold:
                fee += turnover @ fee_rates
                notionals = target
                count += 1
        equity.append(float(1 + leg_pnl.sum() - fee - borrow))
        net_exposure.append(notionals.copy())

    return np.array(equity), leg_pnl, float(fee), float(borrow), count, np.array(net_exposure)


def summarize(path, days, btc_returns):
    equity, leg_pnl, fee, borrow, count, exposures = path
    if min(equity) <= 0:
        raise ValueError("Portfolio equity exhausted, cannot report continuous percentage returns")
    peaks = np.maximum.accumulate(np.r_[1.0, equity])[1:]
    drawdowns = equity / peaks - 1
    trough = int(np.argmin(drawdowns))
    peak = int(np.argmax(equity[:trough + 1])) if peaks[trough] > 1 else 0
    returns = equity[1:] / equity[:-1] - 1
    beta = relative_metrics(returns, btc_returns, ANN_STOCK)["beta"]
    gross = exposures[:-1].sum(axis=1) / equity[:-1]
    return {
        "return_pct": (equity[-1] - 1) * 100,
        "max_drawdown_pct": drawdowns[trough] * 100,
        "drawdown_peak": str(days[peak]),
        "drawdown_trough": str(days[trough]),
        "vol_pct": returns.std(ddof=1) * ANN_STOCK * 100,
        "sharpe_zero_rf": returns.mean() / returns.std(ddof=1) * ANN_STOCK,
        "btc_beta": beta,
        "btc_pnl_pct_initial_equity": leg_pnl[0] * 100,
        "mstr_pnl_pct_initial_equity": leg_pnl[1] * 100,
        "execution_cost_pct_initial_equity": fee * 100,
        "borrow_cost_pct_initial_equity": borrow * 100,
        "rebalances": count,
        "max_gross_leverage_at_close": float(gross.max()),
    }


def main():
    days_all, timestamps, prices_all = load_prices()
    first = days_all.index(START)
    beta = beta_targets(prices_all, first)
    days = days_all[first:]
    prices = prices_all[first:]
    equal = np.ones(len(days))
    market_returns = prices[1:] / prices[:-1] - 1
    r_btc, r_mstr = market_returns.T

    # The shared engine uses a single execution fee and end-of-day borrow notionals.
    # Cross-check equal-notional price P&L with both costs zero.
    for threshold in (0.0, 0.05, 0.10, float("inf")):
        logs = np.log1p(market_returns)
        shared = standing_pair_dollar(
            timestamps[first + 1:], logs[:, 0], logs[:, 1],
            np.arange(len(logs)), tau=threshold, fee_side=0, borrow_ann=0,
        )
        local = simulate(prices, days, equal, threshold, 0, costs=False)
        np.testing.assert_allclose(shared["equity"], local[0], rtol=0, atol=1e-12)

    paths = {}
    results = {}
    for borrow in (0.0, 0.0041, 0.03, 0.05, 0.10):
        for name, ratio, threshold, legs in (
            ("equal_daily", equal, 0.0, (1, 1)),
            ("equal_5pct", equal, 0.05, (1, 1)),
            ("equal_10pct", equal, 0.10, (1, 1)),
            ("equal_hold", equal, float("inf"), (1, 1)),
            ("beta_60_daily", beta, 0.0, (1, 1)),
            ("short_mstr_hold", equal, float("inf"), (0, 1)),
            ("long_btc_hold", equal, float("inf"), (1, 0)),
        ):
            key = f"{name}_borrow_{borrow * 100:g}%"
            path = simulate(prices, days, ratio, threshold, borrow, legs)
            paths[key] = path[0]
            results[key] = summarize(path, days, r_btc)

    # Fixed-quantity controls have a closed-form terminal gross leg P&L.
    hold = results["equal_hold_borrow_0%"]
    np.testing.assert_allclose(
        [hold["btc_pnl_pct_initial_equity"], hold["mstr_pnl_pct_initial_equity"]],
        (prices[-1] / prices[0] - 1) * np.array([100, -100]), rtol=0, atol=1e-12,
    )
    snapshot_files = sorted(DATA.glob("*.json.gz")) + sorted(BTC_DATA.glob("*.json.gz"))
    data = {
        "start_et": str(START), "end_et": str(END), "closing_marks": len(days),
        "return_intervals": len(days) - 1, "warmup_start_et": str(WARMUP),
        "price_source": "Massive MSTR 1d and X:BTCUSD 1h aggregates",
        "source_sha256": {
            str(path.relative_to(BASE)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in snapshot_files
        },
        "first_close_btc_mstr": prices[0].tolist(),
        "last_close_btc_mstr": prices[-1].tolist(),
        "underlying_returns_pct_btc_mstr": ((prices[-1] / prices[0] - 1) * 100).tolist(),
        "mstr_btc_return_corr": float(np.corrcoef(r_mstr, r_btc)[0, 1]),
        "mstr_btc_sample_beta": relative_metrics(r_mstr, r_btc, ANN_STOCK)["beta"],
        "rolling_beta_min_median_max": [
            float(f(beta[:-1])) for f in (np.min, np.median, np.max)
        ],
        "borrow_rate_assumptions_pct": [0, 0.41, 3, 5, 10],
        "borrow_rate_reference": "ChartExchange IBKR 2026-12-04, point-in-time only",
        "execution_fee_btc_bps": BTC_FEE * 10000,
        "execution_fee_mstr_bps": MSTR_FEE * 10000,
        "initial_equity": 1,
        "initial_pair_gross_exposure": 2,
        "integrity_checks": {
            "corporate_actions": "Source returned no splits or dividends for MSTR",
            "session_calendar": "All expected sessions, including three early closes with warmup",
            "btc_hourly_coverage": "Complete hourly series with no duplicated bars",
            "shared_engine": "Four equal-notional cost-free equity paths matched to 1e-12",
            "fixed_quantities": "Terminal gross leg P&L matched the price-ratio identities",
        },
        "scenarios": results,
    }
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / f"{END}-btc-mstr.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    with (OUTPUT / f"{END}-btc-mstr-equity.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["ny_session", "close_utc", "btc_usd", "mstr_usd", "rolling_beta", *paths])
        for i, day in enumerate(days):
            close = dt.datetime.fromtimestamp(timestamps[first + i] / 1000, dt.timezone.utc)
            writer.writerow([day, close.isoformat(), *prices[i], beta[i], *(v[i] for v in paths.values())])
    print(json.dumps(data, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
