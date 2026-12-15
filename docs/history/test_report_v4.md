# AuditFlow V4 — Actual validation report

## Executed
- Exact original CSV SHA-256 and monetary controls: passed for 63,095 + 68,369 records, signed 56,360,137,271 pence.
- V3: all ten file controls zero; original transaction and finding fingerprints verified during V3.1 execution. Original V3.1 metrics reproduced; 876 P1 records.
- Historical regression suite: **74 passed in 11.88s**.
- Full suite including 25 new tests: **99 passed in 12.87s**. No failed/skipped pytest tests in final run. Logs: `benchmarks/v4_baseline.log`, `benchmarks/v4_pytest.log`.
- New tests: malformed CSV, missing fields, explicit currency, precise pence, XLSX formula rejection, duplicate signals, quarantine, risk, four sampling methods, closure gating, SQL injection-style ID, SQL foreign key checks, reports and HTTP endpoints including token rejection, unsafe export path and XLSX download. Real integration tests verified 344,363 evidence pairs and the SQLite population.
- Native browser navigation attempt failed (`ERR_BLOCKED_BY_ADMINISTRATOR`), retained in `benchmarks/v4_browser.log`. First test-only browser bridge attempt timed out; normalized JSON bridge subsequently passed, logs retained. The final Chromium UI bridge verified actual upload, run, evidence, review, sampling, risk and real baseline rendering. Backend HTTP tested separately; not a full native-browser network end-to-end pass.
- Existing synthetic scalability scenarios rerun: 50,000 synthetic rows, V2 engine median 1.068683s (three trials); 10,000 distinct-name QA workload 0.383100s median, 199,790 comparisons. See `benchmarks/scale_v4_reexecution.csv`. Original benchmark CSV preserved.
- Exploratory QA, seed 42, fictional 1,000 rows, 10 intentionally extreme injected amounts: T08 and A01 both TP 10, FP 0, FN 0, TN 990; precision/recall 100%, FPR 0% for this deliberately easy fixture only. No real-world detection metrics.
- Excel artifact verified with calculation inspection: net bridge 0, route bridge 0, evidence sum 344,363, no detected spreadsheet formula errors. Native Excel not verified.

## Blocked / not performed
- Native Streamlit, DuckDB, Power BI, Alteryx, Excel recalculation; GitHub Actions remote run; external deployment. No enterprise security certification, no statistically labelled real fraud evidence, no production case-management or authentication validation.

## Environment and timings
Python 3.13.5, pandas 2.2.3, NumPy 2.3.5, Linux, AMD EPYC 9V74 80-Core Processor (host CPU model, not an allocation claim). V3 full core 25.636260s, V3.1 23.529943s, V4 load/signals/risk/sample 5.140930s, SQLite 1.846128s, CSV exports 1.166781s. Single real run, not comparative performance improvement. Timings omit separate QA, BI generation, Excel and PDF. No manual savings asserted.

Additional independent checks: offline HTML rendered in Chromium and year/metric/rule filters passed (`benchmarks/v4_offline_browser.log`). Public CI's intended local subset passed 24 tests, 1 intentionally deselected real-data test (`benchmarks/v4_ci_local.log`). Original V3.1 file preservation: 173 byte-identical, only README, NOTICE and .gitignore extended; no files missing. Full archive contains exact original V3.1 ZIP. The baseline aggregate non-timing metrics matched.
