"""Immutable York source ingestion; independent CSV controls and explicit certification gate."""

import csv, hashlib, shutil
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.request import urlopen
import pandas as pd

BASE = "https://data.yorkopendata.org/dataset/27bc1dc6-d62f-4b93-a326-13989f5bfb56/resource/"
URLS = {
    "2024": BASE + "b9987983-d122-4d50-bf33-d161bca2968c/download/over250payments2024.csv",
    "2025": BASE + "87260305-e43a-40a4-866e-ef5e050a3426/download/over250payments2025.csv",
}
FIELDS = [
    "Organisation_Name",
    "Directorate",
    "Department",
    "Service_Plan",
    "Creditor_Name",
    "Payment_Date",
    "Transaction_No",
    "Card_Transaction",
    "Net_Amount",
    "Irrecoverable_VAT",
    "Subjective_Group",
    "Subjective_Subgroup",
    "Subjective_Detail",
]


def download(year, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise FileExistsError("Refusing to overwrite original file")
    temp = dest.with_suffix(".partial")
    try:
        with urlopen(URLS[year], timeout=90) as r, temp.open("wb") as w:
            shutil.copyfileobj(r, w)
        temp.rename(dest)
    finally:
        temp.unlink(missing_ok=True)
    return dest


def load_york(path, year, expected_rows=None, expected_minor=None, reviewed=False):
    path = Path(path)
    payload = path.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    count = 0
    signed = 0
    invalid = 0
    positive = negative = 0
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, strict=True)
        if (
            reader.fieldnames is None
            or len(set(reader.fieldnames)) != len(reader.fieldnames)
            or not set(FIELDS) <= set(reader.fieldnames)
        ):
            raise ValueError(f"Unexpected York schema {reader.fieldnames}")
        for row in reader:
            if None in row or any(x is None for x in row.values()):
                raise ValueError(f"Malformed CSV record {count + 1}")
            count += 1
            try:
                x = Decimal(row["Net_Amount"].replace(",", "").strip()) * 100
                if not x.is_finite() or x != x.to_integral_value():
                    raise InvalidOperation
                n = int(x)
                signed += n
                positive += max(n, 0)
                negative += min(n, 0)
            except (InvalidOperation, ValueError):
                invalid += 1
    if count == 0:
        raise ValueError("Empty file")
    raw = pd.read_csv(
        path, dtype=str, keep_default_na=False, encoding="utf-8-sig", skip_blank_lines=False
    )
    if len(raw) != count:
        raise ValueError("Independent CSV record counts disagree")
    # No date inference: supported explicit publisher formats only.
    dt = pd.to_datetime(raw.Payment_Date, format="%d/%m/%Y", errors="coerce")
    dt = dt.fillna(pd.to_datetime(raw.Payment_Date, format="%Y-%m-%d", errors="coerce"))
    a = pd.DataFrame(
        dict(
            source_line=range(2, count + 2),
            supplier=raw.Creditor_Name,
            date=dt.dt.strftime("%d/%m/%Y").fillna(raw.Payment_Date),
            category=raw.Subjective_Detail,
            amount=raw.Net_Amount,
            currency="GBP",
            publisher_transaction_no=raw.Transaction_No,
        )
    )
    for col in raw.columns:
        a["original_" + col] = raw[col]
    start = pd.Timestamp(f"{year}-04-01")
    end = pd.Timestamp(f"{int(year) + 1}-04-01")
    outside = int(((dt < start) | (dt >= end)).sum())
    invalid_dates = int(dt.isna().sum())
    matches = (
        expected_rows is not None
        and expected_minor is not None
        and count == expected_rows
        and signed == expected_minor
    )
    if expected_rows is not None and count != expected_rows:
        raise ValueError("Independent expected row count mismatch")
    if expected_minor is not None and signed != expected_minor:
        raise ValueError("Independent expected signed total mismatch")
    if invalid:
        raise ValueError(
            f"{invalid} invalid/sub-penny monetary fields; original retained, investigate before processing"
        )
    certified = bool(reviewed and matches and not outside and not invalid_dates)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Original source changed during validation")
    manifest = dict(
        validated_at_utc=datetime.now(timezone.utc).isoformat(),
        source=path.name,
        source_url=URLS[year],
        licence="Open Government Licence 2.0",
        publisher="City of York Council",
        sha256=digest,
        bytes=len(payload),
        source_rows=count,
        signed_minor=signed,
        positive_minor=positive,
        negative_minor=negative,
        invalid_amounts=invalid,
        invalid_dates=invalid_dates,
        outside_period=outside,
        expected_rows=expected_rows,
        expected_minor=expected_minor,
        reviewer_attestation=reviewed,
        published_scope_certified=certified,
        period_start=f"{year}-04",
        period_end=f"{int(year) + 1}-03",
        scope="Published >GBP250 entries, not whole ledger; system-entry dates",
        source_record_definition="CSV logical record ordinal + header, not physical line for multiline cells",
    )
    return a, manifest
