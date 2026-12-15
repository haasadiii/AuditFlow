# AuditFlow V3.1 vs V4 Professional

| Metric | V3.1 baseline | V4 reproduced / expanded |
|---|---:|---:|
| Real records | 131,464 | 131,464 |
| Net expenditure | GBP 563,601,372.71 | GBP 563,601,372.71 |
| Historical P1 | 876 | 876 |
| Original V3 findings | 298,825 | 298,825 |
| V3.1 evidence pairs | 299,446 | 299,446 retained |
| Exploratory additional pairs | — | 44,917 |
| Combined evidence pairs | 299,446 | 344,363 |
| Targeted historical records | 51,677 | 51,677 retained |
| V4 configured High | — | 1,471 |
| V4 other review / no targeted signal | — | 74,633 / 55,360 |
| Automated tests | 74 | 99 passed |
| Real database | SQLite | SQLite + separate FK-linked review DB |
| UI | Offline aggregate, unverified Streamlit | Local Python HTTP app, HTTP + bridged Chromium tested |
| Upload / mapping | Exact York ingestion | General compatible CSV/XLSX, explicit GBP, quarantine |
| Sampling | — | Random, proportional stratified, high-value, risk |
| Review history | Register fields | Local append-only events and closure gates |
| Analytics | 13 applicable historical procedures | 13 retained + 3 exploratory signals |
| Native Power BI/Alteryx/Streamlit | Unverified | Still unverified |

V4 High is not equivalent to historical P1. Additional signals can overlap; no decrease in false positives or fraud loss established. Generic upload uses broad V2 duplicate logic; York baseline uses V3.1 posting-aware methodology. Full archive preserves original snapshot, exact source data and generated outputs. Lightweight release excludes bulky data and generated databases. All 176 original V3.1 archive entries remain recoverable in the full package; original README and notice also archived in docs. Code licence selected as MIT for author-owned software subject to author verification before publication.
