# Career portfolio | Hamid Asadi
## CV (ATS-friendly, after independently reproducing)
**AuditFlow | Python, pandas, SQL, RapidFuzz, Excel, audit analytics** — Developed an AI-assisted transaction-screening portfolio prototype using 40 published supplier expenditure records, 12 executed audit rules, traceable exception reporting and a separate synthetic bank/GL reconciliation. Implemented row-preserving ETL, SQL control queries, configurable risk prioritisation and Excel working papers; prepared Power BI and Alteryx reconstruction guides. Validated core logic with 17 automated tests; scope and tooling limitations documented.

## LinkedIn description
AuditFlow is my third independent portfolio project, focused on AP transaction review and financial control analytics rather than fund valuation or regulatory monitoring. The prototype screens a documented 40-row public expenditure extract with configurable Python rules and SQLite analytics, records review candidates with lineage, and demonstrates deterministic reconciliation using synthetic bank and ledger records. It includes an Excel review pack, reproducible code and BI/workflow build guides. AI-assisted development; not formal audit assurance, a KPMG engagement, or evidence of fraud. Full-year acquisition and native BI execution remain future validation tasks.

## 90-second demonstration
0–15s: Introduce problem: auditors need traceable, repeatable population screening. Clarify that this is a nonrandom 40-row real public extract, not an annual ledger. 15–30s: Show raw CSV, SHA256, schema validation and normalized data; all rows retained. 30–50s: Run pipeline, open test matrix and exception register; explain 20 finding pairs / 12 distinct rows, why matching fields do not prove duplicate payment, and risk priority. 50–65s: Show synthetic matching and signed difference bridge; explain ambiguity and consumed IDs. 65–80s: Open Excel control totals and SQL duplicate query; run pytest. 80–90s: Discuss Power BI/Alteryx build instructions and unvalidated runtime paths; identify next step as obtaining full original export and independently validating it.

## KPMG role alignment
Official posting dated 19 October 2026, starting October 2027 or January 2028: https://careers.kpmg.lu/job/Junior-Audit-%26-Technology-Specialist-Starting-October-2027-or-January-2028-%28mfd%29/2792-en_GB/ . Verified 14 Dec 2026. Audit pillar: planning, substantive/control procedures, reconciliations, review-ready records and analytical reporting correspond to planning sheet, test matrix, reconciliation and evidence register. Technology pillar: prepare datasets, reusable workflows, visual communication and adoption support correspond to Python/SQL, Excel, Streamlit source, Power BI/Alteryx guides and SOP. The posting names Alteryx, Python, SQL, Power BI, Excel and Git; actual Alteryx/Power BI proficiency cannot be claimed from guides alone. No efficiency gain or firm-approved workflow claimed.

## 15 technical interview questions and model answers
1. **Why integer cents?** Avoid binary floating-point rounding in signed monetary controls; decimal conversion with explicit rounding.
2. **How is lineage preserved?** Source hash, ordinal and extraction line connect each finding to an immutable local row; source binary hash is unavailable.
3. **Why not delete duplicates?** Identical published fields may represent legitimate separate invoices; retain and flag both.
4. **How does fuzzy matching work?** First-character blocking and RapidFuzz token-sort similarity; threshold 90. It proposes candidates, not supplier mergers.
5. **How handle missing fields?** Retain row, flag T09, exclude from eligible analytics; signed numeric totals retained.
6. **Currency conversion?** Explicit mapping, Decimal to pence, unsupported currency invalid; GBP identity rate only in real run.
7. **Why SQL and pandas?** SQL provides independently executable group/window/joins; pandas implements configurable rules and export.
8. **How avoid double counting exceptions?** Unique transaction/test grain and distinct transaction IDs; never sum repeated finding amounts as exposure.
9. **How prioritize risk?** Transparent capped weighted score with value, concentration and number of triggered rules, not probability.
10. **How prevent duplicate matches?** Reject nonunique candidates per stage and remove consumed IDs before next stage; assert totals and IDs.
11. **How handle group matching?** Reference-constrained two-entry combinations, same sign, within tolerance dates; reject ambiguous pairs.
12. **Why skip Benford?** Publication censoring and nonrandom narrow extract invalidate assumptions.
13. **How test thresholds?** Boundary fixtures at 4499.99, 4500, 4999.99 and 5000; independently specified expected IDs.
14. **How scale?** Partition candidate matching and use SQL/pandas profiling, benchmark actual full file; current timing is small-extract only.
15. **How design BI grain?** Separate facts for transactions and findings, shared single-direction dimensions; disconnected synthetic reconciliation.

## Five audit interview questions and model answers
1. **What assertion does duplicate testing address?** Occurrence and accuracy; exceptions require invoice and settlement evidence.
2. **Does zero missing fields establish completeness?** No; it checks loaded field availability, not whether all ledger rows are supplied.
3. **What would a split candidate require?** Inspect purchase orders, approval limits and business context; the threshold here is illustrative.
4. **How explain unmatched bank entries?** Investigate timing, charges, errors and outstanding payments; substantiate with independent bank/GL records.
5. **How close a finding?** Document evidence, reviewer, conclusion and impact; escalate unresolved differences, no automatic assurance from a score.
