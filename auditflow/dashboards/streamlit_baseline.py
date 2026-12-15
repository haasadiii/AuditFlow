"""V1 dashboard: streamlit run auditflow/dashboards/streamlit_baseline.py. Reads immutable output; review state is not written."""

from pathlib import Path
import json
import pandas as pd
import streamlit as st
import plotly.express as px

ROOT = Path(__file__).resolve().parents[2] / "examples/baseline"
st.set_page_config(page_title="AuditFlow", layout="wide")
st.title("AuditFlow | Transaction review")
s = json.loads((ROOT / "summary.json").read_text())
st.warning(
    f"Scope: {s['scope']}. Review candidates only; not audit assurance. Bank/GL is synthetic."
)


@st.cache_data
def read(name, mtime):
    return pd.read_csv(ROOT / f"{name}.csv", keep_default_na=False)


def load(name):
    return read(name, (ROOT / f"{name}.csv").stat().st_mtime_ns)


d = load("transactions")
e = load("exceptions")
m = load("test_matrix")
r = load("reconciliation")
sup = load("suppliers")
a, b, c, dq = st.columns(4)
a.metric("Loaded rows", s["rows"])
b.metric("Signed GBP", f"£{s['signed_minor'] / 100:,.2f}")
c.metric("Flagged rows", s["flagged_rows"])
dq.metric("Invalid rows", s["invalid_rows"])
left, right = st.columns(2)
left.plotly_chart(
    px.bar(e.groupby("test_id").size().reset_index(name="findings"), x="test_id", y="findings"),
    use_container_width=True,
)
right.plotly_chart(
    px.bar(e.groupby("severity").size().reset_index(name="findings"), x="severity", y="findings"),
    use_container_width=True,
)
left, right = st.columns(2)
left.plotly_chart(
    px.bar(
        sup.sort_values("positive_minor", ascending=False).head(10),
        x="positive_minor",
        y="supplier",
        orientation="h",
        labels={"positive_minor": "Positive spend (pence)"},
    ),
    use_container_width=True,
)
right.plotly_chart(
    px.bar(
        d.groupby("month", as_index=False).amount_gbp.sum(),
        x="month",
        y="amount_gbp",
        title="Observed monthly extract only",
    ),
    use_container_width=True,
)
st.subheader("Exception drill-down")
tests = st.multiselect("Test", sorted(e.test_id.unique()), default=sorted(e.test_id.unique()))
sev = st.multiselect("Severity", sorted(e.severity.unique()), default=sorted(e.severity.unique()))
filtered = e[e.test_id.isin(tests) & e.severity.isin(sev)]
st.dataframe(filtered, use_container_width=True)
st.download_button(
    "Download filtered exceptions", filtered.to_csv(index=False), "filtered_exceptions.csv"
)
st.subheader("Coverage and review status")
st.dataframe(m[["test_id", "name", "status", "exceptions"]])
st.dataframe(e.groupby(["review_status", "resolution_status"]).size().reset_index(name="findings"))
st.subheader("Synthetic reconciliation")
st.metric("Signed bank minus ledger (GBP)", f"£{s['bank_gl_difference_minor'] / 100:,.2f}")
st.dataframe(r)
