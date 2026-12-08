from pathlib import Path
import json, math
p=Path(__file__).resolve().parent
d=json.loads((p/'data/nav-2026-09-30.json').read_text())
s=sum(d['holdings'].values())
r={'scope':'首轮行业定位；2026-09-30 NAV 披露值复算','holdings_sum':round(s,2),'rounding_difference':round(d['total']-s,2),'arm_pct':round(d['holdings']['Arm（融资调整后）']/d['total']*100,4),'nav':round(d['total']-d['adjusted_net_debt'],2),'ltv_pct':round(d['adjusted_net_debt']/d['total']*100,4)}
assert abs(s-d['total'])<=len(d['holdings'])*0.005+0.005
assert r['nav']==d['nav']
assert round(r['ltv_pct'],1)==d['ltv_pct']
r['result']='通过；合计差异符合分类金额及总额两位小数的舍入界限'
(p/'calculation-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
print(json.dumps(r,ensure_ascii=False))
