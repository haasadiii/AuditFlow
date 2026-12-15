"""Reproducible executive report and two-page portfolio case study."""

from pathlib import Path
import json
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "examples/baseline"
W, H = A4
NAVY = HexColor("#15364A")
TEAL = HexColor("#087F83")
MUTED = HexColor("#526675")
PALE = HexColor("#EAF3F4")
INK = HexColor("#172B37")


def header(c, kind, page):
    c.setFillColor(NAVY)
    c.rect(0, H - 119, W, 119, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, H - 33, "AUDITFLOW  /  " + kind.upper())
    c.setFont("Helvetica-Bold", 25)
    c.drawString(40, H - 70, "Transaction testing & controls")
    c.setFont("Helvetica", 10)
    c.drawString(40, H - 92, "Hamid Asadi  |  Independent, AI-assisted portfolio  |  December 2026")
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8)
    c.drawString(40, 25, "Nonrandom public extract • Synthetic reconciliation • No audit assurance")
    c.drawRightString(W - 40, 25, str(page))


def text(c, y, body, size=10, leading=14, x=40, width=W - 80):
    c.setFillColor(INK)
    c.setFont("Helvetica", size)
    for line in simpleSplit(body, "Helvetica", size, width):
        c.drawString(x, y, line)
        y -= leading
    return y - 6


def section(c, y, heading):
    c.setFillColor(TEAL)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(40, y, heading)
    return y - 22


def cards(c, y, items):
    gap = 9
    w = (W - 80 - gap * (len(items) - 1)) / len(items)
    for i, (label, value) in enumerate(items):
        x = 40 + i * (w + gap)
        c.setFillColor(PALE)
        c.roundRect(x, y - 65, w, 65, 6, fill=1, stroke=0)
        c.setFillColor(TEAL)
        c.setFont("Helvetica-Bold", 18 if len(value) < 12 else 14)
        c.drawString(x + 10, y - 27, value)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 9)
        c.drawString(x + 10, y - 47, label)
    return y - 87


def table(c, y, rows, widths):
    x0 = 40
    h = 21
    for i, row in enumerate(rows):
        c.setFillColor(NAVY if i == 0 else (PALE if i % 2 else white))
        c.rect(x0, y - h, sum(widths), h, fill=1, stroke=0)
        c.setFillColor(white if i == 0 else INK)
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 9)
        x = x0
        for cell, w in zip(row, widths):
            c.drawString(x + 7, y - 14, str(cell))
            x += w
        y -= h
    return y - 15


def executive():
    s = json.loads((OUT / "summary.json").read_text())
    f = pd.read_csv(OUT / "exceptions.csv")
    m = pd.read_csv(OUT / "test_matrix.csv")
    c = canvas.Canvas(str(OUT / "executive_report.pdf"), pagesize=A4)
    c.setTitle("AuditFlow | Executive analytics report")
    header(c, "Executive analytics", 1)
    y = H - 145
    y = cards(
        c,
        y,
        [
            ("Loaded rows", str(s["rows"])),
            ("Signed GBP", f"{s['signed_minor'] / 100:,.2f}"),
            ("Finding pairs", str(s["findings"])),
            ("Flagged rows", str(s["flagged_rows"])),
        ],
    )
    y = section(c, y, "01  |  Scope and data quality")
    y = text(
        c,
        y,
        "The actual run uses 40 real published Wigan Council expenditure rows dated 25 and 28 April 2025, manually transcribed from an indexed public report. The source CSV download was blocked. All 40 loaded rows were retained; zero mandatory-field exceptions were identified. This does not establish completeness of the council ledger.",
    )
    y = section(c, y, "02  |  Review findings by rule")
    y = table(
        c,
        y,
        [["Test", "Screening procedure", "Pairs"]]
        + [[r.test_id, r.name, r.exceptions] for r in m.itertuples() if r.exceptions > 0],
        [55, 355, 105],
    )
    y = text(
        c,
        y,
        "Severity distribution: 2 high, 15 medium and 3 low. Multiple rules can flag one row. Matching published fields, classification variety and threshold groupings are review candidates, not verified errors. No supplier is accused of wrongdoing.",
    )
    y = section(c, y, "03  |  Scope exclusions")
    y = text(
        c,
        y,
        "12 of 14 rule specifications ran. Period change was insufficient because complete periods are unavailable; Benford was not applicable to this censored, nonrandom extract. All other zero counts are screening results, not evidence that controls operate effectively.",
    )
    c.showPage()
    header(c, "Executive analytics", 2)
    y = H - 145
    y = section(c, y, "04  |  Synthetic reconciliation")
    y = table(
        c,
        y,
        [
            ["Control", "GBP"],
            ["Bank signed activity", "1,070.01"],
            ["General ledger signed activity", "910.00"],
            ["Bank less GL", "160.01"],
            ["Matched tolerance difference", "0.01"],
            ["Bank-only fee + unmatched", "-80.00"],
            ["GL-only outstanding candidates", "240.00"],
            ["Bridge total", "160.01"],
        ],
        [360, 155],
    )
    y = text(
        c,
        y,
        "Five matching groups cover exact, amount/date tolerance, reference timing, one-to-two and two-to-one scenarios. All 16 source IDs are consumed once; two synthetic GL entries share attributes. Unmatched entries remain unresolved. No opening or closing balance certification.",
    )
    y = section(c, y, "05  |  Performance and review readiness")
    y = table(
        c,
        y,
        [["Stage", "Wall seconds"]]
        + [[k.replace("_seconds", "").title(), f"{v:.6f}"] for k, v in s["times"].items()]
        + [["Total core run", f"{s['total_seconds']:.6f}"]],
        [360, 155],
    )
    y = text(
        c,
        y,
        "17 pytest checks passed. SQL ran on SQLite; DuckDB, Streamlit runtime, Power BI and Alteryx were unavailable. Excel formulas were structurally checked, not recalculated by Excel. Measured run is small-extract only; excludes workbook, BI, PDF and Python startup. No manual savings claimed.",
    )
    y = section(c, y, "06  |  Recommended next actions")
    y = text(
        c,
        y,
        "Acquire and independently reconcile full annual original data; inspect invoices and authorisation evidence for review candidates; validate native tools and workbook calculations before publication. See docs/provenance.md and docs/methodology.md for source, licence and thresholds.",
    )
    c.save()


