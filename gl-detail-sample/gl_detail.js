/* ===== GL detail drill-down (SAMPLE, added 12/2026): "Details" button on every GL line of the 2027 Budget Worksheet and 2027 Budget tabs.
   Shows that line's Northstar transactions for the rolling 12 months (12/01/2025–11/30/2026, GL Account Transaction Details report pulled 12/04/2026).
   Data (GLD_B64, from gl_payload.js) is gzip+base64 JSON embedded in this page, so it is encrypted with the page passcode like everything else.
   Member Sales/Receipts are shown as DAILY TOTALS (no member names or numbers); vendors are shown on Purchases. ===== */
const GLD={data:null,loading:null,line:null,q:'',type:'all',sort:{k:'d',dir:1},rows:[],shown:[]};
const gldMoney=v=>(v<0?'(':'')+Math.abs(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})+(v<0?')':'');
const gldDate=d=>d.slice(5,7)+'/'+d.slice(8,10)+'/'+d.slice(0,4);
const gldEsc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function gldLoad(){
  if(GLD.data)return GLD.data;
  if(GLD.loading)return GLD.loading;
  GLD.loading=(async()=>{
    if(typeof DecompressionStream==='undefined')throw new Error('This browser cannot open the transaction detail (needs a current Chrome, Edge, Safari or Firefox).');
    const bin=Uint8Array.from(atob(GLD_B64),c=>c.charCodeAt(0));
    const txt=await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
    GLD.data=JSON.parse(txt);return GLD.data})();
  return GLD.loading}
/* rows for one line: [dateISO, acct, type, vendor, comment, batch, postings, amount] */
function gldRowsFor(id){
  const D=GLD.data,L=D.lines[id];if(!L)return[];
  return L.d.map((_,i)=>({d:D.dates[L.d[i]],a:D.accts[L.a[i]],t:D.types[L.t[i]],v:D.vendors[L.v[i]],c:D.comments[L.c[i]],b:D.batches[L.b[i]],n:L.n[i],m:L.m[i]}))}
const gldRow=id=>WS.rows.find(r=>r.id===id);
/* Planner figure for the 11 months the planner and the detail share (Dec 2025–Oct 2026); Nov 2025 is outside the detail, Nov 2026 is not in the planner yet. */
function gldTie(id,rows){
  const r=gldRow(id);if(!r||!r.m0||!r.m0.length)return null;
  const pl=r.m0.slice(1).reduce((a,v)=>a+(v||0),0)+(r.xu||0);
  const dt=rows.filter(x=>x.d<'2026-11-01').reduce((a,x)=>a+x.m,0);
  const nov=rows.filter(x=>x.d>='2026-11-01').reduce((a,x)=>a+x.m,0);
  return {pl,dt,nov,diff:dt-pl,ok:Math.abs(dt-pl)<=1.0,xu:r.xu||0,nov25:r.m0[0]}}
function gldMonths(rows){const M={};rows.forEach(x=>{const k=x.d.slice(0,7);M[k]=(M[k]||0)+x.m});return M}
const GLD_MN=['Dec 25','Jan 26','Feb 26','Mar 26','Apr 26','May 26','Jun 26','Jul 26','Aug 26','Sep 26','Oct 26','Nov 26'],GLD_MK=['2025-12','2026-01','2026-02','2026-03','2026-04','2026-05','2026-06','2026-07','2026-08','2026-09','2026-10','2026-11'];
function gldFilter(){
  const q=GLD.q.trim().toLowerCase(),t=GLD.type;
  let a=GLD.rows.filter(x=>(t==='all'||x.t===t)&&(!q||(x.c+' '+x.v+' '+x.t+' '+x.b+' '+x.a+' '+gldDate(x.d)+' '+x.d+' '+x.m.toFixed(2)+' '+gldMoney(x.m)).toLowerCase().includes(q)));
  const k=GLD.sort.k,dir=GLD.sort.dir;
  a=a.slice().sort((x,y)=>{const p=x[k],q2=y[k];const c=typeof p==='number'?p-q2:String(p).localeCompare(String(q2));return (c||x.d.localeCompare(y.d)||x.m-y.m)*dir});
  GLD.shown=a}
