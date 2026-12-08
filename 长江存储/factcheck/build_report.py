"""Rebuild the offline HTML from the filing transcription and research notes."""
import json
from html import escape
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
CHECK = PROJECT / "factcheck"
DATA = json.loads((CHECK / "data/2026-08-21-filing.json").read_text())
ROWS, BRIDGE = DATA["rows"], DATA["bridge"]
PDF, AUDIT = (DATA["sources"][key] for key in ("prospectus", "audit"))
SSE = "https://star.sse.com.cn/listing/renewal/ipo/index_listing_detail.shtml?auditId=2251"
CP = "https://counterpointresearch.com/en/insights/ymtc-holds-no-3-in-nand-bit-shipments-up-around-50-percent-yoy-revenue-ranks-fifth"
CP_ALL = "https://counterpointresearch.com/en/insights/nand-revenue-jumps-23-percent-to-a-record-on-just-6-percent-bit-growth-samsung-leads"
TF = "https://www.trendforce.com/presscenter/news/20261119-13314.html"
WAFER = "https://www.trendforce.com/research/download/RP261130ZI"
REUTERS = "https://www.marketscreener.com/news/chipmaker-ymtc-s-ipo-on-hold-as-china-tightens-share-sale-approvals-sources-say-ce785fdcd88af721"
CAPACITY_APR = "https://www.investing.com/news/stock-market-news/exclusivechinese-chipmaker-ymtc-plans-new-factories-amid-heightened-us-sino-trade-tensions-sources-say-4611690"
CAPACITY_NOV = "https://www.investing.com/news/stock-market-news/exclusivechinas-top-flash-memory-chipmaker-targets-more-homegrown-tools-for-new-factory-sources-say-5006408"
NAND = "../../行业研究/NAND/reports/nand.html"
CYCLE = "../../行业研究/NAND/reports/cycle.html"
MODULES = [
    ("industry-position", "行业与竞争", "行业走到哪了？", "全球 NAND 出货第三，收入第五。"),
    ("business-model", "业务模式与客户", "谁付钱，售出什么？", "芯片和嵌入式是主体，企业盘兑现待查。"),
    ("revenue-profit", "营收与盈利质量", "盈利跳升来自哪里？", "一季度涨价的作用远大于同期单位成本改善。"),
    ("cash-capital", "现金、融资与资本配置", "旺季现金能否支持持续投入？", "2025 年自由现金流仍为负，2026 Q1 大幅转正。"),
    ("governance", "主体沿革与治理", "谁控制公司，报表边界怎样变？", "武汉新芯已交割出表，剩余股权采用权益法。"),
    ("valuation", "估值与反证", "发行前有哪些可复算的条件？", "发行价空白，先检验中周期盈利和回报门槛。"),
]
CSS = """
:root{color-scheme:light;--ink:#182b2a;--muted:#46615b;--line:#d5e2db;--accent:#06644e;--paper:#fff;--soft:#edf5ef}
*{box-sizing:border-box}body{margin:0;background:#f4f7f3;color:var(--ink);font:16px/1.75 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
main{max-width:1010px;margin:auto;padding:30px 28px 60px}header{border-bottom:2px solid var(--accent);padding-bottom:19px;margin-bottom:24px}
h1{font-size:clamp(1.85rem,5vw,3.2rem);letter-spacing:-.045em;line-height:1.15;margin:12px 0}h2{font-size:1.35rem;line-height:1.35;margin:34px 0 10px}
p{margin:10px 0 15px}a{color:var(--accent);text-underline-offset:.18em}a:focus-visible,.scroll:focus-visible{outline:3px solid #cd762b;outline-offset:3px}
.meta,figcaption,.source{color:var(--muted);font-size:.89rem}.lede{font-size:1.14rem;background:var(--soft);border-left:4px solid var(--accent);padding:13px 15px}
.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.card{display:block;padding:15px 17px;background:var(--paper);border:1px solid var(--line);border-radius:12px;text-decoration:none;color:var(--ink)}.card strong,.card span{display:block}.card strong{color:var(--accent)}.card:hover{border-color:var(--accent)}
.scroll{overflow:auto;background:var(--paper);border:1px solid var(--line);border-radius:8px;margin:12px 0}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}caption{text-align:left;padding:10px;font-weight:650;background:var(--soft)}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}.numbers td,.numbers thead th:not(:first-child){text-align:right;white-space:nowrap}.numbers tbody th{min-width:112px}td small{display:block;color:var(--muted);font-size:.76rem}thead{background:#f0f5f1}
figure{margin:16px 0;padding:12px;background:var(--paper);border:1px solid var(--line);border-radius:8px}figure svg{width:100%;height:auto;display:block}footer{border-top:1px solid var(--line);margin-top:30px;padding-top:12px}
.scenarios{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,185px),1fr));gap:10px}.scenario{background:var(--paper);padding:10px;border:1px solid var(--line);border-radius:8px}.scenario b{display:block}
@media(max-width:610px){main{padding:19px 15px 45px}.cards{grid-template-columns:1fr}th,td{padding:6px 7px}}
@media print{body{background:white;color:black}main{padding:0;max-width:none}.scroll{overflow:visible}table{font-size:9pt}th,td{padding:3px 5px}.card,figure,tr,.scenario{break-inside:avoid}h2{break-after:avoid}footer{display:none}}
"""


def money(value):
    return f"{value / 10000:,.2f}"


def pct(value):
    return f"{value:.2%}"


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def source(url, label):
    return f'<p class="source">{link(url, label)}</p>'


def table(id_, title, headers, rows, numbers=False):
    headers_html = "".join(f'<th scope="col">{x}</th>' for x in headers)
    body = "".join(
        f'<tr><th scope="row">{label}</th>' + "".join(f"<td>{value}</td>" for value in cells) + "</tr>"
        for label, cells in rows
    )
    return (
        f'<div class="scroll" tabindex="0" role="region" aria-label="{title}">'
        f'<table id="{id_}" class="{"numbers" if numbers else ""}"><caption>{title}</caption>'
        f'<thead><tr>{headers_html}</tr></thead><tbody>{body}</tbody></table></div>'
    )


def write(slug, title, body):
    nav = "" if slug == "main" else '<nav><a href="main.html">← 长江存储研究首页</a></nav>'
    footer = "" if slug == "main" else f"<footer>{nav}</footer>"
    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{CSS}</style></head><body><main><header>{nav}<h1>{title}</h1>
