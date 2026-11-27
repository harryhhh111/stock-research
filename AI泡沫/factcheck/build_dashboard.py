"""Render the overview from the published data snapshot and check its references."""

import argparse
from decimal import Decimal
from html import escape
import json
from pathlib import Path
import os
from urllib.parse import quote, urlsplit


PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent
REPORT = PROJECT / "reports/ai-bubble.html"
SNAPSHOT = PROJECT / "reports/assets/dashboard.json"
INDEX = ROOT / "研究流程/index/html-index.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    require(isinstance(value, str), "Decimal values must be strings")
    result = Decimal(value)
    require(result.is_finite() and result >= 0, f"Invalid amount: {value}")
    return result


def render_issuer(issuer, reports):
    sources = issuer["sources"]
    for source in sources.values():
        url = urlsplit(source["url"])
        require(url.scheme == "https" and url.hostname and not url.username,
                f"Invalid source URL: {source['url']}")

    scenario = issuer["liquidity_scenario"]
    observations = issuer["cds_observations"]
    sourced = [*issuer["metrics"], *observations, *scenario["known_outflows"],
               scenario, *issuer["watch_items"]]
    for item in sourced:
        require(set(item["source_ids"]) <= sources.keys(), "Unknown source reference")
    for metric in issuer["metrics"]:
        if metric["status"] == "unknown":
            require(metric["value"] is None, "Unknown metrics must be null")
        else:
            number(metric["value"])

    report = ROOT / reports[issuer["report_id"]]["entry_path"]
    anchor = issuer["report_anchor"]
    require(f'id="{anchor}"' in report.read_text(), "Issuer report anchor missing")
    report_url = quote(os.path.relpath(report, REPORT.parent)) + "#" + quote(anchor)
    sec = issuer["security"]
    name = escape(issuer["name"])
    watch = "".join(
        f'<li><strong>{escape(item["label"])}</strong> {escape(item["detail"])}</li>'
        for item in issuer["watch_items"]
    )
    links = " · ".join(
        f'<a href="{escape(source["url"], quote=True)}">{escape(source["label"])}</a>'
        for source in sources.values()
    )

    if observations:
        bars = []
        ceiling = max(number(row["value_bps"]) for row in observations)
        quote_types = {"intraday_high": "盘中高点", "reported_quote": "报道报价"}
        for row in observations:
            value = number(row["value_bps"])
            width = value / ceiling * 100 if ceiling else 0
            bars.append(
                f'<div class="entry"><span>{escape(row["as_of"])} · {quote_types[row["quote_type"]]}</span>'
                f'<strong>{value} 基点</strong></div><div class="track" aria-hidden="true">'
                f'<span style="width:{width:.2f}%"></span></div>'
            )
        market = "".join(bars)
    else:
        market = "<p>暂无可比较的市场报价。</p>"

    opening = number(scenario["opening_headroom"])
    spent = sum(number(item["value"]) for item in scenario["known_outflows"])
    remaining = opening - spent
    with_credit = remaining + number(scenario["conditional_undrawn_credit"])
    unit_labels = {"JPY_trillion": "万亿日元", "USD_billion": "十亿美元"}
    unit = unit_labels[scenario["unit"]]
    return f'''
<section class="issuer">
  <div class="issuer-title">
    <div><p class="meta">{escape(sec["mic"])}:{escape(sec["symbol"])}</p><h2>{name}</h2></div>
    <a href="{report_url}">打开{name}完整风险看板 →</a>
  </div>
  <div class="grid">
    <section class="panel">
      <p class="status">{escape(issuer["market_signal"]["label"])}</p>
      <h3>市场更担心了吗？</h3>
      {market}
      <p class="meta">{name}五年期 CDS · 报价截止 {escape(issuer["market_as_of"])}</p>
    </section>
    <section class="panel">
      <p class="status unknown">{escape(issuer["liquidity_signal"]["label"])}</p>
      <h3>扣除已知支出后的资金余量</h3>
      <div class="entry"><span>按已披露期末头寸</span><strong>{remaining:.4f} {unit}</strong></div>
      <div class="entry"><span>若授信仍可全数动用</span><strong>{with_credit:.4f} {unit}</strong></div>
      <p class="meta">{escape(scenario["coverage_note"])}</p>
      <p class="meta">财务快照 {escape(issuer["financial_as_of"])}</p>
    </section>
  </div>
  <h3>需要确认的下一步</h3>
  <ul>{watch}</ul>
  <details><summary>来源与口径</summary><p>{links}</p></details>
</section>'''


