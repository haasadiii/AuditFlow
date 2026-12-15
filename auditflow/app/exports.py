"""Application downloads: safe values, compact working paper, complete CSV separately."""

from io import BytesIO
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors


def safe(s):
    if isinstance(s, str) and s.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + s
    return s


def csv_bytes(frame):
    return frame.map(safe).to_csv(index=False).encode("utf-8-sig")


def workbook_bytes(c, m, r, s=None):
    # This is runtime application export, not the separately generated portfolio workbook.
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    b = Workbook()
    b.remove(b.active)
    frames = {
        "Controls": pd.DataFrame(
            [(k, str(v)) for k, v in c.items() if k != "source_manifest"],
            columns=["Control", "Value"],
        ),
        "Procedures": m[["test_id", "name", "status", "exceptions"]],
        "Priority review": r[r.capacity_selected].head(10000),
    }
    if s is not None:
        frames["Sampling"] = s
    for name, f in frames.items():
        sh = b.create_sheet(name)
        sh.append(list(f.columns))
        for row in f.itertuples(index=False, name=None):
            sh.append(
                [safe(x.item() if hasattr(x, "item") else x) if pd.notna(x) else None for x in row]
            )
        for cell in sh[1]:
            cell.font = Font(color="FFFFFF", bold=True)
            cell.fill = PatternFill("solid", fgColor="18364A")
        sh.freeze_panes = "A2"
        sh.auto_filter.ref = sh.dimensions
        for col in sh.columns:
            sh.column_dimensions[col[0].column_letter].width = min(
                50, max(14, len(str(col[0].value)) + 3)
            )
    out = BytesIO()
    b.save(out)
    return out.getvalue()


def pdf_bytes(c, m, r):
    out = BytesIO()
    styles = getSampleStyleSheet()
    p = lambda s: Paragraph(escape(str(s)), styles["BodyText"])
    story = [
        Paragraph("AuditFlow | Analytical review", styles["Title"]),
        p(
            "Independent portfolio demonstration; no audit assurance. All indicators require supporting evidence."
        ),
        Spacer(1, 12),
        p(f"Scope: {c['coverage']}"),
        p(
            f"Rows: {c['retained_rows']:,} | Parseable GBP net: GBP {c['processed_gbp_minor'] / 100:,.2f}"
        ),
        p(
            f"Quarantined rows: {c['quarantined_rows']:,} | Configured high-review rows: {int(r.priority.eq('High').sum()):,}"
        ),
        Spacer(1, 12),
    ]
    rows = [["Procedure", "Status", "Pairs"]] + [
        [p(x.test_id + " " + str(x.name)), p(x.status), str(x.exceptions)] for x in m.itertuples()
    ]
    tab = Table(rows, colWidths=[220, 180, 60], repeatRows=1)
    tab.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#18364A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#edf4f6")]),
            ]
        )
    )
    story.append(tab)
    SimpleDocTemplate(out).build(story)
    return out.getvalue()
