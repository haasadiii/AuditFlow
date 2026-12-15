# Reproduce AuditFlow 3.1 from a lightweight checkout

## 1. Source files — exact V3 snapshot required

This release deliberately excludes the two large raw York annual files and all large derived row-level artifacts/databases. Retrieve the **same original bytes** already verified in V3. Official catalogue: [City of York Council — All Payments to Suppliers](https://data.yorkopendata.org/dataset/all-payments-to-suppliers), Open Government Licence 2.0. The earlier original files were supplied by the author; publisher downloads were blocked in the prior environment. The V3.1 local-copy path and full file controls were tested; direct-download path is supplied but not network-validated in V3.1. The source publisher may revise a file, in which case the hash guard deliberately fails. Use your saved V3 original CSVs, not an updated dataset, to reproduce these frozen results.

| File | Direct official resource | Exact bytes | Records | Signed GBP |
|---|---|---:|---:|---:|
| `over250payments2024.csv` | [2024/25 CSV](https://data.yorkopendata.org/dataset/27bc1dc6-d62f-4b93-a326-13989f5bfb56/resource/b9987983-d122-4d50-bf33-d161bca2968c/download/over250payments2024.csv) | 13,473,666 | 63,095 | 268,070,022.36 |
| `over250payments2025.csv` | [2025/26 CSV](https://data.yorkopendata.org/dataset/27bc1dc6-d62f-4b93-a326-13989f5bfb56/resource/87260305-e43a-40a4-866e-ef5e050a3426/download/over250payments2025.csv) | 14,432,630 | 68,369 | 295,531,350.35 |

SHA-256 (of original raw bytes, not a re-saved spreadsheet):

```text
e0d410be0af267ec26aadbd0cf7f966b96e81120d940ea16bec4baff248c347e  over250payments2024.csv
b1d5eadcf32c0f072d959b5eee2c3e3ff964400b0291c2b43fc05c31c11a69f4  over250payments2025.csv
```

Do not open/save the CSVs in Excel, convert encoding or modify line endings before ingestion. The parser supports the actual cp1252 encoding and mixed date formats. The original manifest contains positive/negative/absolute pence and observed-month controls; the exact ordered schema is defined in `v2/ingest.py` and enforced by `v3/ingest.py`.

## 2. Environment

From the extracted `auditflow/` directory, create and activate a virtual environment. Python 3.13.5 was used with pinned core package versions in `requirements-core.txt`; the original `requirements.txt` remains available for optional Streamlit/DuckDB and original functionality. SQLite comes with Python. Allow about 1.5 GB or more of local disk space for generated CSVs, databases and BI exports. That is a planning allowance, not a measured resource minimum. No credentials or paid APIs required.

```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-core.txt
```

## 3. Acquire and verify the originals

**Preferred:** use your original saved CSVs (including the copies in the V3 full archive). Put both in one folder, then copy/validate without overwriting existing files:

```bash
python -m auditflow.pipeline.acquire --from-dir /path/to/originals
```

Or try official HTTPS downloads (may fail if blocked/revised):

```bash
python -m auditflow.pipeline.acquire
```

Or manually place both exact files in `data/raw/york/` and run:

```bash
python -m auditflow.pipeline.acquire --check-only
```

The script validates bytes, SHA-256, strict ordered schema, integer-pence controls, date/calendar and source publisher, before accepting a file. A mismatch fails closed: retrieve the exact original file from the earlier V3 archive. Do not bypass the guard or replace hashes to obtain matching results; a revised publisher dataset requires its own separate, documented release baseline. The source hash is an integrity control, not a publisher-signed authenticity proof.

## 4. Execute in order

```bash
python -m auditflow.pipeline.annual
python -m auditflow.annual.triage
python -m auditflow.annual.bi
python -m auditflow.pipeline.calibration
python -m auditflow.calibration.dashboard
python -m pytest -q
```

The original pipeline creates `outputs_v3/` and SQLite DB; BI generates `powerbi/annual/data/` and the old Plotly dashboard. The overlay checks original hashes and the baseline fingerprints in `baseline/v3/fingerprints.json` (sorted selected transaction columns and original finding fields with canonical CSV line endings). Any disagreement fails closed rather than changing the reference baseline. Then `outputs_v31/` is created with full union/targeted/legacy High/reference evidence and routing controls. The dashboard generation regenerates `release/dashboard.html` from the calibrated outputs and frozen V3 aggregates. The default complete regression suite needs both real source files and the generated V3/V3.1 and BI outputs; the included V1 small workbook supports the original Excel structural test. Do not expect `pytest -q` to work before the data and artifacts are generated. For dataset-free legacy tests use `python -m pytest -q tests/test_auditflow.py tests/test_v2.py`.

To test different thresholds without overwriting default calibrated evidence, copy `config/calibration_v31.json` to a new file, document changed settings, run `python -m auditflow.pipeline.calibration --config config/your_profile.json --out outputs_v31_sensitivity` and `python -m auditflow.calibration.dashboard --out outputs_v31_sensitivity --dest outputs_v31_sensitivity/dashboard.html`. The default integration tests assert the frozen default release; do not overwrite its outputs. Review thresholds based on accounting policy and evidence; never calibrate merely to reduce a rate. If the optional Chromium/Playwright packages are available, run `python benchmarks/check_dashboard_v31.py` (set `CHROMIUM_PATH` to browser executable path). Browser script is a separate smoke test, not part of pytest count.

## 5. Verify key results

The full command sequence was executed from a separate lightweight checkout, using the exact original CSVs via `--from-dir`. Both original fingerprints and all non-timing calibrated summary fields matched, comparison/routing CSVs were byte-identical, and 74 tests passed again in 12.47 seconds. See `benchmarks/clean_reproduction_v31.log` and `benchmarks/release_preservation_v31.json`.

- V3: 131,464 records, signed 56,360,137,271 pence, 10 zero-difference file controls, 298,825 original finding pairs / 120,772 distinct flagged rows; 24 observed months. Synthetic bank/GL difference £160.01, unallocated £0.00; no real expenditure mixed with synthetic fixture.
- V3.1: original 298,825 pairs preserved + 621 new; targeted 56,650 pairs / 51,677 distinct records; P1 876, P2 50,801; 34,228 reference conflict rows in 17,114 groups; targeted OR reference 72,312 distinct. Every original High remains in `legacy_high_review.csv` (1,592). `routing_totals.csv` sums to source count and signed pence once.
- Compare default output to `release/summary.json`, `release/rule_comparison.csv`, `release/routing_totals.csv`. Times vary; data/counts should match. `benchmarks/pytest_v31.txt` records the actual test execution; no native BI/Alteryx/Streamlit claims.

## 6. Publication hygiene

`outputs_v3/`, `outputs_v31*/`, `data/raw/york/`, BI-generated data folders and databases are ignored by Git. Keep original annual snapshots and complete review outputs privately/local to your working directory; do not force-add generated data or potential supplier-sensitive review details. The compact public demonstration embeds only aggregate York data. Small public Wigan regression extract and synthetic bank/GL fixtures are intentionally retained. Read `NOTICE.md` for source attribution, and choose a code licence before public publication. GitHub upload is not performed by this package.
