"""Synthetic unit fixtures + real V3/V3.1 integration checks (no synthetic financial results)."""

import json
import pandas as pd
import pytest
from auditflow.calibration.routing import (
    ROOT,
    CONFIG,
    posting_units,
    duplicate_candidates,
    calibrate,
    validate_config,
)
from real_data import calibration_outputs

CFG = json.loads(CONFIG.read_text())
OUT = ROOT / "outputs_v31"
BASE = ROOT / "outputs_v3"


def fixture(rows):
    # (id, ref, date, supplier, amount_pence, category, service)
    d = pd.DataFrame(
        rows,
        columns=[
            "transaction_id",
            "publisher_transaction_no",
            "date",
            "supplier",
            "amount_minor",
            "category",
            "original_Service_Plan",
        ],
    )
    d["date"] = pd.to_datetime(d.date)
    d["source_file"] = "QA"
    d["source_sha256"] = "QA"
    d["source_line"] = range(2, len(d) + 2)
    d["fiscal_year"] = 2024
    d["data_origin"] = "REAL_PUBLISHED"
    d["invalid"] = False
    # The origin tag here is solely a test input contract; QA fixtures never leave pytest.
    return d


def row(
    i,
    r,
    amount=600000,
    day="2024-04-01",
    supplier="QA SUPPLIER",
    category="QA CAT",
    service="QA SERVICE",
):
    return (i, r, day, supplier, amount, category, service)


def old(d, tests):
    return pd.DataFrame(
        [
            dict(
                finding_id=f"old-{i}-{t}",
                transaction_id=i,
                test_id=t,
                evidence="original",
                severity="High",
                score=80,
            )
            for i, t in tests
        ],
        columns=["finding_id", "transaction_id", "test_id", "evidence", "severity", "score"],
    )


def test_coherent_multiline_not_duplicate():
    d = fixture([row("a", "R1", 300000), row("b", "R1", 300000)])
    z, p, r = posting_units(d)
    assert (
        len(p) == 1
        and p.amount_minor.iloc[0] == 600000
        and p.rows.iloc[0] == 2
        and duplicate_candidates(p, 7).empty
    )


def test_multiline_total_distinct_reference():
    d = fixture([row("a", "R1", 300000), row("b", "R1", 300000), row("c", "R2", 600000)])
    z, p, r = posting_units(d)
    du = duplicate_candidates(p, 7)
    assert set(du.posting_id) == {"a", "c"} and du.candidate_units.eq(1).all()
    f, _, _, _ = calibrate(d, old(d, [("a", "T02")]), CFG)
    assert (
        set(f[f.targeted].transaction_id) == {"a", "b", "c"}
        and f.priority.eq("P1").all()
        and f.posting_minor.eq(600000).all()
    )


def test_multi_category_context_set():
    d = fixture(
        [
            row("a", "R1", 300000, category="A"),
            row("b", "R1", 300000, category="B"),
            row("c", "R2", 400000, category="B"),
            row("d", "R2", 200000, category="A"),
        ]
    )
    z, p, r = posting_units(d)
    assert len(p) == 2 and len(duplicate_candidates(p, 7)) == 2


def test_reference_collision_isolated():
    d = fixture(
        [
            row("a", "R1", 600000),
            row("b", "R1", 600000, day="2024-04-02", supplier="OTHER"),
            row("c", "R2", 600000),
        ]
    )
    z, p, r = posting_units(d)
    assert len(p) == 3 and z.reference_conflict.sum() == 2
    f, du, _, collision = calibrate(d, old(d, []), CFG)
    assert (
        len(collision) == 2
        and du.reference_conflict_in_pair.all()
        and not f.priority.eq("P1").any()
    )


def test_same_reference_different_date_not_matched():
    d = fixture([row("a", "R1"), row("b", "R1", day="2024-04-02")])
    z, p, r = posting_units(d)
    assert len(p) == 2 and z.reference_conflict.all() and duplicate_candidates(p, 7).empty


def test_blank_reference_and_credit():
    d = fixture([row("a", ""), row("b", "R1", -600000), row("c", "R2"), row("d", "R3", service="")])
    z, p, r = posting_units(d)
    assert len(p) == 4 and duplicate_candidates(p, 7).empty


def test_mixed_credit_unit_not_positive_duplicate():
    d = fixture([row("a", "R1", 700000), row("b", "R1", -100000), row("c", "R2", 600000)])
    z, p, r = posting_units(d)
    assert len(p) == 2 and duplicate_candidates(p, 7).empty


def test_duplicate_window_and_context():
    d = fixture(
        [
            row("a", "R1"),
            row("b", "R2", day="2024-04-08"),
            row("c", "R3", day="2024-04-16"),
            row("d", "R4", service="OTHER"),
        ]
    )
    z, p, r = posting_units(d)
    du = duplicate_candidates(p, 7)
    assert set(du.posting_id) == {"a", "b"} and du.witness_days.eq(7).all()


def test_ambiguous_recurring_candidates_lower_priority():
    d = fixture([row("a", "R1"), row("b", "R2"), row("c", "R3")])
    f, du, _, _ = calibrate(d, old(d, []), CFG)
    assert du.candidate_units.eq(2).all() and f.priority.eq("P2").all()


def test_frequency_and_classification_context_preserved():
    d = fixture([row("a", "R1", 10000), row("b", "R2", 20000, category="B")])
    f, _, _, _ = calibrate(d, old(d, [("a", "T10"), ("b", "T12"), ("a", "T09")]), CFG)
    assert (
        f.was_original.all()
        and set(f[f.targeted].test_id) == {"T09"}
        and f.original_severity.eq("High").all()
        and f.review_status.eq("Open").all()
    )


