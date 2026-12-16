from pathlib import Path
import json
from bs4 import BeautifulSoup
P=Path(__file__).resolve().parent; R=P.parent/'reports'
finance='https://group.softbank/media/Project/sbg/sbg/pdf/ir/presentations/2026/investor-finance_q2fy2026_01_en.pdf'
arm='https://www.sec.gov/Archives/edgar/data/1973239/000197323926000097/arm-20260331.htm'
ifrs='https://www.ifrs.org/issued-standards/list-of-standards/ifrs-10-consolidated-financial-statements/'
bond='https://group.softbank/en/news/press/20260924'
d={"as_of":"2026-09-30","checked_at":"2026-11-24","unit":"JPY billion","source":finance,"source_pages":"Finance 26/28/31/40-43/48","sbg_components":{"bank_and_hybrid_loans":3540.3,"bonds_and_CP":11386.8,"lease":5.8,"other_financing_subsidiaries":7472.5,"openai_SBG_guaranteed":1543.7},"financing_subsidiaries_detail":{"northstar":934.3,"prepaid_forwards":1399.4,"softbank_corp_margin":1197.5,"arm_margin":3896.9,"other":44.4},"sbg_total":23949.1,"group_by_entity":{"sbg_holding_scope":23949.1,"vision_funds_and_latam":1408.2,"softbank_segment":7419.5,"other_including_arm":942.4},"group_total":33719.3,"group_cash_position":8684.2,"sbg_cash_position":5393.4,"group_net_debt":25035.1,"sbg_net_before_adjustment":18555.7,"hybrid_adjustment_T":0.76,"asset_backed_adjustment_T":6.49,"adjusted_net_debt_T":11.30,"effective_cash":4459.1,"undrawn_line":511.4,"bond_maturities_rolling_years":[580.2,1011.0,1060.4,1662.2],"group_debt_history":[20120.3,24250.2,25663.6,27790.7,33719.3],"sbg_debt_history":[12605.9,16344.0,17792.0,18769.8,23949.1],"history_dates":["2025-09-30","2025-12-31","2026-03-31","2026-06-30","2026-09-30"],"usd_bond_tranches_B":[1,4.5,4.5],"usd_coupons_pct":[8.625,9.25,9.75]}
f=P/'data/debt-2026-09-30.json'
if not f.exists():f.write_text(json.dumps(d,ensure_ascii=False,indent=2))
# 输入为核对Finance原表后的抄录；构建不覆盖原始输入。
d=json.loads(f.read_text())
assert abs(sum(d['sbg_components'].values())-d['sbg_total'])<.11
assert abs(sum(d['financing_subsidiaries_detail'].values())-7472.5)<.11
assert abs(sum(d['group_by_entity'].values())-d['group_total'])<.11
assert abs(d['group_total']-d['group_cash_position']-d['group_net_debt'])<.11
assert abs(d['sbg_total']-d['sbg_cash_position']-d['sbg_net_before_adjustment'])<.11
coupon=sum(a*b/100 for a,b in zip(d['usd_bond_tranches_B'],d['usd_coupons_pct']))
audit={'sbg_components_sum_B_JPY':sum(d['sbg_components'].values()),'group_sum_B_JPY':sum(d['group_by_entity'].values()),'group_net_debt_B_JPY':d['group_total']-d['group_cash_position'],'sbg_net_before_adjustment_B_JPY':d['sbg_total']-d['sbg_cash_position'],'adjusted_net_debt_T_JPY':d['sbg_net_before_adjustment']/1000-.76-6.49,'two_year_bond_maturities_B_JPY':sum(d['bond_maturities_rolling_years'][:2]),'effective_cash_including_line_B_JPY':4459.1+511.4,'new_USD_bond_annual_coupon_B_USD':coupon,'new_USD_bond_weighted_coupon_pct':coupon/10*100,'group_debt_change_from_march_pct':(33719.3/25663.6-1)*100,'result':'通过；抄录表金额舍入容差0.11B日元；调整净债务按T口径舍入'}
assert abs(audit['adjusted_net_debt_T_JPY']-11.30)<=.011
audit['holding_debt_excluding_Arm_T_JPY']=(d['sbg_total']-d['financing_subsidiaries_detail']['arm_margin'])/1000
audit['direct_bank_bonds_and_OpenAI_guarantee_T_JPY']=(d['sbg_components']['bank_and_hybrid_loans']+d['sbg_components']['bonds_and_CP']+d['sbg_components']['openai_SBG_guaranteed'])/1000
(P/'debt-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
css=BeautifulSoup((R/'main.html').read_text(),'html.parser').style.string
rows=''.join(f'<tr><td>{date}</td><td class="num">{g/1000:.2f}</td><td class="num">{s/1000:.2f}</td></tr>' for date,g,s in zip(d['history_dates'],d['group_debt_history'],d['sbg_debt_history']))
maturity=''.join(f'<div>{label}：{v/1000:.4f} 万亿日元<span class="bar" style="width:{v/2000*100:.2f}%"></span></div>' for label,v in zip(['2026-10至2027-09','2027-10至2028-09','2028-10至2029-09','2029-10至2030-09'],d['bond_maturities_rolling_years']))
body=f'''<header><p class="meta">更新 2026-11-25 · 债务快照 2026-09-30 · CDS 观察 2026-11-25<br>SoftBank Group Corp. · XTKS:9984 · 并表、债务结构及信用风险专题</p><h1>Arm 为什么并表？软银的钱向谁借？</h1><p class="lead">控制权决定并表，借款人、担保与抵押条款决定偿还责任。两者必须分开看。</p><a href="main.html">返回研究首页</a></header>
<h2 id="control">1. Arm 已上市，为什么仍属于软银？</h2><p>软银2016年收购Arm，2023年将部分股份上市后仍保有控制权。Arm年报披露，截至2026-05-21，软银持有922,733,999股，约86.4%已发行股本及多数普通股投票权。2026-09-30软银财务材料仍列约923百万股持股。86.4%是5月时点数据，不能视作11月精确持股比例。<a href="{arm}">Arm年报，controlled company及主要股东章节</a>；<a href="{finance}">Finance 38页</a>。</p>
<p><a href="{ifrs}">IFRS 10</a>以控制为合并基础：能主导相关活动、分享可变回报，并能用权力影响回报。上市不消除大股东控制。软银保有绝大多数投票权，因此Arm是合并子公司。</p>
<p>并表是把Arm的全部资产、负债、收入和费用纳入集团口径，再抵消集团内部交易并作必要会计调整；净资产和最终利润再区分归属母公司与非控股股东部分。不能只按持股比例纳入营收，也不能把Arm的股市市值直接当成集团账面资产。</p>
<p class="note">并表不等于法律上所有债务都由母公司担保，也不等于母公司能随意拿走子公司的现金。相反，拿Arm股票作抵押融资，借款人可以是软银的融资子公司，而不是Arm经营主体。</p>
<h2 id="debt-scopes">2. 先看三个不同的债务口径</h2><p>下表金额为万亿日元，期末2026-09-30。原始出处：<a href="{finance}">Finance 28、41–42、48页</a>。</p>
<div class="scroll"><table><thead><tr><th>口径</th><th class="num">金额</th><th>包括什么</th></tr></thead><tbody>
<tr><td>集团合并计息债务及租赁</td><td class="num">33.72</td><td>集团各借款主体对外融资；不含银行客户存款</td></tr>
<tr><td>其中：控股层融资口径</td><td class="num">23.95</td><td>公司称SBG stand-alone；包括部分融资子公司及SBG担保的OpenAI相关借款，不等于单一法人直接负债</td></tr>
<tr><td>集团合并净债务</td><td class="num">25.04</td><td>33.7193−8.6842广义现金头寸；现金头寸含短期投资及债券投资，非仅现金等价物</td></tr>
<tr><td>控股层调整后净债务</td><td class="num">11.30</td><td>NAV/LTV使用；扣除自融资主体净债务和融资等调整，不是集团全部债务</td></tr></tbody></table></div>
<p>✅ 勾稽：控股层23.9491−现金头寸5.3934=18.5557；再按公司定义扣混合融资调整约0.76及资产支持融资调整约6.49，对应披露11.30；直接使用舍入输入得11.3057，差0.0057，符合两项调整保留两位小数的舍入界限。Arm等融资在持股价值一侧同步扣减，防止重复扣债；“调整掉”不代表债权人放弃追偿。其他子公司仍有自己的偿债风险。</p>
<h2 id="lenders">3. 控股层23.95万亿日元是怎样构成的？</h2><p>下表是同一控股层口径的互斥组成，2026-09-30，万亿日元，账面值；借款余额与额度、面值分开。</p>
<div class="scroll"><table><thead><tr><th>融资类别</th><th class="num">金额</th><th>风险落在哪里</th></tr></thead><tbody>
<tr><td>SBG银行借款和混合贷款</td><td class="num">3.5403</td><td>其中普通银行借款3.3546、混合贷款0.1857</td></tr>
<tr><td>SBG债券与商业票据CP</td><td class="num">11.3868</td><td>含日本普通债、次级/混合债、外币债和短期票据；CP是企业短期融资工具</td></tr>
<tr><td>SBG租赁</td><td class="num">0.0058</td><td>单独列租赁，避免与银行借款混淆</td></tr>
<tr><td>融资子公司等其他融资</td><td class="num">7.4725</td><td>Arm股票支持借款3.8969、通信公司股票支持借款1.1975、预付远期融资1.3994、Northstar融资0.9343及其他0.0444</td></tr>
<tr><td>OpenAI相关、SBG担保贷款</td><td class="num">1.5437</td><td>借款主体在SVF2下；由SBG担保，因此纳入控股层分析口径</td></tr>
<tr><th>合计</th><th class="num">23.9491</th><td>各项已勾稽，不与集团33.72再次相加</td></tr></tbody></table></div>
<p>Arm股票贷款总额度250亿美元，9月协议期限2年、可延长1年；Finance 43页说明主要股票抵押融资对SBG无追索，跌破约定门槛须补抵押或提前还款。Arm股票融资并非Arm经营公司的借款，风险会落到质押股权及控制权。未取得逐笔触发价，不能判定已追保。</p>
<p>OpenAI相关融资安排为100亿美元、期限2年；与Arm结构不同，SBG提供担保。公司披露没有质押OpenAI股票，而是设现金抵押账户，并以OpenAI优先股价值设置追保机制。不能概括成所有融资都无追索，也不能说都是股票已质押。证据：Finance 17、21、43页。</p>
<h2 id="trend">4. 债务最近增长多快？</h2><p>下表为已核最近五个季末快照，万亿日元；含租赁，采用同一融资材料口径，非三年完整历史。<a href="{finance}">Finance 48页</a>。</p>
<div class="scroll"><table><thead><tr><th>期末</th><th class="num">集团合并</th><th class="num">控股层</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>✅ 集团计息融资及租赁从3月末25.6636升至9月末33.7193，增加8.0557万亿日元，增幅31.39%。借款增长反映融资、投资及合并范围等因素，不能全部归于OpenAI。原400亿美元过桥额度不再是未偿债务：已提款部分9月全数偿还、剩余100亿美元未提款额度9月末取消；偿还过桥贷款不代表总债务下降。</p>
<h2 id="maturity">5. 什么时候要还，利息贵不贵？</h2><figure><figcaption>公司披露的未来四个滚动年度债券偿还安排（含混合债首次赎回假设），万亿日元。共同横轴0–2万亿；基准2026-09-30，Finance 26页。</figcaption>{maturity}</figure>
<p>未来两年债券偿还合计0.5802+1.0110=1.5912万亿；公司有效现金头寸4.4591加未提款承诺额度0.5114，合计约4.9705万亿，披露约5.0万亿。有效头寸已扣Northstar相关融资以免重复计算，并非5万亿银行活期现金。覆盖比较只针对债券，不包括全部银行、追保、经营及投资义务；10月1日OpenAI末笔100亿美元投资在此快照之后支付。</p>
<p>另一张Finance 31页按日本财年展示的债券到期图，已扣除10月提前赎回债券，FY2026余下为零；与滚动两年1.6万亿的期间和调整口径不同。混合债首次赎回是公司假设，不等于最终法定到期。</p>
<p>新增融资有明显成本：2026-09-24公告的美元普通债为10亿、45亿和45亿美元，票息8.625%、9.25%、9.75%，分别2030/2032/2034年到期。✅ 按本金复算加权票息9.4125%，每年约9.4125亿美元名义票息，未计费用、对冲及税；不是集团全部债务平均利率。<a href="{bond}">发行条款与OpenAI末笔付款用途</a>。<a href="https://group.softbank/en/ir/stock/bond">完整债券清单</a>另列日元、欧元和混合融资。</p>
<h2 id="judgment">6. 怎样判断风险？</h2><p>【我的推演】软银用债务和可交易资产支持长期科技投资。高控制权不会消除利息与到期压力；Arm股票价格下跌会削弱抵押缓冲与卖股融资能力。真正需要持续比较的是借款到期、可动用资金、投资义务及抵押条款，而不是用合并净利润代替偿债现金。</p>
<h2 id="validation">本轮核验记录</h2><p>2026-11-24，范围为控制/并表解释及债务结构快照；已核Arm年报、IFRS10、9月末融资原表和期后公告。控制、并表与追索权已区分；金额加总、净债务、两年到期、票息和债务增幅计算通过，证据在factcheck/data/debt-2026-09-30.json、build_debt.py及debt-audit.json。</p>
<p>来源核对截止：9月末债务，10月1日OpenAI付款、10月23日欧元债提前赎回；已查公司IR新闻至核对日。本轮不重建CFO/CapEx/FCF、现金桥或估值；对应技能检查不适用，完整资本配置模块尚未完成。三年余额历史、全集团全部借款及租赁逐笔到期、逐笔抵押触发价、11月最新资产负债和全面对冲成本属于研究尚未完成，影响当前偿债安全程度的定量判断，不将两年债券覆盖当作全面安全结论。</p>
<p>结构与本地导航通过；Chrome桌面、390px窄屏和A4打印另留验收记录。报告保留partial状态，明确未完成范围。</p><footer><a href="main.html">返回研究首页</a> · <a href="industry-position.html#arm-price-impact">Arm下跌压力测算及限制</a></footer>'''
risk='''<h2 id="crisis-thesis">追问：抵押Arm、加码OpenAI，软银会崩吗？</h2>
<p class="meta">核对2026-11-24；最新已取得完整债务快照2026-09-30；报价参照2026-11-23。</p>
<p><strong>【我的判断】这是成立的流动性风险假说。现有事实支持“持股融资加大AI集中风险”，但不足以证明已接近母公司违约。Arm单笔抵押率是否高、质押股数是否多，以及集团整体风险是三个问题。</strong></p>
<h3>逐项检验用户提出的链条</h3>
<div class="scroll"><table><thead><tr><th>命题</th><th>核验</th><th>含义</th></tr></thead><tbody>
<tr><td>抵押Arm参与OpenAI投资融资</td><td>✅ 有直接证据</td><td>半年报PDF6页：9月Arm贷款增加50亿美元，用于偿还主要支持OpenAI追加投资的过桥融资。10月末笔100亿美元则来自外币债发行，不能把全部646亿美元投入都归为Arm抵押借款。</td></tr>
<tr><td>Arm单笔已经高杠杆</td><td>⚠️ 不能仅由质押规模认定</td><td>下方简单市值比例约18.4%，不是合同追保比例。集团还有其他债务和或有资金义务。</td></tr>
<tr><td>可能出现下跌、追保、被迫卖股循环</td><td>✅ 合同机制支持这种可能性</td><td>触发条款后须补资金或还款，若处置股票规模超过市场承接力，可能进一步压价。不是已发生事实。</td></tr>
<tr><td>所以软银很快破产</td><td>⚠️ 证据不足</td><td>还需证明到期或追保现金缺口超过可动用资金、售产与再融资能力；股价崩、NAV缩水与母公司违约分别判断。</td></tr></tbody></table></div>
<p>以上资金用途与合同证据：<a href="https://group.softbank/system/files/pdf/ir/financials/financial_reports/financial-report_q2fy2026_01_en.pdf">2026半年报PDF6、69–70页，借款附注5</a>；<a href="https://group.softbank/en/news/press/20261001">10月1日投资完成公告</a>。风险概括是研究推演，非公司预测。</p>
<p>“追高OpenAI”还需要独立证明：累计投入646亿美元说明资金规模，不等于入场估值不合理。本轮未对OpenAI开展完整估值，不能把集中加码直接写成已证实的高价买入。</p><h3>新证据：实际质押范围可以核对到9月末</h3>
<p>半年报借款附注5披露，借款人为Kronos I (UK) Limited，抵押包括769,029,000股Arm及该借款主体除合同排除项外的资产；9月末长期借款账面值3.896940万亿日元，期限延至2028年9月，对软银母公司无追索。这补充了前一轮抵押范围待核项；精确追保门槛仍未取得。不能用集团全部Arm持股代替已质押股数。</p>
<p>【我的敏感性测算】以250亿美元额度全额借出为假设，固定9月末质押769,029,000股，用11月23日176.67美元报价，抵押股票市值约1358.6亿美元，简单借款/市值比例为18.4%。</p>
<div class="scroll"><table><thead><tr><th>场景</th><th class="num">Arm价格（美元）</th><th class="num">抵押股市值（十亿美元）</th><th class="num">简单比例</th></tr></thead><tbody>
<tr><td>9月末原始基准（满额度）</td><td class="num">289.66</td><td class="num">222.76</td><td class="num">11.2%</td></tr><tr><td>11月23日报价参照</td><td class="num">176.67</td><td class="num">135.86</td><td class="num">18.4%</td></tr>
<tr><td>从该报价再跌50%</td><td class="num">88.34</td><td class="num">67.93</td><td class="num">36.8%</td></tr></tbody></table></div>
<p>✅ 复算：250亿美元/(769,029,000股×价格)。“从该报价再跌50%”一行是未来压力情景，不是已经发生的半年跌幅。合同可能使用不同估值、折扣和现金抵押要求；18.4%不等于银行认可的LTV，36.8%也不是已知追保门槛。报价存在已记录的0.13美元跨供应商差异，不影响量级结论。计算输入及复算见factcheck/data/crisis-risk-2026-11-24.json与verify_crisis_risk.py。</p>
<h3>怎样从风险变成危机？</h3>
<ol><li>Arm下跌、OpenAI商业化或融资受挫，同时压低资产价值与变现能力。</li><li>Arm或参考OpenAI价值的融资触发追保，或贷款到期无法续借，需要在确定日期交付现金。</li><li>投资已占用资金，新增义务、利息及偿债支出超过可动用资金。9月末约5万亿头寸含未提款额度；10月1日又支付100亿美元，不能把旧头寸当作当前余额。</li><li>只能折价卖资产、暂停投资或增发股权；若仍不足以履约，才上升到相关借款主体或母公司违约。卖资产、稀释与暂停投资也可能使股东严重受损，而未发生母公司破产。</li></ol>
<p>OpenAI相关100亿美元融资有母公司担保及参考其优先股价值的追保安排；非上市不等于没有追保风险。Arm融资无追索削弱自动向母公司传染的直接路径，但处置质押股权仍会损害软银。两类安排不能合并视为同一种责任。<a href="https://group.softbank/media/Project/sbg/sbg/pdf/ir/presentations/2026/investor-finance_q2fy2026_01_en.pdf">Finance 20、43页</a>。</p>
<p><a href="https://group.softbank/en/ir/investors/management_policy/risk_factor">公司11月12日风险披露</a>说明OpenAI回报延迟、IPO或融资不确定、出售资产受流动性和合同限制等风险。本文据此推演：危机并不需要OpenAI先破产，只要回报或变现晚于偿债期限，并叠加融资收缩，就可能造成现金压力；OpenAI新增融资需求不等于软银自动负有全部追加投资义务，须另核合同。</p>
<h3>用什么证据升级或推翻判断？</h3>
<p>升级风险的证据：已发生的追保/提前还款、未续借成功、可用现金减少且新增义务增加、核心资产折价出售。缓和风险的证据：偿债和投资义务获长期资金覆盖、抵押缓冲提高、OpenAI出现软银可实际收取的分配或变现。单看账面投资收益、集团合并利润或旧的25%财务政策线，都不能证明短期安全。</p>
<p>本轮结论：仅凭Arm单笔融资不足推导母公司破产；9月末简单抵押率约11.1%，不能称为高抵押率融资；追保和违约是条件风险，尚无接近触发的证据，不给无依据的概率。当前全部合同测试、资金缺口及违约情形尚未重建，不将敏感性表冒充最新偿债测算。</p>'''
body=body.replace('<h2 id="validation">',risk+'<h2 id="validation">')
body=body.replace('Finance 17、21、43页','Finance 17、20、43页')
body=body.replace('范围为控制/并表解释及债务结构快照；','范围为控制/并表解释、债务结构快照及危机逻辑检验；')
body=body.replace('结构与本地导航通过；','新增危机检验：质押股数及资金用途核原始附注，简单抵押率敏感性复算通过；未把历史比例或情景当合同触发。结构与本地导航通过；')
forced='''<section id="forced-financing"><h2>本轮推演：何时不得不卖资产或增发？</h2>
<p class="meta">核对2026-11-24。下面是研究者设定的前瞻资金压力情景，不是公司实际现金余额、合同触发预测或违约概率。原危机逻辑和债务资料保留在下方。</p>
<p><strong>【我的判断】当付款日前的硬性现金需求，超过可动用资金和可落实的非股权融资，且延付、削减投资及增加合格抵押品都无法补齐差额，软银就需要卖资产、引入股权资金，或接受相关资产被处置/债务违约。银行通常要求补钱或还款，不直接指定必须增发。</strong></p>
<p>可以更早发生“经济上的被迫”：公司为保住评级、融资渠道或控制权，在现金归零前主动卖资产或融资。需要分清“保留缓冲的资金需求”与“即使用光缓冲仍付不出钱”。</p>
<h3>先固定窗口与可用资金</h3><p>以2026-09-30为资金起点，观察到2027-09-30；假设期间未发生其他未列示现金流，资产价格冲击发生在相应付款日前。已核事实：有效头寸4.4591万亿日元，加未提款额度0.5114，合计4.9705；10月1日已付OpenAI投资1.5796。仅扣这笔已知付款后，模型起点为<strong>3.3909万亿日元</strong>。不是2026-11-24真实余额，不假装已更新所有期后现金流。</p>
<p>头寸按可动用、额度可提取处理，已经是有利假设；现实受限、资产变现折扣或提款条件不满足会降低可用金额。<a href="https://group.softbank/media/Project/sbg/sbg/pdf/ir/presentations/2026/investor-finance_q2fy2026_01_en.pdf">头寸与债券来源，Finance 26页</a> · <a href="https://group.softbank/en/news/press/20261001">10月付款金额和资金来源</a>。</p>
<h3>先核对9月末实际起点：简单抵押率约11.1%</h3><p>✅ 7.69029亿股×289.66美元=2227.5694亿美元抵押股票市值。9月末借款账面3.896940万亿日元，按157.35折算约247.6606亿美元，占抵押市值11.12%；即使用250亿美元满额度算也只有11.22%。若股价从9月末对半下降、债务与股数不变，账面借款/市值约22.24%。因此，事实起点显示这笔贷款具有较厚市值缓冲，不能用下面人为设定的30%/20%条款证明当时已接近追保。</p><p>约11%指贷款/抵押股票市值，不是银行授信使用率；247.66亿美元账面折算额/250亿美元授信约99.1%，只是账面金额和额度的近似比较，借款本金与费用口径可能有差异。前文18.4%使用11月23日股价176.67美元及满额度，属于不同价格时点。核对见crisis-risk-audit.json中的september_baseline。</p><h3>假设冲击：Arm到100美元</h3><p>真实输入为9月末已质押769,029,000股和250亿美元贷款额度。研究假设是额度全额借出、Arm到100美元、银行在简单LTV超过30%时要求恢复到20%。<strong>30%/20%均为演示假设，未取得实际合同门槛。</strong></p>
<p>✅ 抵押股市值=769,029,000×100=769.029亿美元；借款/市值=250/769.029=32.51%。按假设触发条款后，需要偿还250−769.029×20%=96.1942亿美元；固定157.35日元/美元，约<strong>1.5136万亿日元</strong>。若真实合同触发线是40%，此价格下就不会因这一比例触发。不能将示例写成“Arm跌到100美元一定追保”。</p>
<p>若可以补入合格证券而不付现金，则需求会改变。Arm融资对母公司无追索，因此母公司也可选择不援助融资主体并承担质押股权处置后果。下面A是假设选择保住该项资产，B专门检验不援助Arm是否仍可能有母公司资金缺口。</p>
<h3>两条可能迫使筹资的路径</h3><p>单位：万亿日元；2026-10至2027-09模型窗口。债券0.5802是9月末披露的未来12个月安排，其他未来金额都是研究假设。必要其他净支出1.00是假设的利息、税费及不可撤回付款，已扣非卖资产的日常现金流入；不含下表单列本金/追保、已付OpenAI款，不再叠加集团CFO，也不包含可撤回的新投资。</p>
<div class="scroll"><table id="forced-financing-scenarios"><thead><tr><th>项目</th><th class="num">A：保Arm＋OpenAI补抵押</th><th class="num">B：不保Arm＋母公司担保压力</th></tr></thead><tbody>
<tr><td>已知付款后模型可用资金</td><td class="num">3.3909</td><td class="num">3.3909</td></tr>
<tr><td>未来12个月债券偿还（已披露）</td><td class="num">0.5802</td><td class="num">0.5802</td></tr>
<tr><td>其他必要净支出（假设）</td><td class="num">1.0000</td><td class="num">1.0000</td></tr>
<tr><td>援助Arm融资主体偿还款（假设）</td><td class="num">1.5136</td><td class="num">0.0000</td></tr>
<tr><td>OpenAI相关贷款现金要求（假设）</td><td class="num">0.5000</td><td class="num">1.5735</td></tr>
<tr><td>其他银行本金无法续借（假设）</td><td class="num">0.0000</td><td class="num">0.5000</td></tr>
<tr><th>现金用途合计</th><th class="num">3.5938</th><th class="num">3.6537</th></tr>
<tr><th>即使用光缓冲仍缺钱</th><th class="num">0.2029</th><th class="num">0.2628</th></tr>
<tr><td>若还要留0.75最低缓冲，需筹资</td><td class="num">0.9529</td><td class="num">1.0128</td></tr></tbody></table></div>
<p>A中OpenAI的0.50现金抵押是纯假设；B中假设该100亿美元母公司担保贷款依合同触发全额提前还款，按固定汇率为1.5735，<strong>不再叠加A的0.50</strong>，并假设没有可抵用的既有现金抵押；若有，应从净还款需求扣减。两种贷款都在真实披露中有触发机制，实际触发条件未取得，不能断言会在这个窗口发生。缓冲0.75也是研究假设，不是公司规定。额外OpenAI融资需求不自动等于软银有付款义务。</p>
<p>✅ A硬缺口=0.5802+1+1.513615737+0.5−3.3909=0.202915737；保留缓冲需再加0.75，得0.952915737。B硬缺口=0.5802+1+1.5735+0.5−3.3909=0.2628；保留缓冲需1.0128。原始假设和复算在factcheck/data/forced-financing-scenarios-2026-11-24.json与verify_forced_financing.py、forced-financing-audit.json。</p>
<h3>什么时候才算“被迫”？</h3><p>上述算式还不足以自动判定被迫卖资产。需要同时假设：没有可落实的新债或续借，债权人不接受延期，无法补入合格的非现金抵押品，已停止可撤回投资，其他可用现金和非卖资产流入都已计入。如果新增借款、获得延期或减少支出，就可能补上缺口。</p>
<p>B说明母公司危机不必以救Arm为前提；有母公司担保的义务与无法续借的直接银行贷款也可能迫使筹资。A中若选择不援助Arm，1.5136的现金支出可以消失，不能将其误当成母公司的自动法定义务，但会冒失去核心股权和控制权的风险。</p>
<h3>卖资产和增发分别意味着什么？</h3><p>卖资产需要在付款日前完成，并以实际净到账资金填缺口：净到账=卖价−须随出售偿还的债务−税费。不能将已质押股份的整笔卖价当作自由现金；未上市资产还需考虑转让约束及买方交割时间。</p>
<p>若不愿出售核心资产且普通借款渠道受限，但股权市场仍有承接能力，可以增发、引入战略投资者或发行其他股权性工具。普通股增发会稀释原股东：新股东比例=新发股数/(原有股数+新发股数)，须按实际发行价和净募集额计算。股权融资同样不保证能成功；若资产和股权都无法及时变现，结果可能变成延期、重组或违约。</p>
<p>【本轮结论】一条可量化的路径是：Arm/AI估值下跌触发融资收缩或现金要求，叠加固定付款，而回报与变现没有及时到来。示例A需约0.95万亿、B约1.01万亿才能保留假设缓冲；两者即使把缓冲全部花光仍有硬缺口。成立依赖上述显式假设，不是断言软银目前已缺这些钱。</p>
<p><a href="#crisis-thesis">阅读原危机逻辑检验</a> · <a href="#debt-scopes">核对债务口径</a></p></section>'''
single_loan='<section id="single-loan-conclusion"><h2>单看Arm抵押贷款：不足以推出母公司破产</h2><p>【我的判断】9月末约11.1%的简单抵押率不支持把这笔贷款本身描述成高抵押率融资。按前文使用的2026-11-23收盘176.67美元再减半至88.335美元，假设股数和250亿美元满额借款不变，质押股票市值约679.32亿美元，简单比例36.8%，仍高于本金的资产市值约429.32亿美元。股价减半并不自动意味着抵押资产不足偿债。</p><p>仅按该屏幕价格卖出约2.8301亿股，可取得250亿美元毛款；这是假设无价格冲击、无税费、能够按期成交的算术示意，不是实际可执行卖出方案或已知银行处置要求。追保门槛可能先于资产不足发生，且大额售股可能压价。</p><p>公司披露Arm融资对软银母公司无追索。因此，若融资主体不能履约，直接后果可能是其违约、抵押股权被处置以及软银股东损失；不能仅凭此推导母公司必须无限补钱或破产。“单笔不足以推导母公司破产”也不同于“该笔无风险”或“集团绝不破产”。此前资金情景A选择保Arm属于母公司决策假设；B包含其他独立义务，不能当作Arm单笔风险的证据。</p></section>'
body=body.replace('</header>','</header>'+single_loan,1)
body=body.replace('</header>','</header><nav aria-label="专题目录"><p><a href="#forced-financing">本轮：被迫卖资产或增发的资金模型</a> · <a href="#crisis-thesis">原危机逻辑</a> · <a href="#lenders">债务与担保</a></p></nav>'+forced,1)
body=body.replace('当前全部合同测试、资金缺口及违约情形尚未重建','最新实际合同测试、资金缺口尚未重建；页面顶部已补显式假设的资金压力情景')
body=body.replace('完整资本配置模块尚未完成。','完整资本配置模块尚未完成。本轮新增的是前瞻资金压力模型，非历史现金流量表现金桥，未以假设补写CFO/CapEx/FCF，因此现金流底表技能检查不适用。')
body=body.replace('新增危机检验：','单笔范围复核：11月23日报价减半后的抵押值、简单比例及按屏幕价全额还款需卖股数已复算；无追索主体与母公司、股权损失与破产、单笔与其他义务分别判断。同类口径复核：9月末同一时点抵押率11.12%、满额度11.22%及授信近似使用率99.1%已复算；11月静态敏感性与9月末实际基准区分；首页与事实/压力情景结论同步。新增资金情景：事实与假设分列、费用与本金去重、Arm无追索支援选择和OpenAI两种互斥现金要求已检查；硬缺口与保留缓冲的筹资额分别复算通过。文件与原锚点存在，页面顶部新增目录和全文模型；对外本地文件链接采用不带片段的路径。新增危机检验：')
body=body.replace(single_loan,'',1)
body=body.replace('</header>','</header>'+single_loan,1)
combined='''<section id="combined-debt"><h2>其他债务怎样叠加到母公司风险？</h2>
<p class="meta">本轮核对2026-11-24；融资余额2026-09-30。这里分析实际融资结构，不把下方假设现金缺口当已发生事实。</p>
<p><strong>【我的判断】软银有大量Arm之外的融资。风险叠加在同一时间的现金需求、融资渠道和资产价格相关性；不能仅因债务笔数或余额增加，就认定母公司会违约，也不能把全集团债务都算成对Arm股票的抵押借款。</strong></p>
<p>公司控股层融资口径总额23.9491万亿日元，已含Arm股票支持融资3.8969；扣除Arm这一项仍约<strong>20.0522万亿</strong>。下表单位万亿日元，账面金额，四类互斥且合计20.0522；“控股层”包含融资子公司，不等于单一母公司法人全部直接借款。</p>
<div class="scroll"><table><thead><tr><th>Arm以外的融资</th><th class="num">余额</th><th>如何形成风险</th></tr></thead><tbody>
<tr><td>SBG银行借款及混合贷款</td><td class="num">3.5403</td><td>依合同付息还本或续借；混合融资须看递延与次级条款</td></tr>
<tr><td>SBG债券与商业票据</td><td class="num">11.3868</td><td>依赖母公司信用与偿债资金；不同期限分散，不能都当作今天到期</td></tr>
<tr><td>OpenAI相关、母公司担保贷款</td><td class="num">1.5437</td><td>有母公司担保与参考OpenAI优先股价值的追保机制，可能直接占用母公司资金</td></tr>
<tr><td>其他融资安排及租赁</td><td class="num">3.5814</td><td>包括通信股支持融资、预付远期、Northstar等及租赁；逐项看借款人与追索权，不能统一当作母公司无限担保</td></tr>
<tr><th>Arm以外合计</th><th class="num">20.0522</th><td>加回Arm3.8969后为控股层23.9491</td></tr></tbody></table></div>
<p>其中前面三项“母公司银行/债券直接融资＋明确担保的OpenAI贷款”合计<strong>16.4708万亿</strong>，是识别母公司资金义务的一个重要子集，并非已完成逐笔法律追索认定的总额。来源：<a href="https://group.softbank/media/Project/sbg/sbg/pdf/ir/presentations/2026/investor-finance_q2fy2026_01_en.pdf">Finance 20、28页</a>；复算见factcheck/combined-debt-audit.json。</p>
<h3>三种实际需要检验的叠加</h3>
<ol><li><strong>到期或追保撞在一起：</strong>债券、银行本金、利息及担保贷款的现金要求在相近时点发生，而同一母公司可用资金不能重复覆盖每项支出。</li><li><strong>融资与资产同时受压：</strong>若AI回报不及预期，Arm市值、OpenAI估值和银行/债券市场融资意愿可能一起下降，使卖资产与借新钱两条渠道同时变窄。这是条件推演，非当前已发生的完整事实链。</li><li><strong>资产和现金不能自由调拨：</strong>已质押资产卖出可能先要归还相关融资；子公司经营资产和现金不能全部当成母公司自由现金。母公司支持无追索借款主体是额外决策，不能预设为法律义务。</li></ol>
<p>其他债务也对应其他资产和资金来源，因此不能只把债务加到同一批Arm股票上，再宣布高杠杆。反过来，持股NAV已经扣了相关融资，不能再把16.4708从NAV重复减一遍。</p>
<h3>现在的证据支持多强的结论？</h3>
<p>支持“存在需要跟踪的融资风险”：控股层融资从3月末17.7920升至9月末23.9491，且新增100亿美元债票息为8.625%–9.75%；利息与偿债日不会因为持股回报延期而自动延期。<a href="https://group.softbank/en/news/press/20260924">新债期限、票息和资金用途</a>。</p>
<p>不支持仅据此宣布危机临近：9月末约5万亿有效头寸及额度，相对未来两年约1.6万亿债券偿还提供一定缓冲，但该比较只覆盖债券，并不涵盖全部银行和担保现金要求，也不是当前余额。要升级到偿债危机判断，需要确认实际到期、追保或续借失败造成的缺口超过可动用资金及可落实的融资。</p>
<p>本轮尚未取得所有合同的交叉违约、担保例外与加速到期条款，不能声称Arm融资主体违约会自动让所有母公司债务提前到期。余额加总、责任区分和风险机制已核；最新完整偿债时间表与现金覆盖仍未完成，不给无依据的违约概率。</p></section>'''
body=body.replace(single_loan,single_loan+combined,1)
body=body.replace('单笔范围复核：','其他融资复核：排除Arm后的20.0522万亿、直接银行/债券加明确OpenAI担保子集16.4708万亿及其他3.5814万亿已勾稽；未把集团总额、母公司义务和抵押分母混用，未推定自动交叉违约。单笔范围复核：')
credit_review=f'''<section id="cds-credit-review">
<h2>软银五年期 CDS 为什么扩大？</h2>
<p class="meta">2026-11-25核对 · 财务快照2026-09-30 · CDS观察2026-11-25</p>
<p><strong>我的判断是，市场提高了对软银母公司再融资和现金调度风险的定价。</strong> 路透转述Markit的五年期CDS从11月6日盘中高点466基点，升到11月25日报道时501基点，当日约扩大24基点，为2022年10月以来最高。同日的报道记录了多家AI相关企业信用利差承压，无法定量分解行业因素和软银自身因素。CDS是信用保护的市场报价，换算违约概率还需回收率、期限结构等假设。<a href="https://www.fidelity.com/news/article/company-news/202611052214RTRSNEWSCOMBINED_L6N46N079_1">路透11月6日</a> · <a href="https://www.thestar.com.my/tech/tech-news/2026/11/25/ai-credit-default-swap-spreads-widen-on-unease-over-cash-flow">路透11月25日</a></p>
<div class="scroll"><table><thead><tr><th>信用指标</th><th>已核数据</th><th>如何解读</th></tr></thead><tbody>
<tr><td>资产价值及集中度</td><td>合并总资产69.39万亿日元。控股层调整后持股价值71.14万亿，净债务11.30万亿，NAV 59.84万亿。</td><td>Arm和SVF2合占调整后持股价值81.9%。公司用11月9日部分股价和汇率试算NAV约44.7万亿，比9月底低约25.3%。保留9月底资产及负债构成。</td></tr>
<tr><td>债务与母公司追索</td><td>有息债务及租赁集团口径33.72万亿，控股层23.95万亿，后者较3月底17.79万亿增34.6%。</td><td>公司Finance 28页将17.46万亿归为未标注对母公司无追索的部分，另外6.49万亿标为无追索。3.90万亿Arm融资已含在无追索部分。上轮直接银行、债券及明确担保贷款16.47万亿为筛选子集。</td></tr>
<tr><td>现金及偿还</td><td>9月底控股层有效头寸4.4591万亿，未提款额度0.5114万亿。债券未来12个月0.5802万亿，24个月累计1.5912万亿。</td><td>4.9705÷1.5912约为3.12倍，仅是期末头寸及额度对披露债券偿还安排的比值。银行还本、利息、追保及投资另计。10月1日已付OpenAI最后一笔100亿美元。</td></tr>
<tr><td>损益及现金压力</td><td>4–9月归母净亏损0.768万亿，合并经营现金净流出0.527万亿，付息0.735万亿，上年同期付息0.335万亿。</td><td>现金利息约为上年同期2.20倍。付息已包含在合并经营现金流中。合并现金流不可直接代替母公司可支配现金，半年度实绩也不代表全年。</td></tr>
</tbody></table></div>
<p>来源与日期。<a href="{finance}">财务说明Finance 10、16、20、26、28、37、48页</a> · <a href="https://group.softbank/system/files/pdf/ir/financials/financial_reports/financial-report_q2fy2026_01_en.pdf">合并半年报第3、39、49、67页</a> · <a href="https://group.softbank/en/news/press/20261001">10月1日追加投资及过桥融资公告</a></p>
<p>9月已还清400亿美元过桥授信中实际提取的300亿美元，其余100亿美元额度取消。再融资包括118.7亿美元母公司无抵押定期贷款，按合同最晚2028年9月全数偿还。8月签订的100亿美元OpenAI相关贷款期限约两年，母公司担保，重大估值下降等情形可触发现金抵押或提前还款。两笔已包含于上列余额。同期软银仍能发债，但9月美元新债票息8.625%–9.75%。已完成的过桥替换缓和近期到期压力，未来仍须关注银行及担保融资的偿还安排。<a href="{finance}">财务说明Finance 16、20页</a> · <a href="{bond}">新债条款</a></p>
<p>Arm单笔贷款9月底的简单抵押率约11.1%且对母公司无追索。它对母公司信用的主要传导是持股下跌削弱变现与融资能力。OpenAI持股的退出时间不确定，且软银对另一笔参考OpenAI优先股价值的贷款提供担保。资产变现慢、融资变贵和付款集中若同时发生，债权人承担的风险就会上升。S&amp;P于9月将拟发优先无担保债评为BB+，并指出Arm和AI相关资产集中度仍高。<a href="https://spratings.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3630245">S&amp;P评级说明</a></p>
<p>本轮验收覆盖报价时点、债务范围、贷款期限和现金覆盖边界。81.9%、34.6%、25.3%、3.12倍及2.20倍已复算。公开资料仍不足以确认11月25日实际母公司可用头寸、逐笔追保触发线及全口径付款日历。因而可以判断风险溢价显著上升，距离实际流动性缺口仍无法量化。</p></section>'''
body=body.replace('</header>', '</header>'+credit_review,1)
html=f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>软银集团｜Arm并表与债务结构</title><style>{css}</style></head><body><main>{body}</main></body></html>'
(R/'debt-structure.html').write_text(html)
print(json.dumps(audit,ensure_ascii=False))
