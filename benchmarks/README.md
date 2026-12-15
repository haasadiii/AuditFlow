# Actual benchmark | 14 December 2026

Single measured execution of `python -m auditflow.pipeline.baseline --backend sqlite` on the fixed 40-row real extract and 16 synthetic reconciliation records. `time.perf_counter()` wall time; includes reading, transforms, rules, synthetic matching, CSV and SQL ingestion/query exports. Does not include Python startup/import time, Excel/BI export, test execution, PDF rendering, or external download. No warmup or repeated trial, no manual comparison.

| Stage | Seconds |
|---|---:|
| ingestion_seconds | 0.007570 |
| transformation_seconds | 0.023861 |
| testing_seconds | 0.119964 |
| reporting_seconds | 0.115431 |
| Total core run | 0.270343 |

Environment: Linux x86_64; AMD EPYC 9V74, 5 visible logical CPUs, 5.8 GiB reported memory; Python 3.13.5. Resource limits may differ from visible hardware.
- pandas: 2.2.3
- numpy: 2.3.5
- rapidfuzz: 3.14.3
- openpyxl: 3.1.5
- pytest: 9.0.2
- plotly: 6.5.2
- reportlab: 4.4.9

SQLite used because DuckDB was not installed. Streamlit unavailable. No claim about large-population throughput or savings. See pipeline log and summary JSON for raw timing.
