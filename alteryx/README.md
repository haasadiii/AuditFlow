# Alteryx Designer reconstruction guide (not executed)
Use your university Designer access. Workflow input is `data/raw/wigan_excerpt.csv` (all fields initially V_WString); config values from config/settings.json. The reference baseline is Python outputs; do not treat the workflow as validated until all checks pass. Set output directory to a new folder to avoid overwriting reference results.

| Stage | Tool | Configuration / outputs |
|---|---|---|
| 1 | Input Data | CSV UTF-8 header; keep all six fields. Add Record ID before any sorting. |
| 2 | Select | Rename raw columns; keep source_line and Record ID. |
| 3 | Data Cleansing | Trim duplicate working columns only; do not remove null rows or alter original columns. |
| 4 | Formula | `Uppercase(REGEX_Replace([supplier_raw], "[^a-zA-Z0-9]+", " "))`; Trim result. DateTimeParse([date_raw],"%d/%m/%Y"); parse amount with validation and convert to fixed decimal / signed integer cents. Currency GBP=1; mark unsupported currency invalid. |
| 5 | Filter | Invalid branch (missing fields or unparseable date/amount) -> T09; keep all rows for population controls. Valid positive branch for value tests. |
| 6 | Unique | Use raw supplier/date/category/amount/currency; Unique D emits repeat occurrences only. Join duplicate keys back to all records to flag originals too. |
| 7 | Join | Self-join valid rows on normalized supplier + amount; left Record ID < right ID; date gap <=7; remove exact-field repeats; Union both IDs. |
| 8 | Fuzzy Match | Unique supplier list; record key; company-name match style with minimum score 90; self match off; join results back to rows. Alteryx score differs from RapidFuzz; document differences. |
| 9 | Formula / Filter | Positive integer cents modulo 100000 =0 for round amount; [amount]>=4500 AND [amount]<5000 for T05; weekday check for T07. |
| 10 | Summarize / Join | Group supplier and sum positive amount; append total; share >=10%; join IDs. Group supplier/date count >=3; group supplier/category count distinct >=2. |
| 11 | Summarize / Formula | Quartiles Q1/Q3 on valid positive amounts, fence Q3+1.5*(Q3-Q1), filter above fence with >=20 values. Confirm interpolation differences. |
| 12 | Filter / Summarize / Join | Keep individual amounts <5000; group supplier/date/category; count>=2 and sum>=5000; join IDs. |
| 13 | Multi-Row Formula | Sort monthly aggregates by month, compare previous calendar month only after verifying complete periods; otherwise mark T11 insufficient. Benford T14 not applicable. |
| 14 | Union / Unique | Combine test-ID/row-ID/evidence streams, summarize unique row/test pairs; apply config scoring; retain evidence. |
| 15 | Output Data | Population, findings, test matrix, supplier aggregates, controls to CSV. |

## Reconciliation branch
Input separate synthetic bank and GL; Join on reference, amount and date for exact matches. Preserve unmatched outputs, then candidate join with date/amount tolerance. Summarize both sides to reject nonunique candidates; anti-join matched IDs before each later stage. For reference timing match use equal amount/reference. Group two-entry same-reference combinations on unmatched data only; compare sums and dates, reject ambiguous combinations. Output unmatched bank/GL and signed totals. This branch is a design, not an exported YXMD; use Python implementation as executable oracle.

## Acceptance
40 input/output, GBP 140,839.71, T01 2 rows, 20 total Python finding pairs (fuzzy/quantile methods can differ), 12 executed, 2 not executed, no duplicate consumption in synthetic matching. Record Designer version, screenshot of run results, and compare exported rows; investigate discrepancies before portfolio claims.
