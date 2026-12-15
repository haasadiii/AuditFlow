"""V3 review workbook: complete controls and high-priority queue; full data remains in CSV/SQL."""

from pathlib import Path
import json, pandas as pd
from artifact_tool import Workbook, SpreadsheetFile

ROOT = Path(__file__).resolve().parents[2]


def build(out=ROOT / "outputs_v3"):
    out = Path(out)
    s = json.loads((out / "summary.json").read_text())
    manifest = json.loads((out / "source_manifest.json").read_text())
    w = Workbook.create()

    def cell(x):
        if pd.isna(x):
            return None
        if hasattr(x, "item"):
            x = x.item()
        if isinstance(x, str) and x.startswith(("=", "+", "-", "@")):
            return "'" + x
        return x

    def tab(name, headers, rows, widths=None):
        sh = w.worksheets.add(name)
        headers = list(headers)
        rows = [list(map(cell, r)) for r in rows]
        n = len(headers)
        sh.get_range_by_indexes(0, 0, 1, n).values = [headers]
        sh.get_range_by_indexes(0, 0, 1, n).format = {
            "fill": "#18384D",
            "font": {"bold": True, "color": "#FFFFFF"},
            "wrap_text": True,
            "row_height": 31,
        }
        sh.freeze_panes.freeze_rows(1)
        if rows:
            sh.get_range_by_indexes(1, 0, len(rows), n).values = rows
        for i, col in enumerate(headers):
            sh.get_range_by_indexes(0, i, max(len(rows) + 1, 2), 1).format.column_width = (
                widths or {}
            ).get(col, min(39, max(15, len(str(col)) + 3)))
        return sh

    def frame(name, d, widths=None):
        return tab(name, d.columns, d.itertuples(index=False, name=None), widths)

    def read(name):
        return pd.read_csv(out / f"{name}.csv", keep_default_na=False)

    ex = tab(
        "Executive",
        ["Metric", "Value", "Interpretation"],
        [
            ["Release", "3.0", "AI-assisted portfolio"],
            ["Real source rows", None, "Both annual files; complete relative to supplied files"],
            ["Net GBP", None, "Published amounts exclude VAT"],
            ["Positive GBP", None, "Signed positive entries"],
            ["Credit GBP", None, "Negative corrections or credits"],
            ["Finding pairs", None, "Multiple tests per record; not proven error"],
            ["Distinct flagged", None, "Counted once per record"],
            ["High-priority pairs", None, "All High findings included in workbook"],
            ["Rules executed", None, "Benford not applicable"],
            ["Population differences", None, "10 source-to-processed controls"],
            ["Observed months", 24, "No external completeness certification"],
            [
                "Synthetic bank-GL GBP",
                s["bank_gl_difference_minor"] / 100,
                "Fixture only; separate",
            ],
            [
                "Synthetic unallocated GBP",
                s["recon_unallocated_variance_minor"] / 100,
                "Allocation control; open items remain",
            ],
            ["Review status", "Pending", "No assurance or independent sign-off"],
        ],
        {"Metric": 32, "Value": 24, "Interpretation": 70},
    )
    ex.get_range("C2:C15").format.wrap_text = True
    ex.get_range("C2:C15").format.row_height = 25
    a = read("annual")
    a["signed_gbp"] = a.signed_minor / 100
    a["positive_gbp"] = a.positive_minor / 100
    a["credit_gbp"] = a.credit_minor / 100
    annual = frame(
        "Annual",
        a[
            [
                "fiscal_year",
                "rows",
                "signed_gbp",
                "positive_gbp",
                "credit_gbp",
                "invalid_rows",
                "findings",
                "flagged_rows",
                "suppliers",
                "signed_yoy_pct",
            ]
        ],
    )
    annual.get_range("C2:E3").set_number_format("#,##0.00;[Red](#,##0.00)")
    controls = frame(
        "Population controls",
        read("population_controls"),
        {"source_file": 32, "control": 23, "source": 24, "processed": 24},
    )
    controls.get_range("E2:E11").formulas = [[f"=D{i}-C{i}"] for i in range(2, 12)]
    controls.get_range("E2:E11").conditional_formats.add_cell_is(
        {"operator": "notEqual", "formula": 0, "format": {"fill": "#FCE4D6"}}
    )
    p = read("monthly")
    p["signed_gbp"] = p.signed_minor / 100
    p["positive_gbp"] = p.positive_minor / 100
    p["credit_gbp"] = p.credit_minor / 100
    p["signed_ytd_gbp"] = p.signed_ytd_minor / 100
    mon = frame(
        "Monthly",
        p[
            [
                "month",
                "fiscal_year",
                "rows",
                "signed_gbp",
                "positive_gbp",
                "credit_gbp",
                "positive_change_pct",
                "signed_ytd_gbp",
                "yoy_signed_change_pct",
                "coverage",
            ]
        ],
        {"coverage": 46},
    )
    mon.get_range("D2:F25").set_number_format("#,##0.00")
    mon.get_range("H2:H25").set_number_format("#,##0.00")
    chart = ex.charts.add(
        "line", {"title": "Observed monthly net expenditure (GBP)", "has_legend": False}
    )
    series = chart.series.add("Net GBP")
    series.category_formula = "'Monthly'!$A$2:$A$25"
    series.formula = "'Monthly'!$D$2:$D$25"
    chart.set_position("E2", "M16")
    mat = read("test_matrix")
    frame(
        "Test matrix",
        mat,
        {
            "name": 32,
            "method": 55,
            "data_requirements": 45,
            "limitation": 55,
            "threshold_config": 36,
            "evidence_reference": 30,
        },
    )
    detail = frame(
        "Detailed results",
        mat[["test_id", "name", "status", "exceptions", "high", "medium", "low"]],
        {"name": 34},
    )
    detail.get_range("H1").values = [["Severity total check"]]
    detail.get_range("H2:H15").formulas = [[f"=D{i}-SUM(E{i}:G{i})"] for i in range(2, 16)]
    q = read("priority_review")
    cols = [
        "review_rank",
        "finding_id",
        "transaction_id",
        "test_id",
        "source_file",
        "source_line",
        "amount_gbp",
        "score",
        "severity",
        "evidence",
        "review_status",
        "reviewer_comments",
    ]
    hi = frame(
        "Priority review ALL",
        q[cols],
        {
            "finding_id": 30,
            "transaction_id": 30,
            "source_file": 32,
            "evidence": 65,
            "reviewer_comments": 35,
        },
    )
    hi.get_range(f"K2:K{len(q) + 1}").data_validation = {
        "rule": {"type": "list", "values": ["Open", "In review", "Closed"]}
    }
    hi.get_range(f"G2:G{len(q) + 1}").set_number_format("#,##0.00")
    exposure = read("distinct_priority_exposure")
    exposure["signed_gbp"] = exposure.signed_minor / 100
    frame("Distinct exposure", exposure[["priority", "rows", "signed_gbp"]])
    sup = read("suppliers")
    sup["positive_gbp"] = sup.positive_minor / 100
    ss = frame(
        "Top suppliers",
        sup.head(100)[["supplier", "positive_gbp", "lines", "share"]],
        {"supplier": 45},
    )
    ss.get_range("D2:D101").set_number_format("0.00%")
    refs = read("repeated_references")
    frame(
        "Repeated ref sample",
        refs.head(250)[
            [
                "transaction_id",
                "source_file",
                "publisher_transaction_no",
                "source_line",
                "amount_minor",
                "reference_group_rows",
                "review_note",
            ]
        ],
        {
            "transaction_id": 30,
            "source_file": 32,
            "publisher_transaction_no": 30,
            "review_note": 70,
        },
    )
    frame("Data quality", read("data_profile"), {"field": 30, "source": 32})
    frame("Period candidates", read("period_exceptions"), {"evidence": 65, "coverage": 48})
    rec = frame(
        "Synthetic reconciliation",
        read("reconciliation"),
        {"match_type": 27, "evidence": 62, "bank_dates": 28, "gl_dates": 28},
    )
    rec.get_range("A12:F14").values = [
        ["Allocated totals", "", "", None, None, None],
        ["Source controls", "", "", s["bank_minor"], s["gl_minor"], s["bank_gl_difference_minor"]],
        ["Variance", "", "", None, None, None],
    ]
    rec.get_range("D12:F12").formulas = [[f"=SUM({c}2:{c}10)" for c in "DEF"]]
    rec.get_range("D14:F14").formulas = [[f"={c}12-{c}13" for c in "DEF"]]
    tab(
        "Evidence",
        ["Source", "Field", "Value"],
        [[m["source"], k, str(v)] for m in manifest for k, v in m.items()]
        + [
            ["All", "Full population", "outputs_v3/transactions.csv"],
            ["All", "Full exception register", "outputs_v3/exceptions.csv"],
            ["All", "All repeated references", "outputs_v3/repeated_references.csv"],
            ["All", "SQL evidence", "outputs_v3/auditflow.sqlite"],
            ["All", "Publisher", "https://data.yorkopendata.org/dataset/all-payments-to-suppliers"],
        ],
        {"Source": 33, "Field": 34, "Value": 100},
    )
    tab(
        "Planning and sign-off",
        ["Area", "Objective / scope", "Evidence / limitation", "Reviewer", "Conclusion"],
        [
            [
                "Population",
                "File-level reconciliation",
                "External ledger completeness not verified",
                "",
                "Pending",
            ],
            [
                "AP",
                "Review candidates, prioritize High",
                "Invoices, supplier IDs, orders and approvals required",
                "",
                "Pending",
            ],
            ["Periods", "Observed 24 months", "Not external coverage assurance", "", "Pending"],
            [
                "Reconciliation",
                "Synthetic fixture only",
                "Real bank and GL unavailable",
                "",
                "Pending",
            ],
            [
                "Prepared by",
                "Hamid Asadi",
                "AI-assisted portfolio; full evidence in CSV/SQL",
                "",
                "Pending independent review",
            ],
        ],
        {
            "Area": 24,
            "Objective / scope": 42,
            "Evidence / limitation": 65,
            "Reviewer": 25,
            "Conclusion": 32,
        },
    )
    for pos, formula in {
        "B3": "=SUM(Annual!B2:B3)",
        "B4": "=SUM(Annual!C2:C3)",
        "B5": "=SUM(Annual!D2:D3)",
        "B6": "=SUM(Annual!E2:E3)",
        "B7": "=SUM('Detailed results'!D2:D15)",
        "B8": "=SUMIF('Distinct exposure'!A2:A5,\"<>Not flagged\",'Distinct exposure'!B2:B5)",
        "B9": "=SUM('Detailed results'!E2:E15)",
        "B10": "=COUNTIF('Detailed results'!C2:C15,\"Executed\")",
        "B11": "=COUNTIF('Population controls'!E2:E11,\"<>0\")",
    }.items():
        ex.get_range(pos).formulas = [[formula]]
    ex.get_range("B4:B6").set_number_format("#,##0.00;[Red](#,##0.00)")
    ex.get_range("B13:B14").set_number_format("#,##0.00")
    print(
        w.inspect(
            {
                "kind": "table",
                "range": "Executive!A1:C15",
                "include": "values,formulas",
                "table_max_rows": 15,
                "table_max_cols": 3,
            }
        ).ndjson
    )
    print(
        w.inspect(
            {
                "kind": "table",
                "range": "Population controls!A1:E11",
                "include": "values,formulas",
                "table_max_rows": 11,
                "table_max_cols": 5,
            }
        ).ndjson
    )
    w.render({"sheet_name": "Executive", "range": "A1:C15", "scale": 1.2}).save(
        str(out / "workbook_preview.png")
    )
    SpreadsheetFile.export_xlsx(w).save(str(out / "audit_working_papers_v3.xlsx"))


if __name__ == "__main__":
    build()