<div class="meta">整理 2026-12-02 · 财报截至 2026-03-31 · 行业证据截至 2026-12-01 · 拟上市，暂无公开行情</div>
</header>{body}{footer}</main></body></html>
"""
    (PROJECT / "reports" / f"{slug}.html").write_text(page)


def waterfall(id_, title, labels, changes, final, caption):
    """Plot running totals on one linear scale. The last column is the disclosed/derived total."""
    cumulative = [0]
    for change in changes:
        cumulative.append(cumulative[-1] + change)
    lo = min(cumulative + [final, 0])
    hi = max(cumulative + [final, 0])
    y = lambda value: 120 - (value - lo) / (hi - lo) * 94
    step = 510 / len(labels)
    chunks = [f'<line x1="5" y1="{y(0)}" x2="515" y2="{y(0)}" stroke="#788d83"/>']
    for i, (label, start, end, amount) in enumerate(zip(labels, cumulative + [0], cumulative[1:] + [final], changes + [final])):
        if i == len(labels) - 1:
            start = 0
        x = 8 + i * step
        y0, y1 = y(start), y(end)
        color = "#234f44" if i in (0, len(labels) - 1) else "#087d60" if amount >= 0 else "#aa5332"
        chunks.append(f'<rect x="{x+4}" y="{min(y0,y1):.2f}" width="{step-13:.2f}" height="{max(.25,abs(y1-y0)):.2f}" fill="{color}"/>')
        if i < len(labels) - 1:
            chunks.append(f'<line x1="{x+step-9}" y1="{y1:.2f}" x2="{x+step+4}" y2="{y1:.2f}" stroke="#788d83"/>')
        text_x = x + (step - 5) / 2
        chunks.append(f'<text x="{text_x:.2f}" y="143" text-anchor="middle">{label}</text><text x="{text_x:.2f}" y="158" text-anchor="middle">{money(amount)}</text>')
    return f'<figure id="{id_}"><svg viewBox="0 0 520 170" role="img" aria-labelledby="{id_}-title"><title id="{id_}-title">{title}</title><g font-size="10" fill="#182b2a">{"".join(chunks)}</g></svg><figcaption>{title}。{caption}</figcaption></figure>'


def groups(id_, heading, labels, values, caption):
    maximum = max(values)
    bars = "".join(
        f'<text x="0" y="{i*28+17}">{label}</text><rect x="88" y="{i*28+5}" width="{320*value/maximum:.2f}" height="16" fill="#087d60"/><text x="{100+320*value/maximum:.2f}" y="{i*28+17}">{money(value)}</text>'
        for i, (label, value) in enumerate(zip(labels, values))
    )
    return f'<figure id="{id_}"><svg viewBox="0 0 520 {len(labels)*28}" role="img" aria-labelledby="{id_}-title"><title id="{id_}-title">{heading}</title><g fill="#182b2a" font-size="12">{bars}</g></svg><figcaption>{heading}。{caption}</figcaption></figure>'


def financial_rows(indices, labels, annotate=False):
    result = []
    for label in labels:
        cells = []
        for i in indices:
            value = ROWS[label][i]
            cell = money(value)
            if annotate:
                growth = pct(value / ROWS[label][i - 1] - 1) if i in (1, 2) else "—"
                cell += f'<small>同比 {growth} · 占比 {pct(value / REV[i])}</small>'
            cells.append(cell)
        result.append((label, cells))
    return result


def margin_rows(indices):
    pairs = [("集团毛利率", ROWS["营业成本"], True), ("营业利润率", ROWS["营业利润"], False), ("归母净利率", NET, False)]
    return [(label, [pct(1 - values[i] / REV[i] if inverse else values[i] / REV[i]) for i in indices])
            for label, values, inverse in pairs]


REV, NET = ROWS["集团营收"], ROWS["归母净利润"]
CFO, CAPEX = ROWS["经营现金流"], ROWS["现金资本开支"]
FCF = [a - b for a, b in zip(CFO, CAPEX)]
GM = [a - b for a, b in zip(REV, ROWS["营业成本"])]
PERIODS = DATA["periods"]
ANNUAL = [0, 1, 2]
EXCEPTIONS = {
    f"2025Q{q}": {
        "kind": "undisclosed",
        "source": f"上交所 2026-08-21 申报稿 PDF 第25、142–146、159–161页及德勤审计报告 PDF 第10、12页；2026-12-02 复核项目披露页 {SSE}",
        "reason": "已核发行人公开申报文件仅列年度及2026 Q1，缺2025年可拆季的累计与单季合并底表。",
        "impact": "无法拆出该季的集团、产品及现金流，无法计算对应环比；2025 Q1 也缺，无法计算2026 Q1同比及TTM。",
    }
    for q in (2, 3, 4)
}
(CHECK / "period-exceptions.json").write_text(json.dumps(EXCEPTIONS, ensure_ascii=False, indent=2) + "\n")
CA = {"cfo": "经营现金流", "cash_capex": "现金资本开支", "fcf": "自由现金流"}
ROLES = ["opening", "cfo", "investing", "financing", "fx", "closing"]
audit_values = {
    "2023": (988697623.11, 21315835630.99),
    "2024": (21720715977.10, 31012348866.37),
    "2025": (32683578879.48, 36192246907.41),
    "2026Q1": (26744054743.37, 7869836178.55),
}
audit_bridge = (34624374766.05, 26744054743.37, -9052175689.53, -519851637.47, -74404387.17, 51721997795.25)
assert abs(sum(audit_bridge[:-1]) - audit_bridge[-1]) < 0.01
for index, (cfo, capex) in enumerate(audit_values.values()):
    assert abs(CFO[index] - cfo / 10000) < .0051
    assert abs(CAPEX[index] - capex / 10000) < .0051
for i in range(4):
    assert abs(sum(ROWS[k][i] for k in ("存储芯片", "智能终端", "固态硬盘")) - ROWS["NAND 产品"][i]) < .03
    assert abs(sum(ROWS[k][i] for k in ("NAND 产品", "其他产品及服务", "其他业务收入")) - REV[i]) < .03


def cash_input(id_, periods):
    values = {}
    for period in periods:
        cfo, capex = audit_values[period]
        values[period] = dict(cfo=cfo / 1e8, cash_capex=capex / 1e8, fcf=(cfo - capex) / 1e8)
    return {"table": {"id": id_}, "rows": CA, "source": f"{AUDIT}#page=12，PDF第12页人民币元÷1亿", "capex_basis": "cash_paid", "values": values}


cash_check = {
    "entity": "长江存储控股股份有限公司", "unit": "亿元人民币",
    "latest_annual": 2025, "latest_period": "2026Q1", "period_exceptions": EXCEPTIONS,
    "annual": cash_input("annual-cash-flow", ["2023", "2024", "2025"]),
    "interim": cash_input("quarter-cash-flow", ["2026Q1"]),
    "bridge": {"table": {"id": "cash-bridge"}, "period": "2026Q1", "cash_scope": "现金及现金等价物",
               "source": f"{AUDIT}#page=12", "required_roles": ROLES,
               "items": [dict(role=role, label=label, expected=value / 1e8)
                         for role, label, value in zip(ROLES, BRIDGE, audit_bridge)]},
}
(CHECK / "cash-input.json").write_text(json.dumps(cash_check, ensure_ascii=False, indent=2) + "\n")
cards = "".join(f'<a class="card" href="{slug}.html"><strong>{title}</strong><span>{question}</span><span>{finding}</span></a>' for slug,title,question,finding in MODULES)
write("main", "长江存储｜出货规模如何转成持续回报", f"""
<p class="lede">【我的推演】长江存储已经进入全球 NAND 出货前三，但 Q3 销售份额低于容量份额，2026 Q1 盈利又处于存储涨价高位。决定长期回报的是降价时单位成本能降多少，以及企业级 SSD 能否持续出货、回款。</p>
<p><strong>本轮主问题</strong>　如果 2027 年 NAND 降价，新增产量和产品组合升级能否同时覆盖现金资本开支，并维持中周期利润？</p>
<p><strong>当前动作</strong>　跟踪发行条款、武汉新芯出表后的财务和企业级 SSD 量产证据，待取得后进入认购评估。<a href="valuation.html#investment-decision">查看投资决策</a></p>
<nav class="cards" aria-label="报告模块">{cards}</nav>
<p>{link(NAND, "独立行业研究 · NAND 闪存")} · {link(CYCLE+"#late-2026-update", "NAND 周期最新核对")}</p>
<h2 id="tracking">什么会改变判断</h2>
<ul><li>跟踪季度 NAND 收入份额／容量份额。2026 Q3 为 13%／16%，比值约 0.81。若差距收窄，同步查实名客户、量产和实际回款，排除行业价格差异。</li><li>跟踪长存控股出表后经营现金流与现金 CapEx。FY2025 覆盖比 0.90 倍，2026 Q1 为 3.40 倍。降价窗口连续报告期覆盖现金 CapEx，才上调现金韧性判断。</li><li><a href="industry-position.html#capacity">跟踪 Fab3 首批出片和爬坡</a>。截至 2026-12-02，外部报道指向跨年启动、2027 年爬坡。取得实际投片、良率和可售 NAND 出货数据后再调整供给判断。DRAM 研发只保留为未获公司确认的外部线索。</li></ul>
<h2 id="verification">核验记录</h2>
<p>研究主体为长江存储控股股份有限公司（长存控股，CCSH），主要制造经营由长江存储科技有限责任公司（YMTC）开展。自然年度，人民币。证据截至 2026-12-02，最新核实的经审计合并财务期末为 2026-03-31，含武汉新芯及少数股东；2026-07-09 完成交割后采用权益法。拟报科创板，证券代码和公开行情不适用。{link(SSE,"上交所项目")} · {link(PDF,"申报稿")} · {link(AUDIT,"审计报告")}</p>
<ul><li>行业及客户核对见<a href="industry-position.html#market">份额与竞争</a>及<a href="business-model.html#clients">实名案例</a>。企业盘收入、销量、可靠性量产数据及持续订单缺公开量化证据。</li><li>营收与现金原表交叉核对审计 PDF 第 10、12 页。FY2023–FY2025 和 2026 Q1 有原表，2025 Q2–Q4 与 2025 Q1 比较期在已查披露缺失。见<a href="revenue-profit.html#coverage">营收覆盖</a>和<a href="cash-capital.html#coverage">现金验收</a>。产品收入复算存在万元末位舍入。</li><li><a href="governance.html#disposal">控制权与出表</a>已核交割；成交价、处置损益、现金到账及出表后正常化财务待核。<a href="valuation.html#scenarios">估值条件</a>为假设试算，现价反推不适用。</li></ul>
<p>HTML 报告索引及完整公司结构检查通过。用 Chrome 以 1280 与 375 CSS 像素离线检查七页，重点核对手机估值卡片、现金及营收表，检查了 A4 打印纸宽。<br>研究状态为阶段验收。HTML 首次建档，经报告索引定位。HTML 未接入旧 Markdown 章节提取。</p>""")

write("industry-position", "长江存储｜行业与竞争", f"""
<p>长江存储位于全球 3D NAND 制造环节，同时向下游出售嵌入式存储和整盘。公司在全球出货容量上进入前三；消费和非服务器产品权重较高，当前每 GB 实现收入仍落后行业均值。</p>
<h2 id="market">公司的行业地位、生态位与市场份额</h2>
{table("shares","2026 Q3 全球 NAND · Counterpoint 2026-12-01 估计",["厂商","bit 出货份额","收入份额","隐含收入/bit 相对行业"],[
("三星",["24%","28%","1.17×"]),("SK 海力士",["21%","19%","0.90×"]),("长江存储",["16%（第 3）","13%（第 5）","0.81×"]),("铠侠",["—","15%","—"])])}
<p>【研究复算 ✅】用收入份额除以 bit 份额，长江存储约 0.81 倍，较全市场均值低约 19%。分母分别是同季度全球 NAND 收入和出货容量。该比值混合产品组合、价格、渠道和机构统计，适合跟踪变动。机构披露四舍五入，比例为近似值。</p>
<p>Counterpoint 2026-08-12 首次报告长江存储在 2026 Q2 按出货容量进前三，出货份额为 14%，略超铠侠。12 月报告称 2026 Q3 连续第二季第三，份额 16%，但也称环比略降。两次公报缺少可用于对账的底层修订表，环比变化暂无法复算。</p>
{source("https://counterpointresearch.com/en/insights/server-led-essds-hit-48-percent-of-nand-shipments","Counterpoint Q2 出货原始版本，2026-08-12")}{source(CP,"Counterpoint 长江存储专题，2026-12-01")}{source(CP_ALL,"Counterpoint 行业总表，2026-12-01")}<p>更早的 2026 Q1，发行人在 8 月 21 日申报稿中称，据 TrendForce 数据计算，按销售金额和出货量都排全球第三。TrendForce 5 月公开营收榜第三为铠侠，该榜未单列长江存储，因此 Q1 第三目前只能追溯到发行人的计算。Counterpoint 的 Q3 收入榜则把长江存储排在第五。</p>{source(PDF+"#page=4","申报稿 PDF 第4页，2026-08-21")}{source("https://www.trendforce.com/presscenter/news/20260525-13058.html","TrendForce Q1 公开营收榜，2026-05-25")}
<h2 id="cycle">行业景气与公司暴露</h2>
<p>研究边界为 NAND 晶圆、颗粒及其嵌入式与 SSD 终端需求。观察企业盘、手机和 PC 的容量需求，分别跟踪合约价、渠道晶圆报价、库存与有效供给。公司利润由每 GB 价格减每 GB 成本，再乘可售 GB，之后扣研发、利息及税。高固定折旧使价格回撤更快传到利润。行业已有{link(CYCLE+"#supply-definitions","有效供给定义")}和{link(CYCLE+"#vendor-expansion","厂商扩产表")}。</p>
<p>【机构估计】Counterpoint 估 2026 Q3 全球 bit 环比 +6%、混合 ASP 约 +16%、收入 +23%。复算 1.06×1.16−1＝22.96%，价格组合解释了大部分增长。【机构调研】TrendForce 11 月观察到晶圆合约价全面下跌，并预期 2027 bit 供给同比增 25%–30%。两者对应不同日期与产品范围，合起来支持“高位出现转向信号”。11 月晶圆价尚不足以推定全部企业盘合约同步下跌。</p>
{source(TF,"TrendForce 2027 合约价展望，2026-11-19")}{source(WAFER,"TrendForce 11 月晶圆合约价，2026-11-30")}
<h2 id="competition">竞争、扩产与反证</h2>
<ul><li>三星的销售份额高于容量份额，铠侠和 SK 海力士也受益于高价值企业 SSD。用各家 NAND 同口径与长存比较，混有 DRAM/HBM 的集团利润率参考价值有限。铠侠与闪迪共享制造 JV，计算晶圆供给时只算一次。</li><li>企业 SSD 的低延迟、耐久、兼容、固件维护和批量供货稳定性是认证门槛。高密度 QLC 有容量优势，但高写入负载仍更看重耐久和性能。竞争力看认证转量产、重复订单与收入/bit。</li></ul>
<h2 id="capacity">武汉产能进度 · 2026-12-02 核对</h2>
<p class="lede">近期新增晶圆产能主要看 Fab3。公开材料证实项目建设，投产窗口集中在 2026 年末至 2027 年，尚未找到长江存储确认首批晶圆已出片或已稳定量产的披露。</p>
{table("fab-status","长江存储武汉晶圆厂 · 月产能为外部报道或设计目标",["项目","证据与最近节点","规模与边界"],[
("Fab1、Fab2",["武汉两座现有厂在产。招股书披露 NAND 产能利用率 2025 年 97.91%、2026 Q1 98.02%。","路透 4 月引述信源估合计约 20 万片/月；利用率来自发行人，绝对月产能为媒体来源。"]),
("Fab3",["2025-09-05 成立项目公司，注册资本 207.2 亿元，长江存储持股 50.19%。2026 年 1 月长江日报现场报道洁净厂房设备安装，5 月地方政府确认建设推进。路透 11 月仍预期 2026 年末启动，Counterpoint 12 月 1 日按 2027 年开始生产。","路透信源估 2027 年约 5 万片/月，最终约 10 万片/月。已查来源未确认当前投片量、良率及稳定出货。两种日期口径未公布验收节点，不能据此断言延期或已投产。"]),
("Fab4",["路透 11 月称拟 2027 年开工、面向 300 层以上 NAND。报道时仅与设备商初谈、尚未正式下单。","国产设备份额目标 60%–70%，仍属规划。满产约 10 万片/月是匿名信源估计，投产时点未确认。"]),
("Fab5",["外部报道有规划，暂无可核实的开工、设备进场或投产时间。","满产约 10 万片/月同为外部报道，项目用途及时间仍待确认。"])])}
<p>【研究复算 ✅】按现有 20 万片/月加上 Fab3 阶段目标 5 万片/月，若现有产能不变，达到该节点时总月产能约 25 万片，较基数增约 25%。这是某一时点的晶圆产能情景。长期约 50 万片/月＝现有 20 万＋三个满产新厂各 10 万，是外部报道口径下的总晶圆产能情景。可售 NAND 增量取决于实际投片、工艺密度和良率。对 2027 年 NAND 供给，先看 Fab3 和现有产线升级的可售 bit，Fab4、Fab5 未有可核实的量产计划。</p>
<p><strong>DRAM 证据边界</strong>　申报稿的主要产品和营收分类以 NAND 为核心，未披露自有 DRAM 芯片的商业量产、收入或各厂分配。Counterpoint 报道过 LPDDR5 研发测试；路透关于新厂可能拨作 DRAM 的报道来自匿名信源。将这些信息作为待核线索；本节的 NAND 供给判断未设置 DRAM 分流比例。</p>
{source(PDF+"#page=160","长存控股申报稿 PDF 第160页（主营业务收入分类）")}
{source(PDF+"#page=42","长存控股申报稿 PDF 第42、110页（项目主体、现有利用率）")}
{source("https://cjrb.cjn.cn/resfile/2026-01-29/2/29R02C.pdf#page=1","长江日报三期现场，2026-01-29")}
{source("https://www.hbhr.gov.cn/zxzx/hryw/202605/t20260527_766050.html","华容区政府，2026-05-27（三期建设进度）")}
{source(CAPACITY_APR,"路透，2026-04-14（现有规模、三期爬坡和用途，匿名信源）")}
{source(CAPACITY_NOV,"路透，2026-11-06（预计启动及四期设备，匿名信源）")}
{source("https://counterpointresearch.com/en/insights/ai-turns-nand-from-commodity-to-contract-long-term-deals-lock-up-and-supply","Counterpoint，2026-12-01（Fab3 及 2027 供给展望）")}
{source("https://counterpointresearch.com/en/insights/ymtc-files-for-landmark-ipo-after-climbing-to-no-3-in-global-nand-race-with-dram-next","Counterpoint（外部报道的 LPDDR5 研发及远期晶圆计划）")}
<p>【我的推演】起点是更大规模与更低单位成本。若长存出货增长领先但收入/bit 差距继续扩大、应收或库存先涨，新增现金回报可能有限。相反，晶圆报价企稳、企业盘认证转量产和连续正 FCF 均可推翻偏谨慎判断。</p>""")

write("business-model", "长江存储｜业务模式与客户", f"""
<p>长江存储制造手机、电脑和服务器用来长期保存数据的 NAND 闪存。它可以卖给模组厂一片含许多存储芯片的晶圆，也可以把芯片配上控制器和固件，做成手机等设备内置的存储器或可直接装入电脑、服务器的 SSD。</p>
<h2 id="payments">一笔生意如何变成收入和现金</h2>
<p>德明利在 2024 年 5 月募集说明书披露，从长江存储完成了验证和批量采购，强化其晶圆采购渠道。这证明长存作为直接上游供应方、德明利作为采购方的商业关系。单笔报价、付款日、采购量未公开。通常由采购方就型号、等级、容量和交货批次议价，长存按合同交付和控制权转移确认收入，信用期后收现；先发生的是设计、设备、晶圆生产和验证投入。</p>
{source("https://static.cninfo.com.cn/finalpage/2024-05-21/1220111451.PDF#page=113","德明利募集说明书 PDF 第113页，2024-05-21")}{source(PDF+"#page=110","长存控股申报稿销售模式和客户，PDF 第110–111页")}
{table("product","集团产品收入和毛利率 · 亿元人民币及百分比",["产品","FY2025","2026 Q1","付费链路"],[
("存储芯片",["294.44 / 44.21%","238.55 / 84.23%","模组厂及渠道采购晶圆或颗粒，需要成本、可得性和验证。"]),
("智能终端",["211.91 / 29.83%","166.68 / 73.26%","品牌、代工厂或渠道采购嵌入式存储，按容量规格集成到终端。"]),
("固态硬盘",["60.25 / 23.75%","47.14 / 70.29%","消费、零售和企业产品合计。企业盘单独收入、毛利未拆。"]),
("其他产品及服务",["57.62 / 16.06%","16.80 / 24.45%","晶圆代工、NOR、封测等，历史含武汉新芯。"])])}
{source(PDF+"#page=160","申报稿 PDF 第160、169–170页；产品口径以披露为准")}
<h2 id="clients">客户证据、集中度和转化</h2>
<p>前五大客户占集团营收 FY2023–FY2025 分别为 55.73%、64.62%、51.65%，2026 Q1 为 54.34%。申报稿未列该五家实名，称无单一客户占集团收入超过一半、前五大非关联。2026 Q1 NAND 收入中 29.83% 为直销，70.17% 为经销；渠道合同的买方与终端实际采用者可能不同。境内收入占 NAND 收入 36.72%（按交易区域列示），无法据此判断最终消费区域。</p>
<ul>
<li><strong>德明利旗下源德（香港）｜直接采购</strong>　德明利披露过批量采购与验证。源德和长江存储（香港）的采购协议覆盖 3D NAND 晶圆、颗粒及相关服务，有效期为 2025-06-01 至 2028-05-31。具体量价按订单约定。公告中的 2 亿元为最高担保额度，不能用来估计实际采购额。{link("https://disc.static.szse.cn/disc/disk03/finalpage/2025-11-07/2de509c5-7ac4-43e6-a2c0-fc630fb88ebd.PDF#page=5","德明利公告，2025-11-07")}</li>
<li><strong>江波龙｜原厂合作</strong>　2026 年 3 月明确将长江存储列为长期晶圆供应战略合作方。公开记录未给长江存储单家的产品、采购金额或具体协议。{link("https://static.cninfo.com.cn/finalpage/2026-03-30/1225055712.PDF#page=2","江波龙投资者交流记录，2026-03-30")}</li>
<li><strong>联想 ThinkBook｜整机采用</strong>　德国版 ThinkBook 14 G9 IPL 的评测样机装有长江存储 512 GB PCIe 4.0 SSD。联想说明北美出货配置未使用；样机证据只能确认该配置，付款方和采购量未知。{link("https://www.notebookcheck.net/New-era-for-storage-Chinese-made-laptop-SSD-tested-in-Lenovo-laptop-for-the-first-time.1334493.0.html","Notebookcheck 实测及联想回复，2026-07")}</li>
<li><strong>海康存储 HIKSEMI｜颗粒采用</strong>　TechInsights 2022 年在 CC700 2 TB 零售 SSD 中识别出长江存储 232 层 TLC 裸片；采购路径和规模未知。{link("https://www.techinsights.com/sites/default/files/2022-11/TechInsights-DE-YMTC-232L-FINAL.pdf#page=11","TechInsights 拆解，2022-11")}</li>
</ul>
<p>2026 年产品目录列 PE501、PE511、PE522 企业盘，PE501 标称最大 122.88TB，证明产品存在。结合申报稿与官网，仍缺可核实的具体主流云客户重复订单、企业盘单独收入和订单积压。这些实名案例与当期前五身份没有公开对应证据。2026 Q1 合同负债 5.66 亿元主要来自预收货款和服务款；它不覆盖全部未来订单。</p>
{source(PDF+"#page=111","申报稿 PDF 第111、162–164、199页")}{source("https://www.ymtc.com/cn/products/76.html?cat=36","长江存储 PE501 官网，2026-12-02 核查")}
<h2 id="moat">竞争优势能验证到哪一步</h2>
<p>晶栈 Xtacking 将外围电路与存储阵列分开制造再键合，支持工艺独立优化；单位成本在 2024、2025 年分别下降 20.20%、20.78%，为规模和工艺效率提供结果证据。良率、键合设备和利用率共同影响长期优势。行业下行的 2023 年 NAND 产品毛利率只有 1.00%，因此成本改善与周期定价需分别观察。2022 年美国 BIS 将 YMTC 列入实体清单，后续产线交期、备件和可维持良率是需跟踪的约束。企业盘导入越深，客户切换验证成本越高；公开材料对长存的具体留存、定价溢价和长期合约支持有限。<a href="revenue-profit.html#profit">查看盈利与价格复算</a></p>{source("https://www.bis.gov/press-release/commerce-adds-36-entity-list-supporting-peoples-republic-chinas-military-modernization-violations-human","美国 BIS 实体清单公告，2022-12-15")}""")
revenue_keys = ["集团营收", "NAND 产品", "存储芯片", "智能终端", "固态硬盘", "其他产品及服务", "其他业务收入"]
profit_keys = ["营业成本", "营业利润", "归母净利润", "扣非归母净利润", "研发费用", "资产减值损失", "所得税费用"]
profit_rows = financial_rows(ANNUAL, profit_keys) + margin_rows(ANNUAL)
profit_rows.append(("复算 ROE（期初期末平均归母权益）", ["—"] + [pct(NET[i] / ((ROWS["归母权益"][i - 1] + ROWS["归母权益"][i]) / 2)) for i in (1, 2)]))
growth_rows = []
for label in ("存储芯片", "智能终端", "固态硬盘", "其他产品及服务", "其他业务收入"):
    delta = ROWS[label][2] - ROWS[label][1]
    growth_rows.append((label, [money(delta), pct(delta / (REV[2] - REV[1]))]))
recent_headers = ["指标", "2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1"]
recent_revenue = [(label, ["—", "—", "—"] + cells) for label, cells in financial_rows([3], revenue_keys, True)]
recent_profit = [(label, ["—", "—", "—"] + cells) for label, cells in financial_rows([3], profit_keys) + margin_rows([3])]
volume25 = ROWS["NAND 产品"][1] * .6474
price25 = ROWS["NAND 产品"][1] * 1.6474 * -.1376
residual25 = ROWS["NAND 产品"][2] - ROWS["NAND 产品"][1] - volume25 - price25
segment_rows = []
for label, values in DATA["segment_revenue_yuan"].items():
    gp = DATA["segment_profit_yuan"][label]
    segment_rows.append((label,[f'{a/1e8:,.2f}<small>分部利润 {b/1e8:,.2f}</small>' for a,b in zip(values,gp)]))
for i in range(4):
    assert abs(sum(series[i] for series in DATA["segment_revenue_yuan"].values()) / 1e4 - REV[i]) < .01
    assert abs(sum(series[i] for series in DATA["segment_profit_yuan"].values()) / 1e4 - GM[i]) < .02
q1_period = "长存控股合并；2026 Q1；亿元人民币；来源为申报稿同页合并原表。"
op_adjustments = [REV[3], -ROWS["营业成本"][3], -281256.26,
                  ROWS["营业利润"][3] - GM[3] + 281256.26]
write("revenue-profit", "长江存储｜营收与盈利质量", f"""
<p class="lede">实绩速览。FY2025 营收 {money(REV[2])} 亿元、归母净利 {money(NET[2])} 亿元。2026 Q1 营收 {money(REV[3])} 亿元、归母净利 {money(NET[3])} 亿元，已是上年全年归母利润的 {NET[3]/NET[2]:.2f} 倍。上交所项目当前所列申报材料未给可核验的全年数值指引，单季高点仅用于诊断利润弹性。</p>
{groups("revenue-chart","年度集团营收",PERIODS[:3],REV[:3],"长存控股合并，亿元人民币，2026-08-21 申报稿 PDF 第144、160页。")}
<p>现金用途紧邻对照。2026 Q1 经营现金流 {money(CFO[3])} 亿元，支付现金 CapEx {money(CAPEX[3])} 亿元，差额 FCF {money(FCF[3])} 亿元。<a href="cash-capital.html#cash-uses">现金用途图</a> · <a href="cash-capital.html#cash-bridge">现金桥</a></p>
<section id="revenue"><h2>年度和单季营收底表</h2>
<p>各金额用亿元人民币。单元格占比以同期间集团营收为分母。NAND 汇总的下三行是子项。末位舍入可造成微差。</p>
{table("annual-revenue","集团及产品营收 · 年度",["指标"]+PERIODS[:3],financial_rows(ANNUAL,revenue_keys,True),True)}
{table("quarter-revenue","集团及产品营收 · 单季度",recent_headers,recent_revenue,True)}
{source(PDF+"#page=159","申报稿 PDF 第159–161页（2026-08-21）；集团合计另核审计报告 PDF 第10页")}
</section><h2 id="drivers">量、价和组合驱动</h2>
<p>【研究复算 ✅】FY2024 集团营收同比 +{(REV[1]/REV[0]-1):.2%}，FY2025 +{(REV[2]/REV[1]-1):.2%}。2023–2025 集团营收 CAGR {(REV[2]/REV[0])**.5-1:.2%}。FY2025 NAND 容量销量同比 +64.74%，按容量计混合单价 −13.76%。以先量后价拆分，量贡献 +{money(volume25)} 亿元，价及交互 {money(price25)} 亿元，公布增速舍入残差 {money(residual25)} 亿元，两者净增 {money(ROWS["NAND 产品"][2]-ROWS["NAND 产品"][1])} 亿元。较 FY2024 的量 +25.63%、价 +125.11%，驱动已从涨价转为放量。</p>
{table("growth","FY2025 集团营收增加 179.81 亿元 · 产品贡献",["产品","增量（亿元）","占净增"],growth_rows,True)}
<p>2026 Q1 NAND 平均单价较 FY2025 均值 +172.72%，单位成本 −9.38%。这是季度与上年均值比较，缺可比季度销量基期，无法给集团季度同比或环比量价归因。公司没有给消费 SSD、企业 SSD 的单独收入或经营利润；三类 NAND 产品毛利见<a href="business-model.html#product">产品表</a>。</p>
<h2 id="segments">审计报告分部与并表边界</h2>
{table("segments-financial","分部收入及分部利润 · 亿元人民币 · 分部利润等于收入减成本",["指标"]+PERIODS,segment_rows,True)}
<p>【研究复算 ✅】各行含抵销后勾稽至集团收入和毛利。FY2025 武汉新芯抵销前收入 49.33 亿元、分部利润 9.77 亿元；2026 Q1 为 14.05 亿元及 3.83 亿元。分部利润未扣集团经营费用，且未取得抵销按交易方的拆分，不能按这两行直接构造出表后的集团利润与收入。</p>
{source(AUDIT+"#page=157","审计报告 PDF 第157–160页，报告分部")}
<h2 id="profit">盈利表与异常解释</h2>
{table("annual-profit","集团盈利 · 年度 · 亿元人民币（比率除外）",["指标"]+PERIODS[:3],profit_rows,True)}
{table("quarter-profit","集团盈利 · 单季度 · 亿元人民币（比率除外）",recent_headers,recent_profit,True)}
{waterfall("profit-bridge","2026 Q1 从集团收入到营业利润",["营收","营业成本","税金费用","其他净项","营业利润"],op_adjustments,ROWS["营业利润"][3],q1_period+" 费用含销售、管理、研发、财务及税金附加。其他净项含补助、投资、公允价值及减值等不同符号项，使用瀑布保留方向。")}
<p>【研究复算 ✅】2026 Q1 集团毛利率 {pct(GM[3]/REV[3])}，NAND 产品毛利率 78.73%。若只做单位收入、成本的可比压力：以 FY2025 NAND 当期成本率 63.34% 为起点，售价涨 172.72%、单位成本降 9.38%，按 1−0.6334×0.9062÷2.7272 估毛利率约 78.95%，与原表方向一致。所得税费用仅 0.38 亿元，税前利润 335.23 亿元，账面有效税率约 0.11%；审计调节表列以前年度未确认递延税资产的暂时性差异利用、子公司适用不同税率、研发加计扣除等，未来税负须随盈利和优惠变化重估。</p>
<p>FY2023 集团毛利 10.21 亿元却营业亏损 191.26 亿元。资产减值 115.18 亿元主要由存货跌价推动，研发 43.10 亿元、财务费用 32.26 亿元，其余销售、管理与税金附加 14.70 亿元，其他收益等净抵回约 3.78 亿元。减值在利润表单列；申报稿另披露还原存货跌价准备转销对营业成本的减计影响后，FY2023 NAND 毛利率可降至 −96.72%，不能混用两表。减值是当期非现金费用，历史购入存货的现金支出已在经营流中。FY2025 营业利润 141.73 亿元、归母净利 142.11 亿元，所得税为 −0.14 亿元，另有营业外净项及少数股东影响。</p>
{source(PDF+"#page=144","申报稿 PDF 第144、167–170页")}{source(AUDIT+"#page=120","审计报告附注（五）第50、54项；所得税调节表与减值损失")}
<h2 id="coverage">期间覆盖与验收</h2>
<p>开工与最终表覆盖均为 FY2023–FY2025 和 2026 Q1。按 SOP 预期 2025 Q2→2026 Q1 连续四季，缺 2025 Q2/Q3/Q4，亦缺 2025 Q1 同比基期。已查上交所项目、申报稿审计日后事项、德勤合并利润表及附注，未见集团或产品可拆季的累计数。无法复算 2026 Q1 同比、环比或 TTM；申报稿经营披露仍含武汉新芯，出表后须另作可比桥。</p>
<p>营收检查覆盖集团四个已披露期间，财务转录另与审计原表和产品分项勾稽，详见公司 factcheck 目录的 revenue-check.json 和原始录入数据。</p>""")

debt = [sum(ROWS[key][i] for key in ("短期借款","一年内到期长期借款本金","长期借款","股东借款")) for i in range(4)]
cash = ROWS["现金及现金等价物"]
cash_debt = financial_rows(range(4), ["货币资金","现金及现金等价物","短期借款","一年内到期长期借款本金","长期借款","股东借款","利息费用","应收账款","存货"])
cash_debt.extend([("借款本金口径合计（不含租赁）",[money(x) for x in debt]),
                  ("净借款（减现金等价物）",[money(a-b) for a,b in zip(debt,cash)]),
                  ("营业利润加利息费用／利息费用",[f"{(oper+interest)/interest:.2f}×" if oper >= 0 else "营业亏损"
                  for oper,interest in zip(ROWS["营业利润"],ROWS["利息费用"])])])
cash_summary = [(label, [money(x) for x in series]) for label, series in zip(CA.values(),(CFO,CAPEX,FCF))]
write("cash-capital", "长江存储｜现金、融资与资本配置", f"""
<p class="lede">FY2023–FY2025 的经营现金持续改善，但未覆盖现金资本开支。2026 Q1 经营现金流 {money(CFO[3])} 亿元，现金 CapEx {money(CAPEX[3])} 亿元，FCF {money(FCF[3])} 亿元。这个季度的主要资金来源已经是经营现金。</p>
<h2 id="cash-uses">现金底表与实际用途</h2>
{table("annual-cash-flow","集团现金流 · 年度 · 亿元人民币",["指标"]+PERIODS[:3],[(label,cells[:3]) for label,cells in cash_summary],True)}
{table("quarter-cash-flow","集团现金流 · 单季度 · 亿元人民币",recent_headers,[(label,["—","—","—",cells[3]]) for label,cells in cash_summary],True)}
{groups("cash-outlays","2026 Q1 主要实际现金支出",["现金 CapEx","投资支付","偿还债务","利息等"],[CAPEX[3],570710.52,437360.82,41897.59],q1_period+" 选列投资和融资款；经营付款已经计入 CFO。")}
<p>【研究复算 ✅】FCF＝经营现金流－购建固定资产、无形资产和其他长期资产支付的现金。FY2025 缺口 {money(-FCF[2])} 亿元。2026 Q1 自由现金流率 {pct(FCF[3]/REV[3])}，CFO 相当于合并净利润约 80%。审计调节表中，经营性应收增加吞掉 183.18 亿元，存货增加占 22.20 亿元，经营应付增加返还 82.45 亿元，固定资产折旧加回 48.88 亿元，其余净调节约 6.64 亿元。期末应收 228.45 亿元，申报稿披露截至 7 月末已回收 99.39%，因此余额跳升尚不能直接推成坏账。</p>
{source(AUDIT+"#page=12","德勤合并现金流量表 PDF 第12页及附注 PDF 第125页（2026-08-21）")}{source(PDF+"#page=186","申报稿应收账款期后回款 PDF 第186页")}
<h2 id="bridge">现金余额为什么变了</h2>
{waterfall("cash-bridge-chart","2026 Q1 现金及现金等价物桥",["期初","经营","投资","融资","汇率","期末"],list(BRIDGE.values())[:-1],BRIDGE["期末现金及现金等价物"],q1_period+" 投资、融资和汇率是有符号净变动，采用瀑布保留余额变化并避免与投资、融资内的 gross 支出双计。")}
{table("cash-bridge","2026 Q1 合并现金及现金等价物 · 亿元人民币",["指标","金额"],[(label,[money(value)]) for label,value in BRIDGE.items()],True)}
<p>期末现金等价物为 517.22 亿元，资产负债表货币资金 519.90 亿元，两表口径差 2.68 亿元。现金桥采用现金流量表定义。底层原表按元勾稽，展示值两位小数可能有舍入误差。</p>
<h2 id="debt">债务、期限与投向</h2>
{table("balance","合并资产负债及融资 · 亿元人民币（倍数除外）",["指标"]+PERIODS,cash_debt,True)}
{table("maturities","2026-03-31 未折现合同现金流 · 亿元人民币（含合同利息，区别于账面本金）",["项目","1 年内","1–5 年","5 年以上"],[
("短期借款",["14.21","0.00","0.00"]),("长期借款（含流动部分）",["122.21","263.34","625.59"]),("租赁",["0.69","1.34","0.54"])],True)}
<p>2026 Q1 末借款净额 {money(debt[3]-cash[3])} 亿元。近端仍要支付银行借款与设备承诺。已签约未入表的长期资产承诺 200.53 亿元，较 FY2025 末 178.69 亿元增加约 21.84 亿元；它是未来义务。2025 年吸收投资 86.97 亿元，含少数股东投入 65.70 亿元，另有借还款滚动。2026 Q1 无新增吸收投资，偿还债务现金略高于借款收现。申报稿列覆盖期间现金分红为零，未见回购现金流。</p>
<p>募投计划 330 亿元拟分配 208 亿元（63.03%）用于量产线升级、122 亿元（36.97%）用于研发。公司可用自有或自筹资金先行投入，募集到位再置换。申报稿附件六说明 208 亿元项目在现有厂区实施，购置新设备和改造现有设备，推动高代次 NAND，不涉及新增土地。Fab3 项目公司注册资本 207.2 亿元是独立披露的股权口径；已查资料未给两个项目之间的投资重叠或资金桥。资金到位、已付 CapEx、设备承诺与<a href="industry-position.html#capacity">Fab3 工程进度</a>须按各自口径跟踪。2027 降价若与产线低良率并行，将同时影响 CFO 和单位成本；3 月现金余额不说明 7 月后实际资源，需对照武汉新芯出表。</p>
{source(AUDIT+"#page=142","审计报告 PDF 第142、156页（合同期限、资本承诺）")}{source(PDF+"#page=213","申报稿 PDF 第24、201–202、208–210、213页")}{source(PDF+"#page=302","申报稿 PDF 第302页（现有厂区量产线技术升级）")}
<h2 id="coverage">期间与核验</h2>
<p>FY2023–FY2025 和 2026 Q1 已核德勤审计 PDF 第12页现金支付、期初期末及分类净流量。与营收模块同一范围，2025 Q2–Q4 属已查申报资料缺期。现金核验输入来自审计报告人民币元，表格换为亿元；核验输出在公司 factcheck 目录的 cash-check.json。武汉新芯处置价款和期后融资余额待核公开披露。</p>""")

write("governance", "长江存储｜主体沿革与治理", f"""
<p>发行人是长江存储控股股份有限公司，控股平台 2016 年 12 月设立，主要 NAND 业务由长江存储科技有限责任公司开展。审计报表按长存控股合并，主要生产资产常通过多层子公司持有。</p>
<h2 id="control">股东、控制权和激励</h2>
{table("ownership","申报稿签署时 · 发行前直接持股",["股东","占比"],[("湖北长晟",["26.54%"]),("芯飞科技",["25.35%"]),("大基金一期",["11.97%"]),("大基金二期",["11.38%"]),("光谷产投",["9.25%"]),("国芯基金",["5.90%"]),("长江产业集团及其他",["9.61%（总数差额）"])])}
<p>发行人认定无控股股东、无实际控制人，也无特殊表决权。应结合董事提名、股东关联和表决机制理解其约束。员工持股通过多层平台实施；审计报告确认 FY2025 和 2026 Q1 权益结算股份支付分别约 0.89 和 0.45 亿元。股份支付费用是报表费用，不能换算为当期新增股数。2025 年整体变更后申报前股本为 178.20 亿股；拟新发 19.80–24.30 亿股，发行后 198.00–202.50 亿股，未计超额配售。按端点复算，既有股东持股在静态下被稀释 10%–12%。</p>
{source(PDF+"#page=44","申报稿 PDF 第44–52、68–72页（控制权、股本及员工持股）")}{source(AUDIT+"#page=125","审计报告 PDF 第125页（股份支付）")}
<h2 id="disposal">武汉新芯出表与经济权益</h2>
<p>2026-05-31 股东会批准将武汉新芯 39% 股权转给武汉光谷半导体产业投资及光新启航，7 月 9 日交割。长存控股从持有 68.19%、合并资产负债与收入，转为持有 29.19%、权益法确认投资损益。武汉新芯 2025 年及 2026 Q1 抵销前分部收入分别为 49.33 亿、14.05 亿元，参见<a href="revenue-profit.html#segments">分部底表</a>。对价、实际现金回收、剩余权益重估和处置损益在已核材料未见量化。未来接报表时先查看出表时点、出表前纳入的月份和一次性收益，再比较核心 NAND 营业及现金回报。</p>
{source(PDF+"#page=212","申报稿 PDF 第212页（资产负债表日后事项）")}{source(AUDIT+"#page=156","审计报告 PDF 第156页（处置交割）")}
<h2 id="governance-risk">关联交易与执行观察</h2>
<p>FY2023、FY2024、FY2025、2026 Q1 重大关联销售占集团营收分别为 2.23%、1.17%、0.19%、0.07%。申报稿列芯盟科技流片/代工、匿名客户 F 研发封测以及匿名客户 G 技术授权。交易结构变化也会改变报表可比性。观察武汉新芯处置的定价依据、收款以及剩余投资披露，才能评估其对股东回报的影响。陈南翔担任董事长、总裁。已知治理行为包括股东会审议处置、交割并改用权益法；文化、客户处理和长期激励兑现缺可独立验证的结果序列。</p>
{source(PDF+"#page=235","申报稿第八节，公司治理与独立性之关联交易明细，2026-08-21")}
<h2 id="ipo">科创板审核</h2>
<p>上交所项目页显示 2026-08-21 受理，9 月 3 日已问询，查阅时未见上市委或注册结果。路透 11 月报道战略配售筹备延迟，基于内部材料与知情人。交易所项目记录和非官方进度报道反映不同层面的信息，最终以交易所后续披露为准。</p>
{source(SSE,"上交所审核进程，2026-12-02 核查")}{source(REUTERS,"Reuters 关于配售延迟的报道，2026-11（转载）")}""")

targets = [("价格承压", 2028, 850, .10, 14),("中周期", 2028, 1100, .15, 18),
           ("企业盘兑现", 2028, 1350, .22, 22),("同利润延迟一年", 2029, 1350, .22, 22),
           ("企业盘兑现但 PE 收缩",2028,1350,.22,15)]
scenario_rows, scenarios = [], []
for label, year, revenue, margin, pe in targets:
    earnings = revenue * margin
    pv = earnings * pe / 1.12**(year - 2026)
    low, high = pv / 202.5, pv / 198
    scenario_rows.append((label,[str(year),f"{revenue:,}",pct(margin),f"{earnings:.2f}",f"{pe}×",f"{pv:,.0f}",f"{low:.2f}–{high:.2f}"]))
    scenarios.append(f'<div class="scenario"><b>{label} · FY{year}</b>{low:.2f}–{high:.2f} 元/股<small>　条件现值</small></div>')
threshold_rows = []
for year in (2028,2029):
    for multiple in (15,18,22):
        required = [capital * 1.12**(year-2026) / multiple for capital in (2750,3300)]
        threshold_rows.append((f"FY{year}／{multiple}×",[f"{required[0]:.2f}–{required[1]:.2f}", f"{required[0]/.15:,.0f}–{required[1]/.15:,.0f}"]))
write("valuation", "长江存储｜估值与反证", f"""
<p class="lede">长存控股处于发行审核阶段，申报稿发行价留白，拟募资额与发行股数只能做算术情景。盈利基数经历 2023 亏损、2025 复苏、2026 Q1 价格冲顶，年化单季会把涨价和低税率误带进远期。</p>
<h2 id="basis">公开条款、盈利与资金效率</h2>
<p>2026-12-02 没有公开交易价格、实际发行价或最终摊薄股数。以发行前 178.20 亿股、拟新发 19.80–24.30 亿股、330 亿元全额用于假想认购对价作条件计算（发行费与超配暂置零），对应单价 13.58–16.67 元、发行后股权值 2,750–3,300 亿元。330 亿元来自募投拟使用金额及审核项目，最终募集总额、费用和市值会随定价而变。按 FY2025 合并利润 142.11 亿元，条件 PE 约 19.35–23.22 倍；因出表范围变化，该 PE 仅供观察量级。</p>
<p>FY2024、FY2025 按期初期末平均归母权益复算的 ROE 分别为 {pct(NET[1]/((ROWS["归母权益"][0]+ROWS["归母权益"][1])/2))}、{pct(NET[2]/((ROWS["归母权益"][1]+ROWS["归母权益"][2])/2))}。2026 Q1 高 ROE 不作年化。未提供出表后的经营税率、资本和对价，无法可靠估算可比正常化 ROIC。<a href="revenue-profit.html#profit">财务基数</a> · <a href="governance.html#disposal">出表桥</a></p>
{source(PDF+"#page=6","申报稿 PDF 第6、24、213页（拟发行条款、财务与募集用途）")}
<h2 id="scenarios">假设挂牌后什么经营结果能支撑回报</h2>
<p>【我的推演】以 2026 年末为折现起点，必要回报 12%，终点归母利润＝收入×归母净利率，股权现值＝终点归母利润×PE÷1.12<sup>年数</sup>。每股现值按无超配的发行后 198.00–202.50 亿股算。无期间分红、回购或进一步稀释；倍数与情景均为研究假设。暂无实际发行价，无法比较相对现价涨跌。</p>
<div class="scenarios">{"".join(scenarios)}</div>
{table("valuations","盈利和倍数情景 · 金额为亿元人民币",["情景","兑现财年","收入","归母净利率","归母净利","终点 PE","股权现值","元/股"],scenario_rows,True)}
<p>价格承压情景对应 2027 降价、Fab3 前期开工与费用先发生、企业盘商业化较慢。中周期情景对应规模与成本改善抵销部分降价，客户结构改善温和。兑现情景要求 2027–2028 企业盘认证转量产，收入/bit 差距收窄且现金能支付扩产。延迟一年仍给同一终点利润和倍数，仅显示折现代价；额外研发、低利用率和竞争挤压会进一步压低利润。末行用 15 倍单独测试倍数压缩。</p>
{table("threshold","支撑假设发行股权值 2,750–3,300 亿元须达到的财年业绩",["兑现财年／PE","所需归母净利（亿元）","若净利率 15% 所需营收（亿元）"],threshold_rows,True)}
<p>公式为所需利润＝假设股权现值×1.12<sup>年数</sup>÷PE，收入＝所需利润÷15%。以 FY2028 和 18 倍为例，需要约 192–230 亿元归母净利，较 FY2025 增长约 35%–62%，按三年复合约 11%–17%。中周期情景的 165 亿元弱于这一门槛，强兑现的 297 亿元高于门槛；用同一强兑现利润，倍数压到 15 倍或延迟一年分别令每股现值下降。2026 Q1 的 333.79 亿元已超过多数条件，恰说明单季高价利润对长期预测会产生很大误导。</p>
<h2 id="valuation-verification">证据边界</h2>
<p>已按 implied-valuation 技能检查适用性：缺当前股价、最终股本及用户确认假设，且武汉新芯出表后的年度可比利润尚未披露，现价反推脚本不适用。本页用可复算的发行前条件情景，输入与公式可在公司 factcheck 复核；没有引用市场共识或用计划募资代替已完成交易。</p>
<h2 id="investment-decision">投资决策</h2>
<p><strong>现在怎么做？</strong> 保持研究跟踪，实际定价后再评估认购。</p>
<p><strong>为什么是现在？</strong> 全球出货份额 16% 已有规模证据，收入份额 13% 仍落后。11 月晶圆合约价走弱，最新可得利润仍含武汉新芯并处 NAND 涨价阶段。发行价格和出表后现金底表缺失。</p>
<p><strong>什么会改变决定？</strong> 获得真实发行价格后，按可比净利和股本重算。若企业盘获实名批量订单且持续回款，降价窗口的可比 CFO 仍覆盖现金 CapEx，再评估兑现情景的概率与认购价格。若收入/bit 比值继续下降或出表后 FCF 转负，优先用承压情景检验估值。</p>""")
