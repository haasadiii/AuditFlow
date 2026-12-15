# AuditFlow 3.1 | Methodology & actual release evidence

## Scope and version control

The two supplied City of York Council CSVs, V3 ingestion and core audit engine are unchanged. V3.1 consumes the verified V3 output files rather than replacing the data pipeline. It checks the SHA-256 of both original files against the frozen manifest, all 10 file controls, source counts/signed pence, original rule totals and canonical fingerprints of the relevant normalized transactions and original findings. The earlier baseline's complete output can be regenerated; `baseline/v3/` retains compact original results. Every original finding pair, ID, evidence, score and severity is copied into the union register and checked for exact equality. All original findings remain open; the narrower queue is an additional review disposition, not a closure or removal. Original status: Open/Unresolved; the new routing fields are also Open/Unresolved.

The V3 baseline processed 131,464 real published transaction lines (63,095 FY2024/25, 68,369 FY2025/26), signed £563,601,372.71, positive £585,074,275.63, negative −£21,472,902.92. All 24 months are observed. Ten source-to-processed count/monetary checks reconcile with zero variance. Original files are user-supplied snapshots of the public annual datasets; no publisher hash or ledger-wide control attestation is available. The included manifest hashes freeze the exact bytes supplied. They do not authenticate the publisher's full accounting system.

## Investigation: why 91.87%?

V3 screened 298,825 transaction/test pairs on 120,772 distinct records. High frequency (97,466), broad category variety (76,739) and broad split groupings (63,980) together produced 238,185 pairs (~79.71%). Three lines/day can be normal; a supplier can legitimately provide multiple services; sum of many small expense lines does not demonstrate procurement circumvention. V3's equal-line-amount test also generated 44,133 candidates without reliable invoice identifiers. These are valid *screening* observations with weak standalone specificity, not confirmed errors. Count and review coverage are not the same as detection accuracy.

## Default calibration profile (config/calibration_v31.json)

| Rule | Original V3 | V3.1 targeted criteria & rationale | Remaining limitation |
|---|---|---|---|
| T01 exact published repeats | All exact published-field repeats | Retain original; mandatory P1 for direct integrity signal | Not invoice identity |
| T02 potential duplicates | Same supplier and line amount, distinct fields, ±7 days | Coherent positive posting total, same normalized supplier, complete matching set of category/service-plan contexts, distinct nonblank publisher refs, ±7 inclusive days. One explicit witness and candidate count. P1 only mutually unique same-day match, no known reference conflict in either unit, ≥£5,000 total. | Reference semantics not attested; even isolated matches can be legitimate; recurring payment patterns remain P2 |
| T03 fuzzy supplier | Bounded name similarity ≥90 | Original evidence retained as context, not targeted on spelling similarity alone | May miss aliases; normalized name is not verified entity ID |
| T04 round amounts | Multiples of £1,000 | Context, not independent escalation | Round contractual amounts common |
| T05 threshold proximity | £4,500–<£5,000 | Context pending actual approval limits | £5,000 is illustrative, not verified council policy |
| T06 concentration | ≥10% eligible positive combined value | Context for risk assessment; preserve supplier analytics | Combined share is not evidence of error |
| T07 unusual dates | Weekend system-entry date | Context until posting calendar and batch process verified | Not settlement date |
| T08 outlier | Global 1.5 IQR | Within fiscal year/category among eligible positive single-category/single-service posting units, ≥30 observations, strictly above Q3 + 3×IQR, and ≥£5,000. Outer fence focuses on extreme peer deviations; peer comparison can identify new signals below original global fence. | Peer categories not necessarily economically homogeneous; thresholds descriptive, not audit materiality |
| T09 invalid mandatory fields | Mandatory invalid data | Retain original; P1 | Blank optional VAT field does not mean invalid transaction |
| T10 frequency | ≥3 lines per supplier/day | Count distinct refs per active day within supplier/year among eligible positive single-category/single-service units; require ≥20 observed active days, ≥10 refs on day and >Q3 + 3×IQR. Relative cadence rather than cross-supplier fixed count. | Active days only; not a predictive model or independent holdout; batches can be legitimate |
| T11 period changes | >50% adjacent-month positive expenditure | Preserve original applicable screening; no hits in V3 | Observed-file coverage only |
| T12 classification | Supplier in ≥2 categories | Eligible positive single-category/single-service units; supplier/year with ≥30 units, category frequency ≤2 and share ≤1%. Rare classification relative to same supplier, rather than diversity. | Rare work can be genuine; new suppliers and small groups have insufficient baseline |
| T13 splits | ≥2 small lines sum ≥£5,000 by supplier/date/category | Positive homogeneous units, same supplier/date/category/service, ≥2 distinct refs each individually in [£4,500,£5,000), total ≥£5,000. Focus on proximity to illustrative threshold, rather than any group of routine expenses. | Actual procurement policy and PO/approval trail required. May miss splitting into much smaller amounts; original rule retained as context |
| T14 Benford | Not applicable | Not applicable | Censored publication population |

