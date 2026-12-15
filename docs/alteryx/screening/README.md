# AuditFlow 2.0 | Alteryx Designer reconstruction (not executed)

Use V1's detailed tool map at `alteryx/README.md` for rule definitions and source validation, but replace expensive all-pairs joins with the following bounded workflow. Export to separate folders. Native Alteryx fuzzy scoring will not necessarily equal RapidFuzz; use Python tool with the V2 engine for exact parity where supported or reconcile differences explicitly. No YXMD/native execution claimed.

| Stage | Designer tools and implementation | Acceptance |
|---|---|---|
| Immutable ingestion | Input Data all fields as strings; Record ID before sorting; preserve original CSV separately. Run `python -m auditflow.pipeline.screening --york-file ... --out outputs_york` as independent control oracle. | SHA-256, source row ordinal, signed/positive/credit controls |
| Schema & quality | Select, Formula, Filter; explicit date formats; integer minor units; preserve invalids on population stream. | No row deletion, raw values retained |
| T01 exact | Summarize count grouped by raw fields including publisher ref where present; Join counts >1 to all input rows. | Both original and repeat flagged |
| T02 potential | Sort supplier/amount/date; use Python tool for `v2.engine.audit` two-pointer window if available. Alternative: aggregate raw signature counts by date, join only dates in fixed ±7-day band (15 days), then subtract same-signature counts. Do not join the full transaction table to itself. | Unique transaction/test; no quadratic raw pairs |
| T03 fuzzy | Unique names; sort two neighbourhoods (name, token-sorted name), group by initial; generate offsets 1..20 within each block, join on block/ordinal; calculate score with Python RapidFuzz or Designer approximate Fuzzy Match; select best per name and join back. | Candidate comparisons <= 40 × unique names with V2 algorithm; native scorer differences recorded |
| T04–T10, T12–T13 | Filter, Formula, Summarize, Join; use integer amounts; IQR positive eligible only; review classification rather than assert miscoding. | Compare per-rule counts and IDs to Python |
| T11 calendar | Generate Rows month spine, join observed aggregates, retain null in unverified months. Review source controls and approved coverage before zero filling; Multi-Row Formula on sorted month; prior zero => undefined percent. | Missing != zero; separate period review table even if no transaction in month |
| Risk/evidence | Union rule outputs, Unique by transaction/test, stable source key + test, summarize test count; Formula severity; retain reviewer fields. | No duplicate pairs; source hash and row reference |
| Bank/GL synthetic | Exact grouped reference/date/amount, unique only. Anti-join consumed IDs. For residual reference groups >40 stop and report; tolerance and timing groups use mutual unique candidates; create two-line splits in both directions before allocation; block overlap; reconcile allocation totals. | Every ID consumed once; zero unallocated; unmatched open |
| Output | CSV population, exceptions, monthly, period exceptions, source controls, reconciliation. | Compare to run summary and SQL results |

Use `workflow_v2.mmd` as the architecture. Record Designer version, installed packages, actual run log and independent reconciliation before portfolio claims.
