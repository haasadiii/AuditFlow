"""Build validated V2 star-schema CSVs; no native Power BI execution claimed."""

from pathlib import Path
import json, argparse
import pandas as pd
from auditflow.screening.dashboard_data import load_bundle


def export(out, dest):
    s, b = load_bundle(out)
    d = b["transactions"].copy()
    e = b["exceptions"].copy()
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    suppliers = pd.DataFrame({"supplier": sorted(d.supplier.unique())})
    suppliers["supplier_key"] = range(1, len(suppliers) + 1)
    cats = pd.DataFrame({"category": sorted(d.category.unique())})
    cats["category_key"] = range(1, len(cats) + 1)
    date = pd.to_datetime(d.date, errors="coerce")
    m = b["monthly"]
    dates = (
        pd.date_range(
            pd.Period(m.month.iloc[0]).start_time,
            pd.Period(m.month.iloc[-1]).end_time.normalize(),
            freq="D",
        )
        if len(m)
        else pd.DatetimeIndex([])
    )
    dates = dates.union(pd.DatetimeIndex(date.dropna().unique()))
    cal = pd.DataFrame(
        {
            "date": dates.strftime("%Y-%m-%d"),
            "date_key": dates.strftime("%Y%m%d").astype(int),
            "month": dates.strftime("%Y-%m"),
            "year": dates.year,
            "quarter": dates.quarter,
        }
    )
    cal = pd.concat(
        [
            pd.DataFrame(
                [{"date": "", "date_key": 0, "month": "Unknown", "year": 0, "quarter": 0}]
            ),
            cal,
        ],
        ignore_index=True,
    )
    d["date"] = date.dt.strftime("%Y-%m-%d").fillna("")
    d = (
        d.merge(suppliers, on="supplier", validate="many_to_one")
        .merge(cats, on="category", validate="many_to_one")
        .merge(cal[["date", "date_key"]], on="date", validate="many_to_one")
    )
    fact = d[
        [
            "transaction_id",
            "supplier_key",
            "category_key",
            "date_key",
            "amount_minor",
            "amount_gbp",
            "invalid",
            "source_line",
            "source_sha256",
        ]
    ]
    ex = e.merge(
        fact[["transaction_id", "supplier_key", "category_key", "date_key"]],
        on="transaction_id",
        validate="many_to_one",
    )
    dimtest = b["test_matrix"]
    assert fact.transaction_id.is_unique and len(fact) == s["rows"] and len(ex) == s["findings"]
    assert pd.to_numeric(fact.amount_minor, errors="coerce").sum() == s["signed_minor"]
    assert ex.test_id.isin(dimtest.test_id).all()
    tables = {
        "DimSupplier": suppliers,
        "DimCategory": cats,
        "DimDate": cal,
        "DimTest": dimtest,
        "FactTransaction": fact,
        "FactException": ex,
        "FactReconciliation": b["reconciliation"],
        "FactMonth": m,
        "FactPeriodException": b["period_exceptions"],
        "PopulationControls": b["population_controls"],
    }
    for n, f in tables.items():
        f.to_csv(dest / f"{n}.csv", index=False)
    return {n: len(f) for n, f in tables.items()}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="examples/screening")
    p.add_argument("--dest", default="powerbi/screening/data")
    a = p.parse_args()
    print(json.dumps(export(a.out, a.dest), indent=2))
