"""Offline, dependency-free release dashboard from audited aggregate outputs.
Run `python -m v31.dashboard` after the calibrated run. No row-level supplier data embedded.
"""

from pathlib import Path
import argparse, html, json
import pandas as pd
from auditflow.calibration.routing import ROOT

NAMES = {
    "T01": "Exact repeats",
    "T02": "Potential duplicates",
    "T03": "Supplier name aliases",
    "T04": "Round amounts",
    "T05": "Threshold proximity",
    "T06": "Supplier concentration",
    "T07": "Unusual dates",
    "T08": "Amount outliers",
    "T09": "Invalid fields",
    "T10": "Posting frequency",
    "T11": "Period change",
    "T12": "Classification",
    "T13": "Potential splits",
    "T14": "Benford (not applicable)",
}


def build(
    out=ROOT / "outputs_v31", dest=ROOT / "release/dashboard.html", base=ROOT / "baseline/v3"
):
    out, base, dest = Path(out), Path(base), Path(dest)
    s = json.loads((out / "summary.json").read_text())
    v3 = json.loads((base / "summary.json").read_text())
    c = pd.read_csv(out / "rule_comparison.csv")
    r = pd.read_csv(out / "routing_totals.csv")
    m = pd.read_csv(base / "monthly.csv")
    a = pd.read_csv(base / "annual.csv")
    pc = pd.read_csv(base / "population_controls.csv")
    assert (
        c.original_pairs.sum() == s["original_pairs"]
        and c.targeted_pairs.sum() == s["targeted_pairs"]
        and r.rows.sum() == s["rows"]
        and r.signed_minor.sum() == s["signed_minor"]
        and pc.difference.eq(0).all()
    )
    count = lambda x: f"{int(x):,}"
    gbp = lambda x: f"£{int(x) / 100:,.2f}"
    rate = lambda x: f"{x / s['rows']:.2%}"
    mx = max(c.original_pairs.max(), c.targeted_pairs.max(), 1)
    rule_rows = []
    for z in c.itertuples():
        name = html.escape(NAMES[z.test_id])
        flag = ' data-zero="true"' if z.original_pairs == 0 and z.targeted_pairs == 0 else ""
        rule_rows.append(
            f"""<tr{flag}><th scope="row"><span class="rule-id">{z.test_id}</span> {name}</th><td class="barcell"><div class="barline"><div class="bar original" style="width:{100 * z.original_pairs / mx:.3f}%"></div><span>{count(z.original_pairs)}</span></div><div class="barline"><div class="bar targeted" style="width:{100 * z.targeted_pairs / mx:.3f}%"></div><span>{count(z.targeted_pairs)}</span></div></td><td class="num">{count(z.original_context)}</td><td class="num">{count(z.new_targeted)}</td></tr>"""
        )
    annual = "".join(
        f'<tr><th scope="row">{x.fiscal_year}/{str(x.fiscal_year + 1)[-2:]}</th><td>{count(x.rows)}</td><td>{gbp(x.positive_minor)}</td><td>{gbp(x.credit_minor)}</td><td>{gbp(x.signed_minor)}</td></tr>'
        for x in a.itertuples()
    )
    route = []
    for name in ["P1", "P2", "Context only", "No rule signal"]:
        q = r[r.route.eq(name)]
        route.append(
            f'<tr><th scope="row">{name}</th><td>{count(q.rows.sum())}</td><td>{rate(q.rows.sum())}</td><td>{gbp(q.signed_minor.sum())}</td><td>{count(q.loc[q.reference_integrity, "rows"].sum())}</td></tr>'
        )
    months = [
        {
            "month": str(x.month),
            "signed": round(x.signed_minor / 1e8, 5),
            "positive": round(x.positive_minor / 1e8, 5),
            "rows": int(x.rows),
        }
        for x in m.itertuples()
    ]
    monthly_table = "".join(
        f'<tr><th scope="row">{x.month}</th><td>{count(x.rows)}</td><td>{gbp(x.positive_minor)}</td><td>{gbp(x.signed_minor)}</td></tr>'
        for x in m.itertuples()
    )
    page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>AuditFlow 3.1 | Audit analytics</title>
