"""V4 upload adapter and independent exploratory review tools. Historical engine untouched."""

from __future__ import annotations
import hashlib, io, json, zipfile, time
from decimal import Decimal, InvalidOperation
from pathlib import Path
import numpy as np
import pandas as pd
from auditflow.core.engine import clean
from auditflow.screening.engine import audit

ROOT = Path(__file__).resolve().parents[2]
MAX_BYTES = 24 * 1024 * 1024
MAX_ROWS = 180_000
MAX_COLS = 80
FIELDS = ("supplier", "date", "amount", "category", "reference", "currency", "service")
DEFAULT_WEIGHTS = {
    "T01": 50,
    "T02": 35,
    "T03": 10,
    "T04": 5,
    "T05": 10,
    "T06": 10,
    "T07": 5,
    "T08": 25,
    "T09": 60,
    "T10": 15,
    "T11": 25,
    "T12": 10,
    "T13": 25,
    "A01": 20,
    "A02": 10,
    "A03": 35,
}


def read_upload(data: bytes, kind: str) -> pd.DataFrame:
    if not data or len(data) > MAX_BYTES:
        raise ValueError("File empty or exceeds 24 MiB")
    if kind == "csv":
        import csv

        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252")
        reader = csv.reader(io.StringIO(text), strict=True)
        header = next(reader, [])
        if (
            not header
            or len(header) > MAX_COLS
            or len(set(header)) != len(header)
            or any(not x.strip() for x in header)
        ):
            raise ValueError("Invalid or duplicate header")
        rows = []
        for row in reader:
            if len(row) != len(header):
                raise ValueError("CSV record width mismatch")
            rows.append(row)
            if len(rows) > MAX_ROWS:
                raise ValueError("Too many records")
        d = pd.DataFrame(rows, columns=header)
    elif kind == "xlsx":
        from openpyxl import load_workbook

        with zipfile.ZipFile(io.BytesIO(data)) as z:
            items = z.infolist()
            if (
                len(items) > 2000
                or sum(x.file_size for x in items) > 128 * 1024 * 1024
                or any("vbaProject" in x.filename or x.flag_bits & 1 for x in items)
            ):
                raise ValueError("Unsafe workbook archive")
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=False, keep_links=False)
        try:
            s = book.worksheets[0]
            if s.max_row and s.max_row > MAX_ROWS + 1 or s.max_column and s.max_column > MAX_COLS:
                raise ValueError("Workbook dimensions too large")
            it = s.iter_rows()
            header = [str(c.value or "") for c in next(it, [])]
            if not header or len(set(header)) != len(header) or any(not x.strip() for x in header):
                raise ValueError("Invalid or duplicate header")
            rows = []
            for rr in it:
                if any(c.data_type == "f" for c in rr):
                    raise ValueError("Formula cells not accepted; export values first")
                rows.append([str(c.value) if c.value is not None else "" for c in rr])
                if len(rows) > MAX_ROWS:
                    raise ValueError("Too many records")
            d = pd.DataFrame(rows, columns=header)
        finally:
            book.close()
    else:
        raise ValueError("CSV or XLSX only")
    if d.empty:
        raise ValueError("No data rows")
    return d


def minor(x):
    try:
        v = Decimal(str(x).strip()) * 100
        if not v.is_finite() or v != v.to_integral_value() or abs(v) > 10**12:
            return None
        return int(v)
    except (InvalidOperation, ValueError):
        return None


def date_one(x, fmt):
    from datetime import datetime

    try:
        return datetime.strptime(str(x).strip(), fmt)
    except ValueError:
        return pd.NaT


