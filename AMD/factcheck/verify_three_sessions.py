"""Recompute prices and print an HTML table from saved inputs; no report writes."""
import json
from pathlib import Path
d=json.loads((Path(__file__).resolve().parent/'data/2026-11-23-three-session-prices.json').read_text())
print('<table><caption>美国常规收盘价；单位：美元/股。18—20日三个交易日收益以17日收盘为基期。</caption><tr><th>标的</th><th>11/17</th><th>11/20</th><th>三日累计</th><th>11/19单日</th><th>11/20单日</th></tr>')
for k,v in d['prices'].items():
    r=(v[-1]/v[0]-1)*100
    r19=(v[2]/v[1]-1)*100
    r20=(v[3]/v[2]-1)*100
    assert abs((1+(v[1]/v[0]-1))*(1+r19/100)*(1+r20/100)-v[-1]/v[0])<1e-12
    print(f'<tr><th><a href="{d["sources"][k]}">{k}</a></th><td>{v[0]:.2f}</td><td>{v[3]:.2f}</td><td>{r:+.2f}%</td><td>{r19:+.2f}%</td><td>{r20:+.2f}%</td></tr>')
print('</table>')