function gldRender(){
  gldFilter();const a=GLD.shown,tot=a.reduce((s,x)=>s+x.m,0),multi=GLD.multi;
  const head=[['d','Date'],...(multi?[['a','GL acct']]:[]),['t','Type'],['v','Vendor'],['c','Comment'],['b','Batch'],['n','Postings'],['m','Amount']];
  $('#gld-th').innerHTML=head.map(([k,l])=>`<th class="${k==='m'||k==='n'?'r':'l'}" data-k="${k}" role="columnheader" aria-sort="${GLD.sort.k===k?(GLD.sort.dir>0?'ascending':'descending'):'none'}" tabindex="0">${l}${GLD.sort.k===k?(GLD.sort.dir>0?' ▲':' ▼'):''}</th>`).join('');
  $('#gld-tb').innerHTML=a.map(x=>`<tr><td class="l">${gldDate(x.d)}</td>${multi?`<td class="l">${gldEsc(x.a)}</td>`:''}<td class="l">${gldEsc(x.t)}</td><td class="l">${gldEsc(x.v)}</td><td class="l gld-c">${gldEsc(x.c)}</td><td class="l">${gldEsc(x.b)}</td><td class="r">${x.n>1?x.n:''}</td><td class="r${x.m<0?' neg':''}">${gldMoney(x.m)}</td></tr>`).join('')||`<tr><td class="l" colspan="${head.length}" style="padding:16px;color:var(--muted)">No transactions match.</td></tr>`;
  const all=GLD.shown.length===GLD.rows.length;
  $('#gld-count').innerHTML=`Showing <b>${a.length.toLocaleString('en-US')}</b> of ${GLD.rows.length.toLocaleString('en-US')} rows · ${all?'total':'filtered total'} <b>$${gldMoney(tot)}</b>`}
