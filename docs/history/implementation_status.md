# Implementation status | 14 Dec 2026

> Historical document: records the earlier release at its execution date. For the current lightweight package, see [V3.1 methodology](version_31.md) and [reproduction instructions](reproduce.md). Prior full-archive output statements are historical.

| Deliverable | Status | Evidence / limitation |
|---|---|---|
| Real data acquisition | Partial | Publisher metadata verified, original binary CSV blocked; 40 genuine manually transcribed published rows used; no full annual population |
| Python ETL and audit engine | Executed | Row-preserving CSV, source hash, 14 test specifications, 12 executed; one insufficient, one not applicable |
| Risk register | Executed | 20 transaction-test pairs, review fields, transparent scores |
| Bank reconciliation | Executed on synthetic data | 8 bank and 8 GL fixture rows; exact, tolerance, timing, 1:2, 2:1, outstanding, unmatched, duplicate candidate; no bank balance roll-forward |
| SQL | Executed on SQLite | Six query files and exported results; DuckDB path supplied but not run |
| Excel working papers | Generated and structurally tested | Formula presence and independent totals validated; Excel recalculation not performed |
| Streamlit | Implemented, syntax checked | Runtime unavailable; dashboard not launched |
| Power BI | Implementation package | Fact/dimension CSV, relationships, M, DAX, design and acceptance checklist; native file/runtime unavailable |
| Alteryx | Implementation package | Tool-level guide and Mermaid architecture; no YXMD or execution |
| Benchmark | Measured | Small extract only, no manual baseline or efficiency claim |
| pytest | Executed | 17 passing tests, see benchmarks/pytest.txt |
| Reports / career documents | Generated | PDF reports, README, provenance, method, data dictionary, SOP and interview material; independent review pending |

## Before publishing
Reacquire original files, independently compare transcribed rows and licence, verify annual adapter schema and totals, test DuckDB and Streamlit locally, recalculate Excel formulas in Excel 365, implement native Alteryx and Power BI and compare outputs. Validate data model and approval thresholds with relevant data owner. Select code licence and review AI-generated implementation. No formal assurance or employer affiliation.
