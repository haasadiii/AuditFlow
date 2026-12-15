"""Self-contained aggregate demonstration from executed data; no hard-coded metrics."""

import json
import pandas as pd
from auditflow.app.core import ROOT


def build():
    p = ROOT / "outputs_v4"
    s = json.loads((p / "summary.json").read_text())
    m = pd.read_csv(ROOT / "outputs_v3/monthly.csv")
    a = pd.read_csv(ROOT / "outputs_v3/annual.csv")
    matrix = pd.read_csv(p / "procedure_matrix.csv")
    m["fiscal_year"] = m.fiscal_year.astype(str)
    data = {
        "summary": {k: v for k, v in s.items() if k != "source_manifest"},
        "monthly": json.loads(
            m[["month", "fiscal_year", "signed_minor", "positive_minor"]].to_json(orient="records")
        ),
        "annual": json.loads(a[["fiscal_year", "rows", "signed_minor"]].to_json(orient="records")),
        "procedures": json.loads(
            matrix[["test_id", "name", "status", "exceptions"]].to_json(orient="records")
        ),
    }
    j = json.dumps(data).replace("<", "\\u003c")
    page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>AuditFlow V4 | Executive demonstration</title><style>body{margin:0;background:#eff3f5;color:#18364a;font:15px system-ui}header{background:#132d40;color:white;padding:28px 5%}header small{letter-spacing:2px;color:#a8d7dc}h1{font-size:30px;margin:6px 0}main{max-width:1120px;margin:auto;padding:20px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}.card,section{background:white;border:1px solid #d5e0e5;border-radius:10px;padding:18px;margin:0 0 16px}.card strong{display:block;font-size:27px;color:#167d81;margin-top:8px}h2{font-size:20px}p{line-height:1.55}.bar{height:12px;background:#16858b;border-radius:3px}label,select{margin:4px;padding:8px}table{border-collapse:collapse;width:100%;font-size:13px}td,th{text-align:left;border-bottom:1px solid #dde5e8;padding:8px}th{background:#edf4f6}.muted{color:#536b79;font-size:13px}.notice{background:#fff3dc;padding:12px}.row{display:grid;grid-template-columns:86px 1fr 100px;align-items:center;gap:8px;margin:5px 0;font-size:12px}footer{padding:20px;text-align:center;color:#536b79}</style><header><small> AUDITFLOW / V4 PROFESSIONAL </small><h1>Executive financial analytics</h1><p>City of York Council published expenditure • FY 2024/25–2025/26</p><p>Hamid Asadi · University of Luxembourg · Independent AI-assisted portfolio</p></header><main><div id="kpi" class="grid"></div><section><h2>Financial-year reconciliation</h2><div id="annual"></div><p class="muted">The supplied files reconcile to the cleaned population. Not a council-ledger completeness attestation.</p></section><section><h2>Monthly expenditure</h2><label>Financial year <select id="year"><option value="all">Both years</option><option>2024</option><option>2025</option></select></label><label>Metric <select id="metric"><option value="signed_minor">Net</option><option value="positive_minor">Positive</option></select></label><div id="monthly"></div></section><section><h2>Procedure evidence</h2><label>Filter <select id="filter"><option value="all">All</option><option value="A">Exploratory</option><option value="T">Historical</option></select></label><div id="matrix"></div></section><section><h2>Configured review and sampling</h2><div id="risk"></div><div id="sample"></div><p class="notice">The 876 frozen V3.1 P1 records remain unchanged. V4 configurable High is a different heuristic. No labelled real-world fraud outcomes are available. Reference and peer indicators overlap historical evidence.</p></section></main><footer>Public aggregate data only · No formal audit assurance · Offline demonstration, not upload application</footer><script>const D=__DATA__,s=D.summary,$=x=>document.getElementById(x),n=x=>Number(x).toLocaleString('en-GB'),gb=x=>new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP'}).format(x/100);function e(t,v){let a=document.createElement(t);if(v!==undefined)a.textContent=v;return a}function tab(id,rows){let z=$(id);z.replaceChildren();let t=e('table'),h=e('tr'),ks=Object.keys(rows[0]);ks.forEach(k=>h.append(e('th',k)));t.append(h);rows.forEach(r=>{let tr=e('tr');ks.forEach(k=>tr.append(e('td',r[k])));t.append(tr)});z.append(t)}function k(label,value){let b=e('div');b.className='card';b.append(e('div',label),e('strong',value));$('kpi').append(b)}k('Records',n(s.source_rows));k('Net expenditure',new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP',notation:'compact',maximumFractionDigits:1}).format(s.processed_gbp_minor/100));k('Frozen P1',n(s.v31_p1));k('Evidence pairs',n(s.evidence_pairs));k('Exploratory pairs',n(s.exploratory_pairs));k('Configured High',n(s.new_high_rows));tab('annual',D.annual.map(x=>({year:x.fiscal_year,records:n(x.rows),net:gb(x.signed_minor)})));function month(){let rows=D.monthly.filter(x=>$('year').value==='all'||x.fiscal_year===$('year').value),key=$('metric').value,max=Math.max(...rows.map(x=>Math.abs(x[key])));$('monthly').replaceChildren();rows.forEach(r=>{let b=e('div');b.className='row';let track=e('div'),bar=e('div');bar.className='bar';bar.style.width=(Math.abs(r[key])/max*100)+'%';track.append(bar);b.append(e('span',r.month),track,e('span',gb(r[key])));$('monthly').append(b)})}function matrix(){tab('matrix',D.procedures.filter(x=>$('filter').value==='all'||x.test_id.startsWith($('filter').value)).map(x=>({procedure:x.test_id+' '+x.name,status:x.status,pairs:n(x.exceptions)})))}$('year').onchange=$('metric').onchange=month;$('filter').onchange=matrix;month();matrix();tab('risk',[{route:'Configured High',records:n(s.new_high_rows)},{route:'Other review',records:n(s.new_review_rows)},{route:'No targeted signal',records:n(s.no_targeted_signal_rows)}]);tab('sample',[{method:s.sample.method,seed:s.sample.seed,selected:n(s.sample.selected_rows),absolute_value:gb(s.sample.selected_absolute_minor)}]);</script></html>""".replace(
        "__DATA__", j
    )
    (p / "dashboard.html").write_text(page)
    return p / "dashboard.html"


if __name__ == "__main__":
    print(build())
