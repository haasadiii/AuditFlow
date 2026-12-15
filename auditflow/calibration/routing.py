"""Conservative review routing on immutable V3 rows. No finding is deleted.
All thresholds are illustrative, not council policy or calibrated fraud probabilities.
"""

from collections import Counter
from pathlib import Path
import hashlib, json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config/calibration_v31.json"
COLS = [
    "transaction_id",
    "source_file",
    "source_sha256",
    "source_line",
    "publisher_transaction_no",
    "supplier",
    "category",
    "date",
    "amount_minor",
    "fiscal_year",
    "invalid",
    "data_origin",
    "original_Service_Plan",
]
REPLACED = {"T02", "T08", "T10", "T12", "T13"}
CONTEXT = {"T03", "T04", "T05", "T06", "T07"}
KEEP = {"T01", "T09", "T11"}


def validate_config(c):
    expected = json.loads(CONFIG.read_text())
    if set(c) != set(expected):
        raise ValueError("Unexpected configuration keys")
    for k, v in c.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v) or v <= 0:
            raise ValueError(f"Invalid {k}")
        if isinstance(expected[k], int) and not isinstance(v, int):
            raise ValueError(f"Integer required: {k}")
    for k in ["classification_max_share", "split_near_band"]:
        if c[k] >= 1:
            raise ValueError(f"{k} must be below 1")
    return c


def posting_units(d):
    """Coherent same-file reference + supplier + entry date only. Blank refs stay isolated.
    Conflicting references are never pooled; retain explicit evidence of collision.
    Mixed debit/credit units and mixed contexts remain visible, not positive duplicate candidates.
    """
    d = d.copy()
    d["ref"] = d.publisher_transaction_no.fillna("").astype(str).str.strip()
    known = d.ref.ne("")
    ref = (
        d.loc[known]
        .groupby(["source_file", "ref"], sort=False)
        .agg(
            ref_rows=("transaction_id", "size"),
            ref_suppliers=("supplier", "nunique"),
            ref_dates=("date", "nunique"),
        )
        .reset_index()
    )
    ref["reference_conflict"] = ref.ref_suppliers.gt(1) | ref.ref_dates.gt(1)
    d = d.merge(ref, on=["source_file", "ref"], how="left", validate="many_to_one")
    d["reference_conflict"] = d.reference_conflict.eq(True)
    # Conservative: isolate every row of a conflicting reference, even if a subset shares context.
    isolated = d.ref.eq("") | d.reference_conflict
    d["unit_key"] = list(
        zip(d.source_file, d.ref, d.supplier, d.date, np.where(isolated, d.transaction_id, ""))
    )
    d["posting_id"] = d.groupby("unit_key", sort=False).transaction_id.transform("min")
    d["negative_or_zero"] = d.amount_minor.le(0)
    d["positive"] = d.amount_minor.gt(0)
    d["context_complete"] = d.category.ne("") & d.original_Service_Plan.ne("")
    p = (
        d.groupby("posting_id", sort=False)
        .agg(
            source_file=("source_file", "first"),
            ref=("ref", "first"),
            supplier=("supplier", "first"),
            date=("date", "first"),
            fiscal_year=("fiscal_year", "first"),
            category=("category", "first"),
            service=("original_Service_Plan", "first"),
            categories=("category", "nunique"),
            services=("original_Service_Plan", "nunique"),
            rows=("transaction_id", "size"),
            amount_minor=("amount_minor", "sum"),
            nonpositive=("negative_or_zero", "any"),
            invalid=("invalid", "any"),
            conflict=("reference_conflict", "any"),
            context_complete=("context_complete", "all"),
        )
        .reset_index()
    )
    # Match the set of allocation contexts, not an arbitrary first line. Multi-category units
    # can be compared when the entire known context set agrees.
    ctx = (
        d[["posting_id", "category", "original_Service_Plan"]]
        .drop_duplicates()
        .sort_values(["posting_id", "category", "original_Service_Plan"])
    )
    ctx["allocation"] = list(zip(ctx.category, ctx.original_Service_Plan))
    signature = ctx.groupby("posting_id", sort=False).allocation.agg(
        lambda x: json.dumps(list(x), ensure_ascii=False, separators=(",", ":"))
    )
    p["context_signature"] = p.posting_id.map(signature)
    return d, p, ref


