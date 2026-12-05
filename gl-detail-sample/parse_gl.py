import re, csv, sys
from lxml import etree
ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
rows=[]
acct=desc=None; opening=None; hdr=None
out=[]; accts={}
def colidx(r):
    s=re.match(r'[A-Z]+',r).group(0); n=0
    for ch in s: n=n*26+ord(ch)-64
    return n-1
for ev,el in etree.iterparse('x/xl/worksheets/sheet1.xml',tag=ns+'row'):
    cells={}
    for c in el:
        t=c.get('t'); v=None
        if t=='inlineStr':
            v=''.join(c.itertext())
        else:
            ve=c.find(ns+'v'); v=ve.text if ve is not None else None
        cells[colidx(c.get('r'))]=v
    el.clear()
    while el.getprevious() is not None: del el.getparent()[0]
    a=cells.get(0)
    if a=='Account Number :': acct=cells.get(2); continue
    if a=='Account Desc :': desc=cells.get(2); continue
    if a=='Transaction Total :': accts[acct]['total']=cells.get(2); continue
    if a=='Closing Balance :': accts[acct]['close']=cells.get(2); continue
    if a=='Opening Balance :': opening=cells.get(2); accts[acct]={'desc':desc,'open':opening,'n':0}; continue
    if a=='Trans Date': hdr=cells; continue
    if a and re.match(r'\d\d/\d\d/\d{4}$',a):
        out.append([acct,desc]+[cells.get(i) for i in range(14)])
        accts[acct]['n']+=1
    elif cells and a not in (None,):
        print('OTHER',acct,list(cells.items())[:6],file=sys.stderr)
print(len(out),len(accts))
cols=['acct','acct_desc','trans_date','post_id','journal_id','type','amount','posted_date','gl_ac','comment','party_name','party_type','batch','mrc','account_number','account_type']
import pandas as pd
df=pd.DataFrame(out,columns=cols)
df['amount']=pd.to_numeric(df['amount'])
df.to_csv('gl_flat.csv',index=False)
df.to_parquet('gl_flat.parquet') if False else None
pd.DataFrame([{'acct':k,**v} for k,v in accts.items()]).to_csv('gl_accounts_opening.csv',index=False)
