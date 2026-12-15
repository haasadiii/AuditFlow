"""Extend independently reproduced V3/V3.1 outputs, without altering them."""

import json, time, platform
import pandas as pd
from auditflow.app.core import ROOT, signals, risk, sample
from auditflow.app.store import Store


def load_real():
    p = ROOT / "outputs_v3"
    q = ROOT / "outputs_v31"
    s = json.loads((p / "summary.json").read_text())
    v = json.loads((q / "summary.json").read_text())
    assert (
        s["rows"] == v["rows"] == 131464 and s["signed_minor"] == v["signed_minor"] == 56360137271
    )
    d = pd.read_csv(
        p / "transactions.csv", keep_default_na=False, dtype={"publisher_transaction_no": str}
    )
    d["date"] = pd.to_datetime(d.date)
    d["amount_minor"] = d.amount_minor.astype("Int64")
    f = pd.read_csv(q / "screening_register.csv", keep_default_na=False, low_memory=False)
    f["evidence"] = f.calibrated_evidence.where(f.calibrated_evidence.ne(""), f.original_evidence)
    f = f[["finding_id", "transaction_id", "test_id", "evidence", "targeted", "priority"]]
    e = signals(d)
    e["targeted"] = True
    e["priority"] = "Exploratory"
    f = pd.concat([f, e], ignore_index=True)
    assert f.finding_id.is_unique
    m = pd.read_csv(p / "test_matrix.csv")
    m["legacy_exceptions"] = m.exceptions
    m["exceptions"] = m.test_id.map(f.test_id.value_counts()).fillna(0).astype(int)
    for t, name in [
        ("A01", "Peer robust Z"),
        ("A02", "Month-end entry"),
        ("A03", "Reference conflict"),
    ]:
        m.loc[len(m)] = {
            "test_id": t,
            "name": name,
            "status": "Executed (exploratory)",
            "exceptions": int(f.test_id.eq(t).sum()),
        }
    c = {
        "source_rows": len(d),
        "retained_rows": len(d),
        "source_parseable_gbp_minor": int(d.amount_minor.sum()),
        "processed_gbp_minor": int(d.amount_minor.sum()),
        "quarantined_rows": int(d.invalid.sum()),
        "coverage": "Two supplied real published files; external completeness unverified",
        "currency": "GBP",
        "v31_p1": v["p1_rows"],
        "v31_targeted": v["targeted_rows"],
        "v31_evidence": v["all_evidence_pairs"],
        "source_manifest": json.loads((p / "source_manifest.json").read_text()),
    }
    return d, f, m, c


def build():
    t = time.perf_counter()
    o = ROOT / "outputs_v4"
    o.mkdir(exist_ok=True)
    d, f, m, c = load_real()
    r = risk(d, f[f.targeted])
    s, sc = sample(d, r, "stratified", 100, 42)
    t1 = time.perf_counter()
    db = o / "review.sqlite"
    db.unlink(missing_ok=True)
    store = Store(db)
    store.load(d, f)
    store.db.close()
    t2 = time.perf_counter()
    f.to_csv(o / "exception_register.csv", index=False)
    r.to_csv(o / "risk_register.csv", index=False)
    s.to_csv(o / "sampling_register.csv", index=False)
    m.to_csv(o / "procedure_matrix.csv", index=False)
    (o / "provenance.json").write_text(json.dumps(c, indent=2))
    (o / "sampling_controls.json").write_text(json.dumps(sc, indent=2))
    summary = {
        **c,
        "evidence_pairs": len(f),
        "exploratory_pairs": int(f.test_id.str.startswith("A").sum()),
        "exploratory_by_test": f[f.test_id.str.startswith("A")].test_id.value_counts().to_dict(),
        "new_high_rows": int(r.priority.eq("High").sum()),
        "new_review_rows": int(r.priority.eq("Review").sum()),
        "no_targeted_signal_rows": int(r.priority.eq("No signal").sum()),
        "sample": sc,
        "timings": {
            "load_signals_risk_sampling": round(t1 - t, 6),
            "sqlite": round(t2 - t1, 6),
            "exports": round(time.perf_counter() - t2, 6),
        },
        "python": platform.python_version(),
        "platform": platform.platform(),
    }
    (o / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    build()