def duplicate_candidates(p, days):
    """Equal positive posting total, same supplier/category/service, distinct nonblank ref.
    Sorted window with per-reference counts; one explicit witness, not all pair combinations.
    """
    z = p[
        (~p.nonpositive) & (~p.invalid) & p.ref.ne("") & p.context_complete & p.amount_minor.gt(0)
    ].copy()
    keys = ["supplier", "amount_minor", "context_signature"]
    rows = []
    for _, g in z[z.duplicated(keys, keep=False)].groupby(keys, sort=False):
        g = g.sort_values(["date", "posting_id"])
        dt = pd.to_datetime(g.date).to_numpy(dtype="datetime64[D]").astype("int64")
        refs = g.ref.to_numpy()
        ids = g.posting_id.to_numpy()
        conflicts = g.conflict.to_numpy()
        n = len(g)
        nxt = np.full(n, n, dtype=int)
        for j in range(n - 2, -1, -1):
            nxt[j] = j + 1 if refs[j] != refs[j + 1] else nxt[j + 1]
        count = Counter()
        lo = hi = 0
        for j, day in enumerate(dt):
            while hi < n and dt[hi] <= day + days:
                count[refs[hi]] += 1
                hi += 1
            while lo < hi and dt[lo] < day - days:
                count[refs[lo]] -= 1
                lo += 1
            candidates = hi - lo - count[refs[j]]
            if not candidates:
                continue
            k = lo if refs[lo] != refs[j] else nxt[lo]
            assert k < hi and refs[j] != refs[k]
            rows.append(
                (
                    ids[j],
                    ids[k],
                    int(candidates),
                    int(abs(dt[j] - dt[k])),
                    str(refs[k]),
                    bool(conflicts[j] or conflicts[k]),
                )
            )
    return pd.DataFrame(
        rows,
        columns=[
            "posting_id",
            "witness_posting_id",
            "candidate_units",
            "witness_days",
            "witness_reference",
            "reference_conflict_in_pair",
        ],
    )


