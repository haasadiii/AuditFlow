"""V3 star model and self-contained Plotly HTML dashboard."""

from pathlib import Path
import json
import pandas as pd
from auditflow.screening.bi_export import export
from auditflow.screening.dashboard_data import load_bundle
from plotly.subplots import make_subplots
import plotly.graph_objects as go
from plotly.io import to_html

ROOT = Path(__file__).resolve().parents[2]


def build(out=ROOT / "outputs_v3", dest=ROOT / "powerbi/annual/data"):
    out = Path(out)
    dest = Path(dest)
    counts = export(out, dest)
    s, t = load_bundle(out)
    d = t["transactions"]
    e = t["exceptions"]
    p = t["monthly"]
    a = pd.read_csv(out / "annual.csv")
    f = pd.read_csv(dest / "FactTransaction.csv")
    f = f.merge(
        d[["transaction_id", "fiscal_year", "source_file", "data_origin"]],
        on="transaction_id",
        validate="one_to_one",
    )
    f.to_csv(dest / "FactTransaction.csv", index=False)
    for name, file in [
        ("FactAnnual", "annual.csv"),
        ("FactAnnualSupplier", "annual_suppliers.csv"),
        ("RepeatedReferences", "repeated_references.csv"),
    ]:
        x = pd.read_csv(out / file)
        x.to_csv(dest / f"{name}.csv", index=False)
        counts[name] = len(x)
    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=(
            "Monthly signed and positive expenditure (GBP m)",
            "Finding pairs by rule",
            "Top 10 suppliers — eligible positive GBP m",
            "Finding severity",
        ),
        vertical_spacing=0.16,
        horizontal_spacing=0.18,
    )
    fig.add_trace(go.Scatter(x=p.month, y=p.signed_minor / 1e8, name="Signed"), row=1, col=1)
    fig.add_trace(
        go.Scatter(x=p.month, y=p.positive_minor / 1e8, name="Eligible positive"), row=1, col=1
    )
    mat = t["test_matrix"]
    fig.add_trace(go.Bar(x=mat.test_id, y=mat.exceptions, name="Finding pairs"), row=1, col=2)
    sup = t["suppliers"].nlargest(10, "positive_minor").sort_values("positive_minor")
    fig.add_trace(
        go.Bar(
            x=sup.positive_minor / 1e8,
            y=sup.supplier,
            orientation="h",
            name="Supplier",
            hovertemplate="%{y}<br>GBP %{x:.2f}m",
        ),
        row=2,
        col=1,
    )
    sev = e.severity.value_counts()
    fig.add_trace(go.Bar(x=sev.index, y=sev.values, name="Severity"), row=2, col=2)
    fig.update_layout(
        height=850, template="plotly_white", margin=dict(l=230, r=35, t=65, b=50), showlegend=True
    )
    fig.update_xaxes(tickangle=-45, row=1, col=1)
    html = (
        f'<!doctype html><meta charset="utf-8"><title>AuditFlow 3.0</title><style>body{{font:16px Arial;color:#18384d;margin:32px}}.k{{display:flex;gap:32px;flex-wrap:wrap}}.k div{{padding:14px;background:#edf5f5}}table{{border-collapse:collapse}}td,th{{padding:7px;border:1px solid #ddd}}</style><h1>AuditFlow 3.0 | Published expenditure</h1><p>Real York published files. External completeness not certified; candidates are not proof of error or fraud.</p><div class="k"><div>Rows<br><b>{s["rows"]:,}</b></div><div>Signed GBP<br><b>£{s["signed_minor"] / 100:,.2f}</b></div><div>Finding pairs<br><b>{s["findings"]:,}</b></div><div>Distinct flagged<br><b>{s["flagged_rows"]:,}</b></div></div>'
        + to_html(fig, full_html=False, include_plotlyjs=True)
        + "<h2>Annual controls (minor units)</h2>"
        + a.to_html(index=False, escape=True)
        + "<h2>Population checks</h2>"
        + t["population_controls"].to_html(index=False, escape=True)
        + "<h2>Period candidates</h2>"
        + t["period_exceptions"].to_html(index=False, escape=True)
        + "<h2>Synthetic bank/GL — separate fixture only</h2>"
        + t["reconciliation"].to_html(index=False, escape=True)
        + "<p>Complete transaction and finding evidence is in outputs_v3 CSVs and SQLite. Use Streamlit for searchable review when installed.</p>"
    )
    (out / "dashboard_v3.html").write_text(html, encoding="utf-8")
    (out / "bi_counts.json").write_text(json.dumps(counts, indent=2))
    return counts


if __name__ == "__main__":
    print(build())
