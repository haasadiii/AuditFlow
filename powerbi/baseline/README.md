# Power BI implementation (not executed)
Install Power BI Desktop on Windows. Run `python -m auditflow.core.bi_export` after the core pipeline. Create RootFolder parameter pointing at the absolute `powerbi/data` directory; create LoadCsv function from LoadCsv.pq. Create each query separately from queries.pq, including headers and types; Close & Apply. Add one DAX measure at a time from measures.dax.

## Model
Two fact tables at different grains: FactTransaction = source row; FactException = unique transaction/test. DimSupplier, DimDate and DimCategory each have 1-to-many single-direction relationships from their respective key to both facts. DimTest[test_id] 1-to-many to FactException[test_id]. FactReconciliation stays disconnected because it is synthetic. No direct fact-to-fact relationship; avoid double counting transaction values from findings. Drill-through on FactException[transaction_id]; use a table with evidence and source line. A complete calendar table should replace the observed date dimension for a verified annual import; the supplied dates only represent loaded records.

## Pages
1. Overview: cards Loaded Rows, Signed GBP, Invalid Rows, Findings, Flagged Rows, Executed Tests; bar findings by test and severity; slicers date, category, supplier. Explicit subtitle: nonrandom extract.
2. AP risk: supplier share and spend bars; observed month trends (not complete); detail of category and review status.
3. Exception drill-down: test, transaction ID, score, severity, evidence, status, reviewer comments; keep source-line and hash available. Test filters affect findings but not transaction denominator; label accordingly.
4. Synthetic reconciliation: bank/GL/difference cards; table by match type and IDs, separated from real extract.

## Acceptance checks
No filters: 40 loaded, GBP 140,839.71 signed; 20 finding rows, 12 flagged rows, 0 invalid, 12 executed tests. Reconciliation difference GBP 160.01 synthetic. Confirm dimension keys unique, no unmatched foreign keys, no bidirectional relationships, and compare totals against examples/baseline/summary.json. Export PBIX locally after verification; no PBIX/PBIP is included. Review statuses are imported snapshots, not a workflow database.
