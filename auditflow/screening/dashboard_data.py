"""Shared dashboard contract; executable without Streamlit."""

from pathlib import Path
import json
import pandas as pd


def load_bundle(out):
    p = Path(out)
    s = json.loads((p / "summary.json").read_text())
    tables = {
        n: pd.read_csv(p / f"{n}.csv", keep_default_na=False)
        for n in [
            "transactions",
            "exceptions",
            "test_matrix",
            "suppliers",
            "monthly",
            "population_controls",
            "reconciliation",
            "period_exceptions",
        ]
    }
    d, e = tables["transactions"], tables["exceptions"]
    assert (
        len(d) == s["rows"]
        and len(e) == s["findings"]
        and e.transaction_id.nunique() == s["flagged_rows"]
        and e.transaction_id.isin(d.transaction_id).all()
        and not e.duplicated(["transaction_id", "test_id"]).any()
    )
    assert int(pd.to_numeric(d.amount_minor, errors="coerce").sum()) == s["signed_minor"]
    assert tables["population_controls"].difference.eq(0).all()
    return s, tables


def filter_exceptions(e, tests, severity, query=""):
    mask = e.test_id.isin(tests) & e.severity.isin(severity)
    if query:
        mask &= (
            e.transaction_id.str.contains(query, case=False, regex=False)
            | e.supplier.str.contains(query, case=False, regex=False)
            | e.finding_id.str.contains(query, case=False, regex=False)
        )
    return e.loc[mask]
