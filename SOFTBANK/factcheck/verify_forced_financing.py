from pathlib import Path
import json
p=Path(__file__).resolve().parent
d=json.loads((p/'data/forced-financing-scenarios-2026-11-24.json').read_text());f=d['facts'];a=d['assumptions']
liquidity=f['effective_cash']+f['undrawn_line']-f['oct1_openai_paid']
value=f['arm_pledged_shares']*a['arm_price_USD'];ltv=f['arm_facility_USD']/value
repay_usd=max(0,f['arm_facility_USD']-a['arm_restore_LTV']*value) if ltv>a['arm_trigger_LTV'] else 0
repay=repay_usd*f['fx_JPY_per_USD']/1e12
r={'scope':d['model_type'],'liquidity_after_only_known_oct1_payment':liquidity,'arm_collateral_B_USD':value/1e9,'arm_initial_LTV_pct':ltv*100,'arm_repayment_B_USD':repay_usd/1e9,'arm_repayment_T_JPY':repay,'scenarios':[]}
for name,arm,openai,bank in [('A 选择保Arm，并承担OpenAI额外现金抵押',repay,a['openai_extra_cash_collateral_A'],0),('B 不救Arm，但OpenAI担保贷款提前还款及其他银行本金无法续借',0,f['openai_loan_USD']*f['fx_JPY_per_USD']/1e12-a['existing_cash_collateral_offset_B'],a['other_unrefinanced_bank_principal_B'])]:
 uses=f['next_12_month_bonds']+a['net_essential_outflows_12m']+arm+openai+bank
 raw=liquidity-uses
 r['scenarios'].append({'name':name,'arm_support':arm,'openai_cash_call_or_repayment':openai,'other_bank_principal':bank,'total_uses':uses,'end_before_rescue':raw,'hard_gap_even_without_buffer':max(0,-raw),'funding_to_preserve_buffer':max(0,a['minimum_buffer']-raw)})
assert abs(liquidity-3.3909)<1e-9
assert abs(repay-1.513615737)<1e-9
assert all(x['hard_gap_even_without_buffer']>0 for x in r['scenarios'])
r['result']='算术及互斥支出检查通过；所有合同触发率及未来其他支出均为假设，不代表真实发生或概率'
(p/'forced-financing-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
print(json.dumps(r,ensure_ascii=False,indent=2))
