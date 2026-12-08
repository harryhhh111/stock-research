"""Rebuild the quarterly ASP and monthly MU price curves from checked inputs.

Requires NumPy and Matplotlib. Use --monthly with the Nasdaq daily JSON
to regenerate the monthly snapshot. The last partial month is shown separately.
"""
import argparse
import csv
from datetime import date, datetime
import json
from pathlib import Path
import sys

import numpy as np

from backtest_memory_cycle import asp_value, load_quarters

ROOT = Path(__file__).parent
MONTHLY = ROOT / "data" / "micron_cycle_stock_monthly.csv"
IMAGE = ROOT.parent / "reports" / "assets" / "memory-cycle-curves.png"


def monthly_snapshot(path):
    rows = json.loads(path.read_text())["data"]["tradesTable"]["rows"]
    closes = sorted(
        (datetime.strptime(row["date"], "%m/%d/%Y").date().isoformat(),
         row["close"].strip("$").replace(",", ""))
        for row in rows
    )
    by_month = {day[:7]: (day, price) for day, price in closes}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("month", "date", "close_usd", "status"))
    for month, (day, price) in by_month.items():
        writer.writerow((month, day, price, "partial" if month == "2026-11" else "complete"))


def asp_series(rows, product, nand_q2=30, bound="mid"):
    start = 0 if product == "dram" else 2
    series = [(rows[start]["released"], rows[start]["quarter"], 100.0)]
    level = 100.0
    for row in rows[start + 1:]:
        change = asp_value(row, product, bound)
        if product == "nand" and row["quarter"] == "2024Q2":
            change = nand_q2
        assert change is not None
        level *= 1 + change / 100
        series.append((row["released"], row["quarter"], level))
    return series


def numeric_days(series):
    return np.array([date.fromisoformat(row[0]).toordinal() for row in series], dtype=float)


def local_linear_fit(series, width):
    times = numeric_days(series)
    levels = np.log([row[2] for row in series])
    output = []
    slopes = []
    for day in times:
        distances = abs(times - day)
        indices = np.argsort(distances, kind="stable")[:width]
        offsets = times[indices] - day
        bandwidth = abs(offsets).max()
        weights = np.sqrt((1 - (abs(offsets) / bandwidth) ** 3) ** 3)
        design = np.column_stack([np.ones(len(indices)), offsets])
        intercept, slope = np.linalg.lstsq(
            design * weights[:, None], levels[indices] * weights, rcond=None
        )[0]
        output.append(np.exp(intercept))
        slopes.append(slope)
    return np.array(output), np.array(slopes)


def summary(series, widths):
    result = {}
    for width in widths:
        fit, slopes = local_linear_fit(series, width)
        extrema = []
        for i, (left, right) in enumerate(zip(np.diff(fit), np.diff(fit)[1:]), 1):
            if left * right < 0:
                extrema.append((series[i][1], "peak" if left > 0 else "trough"))
        result[width] = {
            "end": series[-1][0],
            "last_observation": round(float(series[-1][2]), 2),
            "last_fit": round(float(fit[-1]), 2),
            "endpoint_slope_pct_per_90_days": round(float(100 * np.expm1(90 * slopes[-1])), 2),
            "historical_extrema": extrema,
        }
    return result


def first_negative_endpoint(series, width, after, through):
    for i, (_, label, _) in enumerate(series):
        if i + 1 >= width and after < label <= through:
            _, slopes = local_linear_fit(series[:i + 1], width)
            if slopes[-1] < 0:
                return label
    return None


