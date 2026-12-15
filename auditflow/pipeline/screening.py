"""V2 independent entry point; V1 files remain untouched."""

import argparse, hashlib, json, platform, sqlite3, time
from pathlib import Path
import pandas as pd
from auditflow.core.engine import clean
from auditflow.core.reconcile import fixtures
from auditflow.screening.engine import audit
from auditflow.screening.periods import monthly
from auditflow.screening.ingest import load_york, download, URLS
from auditflow.screening.reconciliation import reconcile

ROOT = Path(__file__).resolve().parents[2]


def run(
    out=ROOT / "examples/screening",
    source=None,
    year="2024",
    expected_rows=None,
    expected_minor=None,
    reviewed=False,
    backend="sqlite",
):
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

    cfg = json.loads((ROOT / "config/settings.json").read_text())
    cfg["fuzzy_window"] = 20
    if source:
        raw, manifest = load_york(source, year, expected_rows, expected_minor, reviewed)
    else:
        p = ROOT / "data/raw/wigan_excerpt.csv"
        raw = pd.read_csv(p, dtype=str, keep_default_na=False)
        manifest = {
            "source": p.name,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "source_rows": len(raw),
            "scope": "Nonrandom published Wigan excerpt",
            "published_scope_certified": False,
            "source_record_definition": "Published source line reference",
        }
        from decimal import Decimal

        values = [int(Decimal(x.replace(",", "")) * 100) for x in raw.amount]
        manifest.update(
            signed_minor=sum(values),
            positive_minor=sum(max(x, 0) for x in values),
            negative_minor=sum(min(x, 0) for x in values),
        )
    mark("ingestion_seconds")
    d = clean(raw, cfg, manifest["sha256"])
    assert (
        len(d) == manifest["source_rows"]
        and d.transaction_id.is_unique
        and int(d.amount_minor.sum()) == manifest["signed_minor"]
    )
    mark("transformation_seconds")
    p = monthly(
        d,
        manifest.get("period_start"),
        manifest.get("period_end"),
        manifest["published_scope_certified"],
    )
    f, m, stats = audit(d, cfg, manifest["published_scope_certified"], p)
    b, g = fixtures()
    r = reconcile(b, g)
    mark("audit_seconds")
    period_exceptions = p.loc[
        p.positive_change_pct.abs().gt(cfg["period_change"] * 100).fillna(False)
    ].copy()
    period_exceptions["test_id"] = "T11"
    period_exceptions["evidence"] = (
        "Adjacent certified month change beyond configured threshold; period-level candidate"
    )
    period_exceptions["review_status"] = "Open"
    sup = (
        d.loc[~d.invalid & d.amount_minor.gt(0).fillna(False)]
        .groupby("supplier", as_index=False)
        .agg(positive_minor=("amount_minor", "sum"), lines=("transaction_id", "size"))
    )
    sup["share"] = sup.positive_minor / sup.positive_minor.sum()
    controls = pd.DataFrame(
        [
            ["Rows", manifest["source_rows"], len(d)],
            ["Signed pence", manifest["signed_minor"], int(d.amount_minor.sum())],
            ["Positive pence", manifest["positive_minor"], int(d.amount_minor.clip(lower=0).sum())],
            ["Credit pence", manifest["negative_minor"], int(d.amount_minor.clip(upper=0).sum())],
        ],
        columns=["control", "source", "processed"],
    )
    controls["difference"] = controls.processed - controls.source
    assert controls.difference.eq(0).all()
    profile = pd.DataFrame(
        [
            {
                "field": c,
                "rows": len(raw),
                "blank_rows": int(raw[c].eq("").sum()),
                "distinct_values": int(raw[c].nunique()),
            }
            for c in raw
        ]
    )
    tables = dict(
        transactions=d,
        exceptions=f,
        test_matrix=m,
        suppliers=sup,
        monthly=p,
        period_exceptions=period_exceptions,
        population_controls=controls,
        data_profile=profile,
        bank=b,
        gl=g,
        reconciliation=r,
        synthetic_gl_duplicates=g[g.duplicated(["date", "minor", "reference"], keep=False)],
    )
    for name, frame in tables.items():
        frame.to_csv(out / f"{name}.csv", index=False)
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
    for q in sorted((ROOT / "sql/screening").glob("*.sql")):
        result = con.execute(q.read_text())
        pd.DataFrame(result.fetchall(), columns=[x[0] for x in result.description]).to_csv(
            out / f"sql_{q.stem}.csv", index=False
        )
    con.close()
    mark("reporting_seconds")
    s = dict(
        version="2.0",
        source=manifest["source"],
        sha256=manifest["sha256"],
        scope=manifest["scope"],
        published_scope_certified=manifest["published_scope_certified"],
        backend=backend,
        rows=len(d),
        valid_rows=int((~d.invalid).sum()),
        invalid_rows=int(d.invalid.sum()),
        numeric_rows=int(d.amount_minor.notna().sum()),
        signed_minor=int(d.amount_minor.sum()),
        eligible_positive_minor=int(sup.positive_minor.sum()),
        findings=len(f),
        flagged_rows=f.transaction_id.nunique(),
        tests_executed=int(m.status.eq("Executed").sum()),
        period_review_candidates=len(period_exceptions),
        bank_minor=int(b.minor.sum()),
        gl_minor=int(g.minor.sum()),
        bank_gl_difference_minor=int(r.difference_minor.sum()),
        recon_unallocated_variance_minor=int(
            b.minor.sum() - g.minor.sum() - r.difference_minor.sum()
        ),
        python=platform.python_version(),
        pandas=pd.__version__,
        platform=platform.platform(),
        times=times,
        total_seconds=round(time.perf_counter() - start, 6),
        **stats,
    )
    (out / "source_manifest.json").write_text(json.dumps(manifest, indent=2))
    (out / "summary.json").write_text(json.dumps(s, indent=2))
    return s


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--york-file", type=Path)
    p.add_argument("--download-york", action="store_true")
    p.add_argument("--year", choices=URLS, default="2024")
    p.add_argument("--expected-rows", type=int)
    p.add_argument("--expected-minor", type=int)
    p.add_argument("--reviewed", action="store_true")
    p.add_argument("--out", type=Path, default=ROOT / "examples/screening")
    p.add_argument("--backend", choices=["sqlite", "duckdb"], default="sqlite")
    a = p.parse_args()
    if a.download_york:
        a.york_file = download(a.year, ROOT / f"data/raw/york_{a.year}_original.csv")
    if a.york_file and a.out.resolve() == (ROOT / "examples/screening").resolve():
        p.error("Use --out outputs_york to preserve baseline")
    print(
        json.dumps(
            run(
                a.out, a.york_file, a.year, a.expected_rows, a.expected_minor, a.reviewed, a.backend
            ),
            indent=2,
        )
    )
