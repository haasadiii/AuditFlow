"""V3 dashboard: streamlit run auditflow/dashboards/streamlit_annual.py; AUDITFLOW_OUTPUT selects the dataset folder."""

import os
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
from auditflow.screening.dashboard_data import load_bundle, filter_exceptions

ROOT = Path(os.environ.get("AUDITFLOW_OUTPUT", Path(__file__).resolve().parents[2] / "outputs_v3"))
st.set_page_config(page_title="AuditFlow 3.0", layout="wide")
st.title("AuditFlow 3.0 | Transaction review")
try:
    s, t = load_bundle(ROOT)
except (OSError, ValueError, AssertionError) as e:
    st.error(f"Data contract failed: {e}")
    st.stop()
st.warning(
    f"{s['scope']} | Observed file controls: {s['observed_file_controls_pass']}; external completeness not certified | Review candidates, not audit assurance. Bank/GL is synthetic."
)
cols = st.columns(4)
for c, (label, val) in zip(
    cols,
    [
        ("Loaded rows", s["rows"]),
        ("Signed GBP", f"£{s['signed_minor'] / 100:,.2f}"),
        ("Distinct flagged rows", s["flagged_rows"]),
        ("Invalid rows", s["invalid_rows"]),
    ],
):
    c.metric(label, val)
overview, review, recon = st.tabs(
    ["Audit overview", "Exception evidence", "Synthetic reconciliation"]
)
with overview:
    e = t["exceptions"]
    m = t["monthly"].copy()
    m["signed GBP"] = pd.to_numeric(m.signed_minor, errors="coerce") / 100
    m["positive GBP"] = pd.to_numeric(m.positive_minor, errors="coerce") / 100
    a, b = st.columns(2)
    a.plotly_chart(
        px.bar(e.groupby("test_id").size().reset_index(name="findings"), x="test_id", y="findings"),
        use_container_width=True,
    )
    b.plotly_chart(
        px.bar(
            e.groupby("severity").size().reset_index(name="findings"), x="severity", y="findings"
        ),
        use_container_width=True,
    )
    st.plotly_chart(
        px.line(
            m,
            x="month",
            y=["signed GBP", "positive GBP"],
            markers=True,
            title="Monthly observed / certified scope",
        ),
        use_container_width=True,
    )
    st.dataframe(m, use_container_width=True)
    st.subheader("Period review candidates (separate grain)")
    st.dataframe(t["period_exceptions"])
    sup = t["suppliers"].copy()
    sup["positive GBP"] = sup.positive_minor / 100
    st.plotly_chart(
        px.bar(sup.nlargest(10, "positive_minor"), x="positive GBP", y="supplier", orientation="h"),
        use_container_width=True,
    )
    st.dataframe(t["population_controls"])
    st.dataframe(t["test_matrix"])
with review:
    e = t["exceptions"]
    tests = st.multiselect("Test", sorted(e.test_id.unique()), default=sorted(e.test_id.unique()))
    sev = st.multiselect(
        "Severity", sorted(e.severity.unique()), default=sorted(e.severity.unique())
    )
    query = st.text_input("Supplier / transaction / finding search")
    f = filter_exceptions(e, tests, sev, query)
    st.caption(
        f"{len(f):,} finding pairs; {f.transaction_id.nunique():,} distinct rows. Values must not be summed across findings."
    )
    st.dataframe(f.head(1000), use_container_width=True)
    st.download_button(
        "Download all filtered findings", f.to_csv(index=False), "filtered_exceptions.csv"
    )
    st.dataframe(
        f.groupby(["review_status", "resolution_status"]).size().reset_index(name="findings")
    )
    if len(f):
        fid = st.selectbox("Evidence ID (first 1,000)", f.finding_id.head(1000))
        sel = f.loc[f.finding_id.eq(fid)].iloc[0]
        st.dataframe(t["transactions"].loc[t["transactions"].transaction_id.eq(sel.transaction_id)])
with recon:
    st.metric("Signed bank minus ledger", f"£{s['bank_gl_difference_minor'] / 100:,.2f}")
    st.metric("Unallocated variance", f"£{s['recon_unallocated_variance_minor'] / 100:,.2f}")
    st.dataframe(t["reconciliation"])
    st.caption("Unmatched items remain open. No real bank statement or assurance.")
with overview:
    st.subheader("Fiscal-year comparison (net expenditure)")
    st.dataframe(pd.read_csv(ROOT / "annual.csv"))
    st.subheader("Repeated publisher references — not confirmed duplicates")
    st.dataframe(pd.read_csv(ROOT / "repeated_references.csv").head(1000))
    st.download_button(
        "Download all repeated-reference evidence",
        (ROOT / "repeated_references.csv").read_bytes(),
        "repeated_references.csv",
    )
