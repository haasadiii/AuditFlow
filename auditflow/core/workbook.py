"""Generate Excel review pack. Formulas calculate on opening in Excel 365."""

from pathlib import Path
import json
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.chart import BarChart, Reference
from openpyxl.workbook.properties import CalcProperties


def build(out: Path):
    s = json.loads((out / "summary.json").read_text())
    wb = Workbook()
    wb.remove(wb.active)
    wb.calculation = CalcProperties(calcMode="auto", fullCalcOnLoad=True)

    def sheet(name, headers, rows):
        ws = wb.create_sheet(name)
        ws.append(headers)
        for row in rows:
            ws.append(
                [None if pd.isna(x) else (x.item() if hasattr(x, "item") else x) for x in row]
            )
        for cell in ws[1]:
            cell.fill = PatternFill("solid", fgColor="18384D")
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[1].height = 30
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        ws.sheet_view.showGridLines = False
        for i, col in enumerate(ws.columns, 1):
            width = min(52, max(13, max(len(str(c.value or "")) for c in col) + 2))
            ws.column_dimensions[get_column_letter(i)].width = width
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(vertical="top", wrap_text=True)
                if c.row % 2 == 0:
                    c.fill = PatternFill("solid", fgColor="EAF2F5")
        return ws

    def df(name, file, columns=None):
        d = pd.read_csv(out / file, keep_default_na=False)
        if columns:
            d = d[columns]
        return sheet(name, list(d.columns), d.itertuples(index=False, name=None))

    ex = sheet(
        "Executive",
        ["Metric", "Value", "Interpretation"],
        [
            ["Source", s["source"], s["scope"]],
            [
                "Transactions",
                "=COUNTA(Population!A:A)-1",
                "All loaded rows, not full annual population",
            ],
            ["Signed GBP", "=SUM(Population!C:C)", "Published amount, net basis"],
            ["Exceptions", "=COUNTA(Exceptions!A:A)-1", "Transaction-test pairs, not fraud"],
            ["Flagged rows", s["flagged_rows"], "Distinct IDs, calculated by pipeline"],
            [
                "Tests executed",
                "=COUNTIF('Test matrix'!F:F,\"Executed\")",
                "Remaining rules not applicable or insufficient",
            ],
            ["High exceptions", '=COUNTIF(Exceptions!I:I,"High")', "Review priority"],
            ["Reviewer", "", "Pending independent review"],
        ],
    )
    ex["B4"].number_format = "#,##0.00"
    ex.column_dimensions["C"].width = 58
    sheet(
        "Planning",
        ["Area", "Objective", "Scope / follow-up", "Owner", "Sign-off"],
        [
            [
                "AP / occurrence",
                "Review repeated records",
                "Obtain invoice IDs; no conclusion from published fields",
                "Reviewer",
                "",
            ],
            [
                "Classification",
                "Inspect varying categories",
                "Obtain coding policy",
                "Reviewer",
                "",
            ],
            [
                "Data quality",
                "Reconcile published extract",
                "Obtain original export and check completeness",
                "Reviewer",
                "",
            ],
            [
                "Bank reconciliation",
                "Demonstrate deterministic matching",
                "Synthetic only",
                "Reviewer",
                "",
            ],
        ],
    )
    pop = df(
        "Population",
        "transactions.csv",
        [
            "transaction_id",
            "supplier",
            "amount_gbp",
            "date",
            "category",
            "source_line",
            "invalid",
            "source_sha256",
        ],
    )
    for c in pop["C"][1:]:
        c.number_format = "#,##0.00;[Red](#,##0.00)"
    sheet(
        "Data quality",
        ["Check", "Result", "Expected"],
        [
            [
                "Rows with invalid fields",
                "=COUNTIF(Population!G:G,TRUE)",
                "0 for this extract; not whole source",
            ],
            ["Valid rows", s["valid_rows"], "All loaded rows assessed"],
            ["Numeric rows", s["numeric_rows"], "Check missing separately"],
            ["Raw SHA256", s["sha256"], "Immutable excerpt bytes"],
        ],
    )
    sheet(
        "Population control",
        ["Check", "Actual", "Expected", "Difference"],
        [
            ["Rows", "=COUNTA(Population!A:A)-1", s["rows"], "=B2-C2"],
            [
                "Signed amount GBP",
                "=SUM(Population!C:C)",
                s["signed_minor"] / 100,
                "=ROUND(B3-C3,2)",
            ],
        ],
    )
    mat = df(
        "Test matrix",
        "test_matrix.csv",
        [
            "test_id",
            "name",
            "assertion",
            "method",
            "expected",
            "status",
            "exceptions",
            "limitation",
            "evidence_reference",
        ],
    )
    mat.column_dimensions["D"].width = 52
    mat.column_dimensions["H"].width = 50
    exc = df(
        "Exceptions",
        "exceptions.csv",
        [
            "finding_id",
            "transaction_id",
            "test_id",
            "source_line",
            "amount_gbp",
            "supplier",
            "risk_category",
            "score",
            "severity",
            "evidence",
            "review_status",
            "recommended_followup",
            "reviewer_comments",
            "resolution_status",
        ],
    )
    dv = DataValidation(type="list", formula1='"Open,In review,Closed"')
    exc.add_data_validation(dv)
    dv.add(f"K2:K{max(2, exc.max_row)}")
    exc.conditional_formatting.add(
        f"H2:H{max(2, exc.max_row)}",
        CellIsRule(
            operator="greaterThanOrEqual",
            formula=["70"],
            fill=PatternFill("solid", fgColor="FCE4D6"),
        ),
    )
    r = pd.read_csv(out / "exceptions.csv")
    details = sheet(
        "Detailed tests",
        ["Test ID", "Count", "High priority", "Status"],
        [
            [
                t,
                f"=COUNTIF(Exceptions!C:C,A{i})",
                f'=COUNTIFS(Exceptions!C:C,A{i},Exceptions!I:I,"High")',
                status,
            ]
            for i, (t, status) in enumerate(
                pd.read_csv(out / "test_matrix.csv")[["test_id", "status"]].itertuples(
                    index=False, name=None
                ),
                2,
            )
        ],
    )
    chart = BarChart()
    chart.title = "Exceptions by test"
    chart.add_data(Reference(details, min_col=2, min_row=1, max_row=15), titles_from_data=True)
    chart.set_categories(Reference(details, min_col=1, min_row=2, max_row=15))
    chart.height = 9
    chart.width = 18
    details.add_chart(chart, "F2")
    dup = r[r.test_id.isin(["T01", "T02"])]
    dd = sheet(
        "Duplicate review",
        ["Finding ID", "Transaction ID", "Test", "Value lookup GBP", "Review"],
        [
            [
                x.finding_id,
                x.transaction_id,
                x.test_id,
                f'=IFERROR(_xlfn.XLOOKUP(B{i},Population!A:A,Population!C:C),"Missing")',
                "Pending",
            ]
            for i, x in enumerate(dup.itertuples(), 2)
        ],
    )
    sup = df("Supplier review", "suppliers.csv")
    sup.column_dimensions["A"].width = 50
    for c in sup["D"][1:]:
        c.number_format = "0.0%"
    sup["E1"] = "Excel positive GBP control"
    sup["F1"] = "Difference GBP"
    sup.column_dimensions["E"].width = 25
    sup.column_dimensions["F"].width = 20
    for i in range(2, sup.max_row + 1):
        sup.cell(
            i,
            5,
            f'=SUMIFS(Population!C:C,Population!B:B,A{i},Population!C:C,">0",Population!G:G,FALSE)',
        )
        sup.cell(i, 6, f"=ROUND(E{i}-B{i}/100,2)")
        sup.cell(i, 5).number_format = "#,##0.00"
        sup.cell(i, 6).number_format = "#,##0.00"
    for c in sup[1]:
        c.fill = PatternFill("solid", fgColor="18384D")
        c.font = Font(color="FFFFFF", bold=True)
    sup.auto_filter.ref = sup.dimensions
    rec = df("Bank reconciliation", "reconciliation.csv")
    n = rec.max_row
    rec.append(["Control totals", "", "", f"=SUM(D2:D{n})", f"=SUM(E2:E{n})", f"=SUM(F2:F{n})"])
    rec.append(
        [
            "Expected synthetic",
            "",
            "",
            s["bank_minor"],
            s["gl_minor"],
            s["bank_gl_difference_minor"],
        ]
    )
    rec.append(
        ["Variance", "", "", f"=D{n + 1}-D{n + 2}", f"=E{n + 1}-E{n + 2}", f"=F{n + 1}-F{n + 2}"]
    )
    rec["H1"] = "All values signed minor units (pence); synthetic only"
    rec.column_dimensions["H"].width = 55
    sheet(
        "Evidence",
        ["Source", "Location", "Licence / caveat"],
        [
            [
                "Wigan Council",
                "https://www.wigan.gov.uk/Docs/PDF/Council/Data-Protection-FOI/Open-Data/Open-Data-2025-26/Open-Data-M08-Nov-2025-Creditor-Payments.pdf#page=91",
                "Open Government Licence; transcribed selected rows",
            ],
            ["Raw excerpt", "data/raw/wigan_excerpt.csv", s["sha256"]],
            ["Bank/GL", "data/synthetic/", "Synthetic only"],
        ],
    )
    sheet(
        "Sign-off",
        ["Role", "Name", "Date", "Conclusion"],
        [
            ["Prepared by", "Hamid Asadi", "", "AI-assisted portfolio demonstration"],
            ["Independent reviewer", "", "", "Pending"],
            ["Final approval", "", "", "Not formal assurance"],
        ],
    )
    wb.save(out / "audit_working_papers.xlsx")


if __name__ == "__main__":
    build(Path(__file__).resolve().parents[2] / "examples/baseline")