Thresholds are chosen for interpretable review specificity: robust outer fences, minimum peer sample sizes, rare category support and consistent allocation context, not optimized to a desired rate. £5,000 floors and the 10% band inherit the illustrative demonstration threshold; they are not approved materiality or procurement policy. Numeric settings are configurable and validated (positive, finite values; integer counts; shares/bands between 0 and 1). Same-day mutual uniqueness is a defined evidence requirement for P1, not a learned score. No labels, independent validation set or adjudicated errors exist, so false-positive rates, recall, precision and fraud probabilities cannot be estimated. A reviewer should tune using approved business policies and corroborating samples, record settings/approval, and compare the entire evidence union, never target a lower flag rate in isolation.

## Duplicate & reference integrity

Source `Transaction_No` cannot be assumed to uniquely identify an invoice or payment. V3.1 starts with original row IDs (source SHA-256 + record ordinal). Within a source file, a nonblank ref must have the same normalized supplier and normalized system-entry date to form a coherent group. Mixed allocation categories/services are allowed: compare the full sorted set of distinct category/service-plan pairs, not arbitrary first lines. Positive units are the sum of integer pence across coherent lines; if any nonpositive/invalid line or missing allocation context exists, it is not eligible for targeted positive duplicate matching. Blank refs stay isolated. Original broader line-based findings remain available regardless.

If a reference has conflicting suppliers or dates, every row is isolated (no aggregation), recorded in `reference_integrity.csv` and flagged as uncertain in duplicate witness evidence. Repeated raw refs are excluded as a candidate pair, even when across source files (conservative; potential cross-year ref reuse can be missed). Same-reference multi-line allocations are not duplicate-payment evidence. Different refs are also not proven different payments. A sorted window counts candidate posting units with distinct refs and supplies a deterministic first chronological witness; no quadratic pair materialization. A peer can be a later or earlier entry; a witness is not necessarily the nearest. At P1, both units have exactly one candidate, witness date equal, no known reference conflict in either, complete context, and posting total at least the configured value floor. At P2, multiple recurring candidates and known reference conflicts remain reviewable. Aggregate posting totals cannot be summed repeatedly across their constituent line-level findings.

### Real-data reference investigation

- FY2024/25: 17,114 repeated reference groups, each exactly 2 rows (34,228 records).
- All 17,114 have two different normalized entry dates; 16,978 have different normalized suppliers as well. FY2025/26 contains no repeated reference rows.
- No coherent multi-line unit is formed in the actual supplied data. Every row remains a separate posting candidate unit (131,464). This is a conservative result, not a statement that the source has no legitimate multi-line accounting entries.
- 42,003 targeted duplicate candidate units; 11,350 have a known reference conflict in the selected witness pair. The old 44,133 line-based candidates remain documented, including the 2,130 no longer targeted.
- 876 P1 records with mutually unique same-day matches, no known reference conflict, and ≥£5,000 posting totals. Coherent multi-line aggregation, mixed categories, mixed credits, blank refs, cross-reference date conflicts and window edges were tested on **synthetic QA fixtures only**. No actual payment or invoice was confirmed as duplicate.

## Actual comparison (same source population)

| Rule | Original pairs | V3.1 targeted pairs | Original now context | New targeted |
|---|---:|---:|---:|---:|
| T01 | 0 | 0 | 0 | 0 |
| T02 | 44,133 | 42,003 | 2,130 | 0 |
| T03 | 716 | 0 | 716 | 0 |
| T04 | 1,214 | 0 | 1,214 | 0 |
| T05 | 3,180 | 0 | 3,180 | 0 |
| T06 | 0 | 0 | 0 | 0 |
| T07 | 80 | 0 | 80 | 0 |
| T08 | 11,317 | 4,202 | 7,736 | 621 |
| T09 | 0 | 0 | 0 | 0 |
| T10 | 97,466 | 8,388 | 89,078 | 0 |
| T11 | 0 | 0 | 0 | 0 |
| T12 | 76,739 | 287 | 76,452 | 0 |
| T13 | 63,980 | 1,770 | 62,210 | 0 |
| T14 (N/A) | 0 | 0 | 0 | 0 |
| **Total** | **298,825** | **56,650** | **242,796** | **621** |

56,029 original pairs remain targeted; 242,796 remain open in context; 621 additional outlier pairs produce a union of 299,446 pairs covering 120,864 distinct records. 51,585 of the original flagged rows remain targeted, 92 newly targeted distinct records were not flagged by any original rule, and 69,187 original flagged rows are not targeted (retained context). Original flagged rate 91.87%; all evidence union rate 91.94%; targeted rate 39.31%. A separate reference integrity queue has 34,228 records, of which 13,593 are also targeted. The union of targeted and reference integrity is 72,312 records (55.01%). The separate legacy High queue (all 1,592 old High pairs, 1,380 also targeted, 212 remain context) is preserved and must be considered separately; the combined targeted/reference number does not add legacy High records. Review workload does not equal actual misstatement incidence.

