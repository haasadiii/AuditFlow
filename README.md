# AuditFlow V4 Professional
**Financial audit, transaction testing and internal control analytics** | Hamid Asadi | University of Luxembourg | Independent AI-assisted portfolio.

V4 extends the verified V3.1 release. Two original York annual CSVs: **131,464** genuine records and **GBP 563,601,372.71** net published expenditure; **876** historical P1 records remain unchanged. V4 adds a functional local Python HTTP application, mapped CSV/XLSX upload, quarantine, configurable risk, evidence, temporary review trail, sampling, exports, and explainable exploratory indicators. No native Streamlit, Power BI, Alteryx or DuckDB execution claimed. No assurance or fraud conclusion.

## Try in minutes
```bash
python -m venv .venv
# activate .venv (Windows: .venv\Scripts\Activate.ps1; Linux/macOS: source .venv/bin/activate)
python -m pip install -r requirements-core.txt
python -m v4.server
```
Open http://127.0.0.1:8765. For a dataset-free upload, use `data/synthetic/v4_demo.csv` (fictional QA). Select ISO date format, map fields, run and investigate. For recruiters, open `release/dashboard_v4.html` offline. Full app guide: [docs/v4_guide.md](docs/v4_guide.md). For exact real-data reproduction, follow [docs/reproduce.md](docs/reproduce.md) then `python -m v4.real`, `python -m v4.offline`, `python -m pytest -q`. Full distribution already has exact originals and generated files; public distribution omits bulky data and private-style review evidence. Complete tests require exact original data and V3/V3.1/V4 outputs; offline new unit subset: `python -m pytest -q tests/test_v4.py -k 'not real_controls'`.

## Evidence and validation
- `baseline/v3/` and `release/` preserve original frozen results. V4 aggregate summary in `release/summary_v4.json`. Logs under `benchmarks/` include independent reproduction and actual tests.
- Original V3.1 evidence: 299,446 pairs. V4 adds 44,917 exploratory pairs (reference conflicts 34,228, peer robust Z 8,611, month end 2,078). The entire register is 344,363 pairs, not distinct misstatements. Configured High 1,471 is separate from historical P1 876.
- Source licence: OGL v2.0; see NOTICE.md. MIT chosen for author-owned software, confirm rights before public upload. Third-party dependencies retain their licences.
- See [limitations](KNOWN_LIMITATIONS.md), [changelog](CHANGELOG.md), [progress](PROGRESS.md), [historical README](docs/history_readme_v31.md), and interview guide.