def portfolio():
    s = json.loads((OUT / "summary.json").read_text())
    c = canvas.Canvas(str(OUT / "portfolio_case_study.pdf"), pagesize=A4)
    c.setTitle("AuditFlow | Portfolio case study")
    header(c, "Portfolio case study", 1)
    y = H - 145
    y = text(
        c,
        y,
        "Master’s in Digital Transformation and FinTech, University of Luxembourg. Expected graduation July 2027. Target: KPMG Luxembourg Junior Audit & Technology Specialist.",
        11,
        15,
    )
    y = section(c, y, "The problem")
    y = text(
        c,
        y,
        "Audit teams need repeatable financial transaction screening that preserves original evidence, separates review candidates from conclusions, and gives reviewers clear follow-up actions. AuditFlow complements FundAudit (valuation and NAV) and RegTech (risk and compliance) with accounts-payable and reconciliation analytics.",
    )
    y = section(c, y, "The implemented solution")
    y = text(
        c,
        y,
        "Python and pandas preserve all loaded rows and standardize supplier, date and currency fields. RapidFuzz supports candidate name matching. Configurable rules generate a transaction-test register with evidence and priorities; SQL independently checks totals and duplicate patterns. A separate synthetic bank/GL module demonstrates controlled matching.",
    )
    labels = ["Source", "ETL + QA", "Audit rules", "Review outputs"]
    ww = (W - 80 - 30) / 4
    for i, label in enumerate(labels):
        x = 40 + i * (ww + 10)
        c.setFillColor(PALE)
        c.roundRect(x, y - 38, ww, 38, 5, fill=1, stroke=0)
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(x + ww / 2, y - 23, label)
        if i < 3:
            c.setStrokeColor(TEAL)
            c.line(x + ww, y - 19, x + ww + 10, y - 19)
    y -= 60
    y = cards(
        c,
        y,
        [("Real loaded rows", "40"), ("Executed rules", "12 / 14"), ("pytest checks", "17 / 17")],
    )
    y = section(c, y, "What the evidence supports")
    y = text(
        c,
        y,
        "The fixed published extract totals GBP 140,839.71. The engine produced 20 transaction-test pairs affecting 12 rows, retained all 40 rows, and ran six SQL queries. The reconciliation fixture demonstrated unique matching and a fully allocated signed activity difference of GBP 160.01. No actual fraud or misstatement was established.",
    )
    y = section(c, y, "Evidence trail")
    y = text(
        c,
        y,
        "Each finding links to a local row ID, source-line locator and SHA-256 hash of the transcribed file. Original PDF bytes and full CSV were unavailable; the hash does not authenticate the publisher file. Independent reproduction is required.",
    )
    c.showPage()
    header(c, "Portfolio case study", 2)
    y = H - 145
    y = section(c, y, "Technical stack and status")
    y = table(
        c,
        y,
        [
            ["Component", "Demonstrated status"],
            ["Python / pandas / RapidFuzz", "Executed"],
            ["SQLite SQL / CSV exports", "Executed"],
            ["Excel working papers", "Generated; formulas structurally tested"],
            ["DuckDB / Streamlit", "Code supplied; runtime unavailable"],
            ["Power BI / Alteryx", "Reconstruction package; not executed"],
        ],
        [200, 315],
    )
    y = section(c, y, "Fit with KPMG Luxembourg")
    y = text(
        c,
        y,
        "The official role posted 19 October 2026 combines engagement planning, audit testing, reconciliations, clear documentation, reusable data workflows and visual reporting. AuditFlow illustrates those concepts through a test matrix, evidence register, matching controls, SQL, Excel review pack and documented handoff. Native Power BI and Alteryx execution remain learning milestones, not claimed competencies.",
    )
    y = section(c, y, "Reproducible demonstration")
    y = text(
        c,
        y,
        "Run python run_pipeline.py --backend sqlite, then python -m src.workbook, python -m src.bi_export and python -m pytest -q. Open the exception register and population controls. Review the synthetic matching output; explain why unresolved entries require supporting evidence.",
    )
    y = section(c, y, "Limitations and next milestone")
    y = text(
        c,
        y,
        "The 40 records are a nonrandom convenience extract, not a population-wide audit. No full-size performance or manual efficiency claim. Obtain the preferred York annual export, validate original schema and source controls, test DuckDB and Streamlit locally, recalculate the workbook and reproduce the native BI workflows.",
    )
    y = section(c, y, "Sources and authorship")
    y = text(
        c,
        y,
        "Wigan Council expenditure report, November 2025 title; Open Government Licence. Official KPMG Luxembourg careers posting, accessed 14 December 2026. Full links and limitations are in docs/provenance.md and docs/career.md. AI-assisted implementation and verification; author review pending. Independent portfolio, not commissioned by KPMG.",
        9,
        13,
    )
    c.save()


if __name__ == "__main__":
    executive()
    portfolio()