def calibrate(d, e, c):
    validate_config(c)
    d = d.copy()
    e = e.copy()
    d["date"] = pd.to_datetime(d.date)
    assert (
        d.transaction_id.is_unique
        and not e.duplicated(["transaction_id", "test_id"]).any()
        and e.transaction_id.isin(d.transaction_id).all()
    )
    assert d.data_origin.eq("REAL_PUBLISHED").all()
    d, p, refs = posting_units(d)
    signals = []

    def add(t, frame, evidence):
        if len(frame):
            signals.append(
                pd.DataFrame(
                    {
                        "posting_id": frame.posting_id.to_numpy(),
                        "test_id": t,
                        "calibrated_evidence": np.asarray(evidence)
                        if not isinstance(evidence, str)
                        else evidence,
                    }
                )
            )

    dup = duplicate_candidates(p, c["duplicate_days"])
    add(
        "T02",
        dup,
        dup.apply(
            lambda r: (
                f"{r.candidate_units} distinct-reference candidate unit(s); witness {r.witness_posting_id}; ref {r.witness_reference}; {r.witness_days} days; reference conflict in pair={r.reference_conflict_in_pair}"
            ),
            axis=1,
        )
        if len(dup)
        else "",
    )
    v = p[
        (~p.invalid)
        & (~p.nonpositive)
        & p.ref.ne("")
        & p.amount_minor.gt(0)
        & p.categories.eq(1)
        & p.services.eq(1)
    ].copy()
    # Peer outliers at posting grain; within fiscal year and expense category.
    peers = v.groupby(["fiscal_year", "category"]).amount_minor
    n = peers.transform("size")
    q1 = peers.transform("quantile", q=0.25)
    q3 = peers.transform("quantile", q=0.75)
    cut = q3 + c["outlier_iqr_multiplier"] * (q3 - q1)
    hit = (
        n.ge(c["outlier_min_peer_rows"])
        & v.amount_minor.gt(cut)
        & v.amount_minor.ge(c["outlier_min_gbp"] * 100)
    )
    add(
        "T08",
        v[hit],
        ("Peer outer fence pence=" + cut.round(2).astype(str) + "; peers=" + n.astype(str))[hit],
    )
    # Count distinct refs per active date; compare within supplier/year, not all suppliers.
    daily = (
        v.groupby(["fiscal_year", "supplier", "date"], as_index=False)
        .ref.nunique()
        .rename(columns={"ref": "daily_refs"})
    )
    gr = daily.groupby(["fiscal_year", "supplier"]).daily_refs
    days = gr.transform("size")
    q1 = gr.transform("quantile", q=0.25)
    q3 = gr.transform("quantile", q=0.75)
    fence = q3 + c["frequency_iqr_multiplier"] * (q3 - q1)
    hit = (
        days.ge(c["frequency_min_active_days"])
        & daily.daily_refs.ge(c["frequency_min_distinct_postings"])
        & daily.daily_refs.gt(fence)
    )
    daily["note"] = (
        "Distinct refs="
        + daily.daily_refs.astype(str)
        + "; active days="
        + days.astype(str)
        + "; outer fence="
        + fence.round(2).astype(str)
    )
    freq = v.merge(
        daily.loc[hit, ["fiscal_year", "supplier", "date", "note"]],
        on=["fiscal_year", "supplier", "date"],
        validate="many_to_one",
    )
    add("T10", freq, freq.note)
    # Rare coding, rather than penalising legitimate category diversity.
    classn = v.groupby(["fiscal_year", "supplier"]).posting_id.transform("size")
    catn = v.groupby(["fiscal_year", "supplier", "category"]).posting_id.transform("size")
    share = catn / classn
    hit = (
        classn.ge(c["classification_min_postings"])
        & catn.le(c["classification_max_count"])
        & share.le(c["classification_max_share"])
    )
    add(
        "T12",
        v[hit],
        (
            "Category units="
            + catn.astype(str)
            + " of "
            + classn.astype(str)
            + "; share="
            + share.round(5).astype(str)
        )[hit],
    )
    # Illustrative threshold only. Require distinct references individually near the threshold.
    threshold = c["split_threshold_gbp"] * 100
    near = v[
        v.amount_minor.ge(threshold * (1 - c["split_near_band"]))
        & v.amount_minor.lt(threshold)
        & v.service.ne("")
    ].copy()
    gr = near.groupby(["supplier", "date", "category", "service"])
    nr = gr.ref.transform("nunique")
    total = gr.amount_minor.transform("sum")
    hit = nr.ge(2) & total.ge(threshold)
    add(
        "T13",
        near[hit],
        (
            "Distinct near-threshold refs="
            + nr.astype(str)
            + "; group pence="
            + total.astype(str)
            + "; illustrative only"
        )[hit],
    )
    sig = (
        pd.concat(signals, ignore_index=True)
        if signals
        else pd.DataFrame(columns=["posting_id", "test_id", "calibrated_evidence"])
    )
    sig = sig.merge(
        d[["transaction_id", "posting_id"]], on="posting_id", validate="many_to_many"
    ).drop(columns="posting_id")
    assert not sig.duplicated(["transaction_id", "test_id"]).any()
    original = e[
        ["finding_id", "transaction_id", "test_id", "evidence", "severity", "score"]
    ].rename(
        columns={
            "evidence": "original_evidence",
            "severity": "original_severity",
            "score": "original_score",
        }
    )
    f = original.merge(
        sig, on=["transaction_id", "test_id"], how="outer", indicator=True, validate="one_to_one"
    )
    f["was_original"] = f._merge.ne("right_only")
    f["targeted"] = f.calibrated_evidence.notna() | f.test_id.isin(KEEP)
    f["disposition"] = np.select(
        [f.targeted, f.test_id.isin(CONTEXT)],
        ["Targeted review", "Context / corroboration"],
        default="Original broad signal / retained",
    )
    f["finding_id"] = f.finding_id.fillna(
        pd.Series(
            [
                hashlib.sha256(f"{x}|{t}".encode()).hexdigest()[:24]
                for x, t in zip(f.transaction_id, f.test_id)
            ],
            index=f.index,
        )
    )
    f = f.drop(columns="_merge")
    f = f.merge(
        d[
            [
                "transaction_id",
                "posting_id",
                "source_file",
                "source_sha256",
                "source_line",
                "ref",
                "supplier",
                "category",
                "date",
                "amount_minor",
                "fiscal_year",
                "reference_conflict",
            ]
        ],
        on="transaction_id",
        validate="many_to_one",
    )
    f["data_origin"] = "REAL_PUBLISHED"
    f["review_status"] = "Open"
    f["reviewer_comments"] = ""
    f["resolution_status"] = "Unresolved"
    # Prioritise at posting grain. An isolated same-day witness must be mutually unique,
    # value-relevant and free of known reference conflicts. No correlated-test count inflation.
    f["posting_minor"] = f.posting_id.map(p.set_index("posting_id").amount_minor)
    witness_count = dup.set_index("posting_id").candidate_units
    strong = (
        dup.candidate_units.eq(1)
        & dup.witness_posting_id.map(witness_count).eq(1)
        & dup.witness_days.eq(0)
        & ~dup.reference_conflict_in_pair
    )
    strong_ids = set(dup.loc[strong, "posting_id"])
    high = f.targeted & (
        f.test_id.isin(["T01", "T09"])
        | (
            f.test_id.eq("T02")
            & f.posting_id.isin(strong_ids)
            & f.posting_minor.ge(c["priority_value_gbp"] * 100)
        )
    )
    f["priority"] = np.select([high, f.targeted], ["P1", "P2"], default="Context")
    f["routing_reason"] = np.select(
        [high, f.targeted, f.test_id.isin(CONTEXT)],
        [
            "Mandatory integrity or isolated same-day value-relevant duplicate candidate",
            "Meets calibrated targeted criteria; not confirmation",
            "Low-specificity corroboration; retain for review",
        ],
        default="Original broad rule; calibrated criteria not met or insufficient context; retain open",
    )
    f["followup"] = f.test_id.map(
        {
            "T02": "Compare actual invoices, credits, service periods and settlement; verify distinct reference identity",
            "T08": "Inspect supporting amount and peer comparability",
            "T10": "Inspect batch posting and supplier service cadence",
            "T12": "Inspect coding and supplier service mix",
            "T13": "Obtain actual procurement policy, order and approval trail",
            "T01": "Compare full source posting and invoice",
            "T09": "Correct or substantiate invalid fields",
            "T11": "Review monthly movement and underlying drivers",
        }
    ).fillna("Corroborate with other evidence before escalation")
    f = f.sort_values(["transaction_id", "test_id"]).reset_index(drop=True)
    collisions = d.loc[
        d.reference_conflict,
        [
            "transaction_id",
            "source_file",
            "source_sha256",
            "source_line",
            "ref",
            "supplier",
            "date",
            "amount_minor",
            "ref_rows",
            "ref_suppliers",
            "ref_dates",
        ],
    ].copy()
    collisions["disposition"] = "Reference integrity / investigate identifier semantics"
    collisions["data_origin"] = "REAL_PUBLISHED"
    collisions["review_status"] = "Open"
    return f, dup, p, collisions


