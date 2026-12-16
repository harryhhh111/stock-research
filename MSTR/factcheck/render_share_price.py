"""Render the MSTR home page price chart from archived US regular-session closes."""
import csv
from datetime import date, timedelta
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
BASE = PROJECT / "factcheck/results/2026-12-04-btc-mstr-equity.csv"
EXTENSION = PROJECT / "factcheck/data/mstr-close-2026-12-07-to-12-14.csv"
OUTPUT = PROJECT / "reports/assets/mstr-one-year-close.svg"
FIRST = date(2025, 12, 15)
LAST = date(2026, 12, 14)
HOLIDAYS = set("2025-12-25 2026-01-01 2026-01-19 2026-02-16 2026-04-03 "
               "2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26".split())


def quotes(path, date_column, price_column):
    with path.open(newline="", encoding="utf-8") as stream:
        return [(date.fromisoformat(row[date_column]), float(row[price_column]))
                for row in csv.DictReader(stream)]


def main():
    prices = [item for item in quotes(BASE, "ny_session", "mstr_usd") if item[0] >= FIRST]
    prices.extend(quotes(EXTENSION, "date", "close_usd"))
    calendar_days = [FIRST + timedelta(days=i) for i in range((LAST - FIRST).days + 1)]
    sessions = [day for day in calendar_days if day.weekday() < 5 and day.isoformat() not in HOLIDAYS]
    assert [day for day, _ in prices] == sessions
    assert all(0 < price <= 200 for _, price in prices)

    def x(day):
        return 61 + 754 * (day - FIRST).days / (LAST - FIRST).days

    def y(price):
        return 252 - 220 * price / 200

    points = " ".join(f"{x(day):.1f},{y(price):.1f}" for day, price in prices)
    grid = []
    for price in (0, 50, 100, 150, 200):
        ordinate = y(price)
        grid.append(f'<path d="M61 {ordinate:g}H815" stroke="#ccdbe3"/>'
                    f'<text x="53" y="{ordinate+7:g}" text-anchor="end">{price}</text>')
    for day, label in ((FIRST, "2025-12"), (date(2026, 6, 15), "2026-06"), (LAST, "2026-12")):
        grid.append(f'<text x="{x(day):.1f}" y="285" text-anchor="middle">{label}</text>')
    chart = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 296" role="img" aria-labelledby="title">
<title id="title">MSTR regular-session daily close, USD, {FIRST} to {LAST}</title>
<rect width="880" height="296" fill="#f7fafc"/>
<g font-family="system-ui,sans-serif" font-size="23" fill="#374f5f">
<text x="61" y="24">USD</text>
{"".join(grid)}
<polyline points="{points}" fill="none" stroke="#085e81" stroke-width="4" stroke-linejoin="round"/>
<circle cx="{x(LAST):.1f}" cy="{y(prices[-1][1]):.1f}" r="6" fill="#085e81"/>
</g>
</svg>
'''
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(chart, encoding="utf-8")
    print(f"{len(prices)} sessions: {FIRST} {prices[0][1]:.2f} to "
          f"{LAST} {prices[-1][1]:.2f}; {prices[-1][1] / prices[0][1] - 1:+.2%}")


if __name__ == "__main__":
    main()