def test_split_distinct_near_threshold():
    d = fixture(
        [
            row("a", "R1", 450000),
            row("b", "R2", 499999),
            row("c", "R3", 500000),
            row("d", "R4", 449999),
        ]
    )
    f, _, _, _ = calibrate(d, old(d, []), CFG)
    assert set(f[f.test_id.eq("T13")].transaction_id) == {"a", "b"}


def test_split_same_reference_not_targeted():
    d = fixture([row("a", "R1", 450000), row("b", "R1", 490000)])
    f, _, _, _ = calibrate(d, old(d, [("a", "T13")]), CFG)
    assert not f.targeted.any() and f.was_original.all()


def test_peer_outlier_new_signal():
    d = fixture([row(f"a{i}", f"R{i}", 10000 + i) for i in range(30)] + [row("big", "RX", 600000)])
    f, _, _, _ = calibrate(d, old(d, []), CFG)
    assert set(f[f.test_id.eq("T08")].transaction_id) == {"big"} and not f.was_original.any()


def test_invalid_config():
    for key, value in [
        ("duplicate_days", -1),
        ("classification_max_share", 1),
        ("frequency_min_active_days", 1.5),
    ]:
        with pytest.raises(ValueError):
            validate_config(dict(CFG, **{key: value}))


def test_large_duplicate_window_against_brute_force():
    # Deterministic varied reference/date population; independent simple reference check.
    d = fixture(
        [row(f"a{i}", f"R{i % 17}", 600000, day=f"2024-04-{1 + i % 28:02d}") for i in range(150)]
    )
    _, p, _ = posting_units(d)
    du = duplicate_candidates(p, 7).set_index("posting_id")
    expected = {}
    for x in p.itertuples():
        n = sum(y.ref != x.ref and abs((y.date - x.date).days) <= 7 for y in p.itertuples())
        if n:
            expected[x.posting_id] = n
    assert du.candidate_units.to_dict() == expected


@calibration_outputs
def test_actual_original_evidence_preserved():
    f = pd.read_csv(OUT / "screening_register.csv", keep_default_na=False, low_memory=False)
    old = pd.read_csv(
        BASE / "exceptions.csv",
        usecols=["finding_id", "transaction_id", "test_id", "evidence", "severity", "score"],
        keep_default_na=False,
    )
    a = f[f.was_original].set_index(["transaction_id", "test_id"]).sort_index()
    b = old.set_index(["transaction_id", "test_id"]).sort_index()
    assert (
        len(a) == 298825
        and a.finding_id.eq(b.finding_id).all()
        and a.original_evidence.eq(b.evidence).all()
        and a.original_severity.eq(b.severity).all()
        and pd.to_numeric(a.original_score).eq(b.score).all()
    )
    assert f.finding_id.is_unique and f.review_status.eq("Open").all()


@calibration_outputs
def test_actual_routing_and_comparison_controls():
    s = json.loads((OUT / "summary.json").read_text())
    r = pd.read_csv(OUT / "routing_totals.csv")
    m = pd.read_csv(OUT / "rule_comparison.csv")
    assert r.rows.sum() == 131464 and r.signed_minor.sum() == 56360137271
    assert (
        m.original_pairs.sum() == 298825
        and m.targeted_pairs.sum() == s["targeted_pairs"]
        and (m.original_context + m.retained_targeted).eq(m.original_pairs).all()
        and (m.new_targeted + m.retained_targeted).eq(m.targeted_pairs).all()
    )
    assert s["all_evidence_pairs"] == s["original_pairs"] + m.new_targeted.sum()
    assert (
        s["reference_or_targeted_rows"]
        == s["targeted_rows"] + s["reference_conflict_rows"] - s["reference_overlap_targeted"]
    )


@calibration_outputs
def test_actual_duplicate_witness_and_p1():
    w = pd.read_csv(OUT / "duplicate_witnesses.csv", keep_default_na=False)
    t = pd.read_csv(
        BASE / "transactions.csv",
        usecols=[
            "transaction_id",
            "publisher_transaction_no",
            "supplier",
            "date",
            "amount_minor",
            "category",
            "original_Service_Plan",
        ],
        keep_default_na=False,
    ).set_index("transaction_id")
    assert (
        w.posting_id.is_unique
        and w.candidate_units.gt(0).all()
        and w.ref.ne(w.witness_reference).all()
    )
    partner = t.loc[w.witness_posting_id].reset_index(drop=True)
    assert (
        w.supplier.eq(partner.supplier).all()
        and w.amount_minor.eq(partner.amount_minor).all()
        and w.category.eq(partner.category).all()
        and w.service.eq(partner.original_Service_Plan).all()
    )
    assert (
        (pd.to_datetime(w.date) - pd.to_datetime(partner.date))
        .dt.days.abs()
        .eq(w.witness_days)
        .all()
    )
    q = pd.read_csv(OUT / "targeted_review.csv", low_memory=False)
    p1 = q[q.priority.eq("P1")]
    du = w.set_index("posting_id").loc[p1.posting_id]
    assert (
        du.witness_days.eq(0).all()
        and du.candidate_units.eq(1).all()
        and (~du.reference_conflict_in_pair).all()
        and du.amount_minor.ge(CFG["priority_value_gbp"] * 100).all()
    )


@calibration_outputs
def test_actual_reference_integrity():
    r = pd.read_csv(OUT / "reference_integrity.csv")
    assert (
        len(r) == 34228
        and r.ref_dates.eq(2).all()
        and r.ref_rows.eq(2).all()
        and r[["source_file", "ref"]].drop_duplicates().shape[0] == 17114
        and r.loc[r.ref_suppliers.gt(1), ["source_file", "ref"]].drop_duplicates().shape[0] == 16978
    )
    assert r.data_origin.eq("REAL_PUBLISHED").all()
