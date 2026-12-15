# Historical release README — V1 and V2

This is the original historical README. Its status and packaged-output statements refer to the earlier full release archives, not the current lightweight V3.1 checkout.

# AuditFlow 2.0 — Transaction testing, controls & scalable audit analytics

Hamid Asadi | University of Luxembourg | Independent AI-assisted portfolio

**Release status:** 44 tests passed (17 V1 + 27 V2). Real baseline remains 40 nonrandom published Wigan rows; exact 20 finding-pair parity, GBP 140,839.71 signed. York annual source metadata verified but original CSV downloads blocked. Synthetic QA stress exercised up to 50,000 rows, separate from financial results. No audit assurance. Native Streamlit/DuckDB/Power BI/Alteryx execution not verified.

## Quick start (V2)

```bash
python -m venv .venv
# activate .venv (Windows PowerShell: .venv\Scripts\Activate.ps1)
pip install -r requirements.txt
python run_v2.py
python -m pytest -q
python -m v2.bi_export
streamlit run app_v2.py
```

If optional dependencies cannot be installed, SQLite baseline and pytest are supported with pandas, numpy, RapidFuzz, openpyxl, pytest, and reportlab. See `docs/version_2.md` for exact download URLs, local annual ingestion and required independent controls. `python run_v2.py --year 2024 --download-york --out outputs_york_2024` attempts the preferred full file. No reviewed-period claim without verified controls. Never overwrite the packaged baseline with annual data.

V2 modules live in `v2/`, entry point `run_v2.py`, `app_v2.py`, SQL in `sql_v2/`, outputs in `outputs_v2/`, BI and Alteryx guides in `powerbi_v2/` and `alteryx_v2/`. Actual benchmarks and test log in `benchmarks/`. Excel generated pack in `outputs_v2/` (optional artifact_tool generator); reports and V1 files remain available. Original V1 pipeline `run_pipeline.py` and dashboard `app.py` are unchanged. The V1 README content follows for backwards compatibility.

---

# AuditFlow — Automated Transaction Testing & Financial Control Analytics

**Hamid Asadi** | Master's in Digital Transformation and FinTech, University of Luxembourg | Expected graduation July 2027 | Independent AI-assisted portfolio project targeting KPMG Luxembourg Junior Audit & Technology Specialist.

AuditFlow is the AP transaction-testing and reconciliation companion to FundAudit (NAV/valuation) and RegTech (risk/compliance). It is not a formal audit, fraud detection certification or KPMG-commissioned engagement.

## What runs now
40 real published Wigan Council expenditure rows (nonrandom extract, not a full CSV), GBP 140,839.71, 20 review candidates at transaction-test grain, 12 distinct flagged rows, 12 tests executed; period-change insufficient and Benford not applicable. Synthetic bank and ledger: exact, tolerance, timing and two-entry matching; reconciles signed difference with unmatched candidates. SQLite was used because DuckDB was unavailable. The full York CSV acquisition failed due to network restrictions; code is provided for local download and adaptation. No result is represented as annual-population evidence. See [provenance](docs/provenance.md).

## Quick start
Requires Python 3.11+ (validated here on 3.13.5 for installed components). Open terminal in this directory:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_pipeline.py --backend auto
python -m src.workbook
python -m src.bi_export
python -m pytest -q
streamlit run app.py
```

If DuckDB unavailable, run `python run_pipeline.py --backend sqlite`. Core dependencies are pandas, NumPy, RapidFuzz; workbook openpyxl; tests pytest. `python run_pipeline.py --download-york` is optional and unverified; back up outputs first. The default tests are for the fixed 40-row excerpt. The Streamlit app is supplied, syntax checked but not runtime tested. Excel 365 required for XLOOKUP; open and recalculate formulas. Power BI and Alteryx packages are native-tool construction instructions, not executed files.

## Repository map
- `src/`: acquisition adapter, ETL, tests, scoring, reconciliation, Excel and BI exports.
- `config/settings.json`: analyst-defined screening thresholds.
- `data/raw/`: immutable transcribed public extract; `data/processed/`: normalized rows; `data/synthetic/`: fictional reconciliation fixtures.
- `sql/`: six standalone SELECT statements; SQLite executed, DuckDB compatibility not verified.
- `outputs/`: summary, CSVs, SQLite database, workbook, PDF reports.
- `tests/`, `benchmarks/`: executed pytest and timing logs.
- `docs/`: provenance, methodology, data dictionary, SOP, career materials.
- `powerbi/`, `alteryx/`: implementation guides and BI-ready data.

## Review and limitations
See [methodology](docs/methodology.md) and [SOP](docs/SOP.md). Keep source fields and row identifiers; inspect evidence rather than treating exceptions as fraud. The raw local hash does not verify the unavailable source PDF bytes. Never sum finding amounts as loss; overlapping tests duplicate transaction values. No full annual benchmark, manual time comparison, native Power BI or Alteryx execution, or financial statement assurance claimed. AI-assisted implementation and verification; author must independently reproduce, understand and review before using in interviews.

Contains public sector information from Wigan Council licensed under the Open Government Licence. See source register for attribution. No code licence selected by the author; choose a licence before publishing.

