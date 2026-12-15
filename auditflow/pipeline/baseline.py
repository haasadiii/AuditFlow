from pathlib import Path
import argparse, hashlib, json, logging, platform, sqlite3, time
import pandas as pd
from auditflow.core.engine import clean, audit
from auditflow.core.reconcile import fixtures, reconcile

ROOT = Path(__file__).resolve().parents[2]


def run(source=None, backend="auto", out=None):
    source = Path(source or ROOT / "data/raw/wigan_excerpt.csv")
    out = Path(out or ROOT / "examples/baseline")
    out.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    times = {}
    last = start

    def mark(name):
        nonlocal last
        now = time.perf_counter()
        times[name] = round(now - last, 6)
        last = now
        logging.info("%s %.6fs", name, times[name])

    cfg = json.loads((ROOT / "config/settings.json").read_text())
    payload = source.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    raw = pd.read_csv(source, dtype=str, keep_default_na=False)
    mark("ingestion_seconds")
    d = clean(raw, cfg, digest)
    assert len(d) == len(raw) and d.transaction_id.is_unique
    mark("transformation_seconds")
    f, m = audit(d, cfg, complete_periods=False)
    b, g = fixtures()
    rec = reconcile(b, g)
    mark("testing_seconds")
    suppliers = (
        d.loc[~d.invalid & d.amount_minor.gt(0).fillna(False)]
        .groupby("supplier", as_index=False)
        .agg(positive_minor=("amount_minor", "sum"), lines=("transaction_id", "size"))
    )
    suppliers["share"] = suppliers.positive_minor / suppliers.positive_minor.sum()
    duplicate_fixture = g[g.duplicated(["date", "minor", "reference"], keep=False)]
    profile = pd.DataFrame(
        [
            {
                "field": col,
                "rows": len(raw),
                "blank_rows": int(raw[col].eq("").sum()),
                "distinct_values": int(raw[col].nunique()),
            }
            for col in raw.columns
        ]
    )
    tables = {
        "data_profile": profile,
        "transactions": d,
        "exceptions": f,
        "test_matrix": m,
        "suppliers": suppliers,
        "bank": b,
        "gl": g,
        "reconciliation": rec,
        "synthetic_gl_duplicates": duplicate_fixture,
    }
    for name, frame in tables.items():
        frame.to_csv(out / f"{name}.csv", index=False)
    d.to_csv(ROOT / "data/processed/transactions.csv", index=False)
    b.to_csv(ROOT / "data/synthetic/bank.csv", index=False)
    g.to_csv(ROOT / "data/synthetic/gl.csv", index=False)
    try:
        if backend == "sqlite":
            raise ImportError
        import duckdb
    except ImportError:
        if backend == "duckdb":
            raise
        backend = "sqlite"
        con = sqlite3.connect(out / "auditflow.sqlite")
        for name, frame in tables.items():
            frame.to_sql(name, con, if_exists="replace", index=False)
    else:
        backend = "duckdb"
        con = duckdb.connect(str(out / "auditflow.duckdb"))
        for name, frame in tables.items():
            con.register("incoming", frame)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM incoming")
            con.unregister("incoming")
    for script in sorted((ROOT / "sql/baseline").glob("*.sql")):
        pd.read_sql_query(script.read_text(), con).to_csv(
            out / f"sql_{script.stem}.csv", index=False
        )
    con.close()
    mark("reporting_seconds")
    s = {
        "source": source.name,
        "sha256": digest,
        "backend": backend,
        "rows": len(d),
        "valid_rows": int((~d.invalid).sum()),
        "invalid_rows": int(d.invalid.sum()),
        "numeric_rows": int(d.amount_minor.notna().sum()),
        "signed_minor": int(d.amount_minor.sum()),
        "eligible_positive_minor": int(suppliers.positive_minor.sum()),
        "findings": len(f),
        "flagged_rows": int(f.transaction_id.nunique()),
        "tests_executed": int(m.status.eq("Executed").sum()),
        "bank_minor": int(b.minor.sum()),
        "gl_minor": int(g.minor.sum()),
        "bank_gl_difference_minor": int(rec.difference_minor.sum()),
        "scope": "Nonrandom published extract"
        if source.name == "wigan_excerpt.csv"
        else "User-supplied adapter; completeness not established",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "pandas": pd.__version__,
        "times": times,
        "total_seconds": round(time.perf_counter() - start, 6),
    }
    (out / "summary.json").write_text(json.dumps(s, indent=2))
    return s


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser()
    p.add_argument("--source")
    p.add_argument("--backend", choices=["auto", "sqlite", "duckdb"], default="auto")
    p.add_argument("--download-york", action="store_true")
    a = p.parse_args()
    if a.download_york:
        from auditflow.core.acquire import acquire

        a.source = acquire(ROOT)
    print(json.dumps(run(a.source, a.backend), indent=2))
