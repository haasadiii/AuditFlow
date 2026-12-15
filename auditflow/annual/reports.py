"""Actual V3 result PDFs, built from generated outputs and test log."""

from pathlib import Path
import json, re
import pandas as pd
from reportlab.platypus import PageBreak, Spacer
from auditflow.screening.reports import P, H, T, NAVY, MUTED
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate


def footer(canvas, doc):
    w, h = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 12, w, 12, fill=1, stroke=0)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        42, 29, "AuditFlow 3.0 | AI-assisted independent portfolio | No audit assurance"
    )
    canvas.drawRightString(w - 42, 29, str(doc.page))


def write(path, story):
    SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=40,
        bottomMargin=58,
        title=path.stem,
        author="Hamid Asadi",
    ).build(story, onFirstPage=footer, onLaterPages=footer)


ROOT = Path(__file__).resolve().parents[2]


def build(out=ROOT / "outputs_v3"):
    out = Path(out)
    s = json.loads((out / "summary.json").read_text())
    a = pd.read_csv(out / "annual.csv")
    m = pd.read_csv(out / "test_matrix.csv")
    q = pd.read_csv(out / "priority_review.csv")
    tests = (ROOT / "benchmarks/pytest_v3.txt").read_text()
    passed = re.search(r"(\d+) passed", tests).group(1)

    def gbp(v):
        return f"GBP {v / 100:,.2f}"

    def header(kind, title):
        return [
            P(kind, "Kicker"),
            P(title, "CoverTitle"),
            P("Hamid Asadi | University of Luxembourg | December 2026", "SmallV2"),
        ]

    scope = "Two City of York Council annual published expenditure files, FY 2024/25 and 2025/26. All uploaded records retained. File-level completeness only; no external ledger control or publisher hash attestation. System-entry dates; VAT excluded; credits may be corrections."
    metrics = [
        ["Real rows", "Signed value", "Finding pairs", "Distinct flagged"],
        [f"{s['rows']:,}", gbp(s["signed_minor"]), f"{s['findings']:,}", f"{s['flagged_rows']:,}"],
    ]
    annual = [["FY", "Records", "Positive GBP", "Net GBP"]] + [
        [
            f"{r.fiscal_year}/{str(r.fiscal_year + 1)[-2:]}",
            f"{r.rows:,}",
            f"{r.positive_minor / 100:,.2f}",
            f"{r.signed_minor / 100:,.2f}",
        ]
        for r in a.itertuples()
    ]
    ex = header("AUDITFLOW 3.0 / EXECUTIVE REPORT", "Transaction testing at scale") + [
        H("01  Population and controls"),
        T(metrics, [95, 167, 122, 127]),
        Spacer(1, 8),
        P(scope),
        T(annual, [80, 90, 170, 171]),
        P(
            "Ten population controls reconcile with zero difference. All 24 months observed. Net expenditure increased 10.24% year-on-year. 34,228 rows share publisher references in FY2024/25; no exact raw-row duplicates. References are not unique row IDs."
        ),
        H("02  Review priorities"),
        P(
            f"{s['flagged_rows'] / s['rows']:.2%} of rows trigger at least one rule; the original demonstration thresholds are broad for this population. {len(q):,} High-priority finding pairs are separately queued. High daily frequency, classification variety and potential splits dominate. No finding proves a misstatement or fraud."
        ),
        H("03  Synthetic bank / GL only"),
        P(
            f"Signed activity difference {gbp(s['bank_gl_difference_minor'])}; unallocated variance {gbp(s['recon_unallocated_variance_minor'])}. All 16 fixture records allocated once; open items remain. No real bank or GL data."
        ),
        PageBreak(),
        P("AUDIT PROCEDURES / EVIDENCE", "Kicker"),
        P("Actual test results", "CoverTitle"),
        T(
            [["Test", "Procedure", "Finding pairs"]]
            + [
                [r.test_id, r.name, f"{r.exceptions:,}" if r.status == "Executed" else r.status]
                for r in m.itertuples()
            ],
            [50, 315, 146],
        ),
        P(
            "13 of 14 rules executed. T11 found no adjacent-month positive expenditure change above 50%. Benford withheld because published scope is threshold-censored. All thresholds are illustrative; review with client policies before operational use.",
            "SmallV2",
        ),
        PageBreak(),
        P("ENGINEERING / VALIDATION", "Kicker"),
        P("Performance and reliability", "CoverTitle"),
        T(
            [["Stage", "Measured seconds"]]
            + [
                [k.replace("_seconds", "").replace("_", " ").title(), f"{v:.3f}"]
                for k, v in s["times"].items()
            ]
            + [["Core total", f"{s['total_seconds']:.3f}"]],
            [335, 176],
        ),
        P(
            f"{passed} tests passed (44 preserved plus 11 new at first V3 test run). Six SQL queries executed; validated Power BI CSV exports. {s['fuzzy_comparisons']:,} bounded comparisons across {s['fuzzy_names']:,} eligible normalized supplier names. Single run; excludes BI, workbook, PDF and tests."
        ),
        H("Remaining limitations"),
        P(
            "Native Streamlit and DuckDB dependencies unavailable; SQLite executed. Native Power BI, Alteryx and Excel recalculation not verified. Offline Plotly dashboard generated; browser interaction not tested. No external completeness attestation, invoice/approval evidence or actual bank ledger. All source and test evidence preserved in ZIP."
        ),
        P(
            "Source: City of York Council, All Payments to Suppliers, Open Government Licence 2.0. User-supplied CSVs retained and hashed. Source register includes URLs. Independent AI-assisted portfolio; no audit assurance.",
            "SmallV2",
        ),
    ]
    case = header("PORTFOLIO CASE STUDY / 03", "AuditFlow 3.0") + [
        P("Automated Transaction Testing &amp; Financial Control Analytics", "SectionV2"),
        H("Business problem"),
        P(
            "Public financial transaction populations require reliable data ingestion, control reconciliation, scalable screening and reproducible evidence for auditor review."
        ),
        T(metrics, [95, 167, 122, 127]),
        H("Implemented solution"),
        P(
            "Python/pandas pipeline with dual-parser integer-pence controls; immutable source hashes and row IDs; 14 configurable procedures (13 applicable); bounded duplicate and fuzzy matching; SQL evidence joins; 24-month and annual analytics; deterministic synthetic bank/GL reconciliation; Excel review pack, offline dashboard and Power BI/Alteryx implementation packages."
        ),
        H("Evidence of scale"),
        P(
            f"{s['rows']:,} published source rows processed in {s['total_seconds']:.2f} seconds including database and CSV exports. All ten population controls passed. {passed} automated tests passed. No manual savings claimed."
        ),
        H("Professional integrity"),
        P(
            scope
            + " Review exceptions are not confirmed financial errors. AI-assisted development; independent verification and understanding required."
        ),
        PageBreak(),
        P("PORTFOLIO / TECHNICAL DEPTH", "Kicker"),
        P("From prototype to real data", "CoverTitle"),
        T(
            [
                ["Dimension", "V2", "V3"],
                ["Genuine rows", "40", "131,464"],
                ["Real scope", "Nonrandom excerpt", "24 observed months"],
                ["Automated tests", "44", passed],
                ["Applicable rules executed", "12", "13"],
                ["Controls", "4 baseline", "10 annual"],
                ["Review", "20 pairs", "298,825 pairs; 1,592 High"],
            ],
            [160, 155, 196],
        ),
        H("Audit relevance"),
        P(
            "Demonstrates data preparation, population tie-out, exception screening, SQL traceability, reproducible testing, financial reconciliation and review-ready reporting. Complements FundAudit (NAV testing) and RegTech (risk and compliance)."
        ),
        H("What a reviewer should examine"),
        P(
            "The 91.87% flag rate is broad, not a fraud probability. Examine high-priority candidates, verify supporting invoices and approvals, calibrate frequency/classification thresholds and confirm external source totals. Do not equate repeated publisher references with duplicate payments."
        ),
        H("Execution limitations"),
        P(
            "SQLite and Python executed; native Streamlit, DuckDB, Power BI, Alteryx and Excel recalculation pending. Synthetic bank/GL is explicitly separate. No formal audit assurance or KPMG commissioning."
        ),
        P(
            "Technology: Python | pandas | SQL | SQLite | RapidFuzz | Plotly | Excel | pytest. Power BI/Alteryx build specifications; DuckDB/Streamlit code paths provided.",
            "SmallV2",
        ),
    ]
    write(out / "executive_report_v3.pdf", ex)
    write(out / "portfolio_case_study_v3.pdf", case)


if __name__ == "__main__":
    build()
