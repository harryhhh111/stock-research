"""Render both offline charts into the debt report from the checked snapshot."""

import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / 'data/credit-prices-2026-12-12.json').read_text())
START, END = map(date.fromisoformat, DATA['window'])
WIDTH, HEIGHT = 700, 264
LEFT, RIGHT, TOP, BOTTOM = 56, 678, 18, 222
LABELS = [
    ('2025-12-07', '2025.12'), ('2026-03-01', '2026.03'),
    ('2026-06-01', '06'), ('2026-09-01', '09'), (END.isoformat(), '12'),
]


def plot(ticks, series, description):
    def x(day):
        return LEFT + (date.fromisoformat(day) - START).days / (END - START).days * (RIGHT - LEFT)

    def y(value):
        return BOTTOM - (value - ticks[0]) / (ticks[-1] - ticks[0]) * (BOTTOM - TOP)

    svg = [f'<svg class="credit-curve" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{description}">']
    for tick in ticks:
        level = y(tick)
        svg.append(f'<path class="credit-grid" d="M{LEFT} {level:.1f}H{RIGHT}"/>'
                   f'<text text-anchor="end" x="{LEFT-8}" y="{level+5:.1f}">{tick}</text>')
    for day, label in LABELS:
        position = x(day)
        svg.append(f'<path class="credit-grid" d="M{position:.1f} {TOP}V{BOTTOM}"/>'
                   f'<text text-anchor="middle" x="{position:.1f}" y="250">{label}</text>')
    for observations, style, max_gap in series:
        if max_gap:
            for (first, a), (second, b) in zip(observations, observations[1:]):
                gap = (date.fromisoformat(second) - date.fromisoformat(first)).days
                dash = ' credit-gap' if gap > max_gap else ''
                svg.append(f'<path class="credit-line {style}{dash}" d="M{x(first):.2f} {y(a):.2f}L{x(second):.2f} {y(b):.2f}"/>')
        else:
            for day, value in observations:
                svg.append(f'<circle class="{style}" cx="{x(day):.2f}" cy="{y(value):.2f}" r="4.3"/>')
    svg.append('</svg>')
    return '\n'.join(svg)


old = DATA['bonds']['older']['observations']
new = [row for row in DATA['bonds']['new']['observations'] if row[0] >= '2026-09-30']
cds = DATA['cds_chart']['observations']
quotes = DATA['cds_quotes']
cds_chart = plot(
    [200, 300, 400, 500, 600], [(cds, 'credit-teal', 10), (quotes, 'credit-amber', 0)],
    '五年期 CDS，2025年12月约290基点，2026年11月公司图末端约490，12月5日报道约585。',
)
bond_chart = plot(
    [85, 90, 95, 100, 105], [(old, 'credit-teal', 10), (new, 'credit-amber', 10)],
    f'美元债每100面值价格，2031年债最新 {old[-1][1]:.2f}，2034年债最新 {new[-1][1]:.2f}。',
)
block = f'''<div class="credit-history">
<figure class="risk-chart" id="risk-market-chart">
<h3>过去一年 · 五年期 CDS</h3>
<p class="risk-note">基点 · 大致从 290 升至 585</p>
{cds_chart}
<div class="credit-legend"><span class="credit-key credit-teal">软银简报曲线估读</span><span class="credit-key credit-amber credit-dot">媒体观测</span></div>
<figcaption>图表窗口 {START} 至 {END}。最近核实的 CDS 观察为 2026-12-05。软银简报（Capital IQ）截至 11 月 9 日，按周估读并取整至 5 基点，日期和水平为近似。媒体观测独立标点，11 月 6 日 466、11 月 25 日 501、11 月 26 日 534.6、12 月 5 日约 585 基点，取样时点和数据源有差异。<br><a href="{DATA['cds_chart']['source']}">软银 Finance 37</a> · <a href="https://in.marketscreener.com/news/investors-see-rising-risk-of-softbank-default-as-pressure-grows-on-ai-bets-ce7851d8df80f321">路透</a> · <a href="https://www.japantimes.co.jp/business/2026/12/07/companies/softbank-credit-risk-highest/">日本时报转述彭博</a></figcaption>
</figure>
<figure class="risk-chart" id="risk-usd-history">
<h3>过去一年 · 美元现券价格</h3>
<p class="risk-note">每 100 美元面值的报价 · 两只优先债</p>
{bond_chart}
<div class="credit-legend"><span class="credit-key credit-teal">2031 年债 · 6.875% · {old[-1][1]:.2f}</span><span class="credit-key credit-amber">2034 年债 · 9.75% · {new[-1][1]:.2f}</span></div>
<figcaption>2031 年债（XS3109834112）最早观测为 2025-12-31，至 {old[-1][0]}；2034 年债（US83408KAC36）自 2026-09-30 上市起，至 {new[-1][0]}。虚线连接相隔超过 10 天的观测。行情源价格可能含估值，未取得逐笔成交验证。<br><a href="{DATA['bonds']['older']['source']}">2031 券价格序列</a> · <a href="{DATA['bonds']['new']['source']}">2034 券价格序列</a> · <a href="#risk-bond-market">报价和再融资细节</a></figcaption>
</figure>
</div>'''

report = ROOT.parent / 'reports/debt-structure.html'
html = report.read_text()
html, count = re.subn(r'<!-- credit-history:start -->.*?<!-- credit-history:end -->',
                      lambda _: f'<!-- credit-history:start -->\n{block}\n<!-- credit-history:end -->',
                      html, flags=re.S)
assert count == 1
report.write_text(html)
