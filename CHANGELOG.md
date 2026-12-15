# Changes

## 4.1.0 (2026-12-15): repository restructure

No result changed. Before restructuring, every stage was run on the original code and again on the new layout: the full real-data pipeline on the two York files (131,464 rows), plus the excerpt runners, the app and a synthetic two-year dataset. All 60 real output files and all 97 synthetic outputs matched; only run timings and validation timestamps differed. All 99 tests pass on the real data.

- Code moved into one package, `auditflow/`, with subpackages named by purpose: `pipeline`, `annual`, `screening`, `calibration`, `app`, `core` and `dashboards`. Old entry points such as `run_v3.py` are now `python -m auditflow.pipeline.annual`; the mapping is in `docs/history/README.md`.
- SQL, Power BI and Alteryx assets are grouped by stage under `sql/`, `powerbi/` and `docs/alteryx/`. The example runs on the 40-row excerpt moved to `examples/`. Earlier version notes, career guides and progress files moved to `docs/history/`.
- On a fresh clone, the 11 tests that need the real-data outputs are skipped with a reason instead of failing.
- Code formatted with ruff (an AST comparison confirmed no logic change) and unused imports removed. CI runs lint, a format check and the tests on Python 3.11 and 3.13, plus a manual job that reproduces the full pipeline from the council's portal.
- Live dashboard deployed to GitHub Pages. The net-expenditure tile now shows a compact figure so it fits on narrow screens.
- New README, `pyproject.toml`, a rewritten NOTICE and known limitations.
## 4.0 Professional
- Preserve V3.1 frozen historical results and code; regenerate both original real files.
- Add local HTTP upload workspace with optional column mapping and quarantine; add risk, review, sampling, evidence and reports.
- Add peer robust Z, month-end and reference-integrity indicators, separate from historical P1.
- Add SQLite review schema, synthetic labelled QA, new software tests and offline aggregate dashboard.
- Add public CI definition (not executed on GitHub), local launch/reset, operator and career guide. MIT selected for author-owned code; data retains OGL, confirm rights before publishing.
## 3.1 and earlier
See the original README in docs/history/history_readme_v31.md and the other files in docs/history/.
