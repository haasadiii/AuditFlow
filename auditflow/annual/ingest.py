"""Strict dual-parser validation of original York files. Monetary units: integer GBP pence."""

import csv, hashlib, re
from decimal import Decimal
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
from auditflow.screening.ingest import FIELDS, URLS


def minor(x):
    if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", x.strip()):
        raise ValueError(f"Invalid money: {x!r}")
    n = Decimal(x.strip()) * 100
    if n != n.to_integral_value():
        raise ValueError("Sub-penny monetary value")
    return int(n)


def ingest(path, year):
    path = Path(path)
    year = str(year)
    content = path.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    try:
        content.decode("utf-8-sig")
        enc = "utf-8-sig"
    except UnicodeDecodeError:
        content.decode("cp1252", errors="strict")
        enc = "cp1252"
    sums = [0, 0, 0, 0]
    count = 0
    with path.open(encoding=enc, newline="") as f:
        reader = csv.reader(f, strict=True)
        if next(reader) != FIELDS:
            raise ValueError("Unexpected exact ordered schema")
        for row in reader:
            if len(row) != len(FIELDS):
                raise ValueError(f"Malformed record {count + 1}")
            v = minor(row[8])
            count += 1
            sums[0] += v
            sums[1] += max(v, 0)
            sums[2] += min(v, 0)
            sums[3] += abs(v)
    raw = pd.read_csv(path, encoding=enc, dtype=str, keep_default_na=False, skip_blank_lines=False)
    if len(raw) != count or not count:
        raise ValueError("Record count mismatch or empty file")
    p = pd.to_numeric(raw.Net_Amount, errors="raise") * 100
    if not ((p - p.round()).abs() < 1e-5).all():
        raise ValueError("Nonintegral pence")
    p = p.round().astype("int64")
    actual = [
        int(p.sum()),
        int(p.clip(lower=0).sum()),
        int(p.clip(upper=0).sum()),
        int(p.abs().sum()),
    ]
    if actual != sums:
        raise ValueError("Independent monetary totals disagree")
    dt = pd.to_datetime(raw.Payment_Date, format="%d/%m/%Y", errors="coerce").fillna(
        pd.to_datetime(raw.Payment_Date, format="%d/%m/%Y %H:%M", errors="coerce")
    )
    start = pd.Timestamp(f"{year}-04-01")
    end = pd.Timestamp(f"{int(year) + 1}-04-01")
    outside = int(((dt < start) | (dt >= end)).sum())
    invalid = int(dt.isna().sum())
    months = dt.dt.strftime("%Y-%m").nunique()
    if invalid or outside or months != 12:
        raise ValueError(
            f"Incomplete observed annual calendar: invalid={invalid}, outside={outside}, months={months}"
        )
    if set(raw.Organisation_Name) != {"City of York Council"}:
        raise ValueError("Unexpected publisher")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Original changed during ingest")
    a = pd.DataFrame(
        dict(
            source_line=range(2, count + 2),
            supplier=raw.Creditor_Name,
            date=dt.dt.strftime("%d/%m/%Y"),
            category=raw.Subjective_Detail,
            amount=raw.Net_Amount,
            currency="GBP",
            publisher_transaction_no=raw.Transaction_No,
        )
    )
    for c in raw:
        a["original_" + c] = raw[c]
    manifest = dict(
        source=path.name,
        source_url=URLS[year],
        sha256=digest,
        bytes=len(content),
        encoding=enc,
        source_rows=count,
        signed_minor=sums[0],
        positive_minor=sums[1],
        negative_minor=sums[2],
        absolute_minor=sums[3],
        invalid_amounts=0,
        invalid_dates=invalid,
        outside_period=outside,
        months_observed=months,
        period_start=f"{year}-04",
        period_end=f"{int(year) + 1}-03",
        reference_distinct=int(raw.Transaction_No.nunique()),
        reference_repeated_rows=int(raw.Transaction_No.duplicated(keep=False).sum()),
        reference_blank_rows=int(raw.Transaction_No.eq("").sum()),
        raw_exact_repeat_rows=int(raw.duplicated(keep=False).sum()),
        blank_vat=int(raw.Irrecoverable_VAT.eq("").sum()),
        publisher="City of York Council",
        licence="Open Government Licence 2.0",
        observed_file_controls_pass=True,
        published_scope_certified=False,
        validated_at_utc=datetime.now(timezone.utc).isoformat(),
    )
    profile = pd.DataFrame(
        [
            dict(
                field=c,
                rows=len(raw),
                blank_rows=int(raw[c].eq("").sum()),
                distinct_values=int(raw[c].nunique()),
                source=path.name,
            )
            for c in raw
        ]
    )
    return a, manifest, profile
