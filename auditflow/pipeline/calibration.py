"""Run V3.1 on V3 outputs without altering the original baseline."""

import argparse, hashlib, json, time
from pathlib import Path
import pandas as pd
from auditflow.calibration.routing import ROOT, CONFIG, COLS, calibrate, compare


def fingerprint(frame, cols, keys):
    return hashlib.sha256(
        frame[cols].sort_values(keys).to_csv(index=False, lineterminator="\n").encode()
    ).hexdigest()


def run(
    source=ROOT / "outputs_v3", out=ROOT / "outputs_v31", config=CONFIG, raw=ROOT / "data/raw/york"
):
    source = Path(source)
    out = Path(out)
    raw = Path(raw)
    start = time.perf_counter()
    if out.resolve() == source.resolve():
        raise ValueError("Refusing to overwrite V3 outputs")
    out.mkdir(parents=True, exist_ok=True)
    base = json.loads((ROOT / "baseline/v3/summary.json").read_text())
    s = json.loads((source / "summary.json").read_text())
    m = json.loads((source / "source_manifest.json").read_text())
    bm = json.loads((ROOT / "baseline/v3/source_manifest.json").read_text())
    c = json.loads(Path(config).read_text())
    for a, b in zip(m, bm, strict=True):
        digest = hashlib.sha256((raw / a["source"]).read_bytes()).hexdigest()
        if digest != a["sha256"] or digest != b["sha256"]:
            raise ValueError("Original source hash differs from V3")
    for k in [
        "rows",
        "signed_minor",
        "findings",
        "flagged_rows",
        "positive_minor",
        "negative_minor",
    ]:
        if s[k] != base[k]:
            raise ValueError(f"V3 baseline mismatch: {k}")
    d = pd.read_csv(
        source / "transactions.csv",
        usecols=COLS,
        keep_default_na=False,
        dtype={"publisher_transaction_no": str, "transaction_id": str, "source_sha256": str},
    )
    e = pd.read_csv(
        source / "exceptions.csv",
        usecols=["finding_id", "transaction_id", "test_id", "evidence", "severity", "score"],
        keep_default_na=False,
    )
    if (
        len(d) != base["rows"]
        or d.amount_minor.sum() != base["signed_minor"]
        or len(e) != base["findings"]
        or e.transaction_id.nunique() != base["flagged_rows"]
    ):
        raise ValueError("V3 population or finding controls disagree")
    expected_hashes = json.loads((ROOT / "baseline/v3/fingerprints.json").read_text())
    for name, frame, cols, keys in [
        ("transactions", d, COLS, ["transaction_id"]),
        ("findings", e, list(e.columns), ["transaction_id", "test_id"]),
    ]:
        if fingerprint(frame, cols, keys) != expected_hashes[name]:
            raise ValueError(f"V3 canonical {name} fingerprint mismatch")
    expected = pd.read_csv(ROOT / "baseline/v3/test_matrix.csv").set_index("test_id").exceptions
    actual = e.test_id.value_counts().reindex(expected.index, fill_value=0)
    if not actual.eq(expected).all():
        raise ValueError("V3 rule totals disagree")
    controls = pd.read_csv(source / "population_controls.csv")
    assert len(controls) == 10 and controls.difference.eq(0).all()
    for a in m:
        z = d[d.source_file.eq(a["source"])]
        assert (
            len(z) == a["source_rows"]
            and z.amount_minor.sum() == a["signed_minor"]
            and z.source_sha256.eq(a["sha256"]).all()
        )
    t = time.perf_counter()
    f, dup, postings, collisions = calibrate(d, e, c)
    u = time.perf_counter()
    comp, summ = compare(d, f, collisions)
    old = f[f.was_original].set_index(["transaction_id", "test_id"]).sort_index()
    prior = e.set_index(["transaction_id", "test_id"]).sort_index()
    assert (
        old.finding_id.eq(prior.finding_id).all()
        and old.original_evidence.eq(prior.evidence).all()
        and old.original_severity.eq(prior.severity).all()
        and old.original_score.eq(prior.score).all()
    )
    summ.update(
        version="3.1",
        scope="Same two V3 supplied real published files; no external completeness attestation",
        posting_units=len(postings),
        coherent_multi_line_units=int(postings.rows.gt(1).sum()),
        duplicate_candidate_units=len(dup),
        duplicate_candidate_units_with_conflict=int(dup.reference_conflict_in_pair.sum()),
        old_high_pairs=int(e.severity.eq("High").sum()),
        old_high_pairs_targeted=int((f.original_severity.eq("High") & f.targeted).sum()),
        read_validation_seconds=round(t - start, 6),
        calibration_seconds=round(u - t, 6),
    )
    f.to_csv(out / "screening_register.csv", index=False)
    f[f.targeted].sort_values(
        ["priority", "posting_minor", "finding_id"], ascending=[True, False, True]
    ).to_csv(out / "targeted_review.csv", index=False)
    f[f.original_severity.eq("High")].to_csv(out / "legacy_high_review.csv", index=False)
    dup.merge(postings, on="posting_id", validate="one_to_one").to_csv(
        out / "duplicate_witnesses.csv", index=False
    )
    collisions.to_csv(out / "reference_integrity.csv", index=False)
    comp.to_csv(out / "rule_comparison.csv", index=False)
    route = (
        f.assign(rank=f.priority.map({"P1": 2, "P2": 1, "Context": 0}))
        .groupby("transaction_id")["rank"]
        .max()
    )
    a = d[["transaction_id", "amount_minor", "fiscal_year"]].copy()
    a["route"] = (
        a.transaction_id.map(route)
        .map({2: "P1", 1: "P2", 0: "Context only"})
        .fillna("No rule signal")
    )
    a["reference_integrity"] = a.transaction_id.isin(collisions.transaction_id)
    a.to_csv(out / "transaction_routing.csv", index=False)
    a.groupby(["fiscal_year", "route", "reference_integrity"], as_index=False).agg(
        rows=("transaction_id", "size"), signed_minor=("amount_minor", "sum")
    ).to_csv(out / "routing_totals.csv", index=False)
    summ["total_seconds"] = round(time.perf_counter() - start, 6)
    (out / "summary.json").write_text(json.dumps(summ, indent=2))
    (out / "effective_config.json").write_text(json.dumps(c, indent=2))
    return summ


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=ROOT / "outputs_v3")
    ap.add_argument("--out", type=Path, default=ROOT / "outputs_v31")
    ap.add_argument("--config", type=Path, default=CONFIG)
    ap.add_argument("--raw", type=Path, default=ROOT / "data/raw/york")
    a = ap.parse_args()
    print(json.dumps(run(a.source, a.out, a.config, a.raw), indent=2))