def draw(panels, partial_stock):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    from matplotlib import font_manager, pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

    font_path = Path("/System/Library/Fonts/STHeiti Medium.ttc")
    if font_path.exists():
        font_manager.fontManager.addfont(str(font_path))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font_path).get_name()
    else:
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["font.size"] = 11
    ink, muted, faint = "#13283a", "#465d6c", "#d9e4ed"
    fig, axes = plt.subplots(3, 1, figsize=(11.5, 9.6), sharex=True, facecolor="#ffffff")
    fig.subplots_adjust(left=0.095, right=0.97, top=0.807, bottom=0.125, hspace=0.52)
    fig.text(0.095, 0.962, "美光的价格周期，2016–2026", fontsize=25, color=ink)
    fig.text(0.095, 0.924, "历史点位与局部回归拟合线  /  纵轴使用对数刻度", fontsize=12, color=muted)
    fig.legend(
        handles=[
            Line2D([0], [0], color="#8299aa", marker="o", markersize=4, linewidth=1, label="历史点位"),
            Line2D([0], [0], color="#17685f", linewidth=2.8, label="拟合线"),
            Line2D([0], [0], color="#a64d14", marker="D", markersize=6, markerfacecolor="white",
                   linewidth=0, label="11 月 25 日股价"),
        ],
        loc="upper left", bbox_to_anchor=(0.09, 0.899), ncol=3, frameon=False,
    )
    for ax, (series, width, color, title, ticks, landmarks) in zip(axes, panels):
        x = [date.fromisoformat(row[0]) for row in series]
        y = [row[2] for row in series]
        fit, _ = local_linear_fit(series, width)
        ax.set_yscale("log")
        ax.set_title(title, loc="left", fontsize=14, color=ink, pad=9)
        ax.plot(x, y, color="#8299aa", linewidth=1.05, marker="o", markersize=2.8)
        ax.plot(x, fit, color=color, linewidth=2.7)
        ax.yaxis.set_major_locator(FixedLocator(ticks))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}"))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.tick_params(axis="y", labelcolor=muted, length=0)
        ax.tick_params(axis="x", labelcolor=muted, length=0)
        ax.grid(axis="y", color=faint, linewidth=0.8)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for label, caption, delta in landmarks:
            i = next(i for i, row in enumerate(series) if row[1] == label)
            ax.scatter(x[i], fit[i], s=31, color=color, zorder=4)
            ax.annotate(caption, (x[i], fit[i]), xytext=delta, textcoords="offset points",
                        color=ink, ha="center", fontsize=10)
    last_day, last_price = partial_stock
    axes[-1].scatter(date.fromisoformat(last_day), last_price, marker="D", s=42,
                     facecolors="white", edgecolors="#a64d14", linewidth=1.6, zorder=5)
    axes[-1].annotate(f"${last_price:,.2f}", (date.fromisoformat(last_day), last_price), xytext=(2, -18),
                      textcoords="offset points", ha="center", color="#a64d14", fontsize=10)
    axes[-1].xaxis.set_major_locator(FixedLocator(mdates.date2num([date(y, 1, 1) for y in range(2017, 2027)])))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[-1].set_xlim(date(2016, 10, 1), date(2027, 3, 1))
    fig.text(0.095, 0.071, "ASP 点位按财报发布日放置，披露区间采用中点；NAND FY2024 Q2 用披露下限 +30% 接续。", fontsize=10, color=muted)
    fig.text(0.095, 0.043, "股价为 Nasdaq 月末收盘，不含股息；11 月 25 日为月中快照，未纳入拟合。", fontsize=10, color=muted)
    IMAGE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMAGE, dpi=170, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--monthly", type=Path)
    parser.add_argument("--summarize", action="store_true")
    args = parser.parse_args()
    if args.monthly:
        monthly_snapshot(args.monthly)
        return
    quarters = load_quarters()
    dram = asp_series(quarters, "dram")
    nand = asp_series(quarters, "nand")
    with MONTHLY.open(newline="") as source:
        monthly = list(csv.DictReader(source))
    stock = [(r["date"], r["month"], float(r["close_usd"])) for r in monthly if r["status"] == "complete"]
    partial = (monthly[-1]["date"], float(monthly[-1]["close_usd"]))
    if args.summarize:
        print(json.dumps({
            "dram": summary(dram, (5, 7, 9)),
            "nand": summary(nand, (5, 7, 9)),
            "stock": summary(stock, (5, 7, 9, 21)),
            "asp_bound_sensitivity_7q": {
                product: {
                    bound: summary(asp_series(quarters, product, nand_q2=assumption, bound=bound), (7,))[7]
                    for bound, assumption in (("low", 30), ("high", 50))
                }
                for product in ("dram", "nand")
            },
            "selected_historical_dram_endpoint_replay": {
                peak: {
                    width: first_negative_endpoint(dram, width, peak, through)
                    for width in (5, 7, 9)
                }
                for peak, through in (("2018Q4", "2019Q4"), ("2021Q4", "2022Q4"))
            },
            "stock_including_partial": summary(stock + [(partial[0], "2026-11", partial[1])], (5, 7, 9, 21)),
        }, indent=2))
        return
    draw([
        (dram, 7, "#17685f", "DRAM 综合售价指数  ·  FY2017 Q1 = 100",
         [50, 100, 200, 400], [
             ("2018Q4", "FY18 高位", (0, 11)), ("2021Q4", "FY21 高位", (0, 11)),
             ("2023Q4", "FY23 低位", (0, -19)), ("2026Q4", "最新财季", (-34, 10)),
         ]),
        (nand, 7, "#7548a1", "NAND 综合售价指数  ·  FY2017 Q3 = 100",
         [20, 40, 80, 160], [("2023Q4", "FY23 低位", (0, -19)), ("2026Q4", "最新财季", (-34, 10))]),
        (stock, 7, "#225aa4", "美光股价 MU  ·  美元／股",
         [20, 50, 100, 200, 500, 1000], [
             ("2022-10", "2022 低位", (0, -18)), ("2026-07", "2026 夏季高位", (-57, 8)),
         ]),
    ], partial)


if __name__ == "__main__":
    main()
