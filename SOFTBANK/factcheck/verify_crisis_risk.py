from pathlib import Path
import json
p=Path(__file__).resolve().parent
d=json.loads((p/'data/crisis-risk-2026-11-24.json').read_text())
r={'scope':'抵押融资敏感性，非违约预测','scenarios':[]}
sep_price=289.66
sep_value=d['arm_pledged_shares']*sep_price
sep_loan=d['arm_loan_book_value_JPY']/d['fx_JPY_per_USD']
r['september_baseline']={'as_of':'2026-09-30','price_USD':sep_price,'collateral_B_USD':sep_value/1e9,'loan_book_USD_B':sep_loan/1e9,'book_loan_to_collateral_pct':sep_loan/sep_value*100,'full_facility_to_collateral_pct':d['arm_facility_USD']/sep_value*100,'book_balance_div_facility_pct':sep_loan/d['arm_facility_USD']*100,'after_50pct_fall_book_LTV_pct':sep_loan/(sep_value*.5)*100}
assert 11<r['september_baseline']['book_loan_to_collateral_pct']<12
for pct in [0,-.5]:
 price=d['arm_price_USD']*(1+pct);value=price*d['arm_pledged_shares']
 r['scenarios'].append({'price_USD':price,'further_change_pct':pct*100,'collateral_value_B_USD':value/1e9,'facility_fully_drawn_LTV_pct':d['arm_facility_USD']/value*100})
assert 18<r['scenarios'][0]['facility_fully_drawn_LTV_pct']<19
assert abs(r['scenarios'][1]['facility_fully_drawn_LTV_pct']/r['scenarios'][0]['facility_fully_drawn_LTV_pct']-2)<1e-9
half_price=d['arm_price_USD']*.5
r['single_loan_half_price']={'reference_as_of':'2026-11-23','price_USD':half_price,'collateral_B_USD':half_price*d['arm_pledged_shares']/1e9,'fully_drawn_loan_B_USD':25,'market_value_less_loan_B_USD':half_price*d['arm_pledged_shares']/1e9-25,'shares_to_repay_full_facility_at_screen_price':d['arm_facility_USD']/half_price,'limitations':'仅按屏幕价格、不计税费与冲击成本；不证明可以按期成交或不会追保。'}
r['result']='复算通过；未取得精确追保门槛，不据此判断已追保或触发价'
(p/'crisis-risk-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
print(json.dumps(r,ensure_ascii=False))
