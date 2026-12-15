# Release progress
- P0: baseline reproduced; all 74 historical tests passed. Local Python HTTP app supports mapped CSV/XLSX -> audit -> evidence -> reports. No Streamlit dependency required. Real pipeline and V3.1 rerun; original code retained.
- P1: configurable risk and sensitivity, local review history, sampling, three explainable exploratory indicators and seeded synthetic anomaly check; real SQL reconciliation and exports generated.
- P2: no FastAPI, Isolation Forest, native BI, external deployment or enterprise identity; deliberately deferred. See KNOWN_LIMITATIONS.md.
- Recovery: extract V3.1 snapshot from `history/` in full archive; or use original V3.1 ZIP separately. Run instructions in docs/v4_guide.md. Test logs in benchmarks/.
