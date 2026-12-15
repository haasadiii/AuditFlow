"""Scalable review engine. One evidence row per transaction/test; no pair explosion."""

from collections import Counter, defaultdict
import hashlib, json
import pandas as pd
import numpy as np
from rapidfuzz import fuzz
from auditflow.core.engine import SPECS


def audit(d: pd.DataFrame, cfg: dict, complete_periods=False, months=None):
    chunks = []
    statuses = {}
    v = d.loc[~d.invalid & d.amount_minor.gt(0).fillna(False)].copy()
    eligible = d.loc[~d.invalid]
    denom = int(v.amount_minor.sum())
    shares = v.groupby("supplier").amount_minor.sum() / denom if denom else pd.Series(dtype=float)
    weights = {s[0]: s[4] for s in SPECS}
    assertions = {s[0]: s[2] for s in SPECS}

    def emit(t, idx, evidence):
        if len(idx) == 0:
            return
        z = d.loc[
            idx, ["transaction_id", "source_line", "source_sha256", "amount_gbp", "supplier"]
        ].copy()
        z["test_id"] = t
        z["risk_category"] = assertions[t]
        z["evidence"] = (
            evidence if isinstance(evidence, str) else evidence.reindex(z.index).astype(str)
        )
        chunks.append(z)

    def mask(t, frame, m, evidence):
        emit(t, frame.index[m.fillna(False)], evidence)

    rawkeys = ["supplier_raw", "date_raw", "category_raw", "amount_raw", "currency"]
    # Exact means published fields, not actual invoice identity. Include transaction reference when supplied.
    if "publisher_transaction_no" in d.columns:
        rawkeys.append("publisher_transaction_no")
    mask(
        "T01",
        eligible,
        eligible.duplicated(rawkeys, keep=False),
        "Repeated published fields; validate original invoice and line allocation",
    )
    # A two-pointer date window tracks raw-signature frequencies. O(n log n) sorting + O(n) scan.
    dupidx = []
    dupev = {}
    for _, g in v.loc[v.duplicated(["supplier", "amount_minor"], keep=False)].groupby(
        ["supplier", "amount_minor"], sort=False
    ):
        if len(g) < 2:
            continue
        g = g.sort_values(["date", "transaction_id"])
        dates = g.date.to_numpy(dtype="datetime64[D]").astype("int64")
        sig = list(g[rawkeys].itertuples(index=False, name=None))
        ix = g.index.to_numpy()
        count = Counter()
        lo = hi = 0
        for j, day in enumerate(dates):
            while hi < len(g) and dates[hi] <= day + cfg["duplicate_days"]:
                count[sig[hi]] += 1
                hi += 1
            while lo < hi and dates[lo] < day - cfg["duplicate_days"]:
                count[sig[lo]] -= 1
                lo += 1
            n = hi - lo - count[sig[j]]
            if n:
                dupidx.append(ix[j])
                dupev[ix[j]] = (
                    f"{n} other distinct-field equal-amount row(s) within ±{cfg['duplicate_days']} days; supplier/amount group"
                )
    emit("T02", dupidx, pd.Series(dupev, dtype=object))
    # Bounded deterministic candidate comparisons per normalized name, two sort keys.
    # All pairs for small blocks, bounded neighbours for large blocks; no claim of exhaustive matching.
    blocks = defaultdict(list)
    for n in sorted(v.supplier.unique()):
        blocks[n[0]].append(n)
    pairs = set()
    best = {}
    window = int(cfg.get("fuzzy_window", 20))
    comparisons = 0
    for block in blocks.values():
        for order in [block, sorted(block, key=lambda x: (" ".join(sorted(x.split())), x))]:
            for i, a in enumerate(order):
                for b in order[i + 1 : i + 1 + window]:
                    p = tuple(sorted((a, b)))
                    if p in pairs:
                        continue
                    pairs.add(p)
                    comparisons += 1
                    score = fuzz.token_sort_ratio(a, b)
                    if score >= cfg["fuzzy_score"]:
                        for x, y in [(a, b), (b, a)]:
                            candidate = (score, y)
                            if x not in best or candidate > best[x]:
                                best[x] = candidate
    fuzzy = v.supplier.map(
        {k: f"{k} / {y}: {score:.1f}; best bounded candidate" for k, (score, y) in best.items()}
    )
    mask("T03", v, fuzzy.notna(), fuzzy)
    mask("T04", v, v.amount_minor.mod(cfg["round_gbp"] * 100).eq(0), "Round amount")
    mask(
        "T05",
        v,
        v.amount_gbp.ge(cfg["threshold_gbp"] * (1 - cfg["threshold_band"]))
        & v.amount_gbp.lt(cfg["threshold_gbp"]),
        "Illustrative near-threshold amount",
    )
    share = v.supplier.map(shares)
    mask(
        "T06",
        v,
        share.ge(cfg["concentration"]),
        share.map(lambda x: f"{x:.2%} of eligible positive loaded value"),
    )
    mask(
        "T07",
        eligible,
        eligible.date.dt.dayofweek.ge(5),
        "Weekend published date; system-entry date may differ from settlement",
    )
    if len(v) >= 20:
        q1, q3 = v.amount_gbp.quantile([0.25, 0.75])
        cutoff = q3 + cfg["outlier_iqr"] * (q3 - q1)
        mask("T08", v, v.amount_gbp.gt(cutoff), f"Upper IQR fence GBP {cutoff:.2f}")
    else:
        statuses["T08"] = "Insufficient data"
    reasons = pd.Series("", index=d.index, dtype=object)
    for name, m in [
        ("invalid amount/currency", d.amount_minor.isna()),
        ("invalid date", d.date.isna()),
        ("missing supplier", d.supplier.eq("")),
        ("redacted identity", d.supplier.eq("REDACTED")),
        ("missing category", d.category.eq("")),
    ]:
        reasons.loc[m] += name + "; "
    mask("T09", d, d.invalid, reasons)
    counts = v.groupby(["supplier", "date"]).transaction_id.transform("size")
    mask(
        "T10",
        v,
        counts.ge(cfg["daily_frequency"]),
        counts.map(lambda x: f"{x} lines on published date"),
    )
    if not complete_periods or months is None or len(months) < cfg["min_months"]:
        statuses["T11"] = "Insufficient data"
    else:
        changes = months.set_index("month").positive_change_pct.dropna()
        hits = changes[changes.abs() > cfg["period_change"] * 100]
        ev = v.month.map(
            hits.map(lambda x: f"Adjacent calendar month positive eligible spend change {x:.1f}%")
        )
        mask("T11", v, ev.notna(), ev)
    ncat = v.groupby("supplier").category.transform("nunique")
    mask(
        "T12",
        v,
        ncat.ge(cfg["min_class_count"]),
        ncat.map(lambda x: f"{x} distinct categories; inspect classification context"),
    )
    small = v[v.amount_gbp.lt(cfg["split_threshold"])]
    groups = small.groupby(["supplier", "date", "category"])
    n = groups.transaction_id.transform("size")
    total = groups.amount_minor.transform("sum")
    mask(
        "T13",
        small,
        n.ge(2) & total.ge(cfg["split_threshold"] * 100),
        total.map(lambda x: f"Group total GBP {x / 100:.2f}; illustrative threshold"),
    )
    statuses["T14"] = "Not applicable"
    cols = [
        "transaction_id",
        "source_line",
        "source_sha256",
        "amount_gbp",
        "supplier",
        "test_id",
        "risk_category",
        "evidence",
    ]
    f = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame(columns=cols)
    f = f.sort_values(["transaction_id", "test_id"]).reset_index(drop=True)
    assert not f.duplicated(["transaction_id", "test_id"]).any()
    ntests = (
        f.groupby("transaction_id").test_id.transform("size") if len(f) else pd.Series(dtype=int)
    )
    f["score"] = (
        (
            f.test_id.map(weights)
            + ntests.clip(upper=5) * 5
            + pd.to_numeric(f.amount_gbp, errors="coerce")
            .fillna(0)
            .abs()
            .ge(cfg["threshold_gbp"])
            .astype(int)
            * 15
            + f.supplier.map(shares).fillna(0).ge(cfg["concentration"]).astype(int) * 10
        )
        .clip(upper=100)
        .astype(int)
    )
    f["severity"] = np.select(
        [f.score.ge(cfg["risk_high"]), f.score.ge(cfg["risk_medium"])],
        ["High", "Medium"],
        default="Low",
    )
    f.insert(
        0,
        "finding_id",
        [
            hashlib.sha256(f"{x}|{t}".encode()).hexdigest()[:24]
            for x, t in zip(f.transaction_id, f.test_id)
        ],
    )
    f["review_status"] = "Open"
    f["recommended_followup"] = "Inspect source invoice, ledger and approval evidence"
    f["reviewer_comments"] = ""
    f["resolution_status"] = "Unresolved"
    matrix = []
    for t, name, assertion, method, weight, lim in SPECS:
        counts = f.loc[f.test_id.eq(t), "severity"].value_counts()
        if t == "T03":
            method = f"First-character block; two sorted neighbourhoods, {window} neighbours; token-sort score"
            lim = "Bounded candidate recall; aliases can be missed; not entity resolution"
        if t == "T01":
            method += "; publisher reference included when available"
        if t == "T06":
            lim = "Loaded eligible positive values only; not ledger-wide risk"
        if t == "T14":
            lim = "Threshold-censored or nonrandom published expenditure; not a suitable digit population"
        keys = {
            "T01": [],
            "T02": ["duplicate_days"],
            "T03": ["fuzzy_score"],
            "T04": ["round_gbp"],
            "T05": ["threshold_gbp", "threshold_band"],
            "T06": ["concentration"],
            "T07": [],
            "T08": ["outlier_iqr"],
            "T09": ["fx_rates"],
            "T10": ["daily_frequency"],
            "T11": ["period_change", "min_months"],
            "T12": ["min_class_count"],
            "T13": ["split_threshold"],
            "T14": [],
        }
        thresholds = {k: cfg[k] for k in keys[t]}
        if t == "T03":
            thresholds["fuzzy_window"] = window
        matrix.append(
            dict(
                test_id=t,
                name=name,
                assertion=assertion,
                data_requirements=method,
                threshold_config=json.dumps(thresholds),
                method=method,
                expected="Review candidates only",
                status=statuses.get(t, "Executed"),
                exceptions=int(f.test_id.eq(t).sum()),
                base_priority=weight,
                high=int(counts.get("High", 0)),
                medium=int(counts.get("Medium", 0)),
                low=int(counts.get("Low", 0)),
                evidence_reference=f"Exception register / {t}",
                limitation=lim,
            )
        )
    return (
        f,
        pd.DataFrame(matrix),
        {
            "fuzzy_comparisons": comparisons,
            "fuzzy_names": int(v.supplier.nunique()),
            "fuzzy_window": window,
        },
    )
