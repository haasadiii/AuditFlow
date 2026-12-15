"""Generate executive and two-page case study from actual completed outputs."""

import json
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Table,
    TableStyle,
    PageBreak,
)
from xml.sax.saxutils import escape
from auditflow.app.core import ROOT

NAVY = colors.HexColor("#16364B")
TEAL = colors.HexColor("#137F83")
PALE = colors.HexColor("#EBF3F4")
GREY = colors.HexColor("#526977")
styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="Cover4",
        fontName="Helvetica-Bold",
        fontSize=28,
        leading=32,
        textColor=NAVY,
        spaceAfter=12,
    )
)
styles.add(
    ParagraphStyle(
        name="Kicker4",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=TEAL,
        spaceAfter=10,
    )
)
styles.add(
    ParagraphStyle(
        name="H4",
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=NAVY,
        spaceBefore=13,
        spaceAfter=7,
    )
)
styles.add(
    ParagraphStyle(
        name="Body4", fontName="Helvetica", fontSize=10.4, leading=15, textColor=NAVY, spaceAfter=7
    )
)
styles.add(
    ParagraphStyle(name="Cell4", fontName="Helvetica", fontSize=9, leading=12, textColor=NAVY)
)
styles.add(
    ParagraphStyle(
        name="White4", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=colors.white
    )
)
styles.add(
    ParagraphStyle(
        name="Small4", fontName="Helvetica", fontSize=8.5, leading=12, textColor=GREY, spaceAfter=6
    )
)


def p(t, style="Body4"):
    return Paragraph(escape(str(t)), styles[style])


def heading(t):
    return p(t, "H4")