def mapped(raw, mapping, digest, date_format="%Y-%m-%d", assume_gbp=False):
    if date_format not in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%d %H:%M:%S"):
        raise ValueError("Unsupported date format")
    if not isinstance(mapping, dict) or set(mapping) - set(FIELDS):
        raise ValueError("Invalid mapping")
    used = [x for x in mapping.values() if x]
    if (
        len(used) != len(set(used))
        or any(x not in raw for x in used)
        or any(not mapping.get(k) for k in ("supplier", "date", "amount"))
    ):
        raise ValueError("Map distinct supplier, date and amount fields")
    if not mapping.get("currency") and not assume_gbp:
        raise ValueError("Map currency or explicitly declare GBP")
    r = pd.DataFrame(
        {k: raw[mapping[k]].astype(str) if mapping.get(k) else "" for k in FIELDS}, index=raw.index
    )
    if not mapping.get("currency"):
        r["currency"] = "GBP"
    r["source_line"] = np.arange(2, len(r) + 2)
    original_date = r.date.copy()
    dates = pd.to_datetime(r.date.map(lambda x: date_one(x, date_format)), errors="coerce")
    r["date"] = dates.dt.strftime("%d/%m/%Y").fillna("")
    if not mapping.get("category"):
        r["category"] = "[NOT PROVIDED]"
    r["publisher_transaction_no"] = r.reference
    r["original_Service_Plan"] = r.service
    cfg = json.loads((ROOT / "config/settings.json").read_text())
    d = clean(r, cfg, digest)
    d["date_raw"] = original_date
    d["source_file"] = "upload"
    d["fiscal_year"] = d.date.dt.year - d.date.dt.month.lt(4)
    d["data_origin"] = "USER_UPLOAD_UNVERIFIED"
    vals = pd.array([minor(x) for x in r.amount], dtype="Int64")
    d["amount_minor"] = pd.Series(vals, index=d.index).where(d.currency.eq("GBP"))
    d["amount_gbp"] = d.amount_minor / 100
    d["invalid"] = (
        d.amount_minor.isna()
        | d.date.isna()
        | d.supplier.eq("")
        | d.supplier.eq("REDACTED")
        | d.category.eq("")
    )
    d["quarantine_reason"] = ""
    for mask, reason in [
        (d.amount_minor.isna(), "Invalid amount or non-GBP; "),
        (d.date.isna(), "Invalid date; "),
        (d.supplier.eq("") | d.supplier.eq("REDACTED"), "Missing/redacted supplier; "),
        (d.category.eq(""), "Missing mapped category; "),
    ]:
        d.loc[mask, "quarantine_reason"] += reason
    # Raw financial amount control includes parseable GBP even when other fields invalid.
    source_total = sum(int(x) for x, c in zip(vals, d.currency) if pd.notna(x) and c == "GBP")
    assert source_total == int(d.amount_minor.sum()) and len(d) == len(raw)
    return d, {
        "source_rows": len(raw),
        "retained_rows": len(d),
        "source_parseable_gbp_minor": source_total,
        "processed_gbp_minor": int(d.amount_minor.sum()),
        "quarantined_rows": int(d.invalid.sum()),
        "quarantined_parseable_gbp_minor": int(d.loc[d.invalid, "amount_minor"].sum()),
        "unavailable_fields": [k for k in FIELDS if not mapping.get(k)],
        "source_sha256": digest,
        "coverage": "Uploaded file only; external completeness unverified",
        "currency": "GBP only; other currencies quarantined",
    }


def signals(d):
    """Peer MAD, month-end and reference conflicts. No labels or fraud probabilities."""
    v = d.loc[~d.invalid & d.amount_minor.gt(0).fillna(False)].copy()
    grp = v.groupby(["fiscal_year", "category"]).amount_minor
    med = grp.transform("median")
    dev = (v.amount_minor - med).abs()
    mad = dev.groupby([v.fiscal_year, v.category]).transform("median")
    z = (0.67448975 * (v.amount_minor - med) / mad.where(mad > 0)).astype(float)
    n = grp.transform("size")
    masks = [
        (
            "A01",
            v,
            n.ge(30) & z.gt(3.5) & v.amount_minor.ge(500000),
            (
                "Peer robust Z="
                + z.round(2).astype(str)
                + "; median pence="
                + med.astype(str)
                + "; MAD pence="
                + mad.astype(str)
            ),
        ),
        (
            "A02",
            v,
            v.date.dt.is_month_end,
            "Positive entry on calendar month end; not settlement date",
        ),
    ]
    ref = d[d.publisher_transaction_no.astype(str).str.strip().ne("") & ~d.invalid]
    g = ref.groupby(["source_file", "publisher_transaction_no"])
    conflict = g.supplier.transform("nunique").gt(1) | g.date.transform("nunique").gt(1)
    masks.append(
        ("A03", ref, conflict, "Reference reused across supplier or date; investigate identity")
    )
    out = []
    for t, frame, mask, ev in masks:
        a = frame.loc[mask.fillna(False), ["transaction_id"]].copy()
        a["test_id"] = t
        a["evidence"] = ev if isinstance(ev, str) else ev.loc[a.index]
        out.append(a)
    f = pd.concat(out, ignore_index=True)
    f["finding_id"] = [
        hashlib.sha256(f"{x}|{t}".encode()).hexdigest()[:24]
        for x, t in zip(f.transaction_id, f.test_id)
    ]
    return f


def analyse(
    raw, mapping, digest, date_format="%Y-%m-%d", assume_gbp=False, threshold=5000, selected=None
):
    start = time.perf_counter()
    d, control = mapped(raw, mapping, digest, date_format, assume_gbp)
    cfg = json.loads((ROOT / "config/settings.json").read_text())
    cfg["threshold_gbp"] = cfg["split_threshold"] = float(threshold)
    if not np.isfinite(threshold) or not 1 <= threshold <= 1e9:
        raise ValueError("Threshold outside supported range")
    f, m, _ = audit(d, cfg, False)
    extras = signals(d)
    f = pd.concat(
        [f[["finding_id", "transaction_id", "test_id", "evidence"]], extras], ignore_index=True
    )
    unavailable = set()
    if not mapping.get("category"):
        unavailable.update(["T01", "T12", "T13", "A01"])
    if not mapping.get("reference"):
        unavailable.add("A03")
    if selected is not None:
        unavailable.update(set(DEFAULT_WEIGHTS) - set(selected))
    f = f[~f.test_id.isin(unavailable)].copy()
    m.loc[m.test_id.isin(unavailable), "status"] = "Disabled / input unavailable or deselected"
    m["exceptions"] = m.test_id.map(f.test_id.value_counts()).fillna(0).astype(int)
    for t in ["A01", "A02", "A03"]:
        m.loc[len(m)] = {
            "test_id": t,
            "name": {"A01": "Peer robust Z", "A02": "Month end", "A03": "Reference conflict"}[t],
            "status": "Disabled" if t in unavailable else "Executed (exploratory)",
            "exceptions": int(f.test_id.eq(t).sum()),
        }
    control["seconds"] = round(time.perf_counter() - start, 6)
    return d, f, m, control


