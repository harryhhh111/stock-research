from pathlib import Path
import json
p=Path(__file__).resolve().parent
d=json.loads((p/'data/arm-impact-2026-11-24.json').read_text()); q=d['quotes'];b=d['baseline']
r={'input':'data/arm-impact-2026-11-24.json','six_month_return_pct':(q['2026-11-23']/q['2026-05-22']-1)*100,'may_end_return_pct':(q['2026-11-23']/q['2026-05-29']-1)*100,'scenarios':[]}
for name,price in [('九月末原始基准',q['2026-09-30']),('只将Arm改用11月23日报价',q['2026-11-23']),('自九月末下跌50%压力情景',q['2026-09-30']*.5)]:
 loss=b['arm_gross_T_JPY']*(1-price/q['2026-09-30'])
 holdings=b['holdings_adjusted_T_JPY']-loss
 nav=holdings-b['net_debt_adjusted_T_JPY']
 r['scenarios'].append({'name':name,'arm_price_USD':price,'loss_T_JPY':loss,'holdings_T_JPY':holdings,'nav_T_JPY':nav,'nav_loss_pct':loss/b['nav_T_JPY']*100,'ltv_pct':b['net_debt_adjusted_T_JPY']/holdings*100})
assert round(r['scenarios'][2]['loss_T_JPY'],2)==21.03
assert round(r['scenarios'][2]['nav_T_JPY'],2)==38.81
assert round(r['may_end_return_pct'])==-50
r['result']='通过；时点、场景及非当前资产负债限制需与表格同时阅读'
(p/'arm-impact-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
print(json.dumps(r,ensure_ascii=False,indent=2))
