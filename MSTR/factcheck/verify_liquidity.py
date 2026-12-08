"""Check the first convertible put window with the credit-risk cash ledger."""
from datetime import date, timedelta
import json
from pathlib import Path
import subprocess

base = Path(__file__).resolve().parent
start = date(2026,11,29)
test_days = [start + timedelta(days=n) for n in (30,90,180,365)]
test_days += [date(2027,9,14),date(2027,9,15)]
coupon = {"2026-12-15":9, "2027-03-15":8.29725,
          "2027-06-15":9, "2027-09-15":8.29725}
cases = [
    ('base',4526,1380,0,0),
    ('no-refinancing',4526,1380,1010,0),
    ('stress',3715,1650,1010,600),
]
result={}
for name, opening, annual_carry, put, extra in cases:
    buffer = annual_carry
    flows = []
    for i in range(1,366):
        d=start+timedelta(days=i)
        key=str(d)
        # Smooth projected preferred dividends; retain coupons on scheduled dates.
        recurring=-(annual_carry-sum(coupon.values()))/365
        flow=recurring-coupon.get(key,0)
        if d.day==15:
            flow-=0.3
        if key=="2027-09-15":
            flow-=put+extra
        flows.append({'date':key,'amount':round(flow,9)})
    inp={'liquidity':{'opening_date':str(start),'opening_cash':opening,'buffer':buffer,'flows':flows}}
    (base / 'cache').mkdir(exist_ok=True)
    path = base / 'cache' / f'credit-mstr-{name}-input.json'
    path.write_text(json.dumps(inp,indent=2))
    skill=Path.home() / '.codex/skills/corporate-credit-risk/scripts/credit_risk.py'
    output=json.loads(subprocess.check_output(['python3',str(skill),str(path)]))['liquidity']
    result[name]={'opening_cash':opening,'buffer':buffer,'balance':{r['date']:round(float(r['balance']),3)
        for r in output['path'] if date.fromisoformat(r['date']) in test_days},
        'first_below_buffer':output['first_below_buffer'],'first_cash_shortfall':output['first_cash_shortfall']}
(base / '2026-12-07-liquidity-check.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
