# Career and interview guide | Hamid Asadi

## CV (three ATS-compatible bullets; use after independently reproducing)
- Extended an AI-assisted Python/SQL audit analytics project processing 131,464 published financial records and GBP 563.60m net expenditure across two fiscal years; reproduced source hashes, 10 population controls and 299,446 historical evidence pairs.
- Implemented local CSV/XLSX upload, schema mapping, quarantine, configurable transaction risk, evidence drill-down, SQLite review history, deterministic sampling and downloadable Excel/PDF working papers; preserved 13 existing applicable audit procedures and added three explainable exploratory indicators.
- Executed 99 automated tests including baseline regression and HTTP integration; documented real-data processing benchmarks, reproducible acquisition, Power BI/Alteryx implementation assets and methodological limitations.

## LinkedIn description
AuditFlow V4 Professional is my independent AI-assisted portfolio project at the University of Luxembourg. It extends an existing transaction-testing pipeline over two years of published expenditure (131,464 records, GBP 563.60m net) into a functional local audit analytics workspace. The application maps uploaded CSV/XLSX files, reconciles parseable values, retains quarantined rows, screens transactions, supports configurable review priority, sampling, evidence investigation and report downloads. All original evidence is retained and 99 automated tests passed. It is an exploratory portfolio demonstration, not formal audit assurance or a KPMG engagement. Native Power BI/Alteryx/Streamlit execution is not claimed.

## GitHub description
Reproducible Python/SQLite audit analytics workspace: real published expenditure, mapped uploads, row-level evidence, configurable risk, sampling and review workflow.

## 90-second introduction
0–15s: Explain the AP review problem and public-data limitations. 15–35s: Show 131,464 records, GBP 563.6m and exact source controls; explain the original 91.87% screening rate and V3.1 posting-aware routing. 35–55s: Show V4 upload-to-analysis and quarantine; distinguish original P1 876 from the configurable High 1,471. 55–75s: Show source evidence, sample seed and review controls, export working papers. 75–90s: Discuss 99 tests, independent file-level validation, data licensing, no invoice/settlement evidence, and AI-assisted development.

## Five-minute live demonstration
0:00–0:45: Open offline dashboard. Explain annual figures, source scope and historical baseline. 0:45–1:45: Launch `python -m v4.server`; upload `data/synthetic/v4_demo.csv`, ISO date format, map fields and run. Identify fractional-pence quarantine and exact positive values. 1:45–2:30: Search T02, inspect evidence, describe distinct reference and allocation limitations. 2:30–3:15: Change weights, priority floor and capacity; inspect sensitivity. Explain that priority is not fraud probability. 3:15–4:00: Generate a seed-42 sample; show evidence and a hypothetical Under Review event. 4:00–4:40: Export Excel/PDF and full CSVs; explain separate evidence and sampling populations. 4:40–5:00: Discuss real-data reproduction, tests and what client invoice/bank evidence would be required. Never represent a synthetic demo as actual council activity.

## 30 technical interview questions
1. **Why integer pence?** Decimal parsing avoids binary floating errors in controls; no silent fractional-penny rounding in V4 upload.
2. **How do you prove a file is unchanged?** SHA-256 compared with the frozen source manifest; not proof of publisher authenticity.
3. **What is row grain?** One supplied published accounting record, not necessarily invoice or payment; transaction ID derives from source hash prefix and ordinal.
4. **How do you handle encodings?** V3 validates UTF-8/CP1252; V4 CSV tries UTF-8 BOM then CP1252. Exact original schema enforced for York.
5. **How do you handle dates?** Explicit user-selected format for upload; York handles documented mixed formats; no ambiguous inference.
6. **What does quarantine mean?** Retain row and reason, exclude from eligible analytics; retain parseable GBP in file-level totals.
7. **What happens without category?** T01/T12/T13/A01 disabled; internal placeholder is not a real category. Unmapped is not data error.
8. **How do you handle currency?** GBP only, explicit mapping or user declaration; other currencies quarantined, no assumed FX.
9. **How do you prevent quadratic duplicate operations?** V2 sorted window tracks signature counts; V3.1 compares bounded posting candidate windows.
10. **Why preserve duplicate records?** Identical amounts may be legitimate line allocations, recurring invoices or credits; inspect evidence rather than delete.
11. **How are legitimate multi-line entries handled?** V3.1 groups only coherent same-file reference/supplier/date units; conflicts isolated, matching context sets compared. Generic upload remains broad.
12. **What is fuzzy matching?** RapidFuzz token-sort similarity on bounded name neighborhoods. Candidate search may miss aliases, not supplier master merging.
13. **How do you validate file totals?** V3 independent CSV/Decimal and pandas controls on rows, signed, positive, negative and absolute pence, plus SQL.
14. **Why keep original and calibrated findings?** Audit trail and reproducibility; routing is not resolution.
15. **How does robust Z work?** 0.67448975*(x-median)/MAD, positive valid peers by fiscal year/category; n>=30, MAD>0, Z>3.5 and GBP>=5000.
16. **What happens if MAD=0?** No robust Z signal from that peer group; undefined statistic, not zero risk.
17. **Why no Isolation Forest?** Explainable peer statistics provide clear evidence; no reliable labelled fraud training set or demonstrated need for complexity.
18. **How evaluated anomaly methods?** Seeded 1,000-row fictional QA set, 10 extreme injections; both methods caught all ten and no ordinary fixture rows. Not generalizable.
19. **What is a false-positive rate?** FP/(FP+TN) requires labels. Real published records are unlabelled, so no real FPR claimed.
20. **How is the new risk score computed?** Max weight + bounded extra indicators + value increment; cap 100. Correlated signals may overlap; score is a heuristic.
21. **What is the difference between P1 and High?** Frozen P1 is corroborated V3.1 posting screen; High is configurable V4 weighted routing, not replacement.
22. **How is review capacity used?** Sort by score and ID, select top n signal-bearing rows; all findings remain.
23. **What is a seeded sample?** Reproducible RNG without replacement on stable ID order. Stratified proportional allocation with largest remainder; no projection.
24. **Why SQLite?** Local reproducible persistence, FK integrity, parameterized queries, simple SQL aggregate verification; no server dependency.
25. **How prevent SQL injection?** Parameter bindings for identifiers in review/search history; predefined export names and fixed table names.
26. **How prevent unsafe file uploads?** Allow CSV/XLSX, file/row/column/archive limits, formula rejection, no arbitrary filesystem path, loopback and token checks.
27. **How does review history work?** Append events linked to finding, allowed transitions and evidence/approver checks; local temporary DB not authenticated.
28. **How do you test the UI?** HTTP integration verifies backend endpoints and reports; Chromium rendered same UI via test bridge because direct navigation blocked.
29. **How do you reproduce tests?** Install pinned deps, acquire exact files, execute V3/V3.1/V4 in sequence, run pytest. Public CI subset doesn't need York files.
30. **How would you productionize?** Durable case management, identity/RBAC, independent security review, input scale/load tests, policy calibration, and genuine native integration testing.

