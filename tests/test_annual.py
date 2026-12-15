import csv, hashlib, json, sqlite3
from pathlib import Path
import pandas as pd
import pytest
from auditflow.annual.ingest import ingest, minor
from auditflow.screening.ingest import FIELDS
from auditflow.screening.dashboard_data import load_bundle
from real_data import annual_outputs

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs_v3"


def fixture(path, bad=None):
    with path.open("w", encoding="cp1252", newline="") as h:
        w = csv.DictWriter(h, fieldnames=FIELDS)
        w.writeheader()
        for i, m in enumerate(pd.period_range("2024-04", "2025-03", freq="M")):
            r = dict.fromkeys(FIELDS, "")
            r.update(
                Organisation_Name="City of York Council",
                Creditor_Name="Café QA",
                Payment_Date=m.start_time.strftime("%d/%m/%Y") + (" 00:00" if i % 2 else ""),
                Transaction_No="QA",
                Net_Amount="-1.10" if i == 0 else "500.01",
                Subjective_Detail="QA",
            )
            if i == 0 and bad:
                r.update(bad)
            w.writerow(r)
    return path


def test_money():
    assert minor("-1.10") == -110 and minor("1.2") == 120
    for val in ["1.001", "NaN", "1,00", ""]:
        with pytest.raises(ValueError):
            minor(val)


def test_mixed_encoding_dates(tmp_path):
    a, m, _ = ingest(fixture(tmp_path / "qa.csv"), 2024)
    assert (
        m["encoding"] == "cp1252"
        and len(a) == 12
        and a.supplier.iloc[0] == "Café QA"
        and m["signed_minor"] == 549901
        and not m["published_scope_certified"]
    )


def test_bad_date(tmp_path):
    with pytest.raises(ValueError, match="annual calendar"):
        ingest(fixture(tmp_path / "qa.csv", {"Payment_Date": "31/02/2025"}), 2024)


def test_bad_amount(tmp_path):
    with pytest.raises(ValueError, match="Sub-penny"):
        ingest(fixture(tmp_path / "qa.csv", {"Net_Amount": "1.001"}), 2024)


def test_missing_period(tmp_path):
    with pytest.raises(ValueError, match="annual calendar"):
        ingest(fixture(tmp_path / "qa.csv", {"Payment_Date": "01/05/2024"}), 2024)


@annual_outputs
def test_original_file_controls():
    expected = [(2024, 63095, 26807002236), (2025, 68369, 29553135035)]
    for y, n, v in expected:
        path = ROOT / f"data/raw/york/over250payments{y}.csv"
        _, m, _ = ingest(path, y)
        assert (
            m["source_rows"] == n
            and m["signed_minor"] == v
            and m["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
        )


@annual_outputs
def test_full_output_contract():
    s, t = load_bundle(OUT)
    assert (
        s["rows"] == 131464
        and s["signed_minor"] == 56360137271
        and t["transactions"].transaction_id.is_unique
    )
    assert len(t["population_controls"]) == 10 and t["population_controls"].difference.eq(0).all()


@annual_outputs
def test_calendar_and_ytd():
    p = pd.read_csv(OUT / "monthly.csv")
    assert len(p) == 24 and p.month.nunique() == 24 and p.rows.sum() == 131464
    assert (
        p.signed_minor.sum() == 56360137271
        and p.signed_ytd_minor.iloc[11] == 26807002236
        and p.signed_ytd_minor.iloc[23] == 29553135035
        and p.yoy_signed_change_pct.notna().sum() == 12
    )


@annual_outputs
def test_reference_and_evidence():
    s, t = load_bundle(OUT)
    d = t["transactions"]
    e = t["exceptions"]
    x = pd.read_csv(OUT / "repeated_references.csv")
    assert len(x) == s["repeated_reference_rows"] and x.transaction_id.is_unique
    assert set(e.source_sha256) <= set(d.source_sha256)
    assert e.finding_id.is_unique and e.data_origin.eq("REAL_PUBLISHED").all()


@annual_outputs
def test_sql_and_synthetic():
    with sqlite3.connect(OUT / "auditflow.sqlite") as c:
        assert c.execute("SELECT count(*),sum(amount_minor) FROM transactions").fetchone() == (
            131464,
            56360137271,
        )
        assert c.execute(
            "SELECT count(*) FROM exceptions e LEFT JOIN transactions t USING(transaction_id) WHERE t.transaction_id IS NULL"
        ).fetchone() == (0,)
        assert c.execute(
            "SELECT sum(difference_minor),count(*) FROM reconciliation"
        ).fetchone() == (16001, 9)
        assert c.execute(
            "SELECT count(*) FROM reconciliation WHERE data_origin<>'SYNTHETIC'"
        ).fetchone() == (0,)


@annual_outputs
def test_bi_export():
    p = ROOT / "powerbi/annual/data"
    d = pd.read_csv(p / "FactTransaction.csv")
    e = pd.read_csv(p / "FactException.csv")
    s = json.loads((OUT / "summary.json").read_text())
    assert (
        len(d) == s["rows"]
        and d.amount_minor.sum() == s["signed_minor"]
        and len(e) == s["findings"]
        and e.transaction_id.isin(d.transaction_id).all()
    )