| Exclusive route | Rows | Signed GBP |
|---|---:|---:|
| P1 | 876 | 12,469,077.54 |
| P2 | 50,801 | 283,040,904.56 |
| Targeted total | 51,677 | 295,509,982.10 |
| Context only | 69,187 | See routing_totals.csv |
| No rule signal | 10,600 | See routing_totals.csv |

Reference integrity overlaps these mutually exclusive routes; `routing_totals.csv` splits by FY, route and overlap and reconciles the complete population once (131,464 / £563,601,372.71). Signed exposure is not financial loss; credits and positive lines are not equivalent, and no exceptions have been resolved. P1/P2 are reviewer routing priorities, not original V3 severity levels. A large P2 queue persists, mainly because legitimate recurring payments cannot be distinguished without invoices and settlement information. Do not remove recurring equal-amount candidates merely to lower the rate.

## Reviewer workpaper and evidence paths

| Output (generated locally in outputs_v31/) | Grain and use |
|---|---|
| `screening_register.csv` | One row per union transaction/test pair. Original ID, evidence, severity, score, `was_original`, `targeted`, calibrated evidence, routing reason, priority, source file/hash/line, publisher ref, posting ID/total, category, dates, signed pence and open review/resolution fields. All findings remain visible. New IDs use same deterministic transaction/test hash scheme as V3. |
| `targeted_review.csv` | P1 then P2, posting total descending, finding ID tie-break. Contains finding pairs; group by posting ID or transaction ID before aggregating. |
| `legacy_high_review.csv` | Every original V3 High finding with both original and calibrated dispositions; review even if context. |
| `duplicate_witnesses.csv` | Candidate unit/representative line, witness unit ID and raw ref, count of other units in window, day distance, known conflict in pair, posting context/total. Resolve representative IDs via original transaction table; all constituent lines share posting ID in screening register when flagged. |
| `reference_integrity.csv` | Every conflicting-reference row, raw ref, source hash/line, ref group count, distinct suppliers/dates and open status. Investigate actual source identifier semantics; not duplicate proof. |
| `transaction_routing.csv` | Every source row exactly once, exclusive P1/P2/Context/No signal + separate integrity overlap flag. |
| `rule_comparison.csv` / `routing_totals.csv` / `summary.json` | Compact counts and signed-value controls, retained/new evidence and measured timings. |
| `effective_config.json` | Exact calibration settings used. Store settings with results for reviewer approval. |

Review order: (1) reference-integrity issue with source owner and immutable input evidence, (2) P1 plus all original High, (3) P2 grouped by candidate witness or supplier/service context, (4) context signals for corroboration and risk-based sampling with reviewer-approved escalation. Never mark context as cleared automatically. Obtain invoice numbers, PO/approval records, credit notes, supplier master and bank/GL support; record reviewer decision and evidence before closing. Reconcile row counts and signed pence after review.

## QA and limitations

74 automated tests pass, including all 55 existing tests and 19 new unit/integration checks. New tests include coherent multi-line and mixed-context matching, same-reference exclusion, credits, blank refs, conflict isolation, distinct reference window boundary, ambiguity/P1 gating, split threshold edges, peer outliers, brute-force comparison, real witness validation, full original evidence parity and routing controls. Test log: `benchmarks/pytest_v31.txt` (74 passed in 12.46 s). A separate lightweight checkout fully regenerated V3 and V3.1, matched both canonical fingerprints and the comparison/routing outputs, and passed all 74 tests again in 12.47 s; see `benchmarks/clean_reproduction_v31.log`. Browser smoke test: `benchmarks/dashboard_v31.txt` (headless Chromium using HTML `set_content`, desktop/mobile and interaction checks; file navigation restricted). Actual calibration stage and end-to-end overlay timings in `release/summary.json`/`benchmarks/run_v31.json`; V3 original timings are kept separately. Not comparable to full V3 runtime. No manual savings claimed.

The source data is the two user-supplied published snapshots, not the full ledger or certified invoice/payment records. Source references are not proven globally unique; calendar dates represent system-entry dates. The data is threshold-censored and lacks actual approval policies/settlement. Positive homogeneous units and minimum peer coverage gate targeting; excluded original findings remain in the evidence union. Potential duplicate candidates may be legitimate repetitive care/service payments. Same-period peer fitting is descriptive; no labelled outcomes or external validation. Native Streamlit, DuckDB, Power BI, Alteryx and Excel recalculation are not verified; all original paths and guides retained. HTML dashboard is aggregate, not a row-level replacement for the review CSVs. V3 reporting code and original outputs are historical; V3.1 focuses on calibration, reproducibility and public-release usability.
