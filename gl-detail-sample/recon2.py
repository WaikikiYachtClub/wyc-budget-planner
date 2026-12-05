import json,pandas as pd
rows=json.load(open('planner_rows.json'))
df=pd.read_csv('gl_flat.csv',dtype=str); df['amount']=df.amount.astype(float)
d=pd.to_datetime(df.trans_date,format='%m/%d/%Y'); df['ym']=d.dt.year*100+d.dt.month
MAP={'10-5200':[f'10-52{n:02d}' for n in (0,2,4,6,8)],'10-4100':[f'10-41{n:02d}' for n in (0,2,4,6,8)],'10-4250':[f'10-42{n}' for n in (52,54,56,58)],'10-4270':[f'10-42{n}' for n in (72,74,76,78)]}
months=[202512]+[202600+i for i in range(1,11)]
g=df.groupby(['acct','ym']).amount.sum().unstack(fill_value=0)
out=[]
for r in rows:
    a=r['gl']; accts=MAP.get(a,[a]); accts=[x for x in accts if x in g.index]
    gv=g.loc[accts].sum().reindex(months,fill_value=0).tolist() if accts else [0.0]*11
    pm=[v or 0 for v in r['m'][1:]]
    xu=r.get('xu') or 0
    def _t(sg): return abs((sum(pm)+xu)-sg*sum(gv))<=1.0
    sg=1 if _t(1) else (-1 if _t(-1) else (-1 if r['k']=='oth' else 1))
    # planner months exclude 'xu' (Jan-Sep unsplit) -> compare months, and also total incl xu
    okm=all(abs(sg*b-a_)<=1.0 for a_,b in zip(pm,gv))
    pl_tot=sum(pm)+xu
    gl_tot=sg*sum(gv)
    ok_tot=abs(pl_tot-gl_tot)<=1.0
    out.append(dict(gl=a,name=r['name'],kind=r['k'],gl_accounts='+'.join(accts),sign=sg,planner_dec25_oct26=round(pl_tot,2),northstar_dec25_oct26=round(gl_tot,2),diff=round(gl_tot-pl_tot,2),months_tie=okm,total_tie=ok_tot,planner_unsplit_xu=xu,txn_rows=int(df.acct.isin(accts).sum()),nov26=round(sg*float(g.loc[accts][202611].sum()) if accts else 0,2)))
o=pd.DataFrame(out); o.to_csv('reconciliation_by_line.csv',index=False)
act=o[(o.planner_dec25_oct26.abs()>0.5)|(o.northstar_dec25_oct26.abs()>0.5)]
print('lines',len(o),'active',len(act),'total ties',int(o.total_tie.sum()),'active total ties',int(act.total_tie.sum()),'month-by-month ties',int(o.months_tie.sum()))
print(o[~o.total_tie][['gl','name','planner_dec25_oct26','northstar_dec25_oct26','diff']])
print(o[(~o.months_tie)&o.total_tie][['gl','name','planner_unsplit_xu']])
print('lines with no txns in report at all (active):',act[act.txn_rows==0][['gl','name','planner_dec25_oct26']].to_string())
print(o.txn_rows.sum())
