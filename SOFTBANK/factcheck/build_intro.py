from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'reports'
sources={
'identity':'https://group.softbank/en/ir/stock/info',
'history':'https://group.softbank/en/ir/financials/annual_reports/2026/who_we_are',
'policy':'https://group.softbank/en/ir/investors/management_policy',
'nav':'https://group.softbank/en/ir/stock/sotp',
'openai':'https://group.softbank/en/news/press/20261001',
'risk':'https://group.softbank/en/ir/investors/management_policy/risk_factor',
'arm':'https://investors.arm.com/node/8361/html',
'carrier':'https://www.softbank.jp/en/corp/aboutus/profile/',
'carrierstock':'https://www.softbank.jp/en/corp/ir/faq/',
'finance':'https://group.softbank/system/files/pdf/ir/financials/financial_reports/financial-report_q2fy2026_01_en.pdf'}
def cite(k,label):return f'<a href="{sources[k]}">{label}</a>'
css='''*{box-sizing:border-box}body{margin:0;background:#f4f5f2;color:#192b31;font:17px/1.8 system-ui,-apple-system,sans-serif}main{max-width:1020px;margin:auto;padding:36px 24px 64px}header{border-bottom:2px solid #26675d;padding-bottom:20px}h1{font-size:clamp(30px,5vw,49px);line-height:1.25}h2{font-size:25px;margin-top:34px}a{color:#176154;text-underline-offset:3px}a:focus-visible{outline:3px solid #ba681e;outline-offset:4px}.meta,small{color:#52656b;font-size:14px}.lead{font-size:21px}.card,figure{display:block;background:white;border:1px solid #becdc5;padding:20px;border-radius:10px;margin:20px 0}.card{text-decoration:none}.card strong{display:block;font-size:23px}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:620px;background:white}th,td{text-align:left;vertical-align:top;padding:12px;border-bottom:1px solid #d4ded9}th{background:#e4ede8}.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}.bar{display:block;height:16px;background:#2f7465;margin:5px 0 14px}.note{border-left:4px solid #a97228;padding-left:16px}footer{margin-top:30px;border-top:1px solid #bdcec5;padding-top:15px}@media(max-width:480px){main{padding:20px 16px}body{font-size:16px}}@media print{body{background:white;font-size:11pt}main{max-width:none;padding:0}.scroll{overflow:visible}table{min-width:0;font-size:9pt}tr,figure,.card{break-inside:avoid}h2{break-after:avoid}a{color:inherit}}'''
def page(title,body):return f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{css}</style></head><body><main>{body}</main></body></html>'
meta='<p class="meta">整理与核对：2026-11-24 · 财报参照：截至 2026-09-30 的 FY2026 上半年<br>期后投资事项：2026-10-01 · 风险披露：2026-11-12 · 本轮不使用当前股价</p>'
intro='软银集团是孙正义创立的日本科技投资控股公司，通过持股、基金和控股业务参与技术发展。当前研究重点是 AI 模型、芯片与基础设施之间的资本配置。'
main=f'''<header>{meta}<h1>软银集团 SoftBank Group</h1><p class="lead">{intro}</p><p>主体：SoftBank Group Corp. · 日本 / 东京证券交易所 Prime · 9984 · 交易币种 JPY。{cite('identity','证券与财年资料')}</p></header>
<h2 id="thesis">本轮判断</h2><p>【我的推演】理解软银，先看它拥有什么资产、资产如何增值，以及融资能否支撑投资。它覆盖多家公司，但 AI 资产之间可能一起涨跌；集团名称多不等于风险充分分散。</p><p>本轮主问题：软银在科技产业链中处于什么位置，哪些变量真正影响股东回报？</p>
<a class="card" href="industry-position.html"><strong>01 行业与竞争</strong>谁赚钱、软银站在哪一层？<br>关键发现：2026 年 9 月末，Arm 占经融资调整后持股价值约 53.6%，资产集中度是理解集团的起点。</a>
<h2 id="next">下一步最值得追问</h2><p>软银对 Arm、OpenAI 的经济权益分别是什么，底层利润、投资估值和可分配现金之间有多大差别？业务模式、完整财务、现金融资、治理和现价估值尚待后续研究。</p>
<h2 id="validation">本轮核验记录</h2><p>2026-11-24：首轮行业定位与入门，核对母子公司区分、证券、AI 布局、OpenAI 已投金额和持股口径、NAV 资产构成及计算。证据与反证见<a href="industry-position.html#sources">模块来源</a>及<a href="industry-position.html#checks">验收范围</a>。结构、链接与视觉结果见同一模块。</p><p>阶段交付：本轮已核事实及复算通过；全市场份额、行业同口径收益排名及投资项目现金回报尚未完成，不据此作买卖判断。未建立旧 Markdown 入口：HTML 尚未接入旧 Markdown 章节提取，不维护第二份正文。</p>'''
rows=[('Arm（融资调整后）',38.16),('愿景基金 1（SVF1）',3.45),('愿景基金 2（SVF2，含 OpenAI）',20.07),('拉美基金',.96),('SoftBank Corp.（融资调整后）',3.42),('T-Mobile（融资调整后）',0),('其他',5.07)]
trs=''.join(f'<tr><td>{n}</td><td class="num">{v:.2f}</td><td class="num">{v/71.14*100:.1f}%</td></tr>' for n,v in rows)
module=f'''<header>{meta}<h1>软银集团：行业定位与入门</h1><p class="lead">{intro}</p><a href="main.html">返回研究首页</a></header>
<h2 id="position">1. 公司的行业位置</h2><p>软银处于科技产业的资本配置层：通过直接投资、愿景基金和控股公司，承担新技术的投资风险并分享股权回报。基金投资不自动意味着控制或并表。旗下 Arm、通信和计算业务也有真实经营活动。{cite('history','2026 年报：公司定位与沿革')}</p><p>先分清两个上市主体：软银集团（9984）负责集团投资；SoftBank Corp.（9434）主营日本移动通信、固网与互联网接入等服务，是集团旗下另一家上市公司。{cite('identity','集团证券资料')} · {cite('carrier','通信公司业务')} · {cite('carrierstock','通信公司证券资料')}</p><p>沿革可简记为：1981 年软件分销起家，2000 年投资阿里巴巴，2006 年进入日本移动通信，2016 年收购 Arm，2017 年启动愿景基金。今天的战略重点转向 AI。历史投资成就不能替代对当前组合的核查。{cite('history','2026 年报沿革')}</p>
<p>市场份额：不适用单一产品份额。投资控股、芯片技术、通信、模型投资分属不同市场。本轮未构建全球科技投资机构可比总资产与长期现金收益分母，不宣称软银排名第一；以下用自身资产构成定位其暴露。</p>
<h2 id="exposure">2. 行业怎么研究，软银暴露在哪里？</h2><p>研究顺序是：客户是否愿意为 AI 应用付钱 → 模型与算力能否获得持续利润 → 底层公司价值 → 软银持股价值 → 扣除债务和其他义务后的股东权益。重点观察商业化、芯片竞争、项目交付及融资成本，不能只看发布会或融资估值。</p>
<div class="scroll"><table><thead><tr><th>层次</th><th>付费与价值形成</th><th>软银暴露与要看什么</th></tr></thead><tbody>
<tr><td>AI 模型</td><td>企业和个人为模型服务付费；投资者取得股权收益</td><td>OpenAI：用户付费、利润与融资需求，模型竞争是否压低回报</td></tr>
<tr><td>芯片与计算</td><td>Arm 客户为技术授权付费，并按采用其技术的芯片出货支付版税</td><td>Arm：客户采用、授权条款与出货；集团另有 Ampere、Graphcore 等计算资产</td></tr>
<tr><td>基础设施</td><td>算力服务的收费需要覆盖设备、电力与建设成本</td><td>集团 AI 数据中心和电力布局：交付、利用与融资期限是否匹配</td></tr>
<tr><td>通信</td><td>个人与企业支付通信、宽带等服务费</td><td>SoftBank Corp.：用户、价格、网络投入和股东分配能力</td></tr></tbody></table></div>
<p>{cite('policy','公司战略（2026-06-22）')} · {cite('arm','Arm 经营模式（截至 2026-06-30 披露）')} · {cite('finance','集团半年报第 2 页：AI Computing 分部边界')}。本表解释机制，未核定各业务完整收入与利润贡献，后续业务模块展开。</p>
<h2 id="assets">3. 名下资产多，风险是否分散？</h2><p>公司原始披露，2026-09-30，单位：万亿日元；经资产支持融资调整后的持股价值口径，并非合并资产负债表资产或收入。分母为 71.14。{cite('nav','NAV 原始表与定义')}</p>
<div class="scroll"><table><thead><tr><th>资产类别</th><th class="num">价值</th><th class="num">复算占比</th></tr></thead><tbody>{trs}<tr><th>总额</th><th class="num">71.14</th><th class="num">100.0%</th></tr></tbody></table></div>
<figure><figcaption>最大两项占持股价值的比例（2026-09-30；不是行业份额）</figcaption><label>Arm：53.6%</label><span class="bar" style="width:53.6%"></span><label>SVF2：28.2%</label><span class="bar" style="width:28.2%;background:#789c8a"></span><small>共同刻度 0–100%；SVF2 含 OpenAI，不另加一块 OpenAI，避免重复计算。</small></figure>
<p>✅ 复算属实：各项合计 71.13，与披露总额 71.14 差 0.01，属分类金额保留两位小数的舍入差；Arm = 38.16 ÷ 71.14 = 53.64%。NAV（净资产价值）= 71.14 − 11.30 = 59.84；LTV（公司定义的调整后净债务 / 持股价值）= 11.30 ÷ 71.14 = 15.88%，与公司 15.9% 一致。调整后债务不同于集团全部合并债务，NAV 通常未扣潜在处置税，也不是可立即提取的现金。</p>
<p>2026-10-01，软银宣布经 SVF2 完成 100 亿美元末笔追加投资，累计向 OpenAI 投入 646 亿美元（USD 64.6 billion），约持有 13% 权益。此为公司披露的特定稀释口径，并非控制权；累计投资成本也不同于估值。该笔投资晚于上述 9 月末资产快照。{cite('openai','投资完成公告及持股定义')}</p>
<h2 id="competition">4. 跟谁比较，优势和反证是什么？</h2><p>【分析框架】与独立基金比较时，看投资回报是否扣融资成本、第三方权益以及管理费用；与科技经营公司比较时，看产品收入能否形成利润和现金；与其他控股公司比较时，看每股 NAV 增长、集中度与债务。三类对象不直接按一个 PE 或一个营收规模排名。</p><p>【我的推演】软银的机会在于长周期资本和多个技术环节的组合，若模型、芯片与基础设施形成相互促进，可扩大持股价值。但资本联系本身不能证明客户协同或额外利润。若 AI 商业化迟缓、Arm 竞争地位受损或融资成本上升，集团可能同时遇到资产价值下降和资金支出压力。</p><p>关键会计区别：Arm 是合并子公司，其股票市价变化会影响公司使用的 NAV，但不会仅因股价涨跌就进入集团合并利润；非上市投资公允价值也不能视为已收现金。{cite('risk','2026-11-12 风险披露：市场与集中度')}</p>
<h2 id="next">5. 下一轮主问题</h2><p>软银持有的 Arm 与 OpenAI，如何分别贡献经营利润、账面收益和现金？随后再问：母公司筹来的钱，能否覆盖追加投资与债务期限？本轮不计算现价折价率，也未建立买卖结论。</p>
<h2 id="sources">来源及截止</h2><p>全部链接指向公司或子公司原始披露；公司战略属于管理层表述，本文判断标为“我的推演”。核对日 2026-11-24；资产构成截至 2026-09-30；OpenAI 投资截至 2026-10-01；风险更新截至 2026-11-12。未将搜索摘要独立作为关键结论证据。</p>
<h2 id="checks">验收记录与剩余缺口</h2><p>本轮范围：行业定位与入门；主体为 SoftBank Group Corp.，日本 XTKS:9984，主要金额 JPY/USD；财年为 4 月 1 日至次年 3 月 31 日。不是完整公司研究，未新增营收、现金流底表或现价估值；对应三个技能及季度完整底表验收本轮不适用。</p><p>内容核验通过：主体、证券、布局和投资状态均核原始披露；资产合计、占比、NAV 与 LTV 已复算，输入和结果保存在 factcheck。行业份额无单一适用口径；同行回报排名、完整财务及项目现金回报属于研究尚未完成，影响投资优劣排序和当前买卖判断。未将这些缺口写成公司未披露。</p><p id="visual-status">结构与本地链接、锚点复核通过；Chrome 离线桌面与 390px 窄屏均无页面横向溢出，卡片焦点、进入模块及返回通过；A4 打印预览正文与表格可读。完整记录见 factcheck/visual-check.json。HTML 索引校验另由 reports.py check 记录。</p><p>新增研究仅通过 HTML 索引提供；HTML 未接入旧 Markdown 章节提取，未另建不兼容的 research.yaml。</p>
<footer><a href="main.html">返回软银集团首页</a></footer>'''
impact='''<h2 id="arm-price-impact">追问：Arm 大跌对软银有什么影响？</h2>
<p class="meta">核对：2026-11-24；行情截止美国 2026-11-23 收盘。资产结构基准仍为 2026-09-30。</p>
<p>【我的推演】影响首先落在持股价值和融资弹性，再可能传到现金；股价下跌本身不自动进入集团合并利润。软银自己的股价还取决于其他资产和投资者给予的控股公司折价，不能用 Arm 的跌幅直接等比例推算。</p>
<h3>先对齐“半年下跌50%”</h3><p>🟡 基本属实，取决于起点：按 5 月末 353.29 美元至 11 月 23 日 176.67 美元，复算 −49.99%；严格按半年前最近交易日 5 月 22 日 306.51 美元比较，则为 −42.36%。因此约 50%适用于“5 月末至今”，不能与“9 月末再跌50%”混用。<a href="https://www.statmuse.com/money/ask?q=arm+stock+5%2F2026">5月历史行情</a> · <a href="https://finance.yahoo.com/quote/ARM/history/?frequency=1mo">Yahoo月度历史报价</a> · <a href="https://finance.yahoo.com/quote/ARM/">Yahoo当前收盘报价</a>。</p>
<p>报价证据限制：Yahoo 搜索可见 11 月 23 日收盘 176.67，但页面和 API 直接请求限流；<a href="https://chartexchange.com/symbol/nasdaq-arm/historical/">ChartExchange</a>实际页面显示 176.54，存在 0.13 美元供应商差异。本文统一用 Yahoo 锚值，足够判断量级，不作为交易报价。输入及访问限制保存在 factcheck/data/arm-impact-2026-11-24.json。</p>
<h3>1. 资产价值：用总持股价值计算价格冲击</h3><p>9月末 Arm 持股市值（融资调整前）42.06 万亿日元，扣 3.90 万亿融资调整后为 38.16。集团持股价值 71.14、调整后净债务 11.30、NAV 59.84。价格下跌时债务不会同比减少，故应对 42.06 施加股价跌幅。不能直接用“Arm占53.6% × 跌50%”当集团 NAV 损失。<a href="https://group.softbank/en/ir/stock/sotp">公司NAV原表及定义</a>。</p>
<p class="note">以下是隔离 Arm 股价影响的机械情景，单位：万亿日元。固定 9 月末持股、汇率、其他资产和债务，未计 10 月 OpenAI 追加投资、后续融资、利息、税费及其他资产变化。它既不是半年实际 NAV 损失，也不是 11 月 23 日最新 NAV/LTV。</p>
<div class="scroll"><table><thead><tr><th>项目</th><th class="num">9月末基准</th><th class="num">仅Arm改用11月23日报价</th><th class="num">Arm自9月末跌50%</th></tr></thead><tbody>
<tr><td>Arm价格（美元）</td><td class="num">289.66</td><td class="num">176.67</td><td class="num">144.83</td></tr>
<tr><td>Arm价格变动</td><td class="num">—</td><td class="num">−39.01%</td><td class="num">−50.00%</td></tr>
<tr><td>Arm持股价值减少</td><td class="num">0.00</td><td class="num">16.41</td><td class="num">21.03</td></tr>
<tr><td>集团NAV</td><td class="num">59.84</td><td class="num">43.43</td><td class="num">38.81</td></tr>
<tr><td>NAV相对基准减少</td><td class="num">—</td><td class="num">27.42%</td><td class="num">35.14%</td></tr>
<tr><td>调整后LTV</td><td class="num">15.88%</td><td class="num">20.65%</td><td class="num">22.55%</td></tr></tbody></table></div>
<p>✅ 复算通过：损失 = 42.06 × (1 − 场景股价 / 289.66)；NAV = 59.84 − 损失；LTV = 11.30 / (71.14 − 损失)。例如 −50% 场景：42.06 × 50% = 21.03；21.03 / 59.84 = 35.14%。计算见 factcheck/verify_arm_impact.py 与 arm-impact-audit.json。</p>
<h3>2. 会计：市值缩水不直接等于当期亏损</h3><p>Arm 是合并子公司，股价变化本身不会按持股市值变动额直接计入集团合并利润或账面权益。若底层收入、利润或资产价值恶化，才需要另看经营结果及适用的减值处理，不能由股价跌50%推断利润亏50%。<a href="https://group.softbank/en/ir/investors/management_policy/risk_factor">公司2026-11-12风险披露，市场环境段</a>明确区分了 NAV 与合并报表影响。</p>
<h3>3. 融资：抵押资产缓冲变薄，可能传导到现金</h3><p>公司2026-11-10财务说明的 Finance 17 页披露，Arm 股票支持融资总额度为250亿美元（含未提用额度，不等于精确提款余额）；Finance 43 页说明主要股票抵押贷款在价格跌到约定门槛时可能要求补抵押或提前还款，并为对 SBG 无追索结构。集团总持股价值不能直接当成实际已抵押股份价值。<a href="https://group.softbank/media/Project/sbg/sbg/pdf/ir/presentations/2026/investor-finance_q2fy2026_01_en.pdf">财务原始披露</a>。</p>
<p>因而风险链条是：股价下降 → 抵押价值与再融资余地缩小 → 触及条款时补抵押或还款 → 挤压其他投资资金。9月末质押范围已由后续核验补齐为769,029,000股，见<a href="debt-structure.html#crisis-thesis">危机逻辑检验</a>；精确触发价及完整逐笔条款仍未取得，不据此宣称已追保或被迫出售。无追索也不消除质押资产处置和控制权受损风险。</p>
<p>集团“正常情况 LTV 低于25%”是管理财务政策，与某笔 Arm 贷款的追保阈值不同；表中22.55%不能证明没有追保风险。实际融资空间还须更新所有投资、债务及其他持股。</p>
<h3>本轮结论与核验</h3><p>Arm大跌显著削弱软银资产价值和资本配置能力；融资安排决定何时把市场波动变成现金压力。要继续判断风险，应核对当前抵押缓冲、集团流动性和剩余投资义务。本轮未重建完整现金桥或开展当前估值反推，对应技能不适用；贷款精确触发条件与最新全集团资产负债属于研究尚未完成，影响追保判断和最新LTV估算。</p>
<p>内容与计算：已核对价格起止点、融资调整前后口径、合并会计区别及融资机制；报价差异与获取限制如上。结构、导航和视觉检查记录沿用页面末尾；本轮扩展内容重新检查。<a href="main.html">返回首页</a></p>'''
module=module.replace('<h2 id="sources">',impact+'<h2 id="sources">')
module=module.replace('本轮不使用当前股价','Arm行情截至2026-11-23收盘；软银资产结构基准为2026-09-30')
module=module.replace('未将搜索摘要独立作为关键结论证据。','公司事实核原始披露；行情报价含搜索可见数据，限流与交叉源差异见价格冲击段，不用于精确交易或当前完整NAV判断。')
main=main.replace('<h2 id="next">','<p class="note"><a href="industry-position.html#arm-price-impact"><strong>新增追问：Arm 大跌的传导</strong></a><br>以9月末结构单独模拟Arm股价下跌50%，集团NAV减少约35.1%；市值缩水与合并利润、追保现金支出分别判断。计算与限制见专题段落。</p><h2 id="next">',1)
main=main.replace('本轮主问题：软银在科技产业链中处于什么位置，哪些变量真正影响股东回报？','本轮主问题：软银在科技产业链中处于什么位置，哪些变量真正影响股东回报？新增：Arm大跌如何传导至NAV、利润和融资。')
main=main.replace('本轮不使用当前股价','行情专题采用Arm截至2026-11-23收盘；不采用软银当前股价')
main=main.replace('2026-11-24：首轮行业定位与入门，','2026-11-24：首轮行业定位与入门，以及Arm价格冲击专题，')
main=main.replace('<h2 id="next">','<a class="card" href="debt-structure.html"><strong>专题：Arm并表与债务结构</strong>为什么控股公司要并表，谁向债权人负责？<br>9月末集团计息债务及租赁33.72万亿日元，NAV调整后净债务11.30万亿；新增检验：抵押Arm加码OpenAI构成有证据的流动性风险链，尚不足证明即将违约。</a><h2 id="next">',1)
main=main.replace('现金融资、治理和现价估值尚待后续研究。','现金融资的完整现金桥、治理和现价估值尚待后续研究；并表与债务结构已补充专题。')
main=main.replace('以及Arm价格冲击专题，','以及Arm价格冲击、控制和债务结构专题，')
main=main.replace('<h2 id="next">','<p class="note"><a href="debt-structure.html#crisis-thesis">最新追问：何时被迫卖资产或增发？</a> 仅凭Arm这笔无追索贷款不足推导母公司破产；9月末简单抵押率约11.1%。Arm以外控股层融资约20.05万亿，直接银行/债券及明确OpenAI担保子集约16.47万亿，风险取决于现金要求是否集中及融资能力。后续0.95–1.01万亿筹资需求仅为多项冲击叠加的假设情景，不能当真实缺口或触发概率。打开债务专题即可核对。</p><h2 id="next">',1)
from assets_snapshot import asset_detail
module=module.replace('<h2 id="competition">',asset_detail()+'<h2 id="competition">')
main=main.replace('<h2 id="next">','<p class="note"><a href="industry-position.html#assets">资产组成：持股组合与合并资产</a><br>9月末Arm与SVF2合计占融资调整后持股价值81.9%；OpenAI投资已在基金内，不重复相加。合并报表资产结构及现金可用边界见行业模块。</p><h2 id="next">',1)
main=main.replace('<h2 id="next">','<p class="note"><a href="debt-structure.html#cds-credit-review">2026-11-25信用风险复核</a> 五年期CDS盘中报501基点。母公司信用风险取决于AI资产变现和到期融资安排。详见债务专题核验记录。</p><h2 id="next">',1)
main=main.replace('整理与核对：2026-11-24','更新：2026-11-25 · CDS观察：2026-11-25',1)
(R/'main.html').write_text(page('软银集团｜研究首页',main))
(R/'industry-position.html').write_text(page('软银集团｜行业定位与入门',module))
data={'source':sources['nav'],'accessed_at':'2026-11-24','as_of':'2026-09-30','unit':'JPY trillion','holdings':dict(rows),'total':71.14,'adjusted_net_debt':11.30,'nav':59.84,'ltv_pct':15.9}
(ROOT/'factcheck/data/nav-2026-09-30.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
