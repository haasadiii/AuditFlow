import json, hashlib
from pathlib import Path
import pandas as pd
import pytest
from openpyxl import load_workbook
from auditflow.core.engine import clean, audit, cents
from auditflow.core.reconcile import fixtures, reconcile
from auditflow.pipeline.baseline import run

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "examples/baseline"
CFG = json.loads((ROOT / "config/settings.json").read_text())


def frame(rows):
    return clean(
        pd.DataFrame(
            rows, columns=["source_line", "supplier", "date", "category", "amount", "currency"]
        ),
        CFG,
        "abc",
    )


def row(i, name="Alpha Ltd", date="01/04/2025", amount="500", category="Services", currency="GBP"):
    return [str(i), name, date, category, amount, currency]


def ids(f, t):
    return set(f.loc[f.test_id.eq(t), "transaction_id"])


def test_schema():
    with pytest.raises(ValueError):
        clean(pd.DataFrame({"a": [1]}), CFG, "abc")


def test_missing():
    d = frame([row(1, name="", date="31/02/2025", amount="bad")])
    assert len(d) == 1 and d.invalid.iloc[0]
    assert len(ids(audit(d, CFG)[0], "T09")) == 1


def test_exact_duplicate():
    d = frame([row(1), row(2)])
    assert len(ids(audit(d, CFG)[0], "T01")) == 2


def test_potential_duplicate():
    d = frame([row(1), row(2, date="08/04/2025"), row(3, date="20/04/2025")])
    assert len(ids(audit(d, CFG)[0], "T02")) == 2


def test_fuzzy():
    d = frame([row(1, name="Example Solutions Limited"), row(2, name="Example Solution Limited")])
    assert len(ids(audit(d, CFG)[0], "T03")) == 2


def test_currency():
    assert cents("100.01", "1.25") == 12501 and cents("NaN") is None
    assert frame([row(1, currency="EUR")]).invalid.iloc[0]


def test_threshold():
    d = frame([row(i, amount=a) for i, a in enumerate(["4499.99", "4500", "4999.99", "5000"])])
    assert ids(audit(d, CFG)[0], "T05") == set(d.transaction_id.iloc[1:3])


def test_recon():
    b, g = fixtures()
    r = reconcile(b, g)
    assert dict(r.match_type.value_counts()) == {
        "Outstanding candidate": 2,
        "Exact": 1,
        "Tolerance": 1,
        "Reference timing": 1,
        "One-to-many": 1,
        "Many-to-one": 1,
        "Bank charge candidate": 1,
        "Unmatched bank": 1,
    }
    assert r.difference_minor.sum() == 16001
    for col, table in [("bank_ids", b), ("gl_ids", g)]:
        assert sorted(i for s in r[col] for i in s.split("|") if i) == sorted(table.id)


def test_recon_ambiguity():
    b, g = fixtures()
    g = pd.concat([g, g.iloc[[0]].assign(id="G9")])
    r = reconcile(b, g)
    assert not any((r.bank_ids == "B1") & (r.gl_ids != ""))


def test_recon_tolerance():
    b, g = fixtures()
    assert reconcile(b, g, tolerance=0).match_type.eq("Tolerance").sum() == 0
    assert reconcile(b, g, days=0).match_type.eq("Tolerance").sum() == 0


def test_split():
    d = frame([row(1, amount="3000"), row(2, amount="2000")])
    assert len(ids(audit(d, CFG)[0], "T13")) == 2


def test_risk():
    d = frame([row(1, amount="6000"), row(2, amount="6000")])
    f, _ = audit(d, CFG)
    assert f.score.between(0, 100).all() and f.loc[f.test_id.eq("T01"), "severity"].eq("High").all()


def test_scope():
    _, m = audit(frame([row(1)]), CFG)
    assert m.set_index("test_id").loc["T14", "status"] == "Not applicable"
    assert m.set_index("test_id").loc["T11", "status"] == "Insufficient data"


def test_sql():
    d = pd.read_csv(OUT / "sql_01_duplicates.csv")
    f = pd.read_csv(OUT / "exceptions.csv")
    assert set(d.transaction_id) == ids(f, "T01")
    assert pd.read_csv(OUT / "sql_05_reconciliation.csv").difference_minor.iloc[0] == 16001


def test_export_and_dashboard_consistency():
    s = json.loads((OUT / "summary.json").read_text())
    d = pd.read_csv(OUT / "transactions.csv")
    e = pd.read_csv(OUT / "exceptions.csv")
    assert (
        len(d) == s["rows"] == 40
        and d.amount_minor.sum() == s["signed_minor"] == 14083971
        and len(e) == s["findings"]
        and e.transaction_id.nunique() == s["flagged_rows"]
    )
    assert e.transaction_id.isin(d.transaction_id).all()
    assert (
        d.source_sha256.iloc[0]
        == hashlib.sha256((ROOT / "data/raw/wigan_excerpt.csv").read_bytes()).hexdigest()
    )


def test_excel_controls():
    w = load_workbook(OUT / "audit_working_papers.xlsx", data_only=False)
    assert w["Population control"]["D3"].value == "=ROUND(B3-C3,2)"
    assert w["Population control"]["C3"].value == 140839.71
    assert (
        round(
            sum(
                x[0]
                for x in w["Population"].iter_rows(
                    min_row=2, min_col=3, max_col=3, values_only=True
                )
            ),
            2,
        )
        == 140839.71
    )
    assert w["Executive"]["B3"].data_type == "f"
    assert w["Duplicate review"]["D2"].value.startswith("=IFERROR(_xlfn.XLOOKUP")


def test_integration(tmp_path):
    s = run(backend="sqlite", out=tmp_path)
    assert s["rows"] == 40 and s["signed_minor"] == 14083971 and s["findings"] == 20
