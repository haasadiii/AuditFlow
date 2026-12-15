"""Build baseline-aware V2 executive and portfolio PDFs from actual run / test / benchmark files."""

from pathlib import Path
import argparse, json, re
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
NAVY = colors.HexColor("#15364A")
TEAL = colors.HexColor("#087F83")
MUTED = colors.HexColor("#536675")
PALE = colors.HexColor("#EAF3F4")
styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="CoverTitle",
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=29,
        textColor=NAVY,
        spaceAfter=12,
    )
)
styles.add(
    ParagraphStyle(
        name="Kicker",
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=TEAL,
        spaceAfter=9,
    )
)
styles.add(
    ParagraphStyle(
        name="SectionV2",
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=TEAL,
        spaceBefore=13,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(
        name="BodyV2", fontName="Helvetica", fontSize=10, leading=14, textColor=NAVY, spaceAfter=8
    )
)
styles.add(
    ParagraphStyle(
        name="SmallV2",
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=MUTED,
        spaceAfter=6,
    )
)
styles.add(
    ParagraphStyle(name="CellV2", fontName="Helvetica", fontSize=9, leading=12, textColor=NAVY)
)
styles.add(
    ParagraphStyle(
        name="HeaderV2", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=colors.white
    )
)


def P(t, style="BodyV2"):
    return Paragraph(t, styles[style])


def H(t):
    return P(t, "SectionV2")


def T(rows, widths):
    z = Table(
        [
            [P(escape(str(x)), "HeaderV2" if i == 0 else "CellV2") for x in row]
            for i, row in enumerate(rows)
        ],
        colWidths=widths,
        repeatRows=1,
        hAlign="LEFT",
    )
    z.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [PALE, colors.white]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return z


def decorate(canvas, doc):
    w, h = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 12, w, 12, fill=1, stroke=0)
    canvas.setStrokeColor(colors.HexColor("#CBD9DE"))
    canvas.line(42, 43, w - 42, 43)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(
        42, 29, "AuditFlow 2.0  |  Independent AI-assisted portfolio  |  No audit assurance"
    )
    canvas.drawRightString(w - 42, 29, f"{doc.page}")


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
    ).build(story, onFirstPage=decorate, onLaterPages=decorate)


