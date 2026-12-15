# AuditFlow 3.1 release checklist

## Completed

- [x] Preserve original two source hashes, V3 summary, 10 population controls and 298,825 original finding pairs.
- [x] Investigate 91.87% flag rate and document configurable thresholds, comparison, new findings and context routing.
- [x] Improve duplicate witness screening; isolate reference conflicts and test coherent multi-line handling.
- [x] Retain all original High findings in a separate review queue; no silent clearing.
- [x] V3 documentation moved to README front; V1/V2 historical documentation retained.
- [x] Exact source URLs, SHA-256 verification, local acquisition and full processing instructions.
- [x] Lightweight archive excludes annual raw files, large databases, full generated review exports and redundant BI/PDF artifacts; preserves original code and small regression fixtures.
- [x] 74 automated tests passed twice, including a separate lightweight-checkout reproduction with exact original CSVs; actual logs included.
- [x] Aggregate dashboard content rendered in desktop/mobile headless Chromium; rule and monthly controls tested.
- [x] Licence/data attribution and AI assistance disclosed; native execution limitations stated.

## Author checks before public GitHub publication

- [ ] Select a code licence; review source attribution and small Wigan regression extract (public source, historical transcription).
- [ ] Reproduce and understand the local full run using your exact original CSVs; retain complete row-level results privately.
- [ ] Review the published README, aggregate dashboard and actual results; do not describe screening as confirmed fraud or audit assurance.
- [ ] Create GitHub repository, commit the lightweight folder, verify `git status` excludes raw York files/databases/derived outputs; tag `v3.1.0` and attach the ZIP or dashboard as desired.

Native Streamlit, DuckDB, Power BI, Alteryx and Excel recalculation remain unverified. No requirement to execute them to publish this disclosed analytical portfolio release; never claim execution without verification. Actual GitHub publication has not been performed.
