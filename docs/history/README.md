# Project history

Records from earlier AuditFlow versions (V1–V4.0), kept for transparency. They describe the project as it was at each release, so commands and paths inside them use the old layout:

| Old | Now |
|---|---|
| `src/` | `auditflow/core/` |
| `v2/` | `auditflow/screening/` |
| `v3/` | `auditflow/annual/` |
| `v31/calibration.py` | `auditflow/calibration/routing.py` |
| `v4/` | `auditflow/app/` |
| `run_pipeline.py`, `run_v2.py`, `run_v3.py`, `run_v31.py`, `acquire_v31.py`, `reset_v4.py` | `python -m auditflow.pipeline.baseline`, `.screening`, `.annual`, `.calibration`, `.acquire`, `.reset` |
| `app.py`, `app_v2.py`, `app_v3.py` | `auditflow/dashboards/streamlit_*.py` |
| `outputs/`, `outputs_v2/` | `examples/baseline/`, `examples/screening/` |
| `sql_v2/`, `sql_v3/`, `powerbi_v2/`, `powerbi_v3/`, `alteryx*/` | `sql/<stage>/`, `powerbi/<stage>/`, `docs/alteryx/<stage>/` |

Generated real-data folders keep their names (`outputs_v3/`, `outputs_v31/`, `outputs_v4/`) because the frozen baseline and published summaries refer to them.
