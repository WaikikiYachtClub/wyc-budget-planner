import pandas as pd,json,re,gzip,sys
rec=pd.read_csv('reconciliation_by_line.csv')
df=pd.read_csv('gl_flat.csv',dtype=str); df['amount']=df.amount.astype(float)
SIGN={}; LINES={}
for _,r in rec.iterrows():
    if isinstance(r.gl_accounts,str):
        for a in r.gl_accounts.split('+'): LINES[a]=r.gl; SIGN[a]=int(r.sign)
m=df[df.acct.isin(LINES)].copy()
m['line']=m.acct.map(LINES); m['sg']=m.acct.map(SIGN)
m['amt']=(m.amount*m.sg).round(2)
ROLL=m.type.isin(['Sales','Receipts'])
NAME=re.compile(r"\b[A-Z][A-Za-z'’\-]+(?: [A-Z]\.?)?,\s+[A-Z][A-Za-z'’\-]+(?: [A-Z]\.?)?")
INIT=re.compile(r"\b[A-Z]\. [A-Z][a-z]{2,}\b")
def scrub(c):
    if not isinstance(c,str): return ''
    return INIT.sub('[name removed]',NAME.sub('[name removed]',c))
det=m[~ROLL].copy()
det['red']=[bool(NAME.search(c) or INIT.search(c)) and t!='Purchases' for c,t in zip(det.comment.fillna(''),det.type)]
det['comment']=[c if t=='Purchases' else scrub(c) for c,t in zip(det.comment,det.type)]
det['party']=det.party_name.where(det.type=='Purchases','').fillna('')
# vendor: strip "-CODE" suffix? keep as is
det['n']=1
roll=m[ROLL].groupby(['line','acct','trans_date','type'],as_index=False).agg(amt=('amt','sum'),n=('amt','size'))
roll['amt']=roll.amt.round(2)
roll['comment']=roll.apply(lambda r:f"Daily total of {r.n} {r.type.lower()} posting{'s' if r.n>1 else ''}",axis=1)
roll['party']='';roll['batch']=''
det['batch']=det.batch.fillna('')
cols=['line','acct','trans_date','type','amt','n','comment','party','batch']
allr=pd.concat([det[cols],roll[cols]],ignore_index=True)
allr['d']=pd.to_datetime(allr.trans_date,format='%m/%d/%Y')
allr=allr.sort_values(['line','d','acct','type']).reset_index(drop=True)
print('mapped rows',len(m),'-> payload rows',len(allr),'(per-txn',len(det),'rolled-up daily',len(roll),'from',int(ROLL.sum()),'raw)')
print('comments redacted',int(det.red.sum()))
print('rows per line max',allr.groupby('line').size().sort_values(ascending=False).head(8).to_dict())
# tie check: payload sums == line totals
tot=allr.groupby('line').amt.sum().round(2)
chk=rec.set_index('gl').northstar_dec25_oct26
nov=rec.set_index('gl').nov26
allr['ym']=allr.d.dt.year*100+allr.d.dt.month
t11=allr[allr.ym!=202611].groupby('line').amt.sum().round(2)
bad=[(g,t11.get(g,0),chk[g]) for g in chk.index if isinstance(rec.set_index('gl').gl_accounts[g],str) and abs(t11.get(g,0)-chk[g])>0.01]
print('payload Dec-Oct sums vs recon mismatches:',bad[:5],len(bad))
# build compact payload
def idx(vals):
    u=sorted(set(vals)); return u,{v:i for i,v in enumerate(u)}
dates,dix=idx(allr.d.dt.strftime('%Y-%m-%d'))
types,tix=idx(allr.type); vend,vix=idx(allr.party); coms,cix=idx(allr.comment); bats,bix=idx(allr.batch); acs,aix=idx(allr.acct)
P={'asof':'12/01/2025-11/30/2026','pulled':'2026-12-04','dates':dates,'types':types,'vendors':vend,'comments':coms,'batches':bats,'accts':acs,'lines':{}}
for ln,g in allr.groupby('line'):
    P['lines'][ln]={'a':[aix[x] for x in g.acct],'d':[dix[x] for x in g.d.dt.strftime('%Y-%m-%d')],'t':[tix[x] for x in g.type],'v':[vix[x] for x in g.party],'c':[cix[x] for x in g.comment],'b':[bix[x] for x in g.batch],'m':[float(x) for x in g.amt],'n':[int(x) for x in g.n]}
s=json.dumps(P,separators=(',',':'))
gz=gzip.compress(s.encode(),9)
print('lines in payload',len(P['lines']),'json',len(s),'gz',len(gz),'b64',len(gz)*4//3)
json.dump(P,open('payload_plain.json','w'),separators=(',',':'))
allr.drop(columns=['d','ym']).to_csv('payload_rows_flat.csv',index=False)
