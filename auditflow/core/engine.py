"""Row-preserving ETL and deterministic review rules. No assertion of fraud."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import pandas as pd
import numpy as np
from rapidfuzz import fuzz, process

REQUIRED = {"source_line", "supplier", "date", "category", "amount", "currency"}


def cents(value, rate=1):
    try:
        x = Decimal(str(value).replace(",", "").strip()) * Decimal(str(rate)) * 100
        return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if x.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def clean(raw: pd.DataFrame, cfg: dict, source_hash: str) -> pd.DataFrame:
    if not REQUIRED.issubset(raw.columns):
        raise ValueError(f"Missing columns: {REQUIRED - set(raw.columns)}")
    d = (
        raw.copy()
        .reset_index(drop=True)
        .rename(
            columns={
                "date": "date_raw",
                "amount": "amount_raw",
                "supplier": "supplier_raw",
                "category": "category_raw",
            }
        )
    )
    d.insert(0, "transaction_id", [f"{source_hash[:12]}-{i + 1:07d}" for i in range(len(d))])
    d["source_record"] = np.arange(1, len(d) + 1)
    d["source_sha256"] = source_hash
    d["supplier"] = (
        d.supplier_raw.fillna("")
        .str.upper()
        .str.replace(r"[^A-Z0-9]+", " ", regex=True)
        .str.strip()
    )
    d["category"] = d.category_raw.fillna("").str.strip()
    d["date"] = pd.to_datetime(d.date_raw, format="%d/%m/%Y", errors="coerce")
    d["currency"] = d.currency.fillna("").str.upper().str.strip()
    d["amount_minor"] = pd.array(
        [
            cents(v, cfg["fx_rates"][c]) if c in cfg["fx_rates"] else None
            for v, c in zip(d.amount_raw, d.currency)
        ],
        dtype="Int64",
    )
    d["amount_gbp"] = d.amount_minor / 100
    d["month"] = d.date.dt.strftime("%Y-%m").fillna("Unknown")
    d["invalid"] = (
        d.amount_minor.isna()
        | d.date.isna()
        | d.supplier.eq("")
        | d.category.eq("")
        | d.supplier.eq("REDACTED")
    )
    return d


# id, name, assertion, method, base priority, limitation
SPECS = [
    (
        "T01",
        "Exact published-field repeats",
        "Occurrence",
        "Identical raw supplier, date, category, amount and currency",
        45,
        "No invoice ID; identical legitimate entries possible",
    ),
    (
        "T02",
        "Potential duplicates",
        "Occurrence",
        "Same normalized supplier and positive amount within configured days, excluding T01 pairs",
        40,
        "No invoice identity",
    ),
    (
        "T03",
        "Fuzzy supplier names",
        "Accuracy",
        "Within first-character blocks, token-sort similarity >= threshold",
        25,
        "Blocking misses some aliases; not entity resolution",
    ),
    (
        "T04",
        "Round amounts",
        "Accuracy",
        "Positive amount is exact multiple of configured GBP amount",
        15,
        "Round amounts often legitimate",
    ),
    (
        "T05",
        "Threshold proximity",
        "Occurrence",
        "Positive amount in [threshold*(1-band), threshold)",
        30,
        "Illustrative threshold, not council approval policy",
    ),
    (
        "T06",
        "Supplier concentration",
        "Occurrence",
        "Supplier share of positive eligible value >= threshold",
        25,
        "Extract only, not annual supplier risk",
    ),
    (
        "T07",
        "Unusual dates",
        "Cut-off",
        "Saturday or Sunday on published date",
        15,
        "Date may not be bank settlement date",
    ),
    (
        "T08",
        "Amount outliers",
        "Accuracy",
        "Positive values above Q3 + k*IQR; minimum 20",
        25,
        "Skew and nonrandom scope limit inference",
    ),
    (
        "T09",
        "Missing or invalid fields",
        "Completeness / accuracy",
        "Missing supplier/category/date/amount or unsupported currency",
        55,
        "Redacted supplier is an identity limitation, not error",
    ),
    (
        "T10",
        "High daily frequency",
        "Occurrence",
        "Supplier/date count >= configured minimum",
        20,
        "Descriptive threshold, not historical anomaly",
    ),
    (
        "T11",
        "Period changes",
        "Completeness / cut-off",
        "Adjacent calendar month positive spend change > configured proportion",
        25,
        "Requires complete consecutive periods",
    ),
    (
        "T12",
        "Classification review",
        "Classification",
        "Same supplier appears in at least configured distinct categories",
        20,
        "Different services may be correctly classified",
    ),
    (
        "T13",
        "Potential split",
        "Occurrence",
        "Same supplier/date/category, >=2 positive lines each below threshold, sum >= threshold",
        35,
        "No invoice/order/approval fields; illustrative only",
    ),
    (
        "T14",
        "Benford first digit",
        "Accuracy",
        "Not applied to censored/nonrandom excerpt",
        0,
        "Publication threshold and nonrandom selection violate assumptions",
    ),
]


def audit(d: pd.DataFrame, cfg: dict, complete_periods=False):
    findings = []
    matrix = []
    v = d.loc[~d.invalid & d.amount_minor.gt(0).fillna(False)].copy()
    denom = float(v.amount_gbp.sum())
    shares = v.groupby("supplier").amount_gbp.sum() / denom if denom else pd.Series(dtype=float)

    def emit(t, ids, evidence):
        for i in sorted(set(ids)):
            findings.append(
                {
                    "transaction_id": d.loc[i, "transaction_id"],
                    "test_id": t,
                    "evidence": str(evidence),
                    "source_line": str(d.loc[i, "source_line"]),
                    "amount_gbp": d.loc[i, "amount_gbp"],
                    "supplier": d.loc[i, "supplier"],
                    "risk_category": next(s[2] for s in SPECS if s[0] == t),
                }
            )

    def mask(t, frame, m, evidence):
        emit(t, frame.index[m.fillna(False)], evidence)

    rawkeys = ["supplier_raw", "date_raw", "category_raw", "amount_raw", "currency"]
    eligible = d.loc[~d.invalid]
    mask(
        "T01",
        eligible,
        eligible.duplicated(rawkeys, keep=False),
        "Repeated published fields; validate original invoices",
    )
    for _, g in v.groupby(["supplier", "amount_minor"]):
        rows = list(g.sort_values("date").itertuples())
        for j, a in enumerate(rows):
            for b in rows[j + 1 :]:
                if (b.date - a.date).days > cfg["duplicate_days"]:
                    break
                if any(getattr(a, k) != getattr(b, k) for k in rawkeys):
                    emit(
                        "T02",
                        [a.Index, b.Index],
                        f"Equal amount; {abs((b.date - a.date).days)} days apart",
                    )
    names = sorted(v.supplier.unique())
    blocks = {}
    for n in names:
        blocks.setdefault(n[0], []).append(n)
    for block in blocks.values():
        for j, a in enumerate(block):
            for b, score, _ in process.extract(
                a,
                block[j + 1 :],
                scorer=fuzz.token_sort_ratio,
                score_cutoff=cfg["fuzzy_score"],
                limit=None,
            ):
                emit("T03", v.index[v.supplier.isin([a, b])], f"{a} / {b}: {score:.1f}")
    mask("T04", v, v.amount_minor.mod(cfg["round_gbp"] * 100).eq(0), "Round amount")
    mask(
        "T05",
        v,
        v.amount_gbp.ge(cfg["threshold_gbp"] * (1 - cfg["threshold_band"]))
        & v.amount_gbp.lt(cfg["threshold_gbp"]),
        "Illustrative near-threshold amount",
    )
    for s, share in shares.items():
        if share >= cfg["concentration"]:
            emit(
                "T06", v.index[v.supplier.eq(s)], f"{share:.2%} of eligible positive extract value"
            )
    mask("T07", eligible, eligible.date.dt.dayofweek.ge(5), "Weekend published date")
    statuses = {}
    if len(v) >= 20:
        q1, q3 = v.amount_gbp.quantile([0.25, 0.75])
        cutoff = q3 + cfg["outlier_iqr"] * (q3 - q1)
        mask("T08", v, v.amount_gbp.gt(cutoff), f"Upper IQR fence GBP {cutoff:.2f}")
    else:
        statuses["T08"] = "Insufficient data"
    mask("T09", d, d.invalid, "Missing, redacted or invalid source field; inspect raw values")
    for _, g in v.groupby(["supplier", "date"]):
        if len(g) >= cfg["daily_frequency"]:
            emit("T10", g.index, f"{len(g)} lines on date")
    months = v.groupby("month").amount_gbp.sum()
    if not complete_periods or len(months) < cfg["min_months"]:
        statuses["T11"] = "Insufficient data"
    else:
        for month, amount in months.items():
            prev = str(pd.Period(month) - 1)
            if (
                prev in months
                and months[prev] > 0
                and abs(amount / months[prev] - 1) > cfg["period_change"]
            ):
                emit(
                    "T11",
                    v.index[v.month.eq(month)],
                    f"Change from {prev}: {amount / months[prev] - 1:.1%}",
                )
    for _, g in v.groupby("supplier"):
        if g.category.nunique() >= cfg["min_class_count"]:
            emit("T12", g.index, f"{g.category.nunique()} distinct categories")
    for _, g in v[v.amount_gbp.lt(cfg["split_threshold"])].groupby(
        ["supplier", "date", "category"]
    ):
        if len(g) >= 2 and g.amount_gbp.sum() >= cfg["split_threshold"]:
            emit("T13", g.index, f"Group total GBP {g.amount_gbp.sum():.2f}")
    statuses["T14"] = "Not applicable"
    cols = [
        "transaction_id",
        "test_id",
        "evidence",
        "source_line",
        "amount_gbp",
        "supplier",
        "risk_category",
    ]
    f = pd.DataFrame(findings, columns=cols)
    if len(f):
        f = f.groupby(["transaction_id", "test_id"], as_index=False, sort=True).agg(
            {
                "evidence": lambda s: " | ".join(sorted(set(s))),
                "source_line": "first",
                "amount_gbp": "first",
                "supplier": "first",
                "risk_category": "first",
            }
        )
    weights = {s[0]: s[4] for s in SPECS}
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
    f.insert(0, "finding_id", [f"F{i + 1:06d}" for i in range(len(f))])
    f["review_status"] = "Open"
    f["recommended_followup"] = "Inspect source invoice, ledger and approval evidence"
    f["reviewer_comments"] = ""
    f["resolution_status"] = "Unresolved"
    for t, name, assertion, method, weight, lim in SPECS:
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
        req = {
            "T01": "Raw supplier/date/category/amount/currency",
            "T02": "Supplier/date/amount",
            "T03": "Supplier names",
            "T04": "Positive amount",
            "T05": "Positive amount",
            "T06": "Supplier and positive amount",
            "T07": "Published date",
            "T08": "At least 20 positive eligible amounts",
            "T09": "Mandatory fields and supported currency",
            "T10": "Supplier/date",
            "T11": "Complete consecutive monthly periods",
            "T12": "Supplier/category",
            "T13": "Supplier/date/category/amount",
            "T14": "Uncensored suitable population",
        }
        counts = f.loc[f.test_id.eq(t), "severity"].value_counts()
        matrix.append(
            dict(
                test_id=t,
                name=name,
                assertion=assertion,
                data_requirements=req[t],
                method=method,
                threshold_config=json.dumps({k: cfg[k] for k in keys[t]}),
                expected="Review candidates only; zero is not proof of control effectiveness",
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
    return f, pd.DataFrame(matrix)
