"""Render the report chart from checked daily close data using Pillow."""
import csv
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PROJECT = Path(__file__).resolve().parents[1]
DATA = PROJECT / "factcheck" / "data" / "qlys-daily-close-2026-12-08.csv"
OUT = PROJECT / "reports" / "assets" / "qlys-one-year-price.png"


def plot():
    with DATA.open(encoding="utf-8", newline="") as file:
        prices = [(date.fromisoformat(row["date"]), float(row["close_usd"]))
                  for row in csv.DictReader(file)]
    days = [day for day, _ in prices]
    assert len(days) == 252 and days == sorted(set(days))
    assert all(day.weekday() < 5 for day in days)
    first, last = prices[0], prices[-1]
    low = min(prices, key=lambda item: item[1])
    high = max(prices, key=lambda item: item[1])
    assert (first[1], last[1], low[1], high[1]) == (149.76, 251.35, 76.20, 251.35)

    width, height = 1160, 465
    left, right = 96, 1118
    top, bottom = 28, 393
    min_price, max_price = 50, 275
    image = Image.new("RGB", (width, height), "#ffffff")
    canvas = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=33)
    muted, grid, ink = "#475c6b", "#dce5eb", "#09678b"

    def position(day, close):
        x = left + (right - left) * (day - first[0]).days / (last[0] - first[0]).days
        y = bottom - (bottom - top) * (close - min_price) / (max_price - min_price)
        return x, y

    for price in (50, 100, 150, 200, 250):
        _, y = position(first[0], price)
        canvas.line((left, y, right, y), fill=grid, width=2)
        canvas.text((left - 9, y), str(price), font=font, fill=muted, anchor="rm")
    points = [position(day, price) for day, price in prices]
    canvas.polygon([(left, bottom), *points, (right, bottom)], fill="#edf7fb")
    canvas.line(points, fill=ink, width=5, joint="curve")
    canvas.line((left, bottom, right, bottom), fill="#7c909d", width=2)
    ticks = ((first[0], "2025-12", "lt"), (date(2026, 3, 1), "2026-03", "mt"),
             (date(2026, 6, 1), "2026-06", "mt"), (date(2026, 9, 1), "2026-09", "mt"),
             (last[0], "2026-12", "rt"))
    for day, label, anchor in ticks:
        x, _ = position(day, min_price)
        canvas.line((x, bottom, x, bottom + 9), fill=muted, width=2)
        canvas.text((x, bottom + 18), label, font=font, fill=muted, anchor=anchor)

    for point in (first, low, last):
        x, y = position(*point)
        canvas.ellipse((x - 8, y - 8, x + 8, y + 8), fill=ink, outline="white", width=3)
    OUT.parent.mkdir(exist_ok=True)
    image.save(OUT, optimize=True)
    print(f"{len(prices)} observations, {first} → {last}, low {low}, "
          f"price return {last[1] / first[1] - 1:+.2%}")


if __name__ == "__main__":
    plot()
