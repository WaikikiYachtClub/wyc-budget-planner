"""Build the SAMPLE planner (plain html) from a src_real-style directory + GL detail files.  usage: build_sample.py <src_dir> <out_plain_html>
Same inlining as mockup/src_real/build.py, plus gl_payload.js + gl_detail.js (+ style_gld.css). Never writes into src_dir."""
import pathlib,sys
d=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);w=pathlib.Path(__file__).parent
R=lambda p:pathlib.Path(p).read_text()
h=R(d/'shell.html')
h=h.replace('/*CSS*/',R(d/'style.css')+'\n'+R(w/'style_gld.css'))
h=h.replace('/*CHARTJS*/',R(d/'chart.umd.min.js'))
h=h.replace('/*XLSX*/',R(d/'xlsx.mini.min.js'))
app='\n'.join(R(d/f) for f in ['data.js','real.js','model.js','ui.js','real_ui.js'])+'\n'+R('/workspace/wyc/budget-planner/private/ws_data_gl.js')+'\n'+R(d/'budget_ws.js')+'\nconst PAY='+R('/workspace/wyc/payroll/payroll_ws.json')+';\n'+R(d/'payroll_ws.js')+'\n'+R(d/'rolling12.js')+'\n'+R(d/'m27.js')+'\n'+R(d/'inc.js')+'\n'+R(d/'saving.js')+'\n'+R(w/'gl_payload.js')+'\n'+R(w/'gl_detail.js')
h=h.replace('/*APP*/',app)
out.write_text(h);print('built',len(h))
