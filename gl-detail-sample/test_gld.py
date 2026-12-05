"""GL-detail drill-down tests. usage: test_gld.py <url> <outdir> [enc]   (enc: unlock with WYC_PASS env)"""
import sys,os,json,re,csv,glob
from playwright.sync_api import sync_playwright
url=sys.argv[1];OUT=sys.argv[2];pw=os.environ.get('WYC_PASS') if len(sys.argv)>3 and sys.argv[3]=='enc' else None
os.makedirs(OUT,exist_ok=True);res=[]
def ok(n,c,e=''):
  res.append((n,bool(c)));print(('PASS ' if c else 'FAIL ')+n+('' if c else '  '+str(e)[:300]),flush=True)
with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
  ctx=b.new_context(viewport={'width':1440,'height':900},accept_downloads=True);pg=ctx.new_page()
  errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]));pg.on('console',lambda m:errs.append(m.text[:200]) if m.type=='error' else None)
  ev=pg.evaluate
  pg.goto(url+'#budget',wait_until='load');pg.wait_for_timeout(1500)
  if pw and pg.locator('#staticrypt-password').count():
    pg.fill('#staticrypt-password',pw);pg.click('#staticrypt-form button[type=submit], #staticrypt-form input[type=submit]');pg.wait_for_timeout(3500)
  go=lambda t:(ev(f"showTab('{t}')"),pg.wait_for_timeout(700))
  for tab,tbl,ncols in (('budget','#bw-table',None),('m27','#mb-table',None)):
    go(tab)
    n=ev(f"document.querySelectorAll('{tbl} tr[data-r] .gld-btn').length");rows=ev(f"document.querySelectorAll('{tbl} tr[data-r]').length")
    ok(f'{tab}: Details button on GL lines ({n} of {rows} rows)',n>250,n)
    ok(f'{tab}: no button on lines without Northstar detail / none duplicated',ev(f"[...document.querySelectorAll('{tbl} tr[data-r]')].every(tr=>tr.querySelectorAll('.gld-btn').length<=1)"))
    ok(f'{tab}: header cells == cells in every row (no columns added)',ev(f"(()=>{{const n=document.querySelectorAll('{tbl} thead th').length;return [...document.querySelectorAll('{tbl} tbody tr[data-r]')].every(tr=>tr.children.length===n)}})()"))
    for ln,label in (('20-7250','a 7250 expense line'),('10-5100','a 5100 expense line')):
      ev(f"showTab('{tab}')");pg.wait_for_timeout(300)
      pg.wait_for_selector(f'{tbl} tr[data-r="{ln}"] .gld-btn',timeout=8000);ev(f"document.querySelector('{tbl} tr[data-r=\"{ln}\"] .gld-btn').click()");pg.wait_for_selector('#gld-tb tr',timeout=8000)
      info=ev("(()=>{const rows=GLD.rows,tot=rows.reduce((s,x)=>s+x.m,0);return {n:rows.length,tot:Math.round(tot*100)/100,shown:document.querySelectorAll('#gld-tb tr').length,tie:document.querySelector('.gld-tie').className,big:document.querySelector('.gld-big b').textContent,title:document.querySelector('.gld-t').textContent}})()")
      ok(f'{tab} {ln} ({label}): panel opens with transactions',info['n']>20 and info['shown']==info['n'],info)
      ok(f'{tab} {ln}: total shown ties to the rows and the tie banner is green',info['tie'].endswith('ok') and info['big']=='$'+ev("gldMoney(GLD.rows.reduce((s,x)=>s+x.m,0))"),info)
      ok(f'{tab} {ln}: Dec25-Oct26 detail equals the planner line figure (rolling 12 months)',ev("(()=>{const t=gldTie(GLD.line,GLD.rows);return t.ok})()"))
      pg.screenshot(path=f'{OUT}/{tab}-{ln}-panel.png')
      if ln=='20-7250' and tab=='budget':
        v0=ev("GLD.rows.find(x=>x.v&&x.v.length>3).v").split('-')[0][:6]
        pg.fill('#gld-q',v0);pg.wait_for_timeout(250)
        c=ev("({n:GLD.shown.length,all:GLD.shown.every(x=>(x.c+x.v+x.t+x.b).toLowerCase().includes(%s)),cnt:document.getElementById('gld-count').textContent})"%json.dumps(v0.lower()))
        ok('search narrows the list and the filtered total updates',0<c['n']<info['n'] and c['all'] and 'filtered total' in c['cnt'],c)
        pg.fill('#gld-q','');pg.wait_for_timeout(200)
        pg.click('#gld-th th[data-k=m]');pg.wait_for_timeout(200)
        a=ev("GLD.shown.map(x=>x.m)");ok('sort by amount (high to low, then low to high)',all(a[i]>=a[i+1] for i in range(len(a)-1)),a[:5])
        pg.click('#gld-th th[data-k=m]');pg.wait_for_timeout(200);a=ev("GLD.shown.map(x=>x.m)");ok('sort toggles ascending',all(a[i]<=a[i+1] for i in range(len(a)-1)))
        pg.click('#gld-th th[data-k=d]');pg.wait_for_timeout(200)
        ty=ev("[...document.querySelectorAll('#gld-ty option')].map(o=>o.value)");ok('type filter lists Purchases',('Purchases' in ty),ty)
        pg.select_option('#gld-ty','Purchases');pg.wait_for_timeout(200);ok('type filter works',ev("GLD.shown.length>0&&GLD.shown.every(x=>x.t==='Purchases')"))
        pg.select_option('#gld-ty','all');pg.wait_for_timeout(200)
        with pg.expect_download() as d: pg.click('#gld-csv')
        f=d.value.path();rows=list(csv.reader(open(f,encoding='utf-8-sig')));hi=[i for i,r in enumerate(rows) if r and r[0]=='Date'][0]
        data=[r for r in rows[hi+1:] if r and re.match(r'\d\d/\d\d/\d{4}',r[0])]
        tot=[r for r in rows if r and r[0].startswith('Total')][0]
        ok('CSV download: header + one line per transaction + total row',rows[hi][:3]==['Date','GL account','Type'] and len(data)==ev("GLD.shown.length") and abs(sum(float(r[7]) for r in data)-float(tot[7]))<0.01,(len(data),tot))
        with pg.expect_download() as d: pg.click('#gld-xl')
        import openpyxl
        d.value.save_as(f'{OUT}/sample-download-20-7250.xlsx');wb=openpyxl.load_workbook(f'{OUT}/sample-download-20-7250.xlsx');ws=wb.active;vals=[r for r in ws.iter_rows(min_row=6,values_only=True) if r[0] and re.match(r'\d\d/\d\d/\d{4}',str(r[0]))]
        ok('Excel download: workbook with every row and numeric amounts',len(vals)==ev("GLD.shown.length") and all(isinstance(r[7],(int,float)) for r in vals) and abs(sum(r[7] for r in vals)-ev("GLD.shown.reduce((s,x)=>s+x.m,0)"))<0.01,(len(vals),))
      pg.keyboard.press('Escape');pg.wait_for_timeout(200)
      ok(f'{tab} {ln}: Esc closes the panel',ev("!document.getElementById('gld-modal')&&!document.body.classList.contains('gld-open')"))
  # revenue line = daily rollup, no names
  go('budget');ev("document.querySelector('#bw-table tr[data-r=\"10-4100\"] .gld-btn').click()");pg.wait_for_selector('#gld-tb tr',timeout=8000)
  ok('10-4100 bar sales (member postings): daily totals only',ev("GLD.rows.filter(x=>x.t==='Sales').every(x=>/^Daily total of/.test(x.c)&&!x.v)&&GLD.rows.length<1400&&GLD.rows.filter(x=>x.t==='Sales').length>200"))
  ok('10-4100 ties incl. its 4102-4108 sub-accounts',ev("gldTie(GLD.line,GLD.rows).ok&&GLD.multi"))
  pg.screenshot(path=f'{OUT}/budget-10-4100-panel.png');pg.keyboard.press('Escape')
  # every line that has detail: tie summary against the planner
  r=ev("(()=>{let ok=0,bad=[],none=0;GLD_IDS.forEach(id=>{const row=gldRow(id);if(!row||!row.m0||!row.m0.length){none++;return}const t=gldTie(id,gldRowsFor(id));t.ok?ok++:bad.push([id,Math.round(t.diff*100)/100])});return {ok,bad,none}})()") if ev("(async()=>{await gldLoad();return true})()") else None
  print('TIE SUMMARY',r)
  ok('all GL lines with detail tie to the planner (0 exceptions)',r['ok']>=289 and not r['bad'],r)
  # privacy: no member names in the shipped payload
  txt=ev("JSON.stringify(GLD.data)").lower()
  names=[l.strip().lower() for l in open(os.path.join(os.path.dirname(__file__),'..','..','member_names_sample.txt'))] if os.path.exists(os.path.join(os.path.dirname(__file__),'..','..','member_names_sample.txt')) else []
  hits=[n for n in names if n in txt]
  ok(f'privacy: none of {len(names)} sampled member names appear in the payload',len(names)>500 and not hits,hits[:5])
  ok('no page errors',not errs,errs[:3])
  b.close()
f=[n for n,c in res if not c];print(f'\n{len(res)-len(f)}/{len(res)} passed');sys.exit(1 if f else 0)