<style>
:root{--ink:#132b3b;--muted:#526777;--line:#dce5e9;--paper:#fff;--bg:#f4f7f8;--teal:#086f75;--blue:#245b79;--old:#a5753b;--amber:#fff5e3}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}header{background:#102e40;color:#fff;padding:22px max(24px,calc((100vw - 1200px)/2));border-bottom:5px solid #24a69e}.brand{font-weight:750;letter-spacing:.07em;font-size:13px;text-transform:uppercase;color:#bce9e5}.hero{max-width:1180px;margin:0 auto;padding:32px 24px 12px}.hero h1{font-size:clamp(28px,4.2vw,42px);line-height:1.13;margin:0 0 12px;letter-spacing:-.03em}h2{font-size:21px;line-height:1.25;margin:0 0 8px;letter-spacing:-.018em}h3{font-size:16px;margin:0 0 5px}p{margin:0 0 12px}.muted{color:var(--muted)}.eyebrow{font-size:11px;letter-spacing:.09em;text-transform:uppercase;font-weight:750;color:var(--teal);margin:0 0 8px}.hero .muted{max-width:900px}.main{max-width:1180px;margin:0 auto;padding:0 24px 40px}.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:14px 0 16px}.kpi,.panel{border:1px solid var(--line);border-radius:11px;background:var(--paper)}.kpi{padding:18px 16px}.kpi strong{display:block;font-size:clamp(22px,3vw,30px);letter-spacing:-.035em;font-variant-numeric:tabular-nums;line-height:1.25}.kpi span{display:block;color:var(--muted);font-size:12px}.kpi .label{font-weight:700;color:var(--ink);font-size:13px;margin-bottom:8px}.note{background:#e8f3f2;border-left:4px solid var(--teal);padding:14px 16px;margin:14px 0 20px;border-radius:4px}.warning{background:var(--amber);border-left:4px solid var(--old)}.panel{padding:20px;margin:0 0 16px}.twocol{display:grid;grid-template-columns:1fr 1fr;gap:16px}.twocol>.panel{min-width:0}.rate{display:grid;grid-template-columns:minmax(135px,1fr) 2fr 68px;align-items:center;gap:10px;margin:15px 0}.track{height:13px;background:#e8eef0;border-radius:3px;overflow:hidden}.track div{height:100%;border-radius:3px}.original{background:var(--old)}.targeted{background:var(--teal)}.combined{background:var(--blue)}.rate b{text-align:right;font-variant-numeric:tabular-nums}.tabs{display:flex;flex-wrap:wrap;gap:7px;margin:12px 0}.tabs button{border:1px solid #b7c8ce;background:#fff;color:var(--ink);padding:8px 11px;border-radius:6px;cursor:pointer;font:inherit;font-weight:650;font-size:13px}.tabs button[aria-pressed=true]{background:var(--teal);border-color:var(--teal);color:white}button:focus-visible,summary:focus-visible,a:focus-visible{outline:3px solid #d59b44;outline-offset:3px}.tablewrap{overflow-x:auto;margin-top:12px}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;white-space:nowrap;padding:9px 10px;border-bottom:1px solid var(--line);font-size:13px}thead th{background:#f0f5f6;color:#415969;font-size:12px;text-transform:uppercase;letter-spacing:.025em}th:first-child,td:first-child{text-align:left}tbody th{font-weight:600}.rule-id{display:inline-block;color:var(--muted);font-size:11px;margin-right:5px}.barcell{min-width:220px;width:43%}.barline{display:flex;gap:6px;align-items:center;margin:3px 0}.barline span{font-size:11px;color:var(--muted);min-width:48px;text-align:right}.bar{height:8px;min-width:0;border-radius:2px}.legend{display:flex;gap:15px;flex-wrap:wrap;margin:10px 0;color:var(--muted);font-size:12px}.legend i{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:5px}.chart{width:100%;min-height:220px}.chart svg{width:100%;height:auto;display:block}.chart text{font-family:system-ui,sans-serif;fill:var(--muted);font-size:12px}.chart circle:focus{outline:none;stroke:#0c3344;stroke-width:3}.caption{font-size:12px;color:var(--muted);margin:8px 0}.metric{font-size:26px;font-weight:750;letter-spacing:-.03em}.details{font-size:13px}summary{cursor:pointer;font-weight:650;color:var(--teal)}footer{border-top:1px solid var(--line);padding:20px 24px;color:var(--muted);font-size:12px;max-width:1180px;margin:auto}a{color:var(--teal)}@media(max-width:850px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.twocol{grid-template-columns:1fr}.hero{padding-top:23px}.panel{padding:16px}}@media(max-width:480px){.main,.hero{padding-left:12px;padding-right:12px}.kpi{padding:12px 10px}.kpi strong{font-size:22px}.rate{grid-template-columns:110px 1fr 60px;font-size:12px}.panel{padding:12px}.hero h1{font-size:30px}}@media print{body{background:white}header{background:white;color:var(--ink);border-bottom:2px solid var(--teal)}.brand{color:var(--teal)}.panel,.kpi{break-inside:avoid}.tabs{display:none}}
</style></head><body><header><div class="brand">AuditFlow / 3.1 &nbsp;·&nbsp; Financial control analytics</div><div>Independent portfolio · Hamid Asadi · University of Luxembourg</div></header>
<section class="hero"><p class="eyebrow">City of York Council · FY 2024/25–2025/26</p><h1>From broad screening<br>to defensible review priorities</h1><p class="muted">The same two real published expenditure files. Transparent comparison of original findings, recalibrated targeted review and reference-integrity evidence. No confirmed misstatements or fraud.</p></section><main class="main">"""
    page += f"""<section class="kpis" aria-label="Population and review metrics"><div class="kpi"><span class="label">Published records</span><strong>{count(s["rows"])}</strong><span>24 observed months</span></div><div class="kpi"><span class="label">Net expenditure</span><strong>£{s["signed_minor"] / 1e8:,.2f}m</strong><span>GBP, excludes VAT</span></div><div class="kpi"><span class="label">Targeted review</span><strong>{rate(s["targeted_rows"])}</strong><span>{count(s["targeted_rows"])} distinct records</span></div><div class="kpi"><span class="label">P1 priority</span><strong>{count(s["p1_rows"])}</strong><span>Isolated, corroborated candidates</span></div></section>
<div class="note"><b>Evidence retained:</b> all {count(s["original_pairs"])} original findings, plus {count(s["all_evidence_pairs"] - s["original_pairs"])} new calibrated pairs. Context and legacy-high findings remain open. No target reduction was imposed.</div><div class="twocol"><section class="panel"><p class="eyebrow">01 / Review routing</p><h2>One population, separate queues</h2><p class="caption">Percentages use all {count(s["rows"])} source records; queues overlap.</p>"""
    for label, key, cls in [
        ("Original V3", "original_flagged_rows", "original"),
        ("Targeted V3.1", "targeted_rows", "targeted"),
        ("Reference integrity", "reference_conflict_rows", "combined"),
        ("Targeted OR reference", "reference_or_targeted_rows", "combined"),
    ]:
        page += f'<div class="rate"><span>{label}</span><div class="track" aria-hidden="true"><div class="{cls}" style="width:{100 * s[key] / s["rows"]:.3f}%"></div></div><b>{rate(s[key])}</b></div>'
    page += f"""<p class="caption">The combined queue is {count(s["reference_or_targeted_rows"])} distinct records, not the sum of the two queues. {count(s["reference_overlap_targeted"])} are in both.</p></section><section class="panel"><p class="eyebrow">02 / Reference integrity</p><h2>Repeated ID ≠ repeated payment</h2><div class="metric">{count(s["reference_conflict_groups"])} groups</div><p>{count(s["reference_conflict_rows"])} rows share references in FY 2024/25. Every group has two different entry dates; {count(s["reference_conflict_distinct_supplier_groups"])} also have different normalized suppliers. None is automatically collapsed.</p><p class="caption">Coherent multi-line units require a consistent source file, reference, supplier and date. Conflicting references stay isolated and are independently reviewed. A reference does not prove invoice identity.</p></section></div>
<section class="panel"><p class="eyebrow">03 / Screening comparison</p><h2>Original signals vs targeted review</h2><p class="muted">Counts are transaction–test pairs. The context column retains original pairs not selected by the narrower rules. New pairs remain traceable.</p><div class="legend"><span><i class="original"></i>Original V3</span><span><i class="targeted"></i>Targeted V3.1</span></div><div class="tabs" role="group" aria-label="Rule table filter"><button type="button" id="rules-all" aria-pressed="true">All 14 rules</button><button type="button" id="rules-hit" aria-pressed="false">Rules with signals</button></div><div class="tablewrap"><table id="rule-table"><thead><tr><th>Rule</th><th>Original / targeted</th><th>Original context</th><th>New targeted</th></tr></thead><tbody>{"".join(rule_rows)}</tbody></table></div><p class="caption">T14 is not applicable due to threshold-censored source data. T05 and T13 use illustrative thresholds; no council policy inferred.</p></section>
<section class="panel"><p class="eyebrow">04 / Period analytics</p><h2>Monthly expenditure and record volume</h2><p class="muted">Observed 24-month coverage; external ledger completeness is not independently attested.</p><div class="tabs" role="group" aria-label="Monthly metric"><button type="button" data-metric="signed" aria-pressed="true">Net GBP m</button><button type="button" data-metric="positive" aria-pressed="false">Positive GBP m</button><button type="button" data-metric="rows" aria-pressed="false">Record count</button></div><div class="chart" id="monthly-chart" role="img" aria-label="Monthly net expenditure"></div><p class="caption" id="chart-caption" aria-live="polite"></p><details class="details"><summary>Show monthly data table</summary><div class="tablewrap"><table><thead><tr><th>Month</th><th>Records</th><th>Positive GBP</th><th>Net GBP</th></tr></thead><tbody>{monthly_table}</tbody></table></div></details><div class="tablewrap"><table><thead><tr><th>Fiscal year</th><th>Records</th><th>Positive GBP</th><th>Credits GBP</th><th>Net GBP</th></tr></thead><tbody>{annual}</tbody></table></div></section>
<section class="panel"><p class="eyebrow">05 / Workpaper control</p><h2>Mutually exclusive transaction routing</h2><p class="caption">Reference integrity is an overlapping control dimension; signed exposure is counted once per route, not a financial loss estimate.</p><div class="tablewrap"><table><thead><tr><th>Route</th><th>Records</th><th>Population</th><th>Signed value</th><th>Also reference integrity</th></tr></thead><tbody>{"".join(route)}</tbody></table></div><p class="caption">All {count(s["rows"])} records and {gbp(s["signed_minor"])} reconcile. All 10 original file-level controls have zero differences.</p></section>
<div class="twocol"><section class="panel"><p class="eyebrow">06 / Evidence & limitations</p><h2>Review, not assurance</h2><p>P1: mandatory integrity issues or a mutually unique, same-day, distinct-reference positive posting-total match with complete allocation context, no known reference conflict and configured value floor. P2: remaining targeted signals. Legacy High: all {count(s["old_high_pairs"])} original High pairs remain separately reviewable.</p><p class="caption">No invoice, purchase order, approved policy, settlement evidence or authoritative supplier ID. Same-day entries may be valid. Thresholds require reviewer approval and are not fraud probabilities.</p></section><section class="panel"><p class="eyebrow">07 / Separate synthetic fixture</p><h2>Bank-to-GL reconciliation</h2><div class="metric">£0.00</div><p>Unallocated control variance for the 16-record synthetic fixture. Original signed difference: {gbp(v3["bank_gl_difference_minor"])}. Outstanding items remain unresolved.</p><p class="caption">Synthetic records are excluded from all real expenditure and screening KPIs. Python/SQLite executed; native Streamlit, DuckDB, Power BI and Alteryx not verified.</p></section></div>
</main><footer>AuditFlow 3.1 · City of York Council, <a href="https://data.yorkopendata.org/dataset/all-payments-to-suppliers">All Payments to Suppliers</a> (Open Government Licence 2.0) · AI-assisted independent portfolio · No audit assurance · Offline demonstration, aggregate data only.</footer>
<script>const months={json.dumps(months, separators=(",", ":"))};</script>"""
    page += """<script>
(function(){"use strict"; const fmt=new Intl.NumberFormat('en-GB',{maximumFractionDigits:2});
 const buttons=[...document.querySelectorAll('[data-metric]')]; const chart=document.getElementById('monthly-chart');
 const labels={signed:'Net expenditure (GBP m)',positive:'Positive expenditure (GBP m)',rows:'Transaction records'};
 function render(metric){const W=1040,H=255,l=62,r=18,t=20,b=45, vals=months.map(x=>x[metric]);const max=Math.ceil(Math.max(...vals)/(metric==='rows'?1000:10))*(metric==='rows'?1000:10);const x=i=>l+(W-l-r)*i/(vals.length-1);const y=v=>t+(H-t-b)*(1-v/max);let parts=[`<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">`];for(let j=0;j<=4;j++){let v=max*j/4,yy=y(v);parts.push(`<line x1="${l}" x2="${W-r}" y1="${yy}" y2="${yy}" stroke="#dce5e9"/><text x="${l-10}" y="${yy+4}" text-anchor="end">${fmt.format(v)}</text>`)}for(let i=0;i<months.length;i+=3){parts.push(`<text x="${x(i)}" y="${H-15}" text-anchor="middle">${months[i].month}</text>`)}let mid=(x(11)+x(12))/2;parts.push(`<line x1="${mid}" x2="${mid}" y1="${t}" y2="${H-b}" stroke="#a3b6be" stroke-dasharray="5 5"/>`);let line=vals.map((v,i)=>`${x(i)},${y(v)}`).join(' ');parts.push(`<polyline points="${line}" fill="none" stroke="#086f75" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`);vals.forEach((v,i)=>parts.push(`<circle cx="${x(i)}" cy="${y(v)}" r="3.5" fill="#086f75" stroke="white" stroke-width="1"><title>${months[i].month}: ${fmt.format(v)}${metric==='rows'?' records':' GBP m'}</title></circle>`));parts.push('</svg>');chart.innerHTML=parts.join('');chart.setAttribute('aria-label',labels[metric]);document.getElementById('chart-caption').textContent=labels[metric]+' · dashed line = fiscal-year boundary · monthly details available in the table.';buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.metric===metric)));}
 buttons.forEach(b=>b.addEventListener('click',()=>render(b.dataset.metric)));render('signed');
 const all=document.getElementById('rules-all'),hit=document.getElementById('rules-hit');function ruleFilter(only){document.querySelectorAll('#rule-table tbody tr[data-zero]').forEach(r=>r.hidden=only);all.setAttribute('aria-pressed',String(!only));hit.setAttribute('aria-pressed',String(only));}all.addEventListener('click',()=>ruleFilter(false));hit.addEventListener('click',()=>ruleFilter(true));
})();</script></body></html>"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page, encoding="utf-8")
    return dest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "outputs_v31")
    ap.add_argument("--dest", type=Path, default=ROOT / "release/dashboard.html")
    args = ap.parse_args()
    print(build(args.out, args.dest))