def render_overview(overview):
    sources = overview["sources"]
    for source in sources.values():
        url = urlsplit(source["url"])
        require(url.scheme == "https" and url.hostname and not url.username,
                f"Invalid source URL: {source['url']}")
    for item in [*overview["observations"], *overview["risk_chain"]]:
        require(set(item["source_ids"]) <= sources.keys(), "Unknown overview source reference")
    observations = "".join(
        f'<section class="panel"><h3>{escape(item["title"])}</h3><p>{escape(item["detail"])}</p></section>'
        for item in overview["observations"]
    )
    chain = "".join(
        f'<li><strong>{escape(item["title"])}</strong><p>{escape(item["detail"])}</p></li>'
        for item in overview["risk_chain"]
    )
    limitations = "".join(f'<li>{escape(item)}</li>' for item in overview["limitations"])
    links = " · ".join(
        f'<a href="{escape(source["url"], quote=True)}">{escape(source["label"])}</a>'
        for source in sources.values()
    )
    return f'''
<header><h1>AI 泡沫</h1><p>{escape(overview["headline"])}</p><p>{escape(overview["summary"])}</p></header>
<section class="issuer"><h2>主题级关键观察</h2><div class="grid">{observations}</div></section>
<section class="issuer"><h2>风险传导链</h2><ol>{chain}</ol></section>
<details><summary>研究口径、来源与局限</summary><p>{escape(overview["methodology"])}</p><ul>{limitations}</ul><p>{links}</p></details>
'''


def build():
    data = json.loads(SNAPSHOT.read_text())
    require(data["schema_version"] == 2 and data["topic_id"] == "topic:ai-bubble",
            "Unsupported dashboard identity or schema")
    issuers = data["issuers"]
    ids = {issuer["issuer_id"] for issuer in issuers}
    require(len(ids) == len(issuers), "Duplicate issuer ID")
    index = json.loads(INDEX.read_text())
    reports = {row["report_id"]: row for row in index["reports"]}
    cards = "".join(render_issuer(issuer, reports) for issuer in issuers)
    overview = render_overview(data["overview"])
    date = escape(data["snapshot_id"])
    count = len(issuers)
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI 泡沫｜信用风险跟踪</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;color:#172e34;background:#f3f6f4;font:16px/1.65 system-ui,sans-serif}}
main{{max-width:1050px;margin:auto;padding:clamp(14px,4vw,42px)}}
header{{padding:clamp(20px,4vw,36px);background:#173339;color:#f5faf8;border-radius:14px}}
header h1{{font-size:clamp(36px,6vw,64px);line-height:1.15;margin:0}}
header p{{margin:8px 0 0;color:#e0ebe8}}
.issuer{{margin:28px 0}}.issuer-title,.entry{{display:flex;justify-content:space-between;gap:8px 14px;flex-wrap:wrap;align-items:baseline}}
.issuer-title h2,.issuer-title p{{margin:0}}.issuer-title h2{{font-size:30px}}
.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:12px}}
.panel{{padding:16px;background:white;border:1px solid #bfccc6;border-radius:10px}}
.panel h3{{margin:3px 0 8px}}.status{{margin:0;color:#79511b;font-weight:700}}.unknown{{color:#45605f}}
.entry{{margin-top:8px}}.entry strong{{font-variant-numeric:tabular-nums}}.track{{background:#e9f1ed;height:9px;margin-top:4px}}
.track span{{display:block;height:100%;background:#337962}}.meta{{font-size:.88em;color:#476269}}
a,summary{{color:#176154}}summary{{cursor:pointer;font-weight:650}}a:focus-visible,summary:focus-visible{{outline:2px solid #985f19;outline-offset:3px}}
code{{overflow-wrap:anywhere}}@media(max-width:640px){{.grid{{grid-template-columns:1fr}}}}
</style></head><body><main>
{overview}
<p class="meta">当前覆盖 {count} 家发行人 · 研究快照 {date} · 行业结论待更多证据</p>
{cards}
<details><summary>数据接入说明</summary>
<p>HTML 报告索引标识为 <code>ai-bubble-overview</code>。从同一个获准的仓库快照读取 HTML 索引及登记资产。<a href="assets/dashboard.json" type="application/json">读取 JSON 快照</a></p>
<p><code>schema_version</code> 控制契约版本，<code>overview</code> 提供主题级判断、观察、风险链、来源和局限。公司按 <code>issuer_id</code> 匹配，模块摘要由 <code>summary</code> 提供，完整报告以 <code>report_id</code> 和 <code>report_anchor</code> 从 HTML 索引定位。<code>source_ids</code> 引用所属主题或发行人的 <code>sources</code>。金额使用带单位的十进制字符串，未知写 <code>null</code>。市场日及财务日分别显示。</p>
<p>试算公式为期初头寸减已知支出，再按情景加入未提款授信。新增净支出从已算余量扣减。数据文件和页面同批更新，使用本项目的 <code>factcheck/build_dashboard.py</code> 复建并校验。</p>
</details>
<p class="meta">核验范围为主题入口、软银来源、金额复算与跨页链接。完整偿付时间表及实际违约概率仍待验证。报告已登记至 HTML 索引，HTML 尚未接入旧 Markdown 章节提取。</p>
</main></body></html>
'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check generated HTML without writing")
    args = parser.parse_args()
    content = build()
    if args.check:
        require(REPORT.read_text() == content, "Dashboard HTML is out of date")
        print("Dashboard matches snapshot")
    else:
        REPORT.write_text(content)
