"""Run V3 across two annual files; V1/V2 baselines remain intact."""

import argparse, json, sqlite3, platform, time
from pathlib import Path
import pandas as pd
from auditflow.core.engine import clean
from auditflow.core.reconcile import fixtures
from auditflow.screening.engine import audit
from auditflow.screening.periods import monthly
from auditflow.screening.reconciliation import reconcile
from auditflow.annual.ingest import ingest

ROOT = Path(__file__).resolve().parents[2]


def run(paths, out, backend="sqlite"):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    last = start
    times = {}

    def mark(k):
        nonlocal last
        now = time.perf_counter()
        times[k] = round(now - last, 6)
        last = now
        print(k, times[k], flush=True, file=__import__("sys").stderr)

    cfg = json.loads((ROOT / "config/settings.json").read_text())
    cfg["fuzzy_window"] = 20
    items = [ingest(p, y) for p, y in zip(paths, [2024, 2025], strict=True)]
    mark("ingestion_seconds")
    ds = []
    controls = []
    profiles = []
    manifests = []
    periods = []
    for a, m, profile in items:
        d = clean(a, cfg, m["sha256"])
        d["source_file"] = m["source"]
        d["fiscal_year"] = m["period_start"][:4]
        d["data_origin"] = "REAL_PUBLISHED"
        ds.append(d)
        profiles.append(profile)
        manifests.append(m)
        for label, source, processed in [
            ("Rows", m["source_rows"], len(d)),
            ("Signed pence", m["signed_minor"], int(d.amount_minor.sum())),
            ("Positive pence", m["positive_minor"], int(d.amount_minor.clip(lower=0).sum())),
            ("Credit pence", m["negative_minor"], int(d.amount_minor.clip(upper=0).sum())),
            ("Absolute pence", m["absolute_minor"], int(d.amount_minor.abs().sum())),
        ]:
            controls.append([m["source"], label, source, processed, processed - source])
        z = monthly(d, m["period_start"], m["period_end"], True)
        z["coverage"] = "All months observed; file controls passed"
        z["change_basis"] = z.change_basis.replace(
            "Comparable positive prior", "Observed positive prior; not externally certified"
        )
        z["fiscal_year"] = m["period_start"][:4]
        periods.append(z)
    d = pd.concat(ds, ignore_index=True)
    p = pd.concat(periods, ignore_index=True)
    controls = pd.DataFrame(
        controls, columns=["source_file", "control", "source", "processed", "difference"]
    )
    assert d.transaction_id.is_unique and controls.difference.eq(0).all()
    prior = p.positive_minor.shift()
    p["positive_change_pct"] = (p.positive_minor / prior.where(prior > 0) - 1) * 100
    p.loc[p.index[12], "change_basis"] = "Observed positive prior; cross-year transition"
    p["yoy_signed_change_pct"] = (
        p.signed_minor / p.signed_minor.shift(12).where(p.signed_minor.shift(12) > 0) - 1
    ) * 100
    mark("transformation_seconds")
    f, m, stats = audit(d, cfg, True, p)
    f["fiscal_year"] = f.transaction_id.map(d.set_index("transaction_id").fiscal_year)
    f["source_file"] = f.transaction_id.map(d.set_index("transaction_id").source_file)
    f["data_origin"] = "REAL_PUBLISHED"
    m.loc[m.test_id.eq("T11"), "limitation"] = (
        "Observed months of supplied files only; external completeness not attested. Transaction flags inherit month-level change."
    )
    ref = (
        d[d.publisher_transaction_no.ne("")]
        .groupby(["source_file", "publisher_transaction_no"], sort=False)
        .transaction_id.transform("size")
    )
    refrows = d.loc[
        ref[ref.gt(1)].index,
        [
            "transaction_id",
            "source_file",
            "publisher_transaction_no",
            "source_line",
            "source_sha256",
            "amount_minor",
            "supplier",
            "category",
        ],
    ].copy()
    refrows["reference_group_rows"] = ref.loc[refrows.index]
    refrows["review_note"] = (
        "Repeated publisher reference; inspect line allocation, not proof of duplicate payment"
    )
    b, g = fixtures()
    r = reconcile(b, g)
    b["data_origin"] = "SYNTHETIC"
    g["data_origin"] = "SYNTHETIC"
    r["data_origin"] = "SYNTHETIC"
    mark("audit_seconds")
    period_exceptions = p.loc[
        p.positive_change_pct.abs().gt(cfg["period_change"] * 100).fillna(False)
    ].copy()
    period_exceptions["test_id"] = "T11"
    period_exceptions["evidence"] = (
        "Observed adjacent-month change; provisional, not external coverage certification"
    )
    period_exceptions["review_status"] = "Open"
    v = d.loc[~d.invalid & d.amount_minor.gt(0).fillna(False)]
    sup = v.groupby("supplier", as_index=False).agg(
        positive_minor=("amount_minor", "sum"), lines=("transaction_id", "size")
    )
    sup["share"] = sup.positive_minor / sup.positive_minor.sum()
    sup = sup.sort_values("positive_minor", ascending=False)
    annual = []
    for y, group in d.groupby("fiscal_year"):
        ff = f[f.fiscal_year.eq(y)]
        annual.append(
            dict(
                fiscal_year=y,
                rows=len(group),
                signed_minor=int(group.amount_minor.sum()),
                positive_minor=int(group.amount_minor.clip(lower=0).sum()),
                credit_minor=int(group.amount_minor.clip(upper=0).sum()),
                invalid_rows=int(group.invalid.sum()),
                findings=len(ff),
                flagged_rows=ff.transaction_id.nunique(),
                suppliers=group.supplier.nunique(),
            )
        )
    annual = pd.DataFrame(annual)
    annual["signed_yoy_pct"] = annual.signed_minor.pct_change() * 100
    annual_suppliers = v.groupby(["fiscal_year", "supplier"], as_index=False).agg(
        positive_minor=("amount_minor", "sum"), lines=("transaction_id", "size")
    )
    annual_suppliers["share"] = annual_suppliers.positive_minor / annual_suppliers.groupby(
        "fiscal_year"
    ).positive_minor.transform("sum")
    tables = dict(
        transactions=d,
        exceptions=f,
        test_matrix=m,
        suppliers=sup,
        monthly=p,
        period_exceptions=period_exceptions,
        population_controls=controls,
        data_profile=pd.concat(profiles, ignore_index=True),
        bank=b,
        gl=g,
        reconciliation=r,
        synthetic_gl_duplicates=g[g.duplicated(["date", "minor", "reference"], keep=False)],
        annual=annual,
        annual_suppliers=annual_suppliers,
        repeated_references=refrows,
    )
    for name, frame in tables.items():
        frame.to_csv(out / f"{name}.csv", index=False)
    mark("csv_export_seconds")
    if backend == "duckdb":
        import duckdb

        con = duckdb.connect(str(out / "auditflow.duckdb"))
        for name, frame in tables.items():
            con.register("incoming", frame)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM incoming")
            con.unregister("incoming")
    else:
        con = sqlite3.connect(out / "auditflow.sqlite")
        for name, frame in tables.items():
            frame.to_sql(name, con, if_exists="replace", index=False)
        con.execute("CREATE UNIQUE INDEX IF NOT EXISTS txn_id ON transactions(transaction_id)")
        con.execute("CREATE INDEX IF NOT EXISTS exc_txn ON exceptions(transaction_id)")
        con.commit()
    for q in sorted((ROOT / "sql/screening").glob("*.sql")) + sorted(
        (ROOT / "sql/annual").glob("*.sql")
    ):
        result = con.execute(q.read_text())
        pd.DataFrame(result.fetchall(), columns=[x[0] for x in result.description]).to_csv(
            out / f"sql_{q.stem}.csv", index=False
        )
    con.close()
    mark("sql_seconds")
    s = dict(
        version="3.0",
        source="Two uploaded York annual CSVs",
        scope="Two supplied published >GBP250 financial-year files; external completeness not certified",
        published_scope_certified=False,
        observed_file_controls_pass=True,
        backend=backend,
        rows=len(d),
        valid_rows=int((~d.invalid).sum()),
        invalid_rows=int(d.invalid.sum()),
        numeric_rows=int(d.amount_minor.notna().sum()),
        signed_minor=int(d.amount_minor.sum()),
        positive_minor=int(d.amount_minor.clip(lower=0).sum()),
        negative_minor=int(d.amount_minor.clip(upper=0).sum()),
        eligible_positive_minor=int(sup.positive_minor.sum()),
        findings=len(f),
        flagged_rows=f.transaction_id.nunique(),
        tests_executed=int(m.status.eq("Executed").sum()),
        period_review_candidates=len(period_exceptions),
        bank_minor=int(b.minor.sum()),
        gl_minor=int(g.minor.sum()),
        bank_gl_difference_minor=int(b.minor.sum() - g.minor.sum()),
        recon_unallocated_variance_minor=int(
            b.minor.sum() - g.minor.sum() - r.difference_minor.sum()
        ),
        repeated_reference_rows=len(refrows),
        python=platform.python_version(),
        pandas=pd.__version__,
        platform=platform.platform(),
        times=times,
        total_seconds=round(time.perf_counter() - start, 6),
        **stats,
    )
    (out / "source_manifest.json").write_text(json.dumps(manifests, indent=2))
    (out / "summary.json").write_text(json.dumps(s, indent=2))
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--files",
        nargs=2,
        type=Path,
        default=[
            ROOT / "data/raw/york/over250payments2024.csv",
            ROOT / "data/raw/york/over250payments2025.csv",
        ],
    )
    ap.add_argument("--out", type=Path, default=ROOT / "outputs_v3")
    ap.add_argument("--backend", choices=["sqlite", "duckdb"], default="sqlite")
    a = ap.parse_args()
    print(json.dumps(run(a.files, a.out, a.backend), indent=2))