def build(out):
    out = Path(out)
    s = json.loads((out / "summary.json").read_text())
    m = pd.read_csv(out / "test_matrix.csv")
    bench = pd.read_csv(ROOT / "benchmarks/scale_v2.csv")
    tests = (ROOT / "benchmarks/pytest_v2.txt").read_text()
    passed = re.search(r"(\d+) passed", tests).group(1)
    scope = escape(s["scope"])
    source = escape(s["source"])
    baseline = s["source"] == "wigan_excerpt.csv"
    genuine = f"{s['rows']:,}"
    signed = f"GBP {s['signed_minor'] / 100:,.2f}"
    cert = (
        "Reviewer-attested published scope"
        if s["published_scope_certified"]
        else "Unverified published coverage"
    )
    aq = (
        "Original York CSV downloads blocked; no annual record count, source hash or signed total verified here."
        if baseline
        else "Local file ingested; see source manifest for actual checks and attestation."
    )
    intro = [
        P("AUDIT TECHNOLOGY  /  RELEASE 2.0", "Kicker"),
        P("Transaction testing &amp; control analytics", "CoverTitle"),
        P("Hamid Asadi  |  University of Luxembourg  |  December 2026", "SmallV2"),
    ]
    metrics = [
        ["Real rows loaded", "Signed published value", "Finding pairs", "Distinct flagged"],
        [genuine, signed, str(s["findings"]), str(s["flagged_rows"])],
    ]

    def med(n, version, scope=None):
        rows = bench[(bench.rows == n) & (bench.version == version)]
        if scope is not None:
            rows = rows[rows.scope.eq(scope)]
        return f"{rows.audit_median_seconds.iloc[0]:.6f}" if len(rows) else "Not run"

    b10000 = med(10000, "V2", "Synthetic QA stress only")
    b50000 = med(50000, "V2")
    distinct = bench[bench.scope.eq("Synthetic QA distinct names only")].iloc[0]
    st = int(s["tests_executed"])
    unexec = ", ".join(m.loc[m.status.ne("Executed"), "test_id"].tolist())
    ex = intro + [
        H("01  Executive review"),
        T(metrics, [110, 145, 120, 136]),
        Spacer(1, 8),
        P(
            f"<b>Scope:</b> {scope}. {cert}. {aq} Review candidates are not proven duplicate payments, misstatements or fraud."
        ),
        H("02  Population &amp; test results"),
        T(
            [
                ["Control", "Actual result"],
                ["Input / output rows", f"{s['rows']:,} / {s['rows']:,}"],
                ["Signed value", signed],
                ["Invalid rows", s["invalid_rows"]],
                ["Rules executed", f"{st} of 14; not executed: {unexec}"],
                ["Period candidates (separate grain)", s.get("period_review_candidates", 0)],
            ],
            [235, 276],
        ),
        H("03  Bank/GL reconciliation — synthetic only"),
        P(
            f"Signed difference GBP {s['bank_gl_difference_minor'] / 100:,.2f}; unallocated variance GBP {s['recon_unallocated_variance_minor'] / 100:,.2f}. All 16 fixture IDs allocated once. Unmatched and ambiguous entries require review; this is not a real bank balance reconciliation."
        ),
        P(
            "Decision: retain the source file, inspect invoices and authorisation evidence for flagged entries, and obtain independently verified annual controls before drawing period conclusions.",
            "SmallV2",
        ),
        PageBreak(),
        P("VALIDATION  /  PERFORMANCE", "Kicker"),
        P("Engineering evidence", "CoverTitle"),
        H("04  Measured audit engine performance"),
        T(
            [["Workload", "V1 median (s)", "V2 median (s)"]]
            + [
                [label, med(n, "V1"), med(n, "V2")]
                for n, label in [
                    (40, "40 genuine rows"),
                    (100, "100 QA-only rows"),
                    (1000, "1,000 QA-only rows"),
                    (10000, "10,000 QA-only rows"),
                    (50000, "50,000 QA-only rows"),
                ]
            ],
            [230, 140, 141],
        ),
        P(
            f"Three sequential trials; median audit engine time, excluding acquisition, ETL and reporting. Synthetic workloads are deterministic QA fixtures, not additional financial transactions. A separate 10,000 distinct-name QA case took {distinct.audit_median_seconds:.6f} s ({int(distinct.fuzzy_comparisons):,} comparisons).",
            "SmallV2",
        ),
        H("05  Validation &amp; release limitations"),
        P(
            f"<b>{passed} automated tests passed</b> (17 V1 and 27 V2). V1 and V2 exact finding-pair parity on the packaged excerpt; 4 SQL V2 control/evidence queries executed, BI export and dashboard data contract verified."
        ),
        P(
            "Sorted duplicate windows avoid pair explosion; bounded fuzzy matching trades recall for scale. Indexed reconciliation blocks ambiguous and oversized groups. Calendar comparisons require independently checked coverage; missing months remain unknown."
        ),
        P(
            "Native Streamlit, DuckDB, Power BI, Alteryx and Excel recalculation were not executed here. SQLite, generated Excel formula inspection, actual CSV/BI exports and QA tests were executed. Real annual-scale performance remains unmeasured."
        ),
        P(
            "Source: City of York Council, All Payments to Suppliers, OGL v2.0 (metadata only); Wigan published excerpt provenance retained in repository. See docs/version_2.md and benchmarks for complete evidence.",
            "SmallV2",
        ),
    ]
    write(out / "executive_report_v2.pdf", ex)
    case = intro + [
        H("01  Business problem"),
        P(
            "Audit teams need repeatable transaction screening, reliable population controls and traceable evidence while avoiding false conclusions from partial public data. AuditFlow complements FundAudit (NAV testing) and RegTech (risk and compliance)."
        ),
        H("02  Solution architecture"),
        T(
            [
                ["Layer", "Implementation"],
                [
                    "Acquisition & ETL",
                    "Strict original-file schema, hash, Decimal controls, raw-field retention and explicit coverage gate.",
                ],
                [
                    "Audit rules",
                    "14-rule design; sorted windows, bounded fuzzy names, group-level screening, stable row/test evidence.",
                ],
                [
                    "Reconciliation",
                    "Reference-indexed, conservative exact / tolerance / timing / two-line split allocation.",
                ],
                [
                    "Delivery",
                    "SQLite + SQL, Excel review pack, dashboard code, Power BI and Alteryx reconstruction packages.",
                ],
            ],
            [140, 371],
        ),
        H("03  Actual baseline"),
        T(metrics, [110, 145, 120, 136]),
        P(
            f"{cert}. {aq} 44 tests and stress testing are engineering evidence, not proof of financial control effectiveness."
        ),
        P(
            "Target role: Junior Audit &amp; Technology Specialist, KPMG Luxembourg. Independent project, not commissioned by KPMG.",
            "SmallV2",
        ),
        PageBreak(),
        P("PORTFOLIO CASE STUDY  /  CONTINUED", "Kicker"),
        P("Reliability before claims", "CoverTitle"),
        H("04  Engineering outcomes"),
        T(
            [
                ["V1", "V2"],
                ["40 real published rows", "40 real rows, exact regression parity"],
                [
                    "17 automated tests",
                    "44 passed; schema, dates, duplicates, ambiguity, scale, SQL and BI",
                ],
                [
                    "Nested duplicate pairs",
                    "Sorted window with signature counts; one finding per row/test",
                ],
                [
                    "Unverified monthly extract",
                    "Calendar spine and guarded full-period comparisons",
                ],
                [
                    "Bank/GL match candidates",
                    "Unique indexed matches; bounded groups and full allocation evidence",
                ],
            ],
            [230, 281],
        ),
        H("05  Scalability evidence"),
        P(
            f"The 50,000-record synthetic QA workload completed the audit engine in a median of {b50000} seconds. A 10,000-record collision-heavy QA workload completed in {b10000} seconds. These are isolated engine measurements, not genuine transactions or a measured annual pipeline speedup."
        ),
        H("06  Professional relevance"),
        P(
            "Demonstrates data preparation, scalable substantive screening, reconciliation, documented controls, SQL evidence retrieval, reproducible tests and transparent communication of uncertainty. Native BI and Alteryx workflow specifications support subsequent university-software validation."
        ),
        H("07  Next validation gate"),
        P(
            "Download the official annual CSV, retain original bytes, compare independent source totals, validate coverage, and execute the annual pipeline. Validate Streamlit, DuckDB, Power BI and Alteryx natively before claiming those runs. No formal audit assurance."
        ),
        P(
            "AI-assisted development; reproduce and understand the implementation before presenting in an interview.",
            "SmallV2",
        ),
    ]
    write(out / "portfolio_case_study_v2.pdf", case)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="examples/screening")
    a = p.parse_args()
    build(a.out)
