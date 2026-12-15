import json, csv, hashlib
from pathlib import Path
import pandas as pd
import numpy as np
import pytest
from auditflow.core.engine import clean, audit as legacy
from auditflow.core.reconcile import fixtures
from auditflow.screening.engine import audit
from auditflow.screening.periods import monthly
from auditflow.screening.reconciliation import reconcile
from auditflow.screening.ingest import FIELDS, load_york
from auditflow.pipeline.screening import run

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config/settings.json").read_text())


def frame(rows):
    return clean(
        pd.DataFrame(
            rows, columns=["source_line", "supplier", "date", "category", "amount", "currency"]
        ),
        CFG,
        "qa-only",
    )


def row(i, name="Alpha Ltd", date="01/04/2025", amount="500", category="Services", currency="GBP"):
    return [str(i), name, date, category, amount, currency]


def ids(f, t):
    return set(f.loc[f.test_id.eq(t), "transaction_id"])


def write_york(tmp_path, values=None):
    p = tmp_path / "source.csv"
    values = values or [
        ("01/04/2024", "100.00"),
        ("01/05/2024", "-20.00"),
        ("01/03/2025", "200.00"),
    ]
    with p.open("w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=FIELDS)
        w.writeheader()
        for i, (date, amount) in enumerate(values):
            w.writerow(
                {
                    **dict.fromkeys(FIELDS, "Test"),
                    "Creditor_Name": "QA entity",
                    "Payment_Date": date,
                    "Transaction_No": f"QA{i}",
                    "Net_Amount": amount,
                }
            )
    return p


def test_legacy_parity():
    p = ROOT / "data/raw/wigan_excerpt.csv"
    d = clean(
        pd.read_csv(p, dtype=str, keep_default_na=False),
        CFG,
        hashlib.sha256(p.read_bytes()).hexdigest(),
    )
    f, m, _ = audit(d, CFG)
    old, om = legacy(d, CFG)
    assert set(zip(f.transaction_id, f.test_id)) == set(zip(old.transaction_id, old.test_id))
    assert dict(zip(m.test_id, m.status)) == dict(zip(om.test_id, om.status))
    assert len(f) == 20


def test_duplicate_window_bruteforce():
    rng = np.random.default_rng(42)
    d = frame(
        [
            row(
                i,
                date=f"{rng.integers(1, 29):02d}/04/2025",
                category=["A", "B"][rng.integers(0, 2)],
            )
            for i in range(150)
        ]
    )
    f, _, _ = audit(d, CFG)
    expected = set()
    for a in d.itertuples():
        if any(
            a.Index != b.Index
            and abs((a.date - b.date).days) <= 7
            and (a.date_raw, a.category_raw) != (b.date_raw, b.category_raw)
            for b in d.itertuples()
        ):
            expected.add(a.transaction_id)
    assert ids(f, "T02") == expected


def test_exact_repeat_only():
    d = frame([row(i) for i in range(1000)])
    f, _, _ = audit(d, CFG)
    assert len(ids(f, "T01")) == 1000 and not ids(f, "T02")


def test_boundary_and_credits():
    d = frame(
        [row(i, amount=a) for i, a in enumerate(["4499.99", "4500", "4999.99", "5000", "-4900"])]
    )
    f, _, _ = audit(d, CFG)
    assert ids(f, "T05") == set(d.transaction_id.iloc[1:3])


def test_fuzzy_cap():
    d = frame([row(i, name=f"Alpha QA {i:05d}", amount=str(200 + i)) for i in range(500)])
    f, _, stats = audit(d, {**CFG, "fuzzy_window": 5})
    assert (
        stats["fuzzy_comparisons"] <= 2 * 5 * 500
        and not f.duplicated(["transaction_id", "test_id"]).any()
    )


def test_invalid_evidence():
    d = frame([row(0, name="", date="bad", amount="x")])
    f, _, _ = audit(d, CFG)
    assert (
        "invalid date" in f.evidence.iloc[0]
        and "missing supplier" in f.evidence.iloc[0]
        and f.source_sha256.iloc[0] == "qa-only"
    )


def test_month_unverified_gap():
    d = frame([row(1, date="01/04/2025"), row(2, date="01/06/2025")])
    m = monthly(d)
    assert len(m) == 3 and pd.isna(m.rows.iloc[1]) and m.positive_change_pct.isna().all()
    assert (
        audit(d, CFG, False, m)[1].set_index("test_id").loc["T11", "status"] == "Insufficient data"
    )


def test_month_certified_gap_and_ytd():
    d = frame([row(1, date="01/04/2025"), row(2, date="01/06/2025", amount="2000")])
    m = monthly(d, "2025-04", "2025-06", True)
    assert (
        m.rows.tolist() == [1, 0, 1]
        and m.positive_change_pct.iloc[1] == -100
        and pd.isna(m.positive_change_pct.iloc[2])
        and m.signed_ytd_minor.iloc[-1] == 250000
    )


def test_month_change_flags():
    d = frame(
        [
            row(1, date="01/04/2025"),
            row(2, date="01/05/2025", amount="2000"),
            row(3, date="01/06/2025", amount="2100"),
        ]
    )
    m = monthly(d, "2025-04", "2025-06", True)
    f, mat, _ = audit(d, CFG, True, m)
    assert ids(f, "T11") == {d.transaction_id.iloc[1]}


def test_york_controls(tmp_path):
    p = write_york(tmp_path)
    a, m = load_york(p, "2024", 3, 28000, True)
    assert (
        m["published_scope_certified"]
        and m["positive_minor"] == 30000
        and m["negative_minor"] == -2000
        and m["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
        and a.original_Transaction_No.iloc[1] == "QA1"
    )


def test_york_unattested(tmp_path):
    p = write_york(tmp_path)
    assert not load_york(p, "2024", 3, 28000)[1]["published_scope_certified"]
    assert not load_york(p, "2024", reviewed=True)[1]["published_scope_certified"]


def test_york_mismatch(tmp_path):
    p = write_york(tmp_path)
    with pytest.raises(ValueError, match="row count"):
        load_york(p, "2024", 4, 28000, True)
    with pytest.raises(ValueError, match="signed total"):
        load_york(p, "2024", 3, 1, True)


def test_york_schema(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("foo,bar\n1,2\n")
    with pytest.raises(ValueError, match="schema"):
        load_york(p, "2024")


def test_york_subpenny(tmp_path):
    p = write_york(tmp_path, [("01/04/2024", "0.001")])
    with pytest.raises(ValueError, match="sub-penny"):
        load_york(p, "2024")


def test_york_outside_period(tmp_path):
    p = write_york(tmp_path, [("01/04/2025", "100")])
    assert not load_york(p, "2024", 1, 10000, True)[1]["published_scope_certified"]


def test_york_invalid_date(tmp_path):
    p = write_york(tmp_path, [("31/02/2025", "100")])
    assert not load_york(p, "2024", 1, 10000, True)[1]["published_scope_certified"]


def test_recon_baseline():
    b, g = fixtures()
    r = reconcile(b, g)
    assert (
        r.difference_minor.sum() == 16001
        and r.match_type.eq("One-to-many").sum() == 1
        and r.match_type.eq("Many-to-one").sum() == 1
    )


def test_recon_blank_ref():
    b, g = fixtures()
    b = b.iloc[[0]].assign(reference="")
    g = g.iloc[[0]].assign(reference="")
    r = reconcile(b, g)
    assert len(r) == 2 and not r.match_type.eq("Exact").any()


def test_recon_ambiguous():
    b, g = fixtures()
    g = pd.concat([g, g.iloc[[0]].assign(id="G9")])
    r = reconcile(b, g)
    assert (
        r.loc[r.bank_ids.eq("B1"), "evidence"].str.contains("Ambiguous").all()
        and r.loc[r.bank_ids.eq("B1"), "gl_ids"].eq("").all()
    )


def test_recon_group_cap():
    b, g = fixtures()
    b = b.iloc[[0]].assign(date="2025-04-04")
    g = pd.concat([g.iloc[[0]].assign(id=f"G{i}") for i in range(60)])
    r = reconcile(b, g, max_group=10)
    assert (
        len(r) == 61
        and r.loc[r.bank_ids.eq("B1"), "evidence"].iloc[0] == "Reference group exceeds cap"
    )


def test_recon_timing_limit():
    b, g = fixtures()
    b = b.iloc[[0]].assign(date="2025-06-01")
    g = g.iloc[[0]]
    assert len(reconcile(b, g, max_timing_days=30)) == 2


def test_recon_bad_id():
    b, g = fixtures()
    b.loc[0, "id"] = "x|y"
    with pytest.raises(ValueError):
        reconcile(b, g)


def test_recon_cross_direction():
    # No exact matches; overlapping two-way splits must stay unresolved.
    b = pd.DataFrame(
        [("B1", "2025-04-01", 6, "R"), ("B2", "2025-04-01", 3, "R")],
        columns=["id", "date", "minor", "reference"],
    )
    g = pd.DataFrame(
        [("G1", "2025-04-01", 4, "R"), ("G2", "2025-04-01", 2, "R"), ("G3", "2025-04-01", 9, "R")],
        columns=b.columns,
    )
    r = reconcile(b, g, tolerance=0)
    assert (
        r.bank_minor.sum() == 9
        and r.gl_minor.sum() == 15
        and not r.match_type.isin(["One-to-many", "Many-to-one"]).any()
        and r.evidence.str.contains("Ambiguous split").all()
    )


def test_empty_reconciliation():
    b, g = fixtures()
    assert reconcile(b.iloc[:0], g.iloc[:0]).empty


def test_large_qa_population():
    # Synthetic test fixtures only; never included in real financial outputs.
    n = 10000
    d = frame(
        [
            row(i, name="QA Test Entity", date=f"{1 + i % 28:02d}/04/2025", amount="500")
            for i in range(n)
        ]
    )
    f, _, stats = audit(d, CFG)
    assert (
        len(ids(f, "T02")) == n
        and len(ids(f, "T01")) == n
        and not f.duplicated(["transaction_id", "test_id"]).any()
        and stats["fuzzy_comparisons"] == 0
    )


def test_pipeline_real(tmp_path):
    s = run(tmp_path)
    assert s["rows"] == 40 and s["findings"] == 20 and s["recon_unallocated_variance_minor"] == 0
    assert pd.read_csv(tmp_path / "population_controls.csv").difference.eq(0).all()
    assert len(pd.read_csv(tmp_path / "sql_03_evidence.csv")) == 20
    from auditflow.screening.dashboard_data import load_bundle, filter_exceptions
    from auditflow.screening.bi_export import export

    _, t = load_bundle(tmp_path)
    e = t["exceptions"]
    assert len(filter_exceptions(e, ["T01"], ["High", "Medium", "Low"])) == 2
    assert export(tmp_path, tmp_path / "bi")["FactException"] == 20


def test_pipeline_york_fixture(tmp_path):
    p = write_york(tmp_path)
    s = run(tmp_path / "out", p, "2024", 3, 28000, True)
    assert (
        s["rows"] == 3
        and s["published_scope_certified"]
        and len(pd.read_csv(tmp_path / "out/monthly.csv")) == 12
    )