## 20 audit and internal control questions
1. **What assertions does duplicate screening address?** Occurrence and accuracy; matching fields are not evidence of double settlement.
2. **Does zero reconciliation variance mean audit completeness?** No, file-level completeness only; reconcile to independently sourced GL/control totals for assurance.
3. **What is the population?** Two supplied York published expenditure files, over publication threshold, not whole council ledger.
4. **Why preserve credits?** They may represent corrections, reversals or credit notes; net/positive/negative/absolute controls must reconcile.
5. **Why not Benford?** Censoring and publication thresholds distort leading digits; suitability not established.
6. **What is audit materiality?** Context-specific threshold based on financial statements and judgement. Demo GBP5,000 is illustrative, not materiality determination.
7. **What is a split-payment indicator?** Multiple distinct near-threshold references with shared context, requiring approved authority limits and orders to investigate.
8. **Why does supplier concentration matter?** Exposure to a supplier can inform review scope; not evidence of misconduct or procurement breach.
9. **Why investigate round amounts?** Could be fixed fees or estimates; only a signal, require invoice context.
10. **What does unusual frequency mean?** Supplier-specific posting patterns may warrant review; routine batch activity may explain them.
11. **Why distinguish entry from settlement date?** Entry date cannot prove actual disbursement, cut-off or bank timing.
12. **What evidence supports a confirmed duplicate?** Invoice IDs, invoice image, PO/receipt, AP ledger, bank settlement and reversal checks.
13. **What does a reference conflict establish?** Reference reuse across names/dates; may reflect publisher design; not a duplicate payment.
14. **Why did V3 flag 91.87%?** Broad daily frequency, classification and split thresholds. V3.1 targeted queue narrower while all evidence remains open.
15. **What does P1 mean?** High priority for review under defined corroborating criteria; not confirmed error.
16. **How do you document an exception?** ID, procedure, source row/hash, calculation, reviewer evidence and resolution; preserve history.
17. **When may an issue be closed?** After documented evidence, conclusion, resolution and independent approval in a real engagement; demo only named approver.
18. **How distinguish sampling types?** Random is probability selection; high-value/risk are judgemental; proportional stratification requires documented design and appropriate inference.
19. **What does zero unallocated bank/GL variance mean?** Synthetic differences assigned to matching/unmatched items; unresolved items remain, not true reconciliation assurance.
20. **What business value is relevant to KPMG Audit & Technology?** Repeatable data preparation, population checks, exception analysis, evidence and reporting support auditors; no affiliation or firm-approved methodology claimed.

## Python walkthrough
`acquire_v31.py` verifies immutable files. `v3/ingest.py` independently checks schema, pence and calendar; `run_v3.py` prepares transaction facts, executes `v2.engine.audit`, retains controls, SQLite and synthetic reconciliation. `v31/calibration.py` groups coherent postings and isolates conflicts; `run_v31.py` asserts historical fingerprints. `v4/core.py` adapts uploads, uses the same V2 engine, adds three exploratory signals, calculates configurable risk and sampling. `v4/store.py` builds SQLite tables and review transitions. `v4/server.py` serves the UI and fixed endpoints; `v4/exports.py` creates report downloads. `v4/real.py` loads verified data, preserves V3.1 evidence and generates actual V4 outputs. `v4/offline.py` builds aggregate offline HTML. `v4/portfolio.py` produces PDF reports. Read tests alongside functions. Explain each feature from a known fixture before presenting.

## SQL learning guide
1. `SELECT * FROM population;` returns count and pence, reconcile to Python. 2. `SELECT procedure, COUNT(*) FROM finding GROUP BY procedure;` shows pair grain. 3. `SELECT COUNT(DISTINCT txn_id) FROM finding;` avoids double-counting rows. 4. Join `finding` and `txn` by primary key, then deduplicate transaction IDs before summing amounts. 5. `SELECT finding_id, status, ROW_NUMBER() OVER (PARTITION BY finding_id ORDER BY seq DESC) AS rn FROM review;` returns newest event with `rn=1`. 6. Run `PRAGMA foreign_key_check;` and compare against expected empty output. Historical SQL files demonstrate CTEs, windows, reconciliation and concentration; parameterize user-supplied values, do not concatenate them.
