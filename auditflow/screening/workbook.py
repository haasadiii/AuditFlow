"""V2 Excel review pack. Requires optional artifact_tool spreadsheet runtime."""

from pathlib import Path
import argparse, json
import pandas as pd
from artifact_tool import Workbook, SpreadsheetFile


def build(out, destination):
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
        rows = [list(map(cell, r)) for r in rows]
        n = len(headers)
        sh.get_range_by_indexes(0, 0, 1, n).values = [list(headers)]
        h = sh.get_range_by_indexes(0, 0, 1, n)
        h.format = {
            "fill": "#18384D",
            "font": {"bold": True, "color": "#FFFFFF"},
            "wrap_text": True,
            "row_height": 30,
        }
        sh.freeze_panes.freeze_rows(1)
        if rows:
            sh.get_range_by_indexes(1, 0, len(rows), n).values = rows
        for i, col in enumerate(headers):
            width = (widths or {}).get(col, min(40, max(14, len(str(col)) + 3)))
            sh.get_range_by_indexes(0, i, max(len(rows) + 1, 2), 1).format.column_width = width
        if rows:
            sh.get_range_by_indexes(1, 0, len(rows), n).format.row_height = 18
        return sh

    def csvtab(name, file, columns=None, widths=None):
        d = pd.read_csv(out / file, keep_default_na=False)
        if columns:
            d = d[columns]
        return tab(name, d.columns, d.itertuples(index=False, name=None), widths)

    ex = tab(
        "Executive",
        ["Metric", "Value", "Scope / interpretation"],
        [
            ["Version", "2.0", "AI-assisted independent portfolio"],
            ["Source", s["source"], s["scope"]],
            ["Loaded rows", None, "All loaded records"],
            ["Signed GBP", None, "Net published amount"],
            ["Transaction-test findings", None, "Not fraud or proven error"],
            ["Distinct flagged", s["flagged_rows"], "Transaction IDs; avoid double counting"],
            ["Invalid rows", s["invalid_rows"], "Loaded quality flags"],
            ["Executed rules", None, "Coverage only; not assurance"],
            [
                "Period candidates",
                s.get("period_review_candidates", 0),
                "Separate month/test grain",
            ],
            [
                "Published scope certified",
                str(s["published_scope_certified"]),
                "Annual source not obtained in this run"
                if not s["published_scope_certified"]
                else "Reviewer-attested published scope only",
            ],
            [
                "Synthetic bank difference GBP",
                s["bank_gl_difference_minor"] / 100,
                "Synthetic only",
            ],
            [
                "Unallocated GBP",
                s["recon_unallocated_variance_minor"] / 100,
                "Allocation control; open items remain",
            ],
            ["Reviewer", "", "Pending independent review"],
        ],
        {"Metric": 32, "Value": 24, "Scope / interpretation": 64},
    )
    ex.get_range("C2:C14").format.wrap_text = True
    ex.get_range("C2:C14").format.row_height = 28
    tab(
        "Planning",
        ["Area", "Objective", "Evidence needed", "Reviewer sign-off"],
        [
            [
                "AP / occurrence",
                "Review duplicates and threshold candidates",
                "Original invoices, approvals, line splits",
                "",
            ],
            [
                "Period analysis",
                "Review source coverage and monthly change",
                "Full source, independent count and signed controls",
                "",
            ],
            [
                "Classification",
                "Inspect varying expense coding",
                "Source ledger and coding policy",
                "",
            ],
            [
                "Reconciliation",
                "Review unmatched and ambiguous groups",
                "Synthetic only; real statements required for assurance",
                "",
            ],
        ],
        {"Area": 25, "Objective": 45, "Evidence needed": 58, "Reviewer sign-off": 25},
    )
    pop = csvtab(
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
        {"transaction_id": 28, "supplier": 36, "category": 36, "source_sha256": 70},
    )
    pop.get_range(f"C2:C{max(2, s['rows'] + 1)}").set_number_format("#,##0.00;[Red](#,##0.00)")
    controls = csvtab("Population controls", "population_controls.csv")
    controls.get_range("D2:D5").formulas = [[f"=C{i}-B{i}"] for i in range(2, 6)]
    controls.get_range("D2:D5").conditional_formats.add_cell_is(
        {"operator": "notEqual", "formula": 0, "format": {"fill": "#FCE4D6"}}
    )
    csvtab("Data quality", "data_profile.csv", widths={"field": 32})
    mat = csvtab(
        "Test matrix",
        "test_matrix.csv",
        widths={
            "name": 32,
            "method": 55,
            "data_requirements": 45,
            "limitation": 55,
            "threshold_config": 36,
            "evidence_reference": 32,
        },
    )
    exc = csvtab(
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
            "source_sha256",
        ],
        {
            "finding_id": 30,
            "transaction_id": 28,
            "supplier": 36,
            "evidence": 62,
            "source_sha256": 70,
            "recommended_followup": 45,
        },
    )
    end = max(2, s["findings"] + 1)
    exc.get_range(f"K2:K{end}").data_validation = {
        "rule": {"type": "list", "values": ["Open", "In review", "Closed"]}
    }
    exc.get_range(f"H2:H{end}").conditional_formats.add_cell_is(
        {"operator": "greaterThanOrEqual", "formula": 70, "format": {"fill": "#FCE4D6"}}
    )
    f = pd.read_csv(out / "exceptions.csv", keep_default_na=False)
    m = pd.read_csv(out / "test_matrix.csv", keep_default_na=False)
    detail = tab(
        "Detailed tests",
        ["Test ID", "Findings", "High priority", "Status"],
        [[r.test_id, None, None, r.status] for r in m.itertuples()],
    )
    detail.get_range("B2:C15").formulas = [
        [
            f"=COUNTIF(Exceptions!$C$2:$C${end},A{i})",
            f'=COUNTIFS(Exceptions!$C$2:$C${end},A{i},Exceptions!$I$2:$I${end},"High")',
        ]
        for i in range(2, 16)
    ]
    dup = f[f.test_id.isin(["T01", "T02"])]
    dd = tab(
        "Duplicate review",
        ["Finding ID", "Transaction ID", "Test", "Value lookup GBP", "Review"],
        [[r.finding_id, r.transaction_id, r.test_id, None, "Pending"] for r in dup.itertuples()],
        {"Finding ID": 30, "Transaction ID": 30, "Value lookup GBP": 23},
    )
    pend = max(2, s["rows"] + 1)
    if len(dup):
        dd.get_range(f"D2:D{len(dup) + 1}").formulas = [
            [
                f'=IFERROR(INDEX(Population!$C$2:$C${pend},MATCH(B{i},Population!$A$2:$A${pend},0)),"Missing")'
            ]
            for i in range(2, len(dup) + 2)
        ]
    sup = csvtab("Supplier review", "suppliers.csv", widths={"supplier": 40})
    n = len(pd.read_csv(out / "suppliers.csv"))
    sup.get_range(f"D2:D{max(2, n + 1)}").set_number_format("0.0%")
    csvtab("Monthly coverage", "monthly.csv", widths={"coverage": 30, "change_basis": 35})
    csvtab(
        "Period exceptions",
        "period_exceptions.csv",
        widths={"evidence": 60, "coverage": 30, "change_basis": 35},
    )
    rec = csvtab(
        "Bank reconciliation",
        "reconciliation.csv",
        widths={
            "match_type": 27,
            "evidence": 58,
            "reference": 25,
            "bank_dates": 28,
            "gl_dates": 28,
        },
    )
    rn = len(pd.read_csv(out / "reconciliation.csv")) + 1
    rec.get_range(f"A{rn + 2}:F{rn + 4}").values = [
        ["Allocated totals", "", "", None, None, None],
        ["Source controls", "", "", s["bank_minor"], s["gl_minor"], s["bank_gl_difference_minor"]],
        ["Variance", "", "", None, None, None],
    ]
    rec.get_range(f"D{rn + 2}:F{rn + 2}").formulas = [[f"=SUM({c}2:{c}{rn})" for c in "DEF"]]
    rec.get_range(f"D{rn + 4}:F{rn + 4}").formulas = [[f"={c}{rn + 2}-{c}{rn + 3}" for c in "DEF"]]
    tab(
        "Evidence",
        ["Field", "Value"],
        [[k, str(v)] for k, v in manifest.items()]
        + [
            [
                "Wigan source",
                "https://www.wigan.gov.uk/Docs/PDF/Council/Data-Protection-FOI/Open-Data/Open-Data-2025-26/Open-Data-M08-Nov-2025-Creditor-Payments.pdf#page=91",
            ],
            ["York catalogue", "https://data.yorkopendata.org/dataset/all-payments-to-suppliers"],
            ["Bank/GL", "Synthetic only"],
        ],
        {"Field": 32, "Value": 95},
    )
    tab(
        "Sign-off",
        ["Role", "Name", "Date", "Conclusion"],
        [
            ["Prepared by", "Hamid Asadi", "", "AI-assisted portfolio"],
            ["Independent reviewer", "", "", "Pending"],
            ["Final approval", "", "", "No audit assurance"],
        ],
        {"Role": 28, "Name": 28, "Date": 20, "Conclusion": 45},
    )
    ex.get_range("B4").formulas = [[f"=COUNTA(Population!A2:A{pend})"]]
    ex.get_range("B5").formulas = [[f"=SUM(Population!C2:C{pend})"]]
    ex.get_range("B6").formulas = [[f"=COUNTA(Exceptions!A2:A{end})"]]
    ex.get_range("B9").formulas = [["=COUNTIF('Test matrix'!H2:H15,\"Executed\")"]]
    ex.get_range("B5").set_number_format("#,##0.00")
    ex.get_range("B12:B13").set_number_format("#,##0.00")
    # Compact verify; export native xlsx. Native Excel recalculation not claimed.
    print(
        w.inspect(
            {
                "kind": "table",
                "range": "Executive!A1:C14",
                "include": "values,formulas",
                "table_max_rows": 14,
                "table_max_cols": 3,
            }
        ).ndjson
    )
    print(
        w.inspect(
            {
                "kind": "table",
                "range": "Population controls!A1:D5",
                "include": "values,formulas",
                "table_max_rows": 5,
                "table_max_cols": 4,
            }
        ).ndjson
    )
    w.render({"sheet_name": "Executive", "range": "A1:C14", "scale": 1.2}).save(
        str(Path(destination).with_suffix(".preview.png"))
    )
    SpreadsheetFile.export_xlsx(w).save(str(destination))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="examples/screening")
    p.add_argument("--destination", default="examples/screening/audit_working_papers_v2.xlsx")
    a = p.parse_args()
    build(a.out, a.destination)