function gldClose(){const m=$('#gld-modal');if(m)m.remove();document.body.classList.remove('gld-open');if(GLD.opener&&document.contains(GLD.opener))GLD.opener.focus()}
async function gldOpen(id,opener){
  GLD.opener=opener;GLD.line=id;GLD.q='';GLD.type='all';GLD.sort={k:'d',dir:1};
  const r=gldRow(id);gldClose();GLD.opener=opener;
  document.body.insertAdjacentHTML('beforeend',`<div id="gld-modal" class="gld-ov" role="dialog" aria-modal="true" aria-label="Transaction detail for ${gldEsc(r?r.gl+' '+r.name:id)}"><div class="gld-box"><div class="gld-loading">Loading Northstar detail…</div></div></div>`);
  document.body.classList.add('gld-open');
  let D;try{D=await gldLoad()}catch(e){$('#gld-modal .gld-box').innerHTML=`<div class="gld-loading">${gldEsc(e.message||e)}</div><div style="padding:0 18px 18px"><button class="btn" id="gld-x">Close</button></div>`;$('#gld-x').onclick=gldClose;return}
  GLD.rows=gldRowsFor(id);GLD.multi=new Set(GLD.rows.map(x=>x.a)).size>1;
  const tie=gldTie(id,GLD.rows),M=gldMonths(GLD.rows),types=[...new Set(GLD.rows.map(x=>x.t))].sort();
  const tot=GLD.rows.reduce((s,x)=>s+x.m,0);
  const pr=r&&r.m0&&r.m0.length?r.m0:null;
  const tieHtml=tie?`<div class="gld-tie ${tie.ok?'ok':'bad'}"><b>${tie.ok?'✓ Ties to the planner':'Does not tie to the planner'}</b> · Dec 2025–Oct 2026 (the 11 months the planner and this detail share): planner <b>$${gldMoney(tie.pl)}</b>, Northstar detail <b>$${gldMoney(tie.dt)}</b>${tie.ok?'':`, difference <b>$${gldMoney(tie.diff)}</b>`}.${tie.xu?` The planner holds $${gldMoney(tie.xu)} of this line's Jan–Sep 2026 actual as a single lump with no monthly split; the detail shows it by month.`:''} Nov 2026 (<b>$${gldMoney(tie.nov)}</b>) is not in the planner yet; Nov 2025 is outside this detail.</div>`:'';
  const mrow=GLD_MK.map((k,i)=>`<td class="r">${gldMoney(M[k]||0)}</td>`).join('');
  const prow=pr?GLD_MK.map((k,i)=>i===11?'<td class="r mini">–</td>':`<td class="r">${gldMoney(pr[i+1]==null?0:pr[i+1])}</td>`).join(''):'';
  $('#gld-modal .gld-box').innerHTML=`<div class="gld-hd"><div><div class="gld-k">Northstar transaction detail · rolling 12 months (12/01/2025–11/30/2026)</div><div class="gld-t"><span class="mini">${gldEsc(r?r.gl:id)}</span> ${gldEsc(r?r.name:'')} <span class="mini">· ${gldEsc(r?r.sec:'')}</span></div></div><button class="btn" id="gld-x" aria-label="Close">✕ Close</button></div>
   <div class="gld-sum"><div class="gld-big"><span>12-month total (Dec 25–Nov 26)</span><b>$${gldMoney(tot)}</b></div>${tieHtml}</div>
   <div class="scroll"><table class="t gld-mt"><thead><tr><th class="l"></th>${GLD_MN.map(m=>`<th>${m}</th>`).join('')}</tr></thead><tbody><tr><td class="l">Northstar detail</td>${mrow}</tr>${pr?`<tr><td class="l">Planner (Northstar actual)</td>${prow}</tr>`:''}</tbody></table></div>
   <div class="gld-bar"><input id="gld-q" type="search" placeholder="Search vendor, comment, batch, amount, date…" aria-label="Search transactions" autocomplete="off"><select id="gld-ty" aria-label="Filter by type"><option value="all">All types</option>${types.map(t=>`<option>${gldEsc(t)}</option>`).join('')}</select><span id="gld-count" class="mini"></span><span class="bw-sp"></span><button class="btn" id="gld-csv">⬇ CSV</button><button class="btn gold" id="gld-xl">⬇ Excel</button></div>
   <div class="gld-priv mini">Member sales and member receipts are shown as one total per day (no member names or numbers). Purchases show the vendor and invoice number as posted in Northstar. Person names in free-text comments are redacted.</div>
   <div class="gld-scroll"><table class="t gld-tbl"><thead><tr id="gld-th"></tr></thead><tbody id="gld-tb"></tbody></table></div>`;
  const root=$('#gld-modal');
  $('#gld-x').onclick=gldClose;root.addEventListener('mousedown',e=>{if(e.target===root)gldClose()});
  $('#gld-q').oninput=e=>{GLD.q=e.target.value;gldRender()};$('#gld-ty').onchange=e=>{GLD.type=e.target.value;gldRender()};
  const srt=e=>{const th=e.target.closest('th[data-k]');if(!th||(e.type==='keydown'&&e.key!=='Enter'&&e.key!==' '))return;e.preventDefault();const k=th.dataset.k;GLD.sort=GLD.sort.k===k?{k,dir:-GLD.sort.dir}:{k,dir:(k==='m'||k==='n')?-1:1};gldRender()};
  $('#gld-th').addEventListener('click',srt);$('#gld-th').addEventListener('keydown',srt);
  $('#gld-csv').onclick=()=>gldCSV();$('#gld-xl').onclick=()=>gldXL();
  gldRender();$('#gld-q').focus()}
function gldTable(){const r=gldRow(GLD.line)||{gl:GLD.line,name:''};
  const hdr=['Date','GL account','Type','Vendor','Comment','Batch','Postings','Amount'];
  const body=GLD.shown.map(x=>[gldDate(x.d),x.a,x.t,x.v,x.c,x.b,x.n,x.m]);return {r,hdr,body,tot:GLD.shown.reduce((s,x)=>s+x.m,0)}}