def tbl(rows, widths=None):
    a = [[p(x, "White4" if i == 0 else "Cell4") for x in row] for i, row in enumerate(rows)]
    t = Table(a, colWidths=widths or [240, 240], repeatRows=1, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    return t


def title(t, sub):
    return [p("AUDITFLOW   /   V4 PROFESSIONAL", "Kicker4"), p(t, "Cover4"), p(sub, "Small4")]


def footer(c, d):
    w, h = A4
    c.setStrokeColor(colors.HexColor("#D6E2E6"))
    c.line(50, 43, w - 50, 43)
    c.setFont("Helvetica", 8)
    c.setFillColor(GREY)
    c.drawString(50, 29, "HAMID ASADI  |  UNIVERSITY OF LUXEMBOURG  |  INDEPENDENT PORTFOLIO")
    c.drawRightString(w - 50, 29, str(d.page))


def pdf(path, story):
    SimpleDocTemplate(
        str(path),
        pagesize=A4,
        rightMargin=50,
        leftMargin=50,
        topMargin=46,
        bottomMargin=60,
        title=path.stem,
        author="Hamid Asadi",
    ).build(story, onFirstPage=footer, onLaterPages=footer)


def build():
    o = ROOT / "outputs_v4"
    s = json.loads((o / "summary.json").read_text())
    v = json.loads((ROOT / "outputs_v3/summary.json").read_text())
    q = json.loads((ROOT / "outputs_v31/summary.json").read_text())
    n = lambda x: f"{x:,}"
    gb = lambda x: f"GBP {x / 100:,.2f}"
    qac = json.loads((ROOT / "benchmarks/v4_anomaly_qa.json").read_text())
    tests = (ROOT / "benchmarks/v4_pytest.log").read_text().strip().splitlines()[-1]
    browser = (ROOT / "benchmarks/v4_render.log").read_text().strip()
    browser_label = (
        "UI bridge smoke passed; native navigation blocked"
        if browser.startswith("PASS:")
        else "HTTP tests passed; native browser navigation blocked; separate UI bridge not confirmed"
    )
    story = (
        title(
            "Executive audit analytics report",
            "Real-data execution | City of York Council | FY 2024/25 and FY 2025/26",
        )
        + [
            p(
                "Purpose: reproducible review of published expenditure using transparent procedures, not formal audit assurance."
            ),
            heading("01  Population and controls"),
            tbl(
                [
                    ["Control", "Actual result"],
                    ["Records retained", n(s["source_rows"])],
                    ["Net published expenditure", gb(s["processed_gbp_minor"])],
                    ["Positive expenditure", gb(v["positive_minor"])],
                    ["Negative entries", gb(v["negative_minor"])],
                    ["Quarantined real records", n(s["quarantined_rows"])],
                    [
                        "Original file controls",
                        "10 / 10 passed; hashes and historical fingerprints matched",
                    ],
                    ["Original P1 / V3.1 targeted", f"{n(q['p1_rows'])} / {n(q['targeted_rows'])}"],
                ]
            ),
            heading("02  Evidence expansion"),
            tbl(
                [
                    ["Evidence category", "Finding pairs"],
                    ["Frozen V3.1 register", n(s["v31_evidence"])],
                    ["A01 peer robust Z", n(s["exploratory_by_test"]["A01"])],
                    ["A02 month-end entries", n(s["exploratory_by_test"]["A02"])],
                    ["A03 reference conflicts", n(s["exploratory_by_test"]["A03"])],
                    ["Combined evidence register", n(s["evidence_pairs"])],
                ]
            ),
            p(
                "Signals overlap. Repeated references and unusually large amounts are review candidates, not proven duplicates or financial errors. Source dates are system-entry dates.",
                "Small4",
            ),
            PageBreak(),
        ]
        + title("Review, testing and reproducibility", "Actual execution and explicit constraints")
        + [
            heading("03  Separate configurable risk workspace"),
            tbl(
                [
                    ["Route", "Distinct records"],
                    ["Configured High", n(s["new_high_rows"])],
                    ["Other review", n(s["new_review_rows"])],
                    ["No targeted signal", n(s["no_targeted_signal_rows"])],
                    ["Historical V3.1 P1 (separate)", n(q["p1_rows"])],
                ]
            ),
            p(
                "Default score: maximum procedure weight plus up to three additional-indicator increments and a material-value increment. Not a probability, independent corroboration or audit materiality."
            ),
            heading("04  Sampling and QA"),
            p(
                f"Seeded proportional stratified sample: {s['sample']['selected_rows']} of {n(s['sample']['eligible_rows'])} eligible records; absolute sample value {gb(s['sample']['selected_absolute_minor'])}. No extrapolation or monetary-unit sampling."
            ),
            p(
                f"Synthetic anomaly QA: both traditional T08 and robust Z A01 identified {qac['injected']} of {qac['injected']} intentionally extreme injected values, no false signals in that easy fixture. Not a real-world detection estimate."
            ),
            heading("05  Measured execution"),
            tbl(
                [
                    ["Stage", "Seconds"],
                    ["V3 full pipeline", f"{v['total_seconds']:.3f}"],
                    ["V3.1 calibration / exports", f"{q['total_seconds']:.3f}"],
                    [
                        "V4 load, signals, scoring, sample",
                        f"{s['timings']['load_signals_risk_sampling']:.3f}",
                    ],
                    ["V4 SQLite", f"{s['timings']['sqlite']:.3f}"],
                    ["V4 exports", f"{s['timings']['exports']:.3f}"],
                    ["Pytest", tests],
                ]
            ),
            p(
                browser_label
                + ". Native Streamlit, Power BI, Alteryx, DuckDB and Excel recalculation remain unverified. Local single-user prototype; no external deployment.",
                "Small4",
            ),
            p(
                "Source: City of York Council All Payments to Suppliers, OGL v2.0. Exact source URLs and SHA-256 in provenance.json. No external completeness attestation.",
                "Small4",
            ),
        ]
    )
    pdf(o / "executive_report_v4.pdf", story)
    story = (
        title(
            "AuditFlow V4 Professional",
            "Portfolio case study | Hamid Asadi | University of Luxembourg",
        )
        + [
            p(
                "Master’s in Digital Transformation and FinTech | Independent AI-assisted portfolio | Target: Audit & Technology roles"
            ),
            heading("The business problem"),
            p(
                "Auditors need to reconcile supplied financial populations, screen transactions consistently, document exceptions and preserve traceability. Public data lack internal invoices and approvals, so findings must remain candidates."
            ),
            heading("What I implemented"),
            p(
                "Extended existing V3.1 ETL and scalable rules into a local Python application with CSV/XLSX ingestion, mapping, quarantine, configurable risk, evidence search, review workflow, sampling and downloadable reports. Preserved original data and code."
            ),
            tbl(
                [
                    ["Verified metric", "Result"],
                    ["Genuine rows", n(s["source_rows"])],
                    ["Net published expenditure", gb(s["processed_gbp_minor"])],
                    ["Frozen P1", n(s["v31_p1"])],
                    [
                        "Original evidence + new indicators",
                        f"{n(s['v31_evidence'])} + {n(s['exploratory_pairs'])}",
                    ],
                    ["Software validation", tests],
                ]
            ),
            heading("Architecture"),
            p(
                "Exact raw snapshots → V3 validation and audit → V3.1 posting-aware calibration → V4 exploratory indicators → risk / sampling → SQLite evidence and review → browser interface and reports."
            ),
            p(
                "Stack: Python, pandas, NumPy, RapidFuzz, SQLite, HTTPServer, HTML/CSS/JavaScript, pytest, Excel and PDF. Power BI/Alteryx implementation assets preserved.",
                "Small4",
            ),
            PageBreak(),
        ]
        + title(
            "Methodology and interview value",
            "Defensible review priorities, not inflated fraud claims",
        )
        + [
            heading("Design choices"),
            p(
                "Preserve every original finding, isolate reference conflicts, and compare posting totals when supported. Treat robust Z and month end as additional signals; correlated tests may overlap. No false-positive reduction is claimed."
            ),
            heading("Reproducibility and reliability"),
            p(
                f"Full V3 rerun: {v['total_seconds']:.3f}s; V3.1: {q['total_seconds']:.3f}s; V4 overlay stages: {sum(s['timings'].values()):.3f}s. Exact original hashes and integer-pence controls matched. Existing regression suite executed again before V4 validation."
            ),
            heading("Five-minute demonstration"),
            p(
                "1. Open aggregate dashboard and explain 131,464 rows and file controls. 2. Upload fictional QA CSV, map columns and run. 3. Inspect duplicate and quarantine evidence, change threshold and capacity. 4. Generate sample and append a hypothetical review event. 5. Export working papers; explain baseline vs configured High and limitations."
            ),
            heading("What I would improve in a client environment"),
            p(
                "Obtain invoice, settlement, approved supplier master and delegated authority evidence. Validate threshold policy and reviewer identities. Add persistent access-controlled case management and native BI integration only after independent testing."
            ),
            p(
                "Independent AI-assisted work, not a KPMG project or audit engagement. Reproduce the code and verify source attribution before publication. No native Power BI, Alteryx, Streamlit or DuckDB validation claimed.",
                "Small4",
            ),
        ]
    )
    pdf(o / "portfolio_case_study_v4.pdf", story)


if __name__ == "__main__":
    build()