def compare(d, f, collisions):
    original = f[f.was_original]
    targeted = f[f.targeted]
    rows = []
    for t in [f"T{i:02}" for i in range(1, 15)]:
        a = original[original.test_id.eq(t)]
        b = targeted[targeted.test_id.eq(t)]
        rows.append(
            dict(
                test_id=t,
                original_pairs=len(a),
                targeted_pairs=len(b),
                retained_targeted=int(b.was_original.sum()),
                original_context=len(a) - int(b.was_original.sum()),
                new_targeted=int((~b.was_original).sum()),
            )
        )
    comparison = pd.DataFrame(rows)
    assert comparison.original_pairs.sum() == len(original)
    o = set(original.transaction_id)
    t = set(targeted.transaction_id)
    r = set(collisions.transaction_id)
    high = set(f.loc[f.priority.eq("P1"), "transaction_id"])
    p2 = t - high
    summary = dict(
        rows=len(d),
        signed_minor=int(d.amount_minor.sum()),
        original_pairs=len(original),
        original_flagged_rows=len(o),
        targeted_pairs=len(targeted),
        targeted_rows=len(t),
        original_targeted_overlap=len(o & t),
        original_only_rows=len(o - t),
        new_targeted_rows=len(t - o),
        context_pairs=int((~f.targeted).sum()),
        all_evidence_pairs=len(f),
        all_evidence_rows=f.transaction_id.nunique(),
        reference_conflict_rows=len(r),
        reference_conflict_groups=collisions[["source_file", "ref"]].drop_duplicates().shape[0],
        reference_conflict_distinct_supplier_groups=collisions.loc[
            collisions.ref_suppliers.gt(1), ["source_file", "ref"]
        ]
        .drop_duplicates()
        .shape[0],
        reference_overlap_targeted=len(r & t),
        reference_or_targeted_rows=len(r | t),
        p1_rows=len(high),
        p2_rows=len(p2),
        p1_signed_minor=int(d.loc[d.transaction_id.isin(high), "amount_minor"].sum()),
        p2_signed_minor=int(d.loc[d.transaction_id.isin(p2), "amount_minor"].sum()),
        targeted_signed_minor=int(d.loc[d.transaction_id.isin(t), "amount_minor"].sum()),
    )
    return comparison, summary