def risk(d, f, weights=None, materiality=5000, priority=70, capacity=100, escalation=10):
    weights = DEFAULT_WEIGHTS if weights is None else weights
    if set(weights) != set(DEFAULT_WEIGHTS) or any(
        isinstance(v, bool)
        or not isinstance(v, (float, int))
        or not np.isfinite(v)
        or not 0 <= v <= 100
        for v in weights.values()
    ):
        raise ValueError("Invalid procedure weights")
    if not (
        1 <= materiality <= 1e9
        and 1 <= priority <= 100
        and 0 <= capacity <= MAX_ROWS
        and 0 <= escalation <= 50
    ):
        raise ValueError("Invalid risk settings")
    a = f[["transaction_id", "test_id"]].drop_duplicates().copy()
    a["weight"] = a.test_id.map(weights).fillna(0)
    g = a.groupby("transaction_id").agg(
        base=("weight", "max"),
        indicators=("test_id", "size"),
        reasons=("test_id", lambda x: ", ".join(sorted(x))),
    )
    r = d[["transaction_id", "amount_minor", "invalid"]].merge(
        g, left_on="transaction_id", right_index=True, how="left"
    )
    r[["base", "indicators"]] = r[["base", "indicators"]].fillna(0)
    r["reasons"] = r.reasons.fillna("")
    r["materiality_hit"] = r.amount_minor.abs().ge(materiality * 100).fillna(False)
    r["score"] = (
        r.base
        + (r.indicators - 1).clip(0, 3) * escalation
        + 15 * (r.materiality_hit & r.indicators.gt(0))
    ).clip(0, 100)
    r["priority"] = np.where(
        r.indicators.eq(0), "No signal", np.where(r.score.ge(priority), "High", "Review")
    )
    r = r.sort_values(["score", "transaction_id"], ascending=[False, True])
    r["capacity_selected"] = False
    r.loc[r[r.indicators.gt(0)].head(int(capacity)).index, "capacity_selected"] = True
    return r


def sample(d, r, method, n, seed=42, materiality=5000):
    if (
        method not in ("random", "stratified", "high-value", "risk")
        or not 1 <= n <= MAX_ROWS
        or not 0 <= seed <= 2**32 - 1
    ):
        raise ValueError("Invalid sample settings")
    v = (
        d.loc[~d.invalid & d.amount_minor.notna(), ["transaction_id", "amount_minor", "category"]]
        .copy()
        .sort_values("transaction_id")
    )
    n = min(n, len(v))
    v["absolute_minor"] = v.amount_minor.abs()
    v["stratum"] = np.where(
        v.absolute_minor.ge(materiality * 100), "Above threshold", "Below threshold"
    )
    rng = np.random.default_rng(seed)
    if method == "random":
        s = v.iloc[rng.choice(len(v), n, replace=False)]
    elif method == "stratified":
        groups = list(v.groupby("stratum"))
        exact = [n * len(g) / len(v) for _, g in groups]
        counts = [int(x) for x in exact]
        for i in sorted(range(len(groups)), key=lambda i: (-(exact[i] - counts[i]), i))[
            : n - sum(counts)
        ]:
            counts[i] += 1
        s = (
            pd.concat(
                [g.iloc[rng.choice(len(g), k, replace=False)] for (_, g), k in zip(groups, counts)]
            )
            if groups
            else v
        )
    elif method == "high-value":
        s = v.sort_values(["absolute_minor", "transaction_id"], ascending=[False, True]).head(n)
    else:
        s = (
            v.merge(r[["transaction_id", "score"]], on="transaction_id")
            .sort_values(
                ["score", "absolute_minor", "transaction_id"], ascending=[False, False, True]
            )
            .head(n)
        )
    s = s.copy()
    s["method"] = method
    s["seed"] = seed
    return s, {
        "eligible_rows": len(v),
        "selected_rows": len(s),
        "eligible_absolute_minor": int(v.absolute_minor.sum()),
        "selected_absolute_minor": int(s.absolute_minor.sum()),
        "excluded_rows": len(d) - len(v),
        "method": method,
        "seed": seed,
        "materiality_gbp": materiality,
        "requested_rows": n,
        "limitation": "Nonstatistical design except simple random selection; no projected error or assurance",
    }