function gldStamp(){const d=new Date(),p=n=>String(n).padStart(2,'0');return d.getFullYear()+p(d.getMonth()+1)+p(d.getDate())}
function gldFile(ext){const r=gldRow(GLD.line)||{gl:GLD.line,name:''};return `WYC-GL-detail-${r.gl}-${r.name.replace(/[^A-Za-z0-9]+/g,'-').replace(/^-|-$/g,'')}-R12-${gldStamp()}.${ext}`}
function gldCSV(){const {r,hdr,body,tot}=gldTable(),q=v=>'"'+String(v==null?'':v).replace(/"/g,'""')+'"';
  const pre=[[`WYC GL detail: ${r.gl} ${r.name}`],['Northstar GL Account Transaction Details, 12/01/2025-11/30/2026 (rolling 12 months), pulled 12/04/2026'],['Member sales/receipts are daily totals; no member names'],[]];
  const csv=[...pre,hdr,...body,[],['Total (rows shown)','','','','','','',tot.toFixed(2)]].map(a=>a.map(q).join(',')).join('\n');
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv'}));a.download=gldFile('csv');document.body.appendChild(a);a.click();a.remove()}
function gldXL(){const {r,hdr,body,tot}=gldTable();
  const A=[[`WYC GL detail: ${r.gl} ${r.name}`],['Northstar GL Account Transaction Details, 12/01/2025-11/30/2026 (rolling 12 months), pulled 12/04/2026'],['Member sales/receipts are daily totals; no member names'],[],hdr,...body];
  const ws=XLSX.utils.aoa_to_sheet(A);const n0=5;
  ws[XLSX.utils.encode_cell({r:A.length+1,c:6})]={t:'s',v:'Total'};
  ws[XLSX.utils.encode_cell({r:A.length+1,c:7})]=body.length?{t:'n',f:`SUBTOTAL(9,H${n0+1}:H${n0+body.length})`,v:Math.round(tot*100)/100}:{t:'n',v:0};
  ws['!ref']=XLSX.utils.encode_range({s:{r:0,c:0},e:{r:A.length+1,c:7}});
  for(let i=0;i<body.length;i++){const c=ws[XLSX.utils.encode_cell({r:n0+i,c:7})];if(c)c.z='#,##0.00;(#,##0.00)'}
  const tc=ws[XLSX.utils.encode_cell({r:A.length+1,c:7})];if(tc)tc.z='#,##0.00;(#,##0.00)';
  ws['!cols']=[{wch:12},{wch:10},{wch:11},{wch:34},{wch:52},{wch:15},{wch:9},{wch:14}];
  const wb=XLSX.utils.book_new();XLSX.utils.book_append_sheet(wb,ws,'GL detail');XLSX.writeFile(wb,gldFile('xlsx'))}
/* put a Details button on every GL line of the two 2027 tabs (re-checked after every re-render) */
function gldDecorate(){
  if(!GLD_B64)return;
  document.querySelectorAll('#bw-table tr[data-r], #mb-table tr[data-r]').forEach(tr=>{
    if(tr.querySelector('.gld-btn'))return;const id=tr.dataset.r;if(!GLD_HAS[id])return;
    const td=tr.querySelector('td.l');if(!td)return;
    td.insertAdjacentHTML('beforeend',` <button type="button" class="gld-btn" data-id="${gldEsc(id)}" title="Show this line's Northstar transactions, rolling 12 months" aria-label="Details: Northstar transactions for ${gldEsc(id)}">Details</button>`)})}
const GLD_HAS={};
(function(){
  try{const ids=GLD_IDS;ids.forEach(i=>GLD_HAS[i]=1)}catch(e){}
  document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('.gld-btn');if(!b)return;e.preventDefault();e.stopPropagation();gldOpen(b.dataset.id,b)},true);
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('#gld-modal'))gldClose()});
  let t=null;const sched=()=>{if(t)return;t=setTimeout(()=>{t=null;gldDecorate()},60)};
  new MutationObserver(sched).observe(document.body,{childList:true,subtree:true});sched()})();
