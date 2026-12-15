# AuditFlow: transaction testing and internal-control analytics on public spending data

[![CI](https://github.com/haasadiii/AuditFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/haasadiii/AuditFlow/actions/workflows/ci.yml)
[![Live dashboard](https://img.shields.io/badge/live%20demo-dashboard-167d81)](https://haasadiii.github.io/AuditFlow/)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab)
[![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

AuditFlow tests every published payment of the **City of York Council** for two financial years (**131,464 transactions, £563,601,372.71 net**) the way an internal auditor would. It controls the population to the penny, runs 13 rule-based tests, and then deals with the hard part: broad rules flag most of the population, so the results have to be routed into a review queue a person can actually work through.

**[▶ Open the live dashboard](https://haasadiii.github.io/AuditFlow/)**. It runs in the browser with nothing to install.

![AuditFlow dashboard: population, reconciliation by year and monthly expenditure](docs/images/dashboard.png)

## What it found

- **The population controls exactly.** Both source files reconcile to the cleaned data, row for row and penny for penny: 63,095 rows and £268,070,022.36 for 2024/25, and 68,369 rows and £295,531,350.35 for 2025/26. All 12 months are present in each year, and every source file is pinned by its SHA-256 hash.
- **Broad screening is noisy.** The 13 rules produce 298,825 flags on 120,772 rows, which is 92 % of all payments. A flag list that long is not a review plan.
- **Calibration turns flags into a work queue.** Posting-aware routing sends **876 payments (£12.47m) to priority 1** and 50,801 to priority 2. No flag is deleted: every original finding keeps its evidence, severity and score, and the pipeline checks this on every run.
- **Reference conflicts are a data-integrity finding in their own right.** 34,228 rows share a publisher transaction number with a different payment (17,114 groups). They are reported separately, not treated as duplicates.

These are review candidates, not errors or fraud. The data is the council's published "payments over £250" extract, not its ledger.

## How it works

| Stage | What it does | Code |
|---|---|---|
| Acquire | Downloads or copies the two original CSVs and refuses any file whose SHA-256 differs from the frozen snapshot | `auditflow/pipeline/acquire.py` |
| Ingest | Checks the exact column order, parses money twice (as text and as numbers) into integer pence, and requires all 12 months | `auditflow/annual/ingest.py` |
| Screen | Runs 13 tests in pandas, with SQL queries for population, period and evidence checks. They include duplicates within 7 days, fuzzy supplier names, round amounts, threshold proximity, outliers, weekend dates, potential splits and classification review | `auditflow/screening/engine.py`, `sql/` |
| Calibrate | Groups lines into posting units, finds duplicate witnesses and reference collisions, and routes each finding to P1, P2 or context without deleting any | `auditflow/calibration/routing.py` |
| Review app | A local web app: upload CSV or XLSX, map fields, quarantine invalid rows, weight risks, draw a sample, record review decisions and export | `auditflow/app/` |
| Report | SQLite database, CSV registers, an Excel workpaper, PDF reports, Power BI datasets and the offline dashboard | `auditflow/*/reports.py`, `powerbi/` |

A small synthetic bank-to-ledger reconciliation shows the matching logic. It is labelled synthetic everywhere it appears.

## Quick start

Requires Python 3.11+.

```bash
python -m pip install -r requirements-core.txt

# Local review app at http://127.0.0.1:8765
python -m auditflow.app.server
```

To try the app without any real data, upload `data/synthetic/v4_demo.csv` (fictional) and map its columns.

Reproduce the full real-data results from the two original York files:

```bash
python -m auditflow.pipeline.acquire          # downloads and verifies both files (or: --from-dir /path/to/originals)
python -m auditflow.pipeline.annual           # ingest, 13 tests, SQLite, SQL outputs
python -m auditflow.pipeline.calibration      # review routing; checks the V3 baseline fingerprints first
python -m auditflow.app.real                  # risk register, sampling, review database
python -m pytest -q                           # 99 tests, all of them run once the outputs exist
```

The steps and checks are described in [docs/reproduce.md](docs/reproduce.md). If the council revises a file, its hash no longer matches and acquisition stops instead of silently changing the population.

## Testing

- **99 tests.** On a fresh clone, the 11 tests that need the real-data outputs are **skipped with a reason**; the other 88 run, including the app's HTTP security, upload limits, quarantine, sampling and exports.
- **CI** runs lint, a format check and the tests on Python 3.11 and 3.13. A manually started job downloads the original files from the council's open-data portal and runs the full pipeline and all 99 tests.
- **The frozen baseline** in `baseline/v3/` holds the canonical fingerprints of the V3 transactions and findings. The calibration step stops if a re-run does not reproduce them.

## Repository layout

```
auditflow/
  pipeline/      command-line steps: acquire, annual, calibration, baseline, screening, reset
  annual/        strict two-year ingest, triage queue, BI export and reports (V3)
  screening/     the 13-test screening engine, York ingest, calendar and matching (V2)
  calibration/   posting-aware review routing and the release dashboard (V3.1)
  app/           local web app, risk scoring, sampling, review store, exports (V4)
  core/          row-preserving cleaning, the first rule set, synthetic reconciliation (V1)
  dashboards/    earlier Streamlit dashboards
baseline/v3/     frozen results and fingerprints the pipeline must reproduce
release/         published dashboards and summaries
examples/        complete example runs on a 40-row public excerpt
sql/ powerbi/    SQL procedures and Power BI assets for each stage
docs/            methodology, reproduction guide, SOP, data dictionary; docs/history for earlier versions
tests/           unit, integration and app tests
```

## Data and licence

City of York Council, *All Payments to Suppliers* (over £250), financial years 2024/25 and 2025/26, published under the [Open Government Licence v2.0](NOTICE.md). The original files are not stored in this repository; `docs/reproduce.md` lists their URLs and SHA-256 hashes. Code under the [MIT License](LICENSE).

## Limitations

This is a portfolio project on published data, not an audit and not assurance. The extract leaves out payments under £250 and has no invoice, order or approval fields, so duplicates and splits can only be review candidates. Thresholds are illustrative, not council policy. More detail is in [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).

## About

Built by **Hamid Asadi**, Master's in Digital Transformation and FinTech, University of Luxembourg (expected July 2027), as an independent portfolio project for audit and technology roles, with AI coding assistance.
