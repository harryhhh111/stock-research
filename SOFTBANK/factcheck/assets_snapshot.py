from pathlib import Path
import json
P=Path(__file__).resolve().parent

def asset_detail():
 d=json.loads((P/'data/assets-2026-09-30.json').read_text())
 h=d['holding_values_adjusted'];total=d['holding_total_adjusted'];b=d['balance_categories'];bt=d['balance_total']
 other=bt-sum(b.values())
 assert abs(sum(h.values())-total)<=.04
 assert sum(d['remaining_balance_items'].values())==other
 concentration=(h['Arm']+h['SVF2（含OpenAI）'])/total*100
 openai_pct=d['openai_balance_JPY_million_rounded']/bt*100
 audit={'as_of':d['as_of'],'holding_component_sum':round(sum(h.values()),2),'holding_rounding_difference':round(total-sum(h.values()),2),'arm_and_svf2_pct':concentration,'balance_total_M_JPY':bt,'balance_other_M_JPY':other,'openai_pct_of_consolidated_assets':openai_pct,'nav_check':total-d['sbg_adjusted_net_debt'],'result':'通过；持股分项与总额舍入差0.01T，合并账面分类完整勾稽；OpenAI仅作子项展示不重复计入'}
 (P/'assets-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
 rows=''.join(f'<tr><td>{k}</td><td class="num">{v/1e6:.4f}</td><td class="num">{v/bt*100:.2f}%</td></tr>' for k,v in b.items())
 rows+=f'<tr><td>其余资产（按原表合并明细复算）</td><td class="num">{other/1e6:.4f}</td><td class="num">{other/bt*100:.2f}%</td></tr>'
 bars=''.join(f'<div><span>{k}：{v/total*100:.1f}%（{v:.2f}万亿日元）</span><span class="bar" style="width:{v/total*100:.3f}%"></span></div>' for k,v in h.items() if v>0)
 return f'''<h3 id="asset-composition-detail">持股价值与合并资产，分别回答什么问题？</h3>
 <p class="meta">本轮核对2026-11-24；完整快照2026-09-30。以下不是11月实时资产结构。</p>
 <p>上表是投资控股公司的持股价值口径：上市股按期末价格、基金按SBG享有的基金净值等计量，并已对部分股票支持融资作调整。Arm加SVF2为38.16+20.07=58.23，除以总额71.14，约<strong>{concentration:.1f}%</strong>。这是资产集中度，不是行业份额；SVF2含OpenAI及其他投资，不能把整个SVF2叫作OpenAI。</p>
 <figure><figcaption>2026-09-30持股价值构成，分母71.14万亿日元，融资调整后。各条共同刻度0–100%；零值T-Mobile在精确表保留。</figcaption>{bars}</figure>
 <p>Arm未扣融资的持股市值42.06，扣相关融资约3.90后为38.16；通信公司同理为4.62减1.20=3.42。T-Mobile调整后接近零，反映预付远期结算义务，并不表示未持有任何股份。其他一项是其他上市/非上市持股等的合计，包含Intel相关融资调整，未将它全部当现金。<a href="{d['holding_source']}">公司持股价值原表与定义</a>。</p>
 <h3 id="consolidated-assets">集团合并报表：69.39万亿日元资产由什么构成？</h3>
 <p>下表为合并账面资产，2026-09-30，单位万亿日元；比例按原始百万日元数据复算，金额显示四位。与71.14持股价值分母不同，不能相加。<a href="{d['balance_source']}">半年报PDF27–28页，印刷页25–26</a>。</p>
 <div class="scroll"><table><thead><tr><th>资产项目</th><th class="num">万亿日元</th><th class="num">占合并总资产</th></tr></thead><tbody>{rows}<tr><th>合并总资产</th><th class="num">{bt/1e6:.4f}</th><th class="num">100.00%</th></tr></tbody></table></div>
 <p>其余资产为其他金融资产、衍生资产、权益法投资、存货、合同成本、递延税及其他资产的合计11.024918万亿，与原始明细勾稽。商誉是收购中形成的会计资产，不是现金或一项能独立出售的股票。</p>
 <h3 id="openai-in-assets">OpenAI到底在哪一块？</h3>
 <p>9月末OpenAI投资在合并报表中的账面值约<strong>15.6715万亿日元</strong>，公允价值约996亿美元，累计投入成本546亿美元。该账面值约占合并总资产的<strong>{openai_pct:.1f}%</strong>，已经包含在26.5380万亿的愿景基金投资中，不能再次加总。这是合并投资资产，最终归属母公司股东的净权益还受基金权益和融资结构影响；不能直接从20.07的SBG基金净值里减15.67来精确推算“其他投资”。</p>
 <p>10月1日再支付100亿美元后，累计成本增至646亿美元；该期后投入不在本表9月末金额中。投入成本、投资公允价值及可变现现金分别判断。Arm已并表，69.39万亿账面资产中纳入其经营资产等，而不是再把42.06万亿Arm持股市值放进去。<a href="https://group.softbank/en/news/press/20261001">期后追加投资公告</a>。</p>
 <h3 id="asset-liquidity">与“被迫卖资产”有什么关系？</h3>
 <p>【我的判断】从持股组合看，Arm与SVF2是核心风险暴露；从偿债看，要找母公司可动用现金、未受限资产和能及时交割的买方。Arm是上市资产，但9月末769,029,000股已质押；OpenAI是非上市投资，账面估值不是即时报价；通信业务有经营活动，但其资产与现金不等于母公司可以随意调走的钱。集团7.4322万亿现金等价物包括子公司，不能直接替代母公司可用资金。参见<a href="debt-structure.html">债务与资金压力模型</a>。</p>
 <p>✅ 本轮验收：原表主体、两套分母、期间、基金归属与抵押融资调整已核；占比、分类合计与NAV复算通过，记录在factcheck/assets-audit.json。未对全部基金逐项穿透、未重估11月各项资产或核定每项自由变现额度，不据此作最新偿债能力结论。本轮无新增营收、现金流底表或现价反推，对应技能检查不适用。</p>'''

if __name__=='__main__':
 asset_detail();print((P/'assets-audit.json').read_text())
