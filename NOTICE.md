# Data attribution and licences

**York data.** Contains public sector information from City of York Council, [All Payments to Suppliers](https://data.yorkopendata.org/dataset/all-payments-to-suppliers), licensed under the [Open Government Licence v2.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/2/). The exact FY2024/25 and FY2025/26 snapshots used are identified by their resource URLs and SHA-256 hashes in `baseline/v3/source_manifest.json`. The repository distributes code and aggregate results only; the source files are acquired locally and verified.

**Wigan excerpt.** The 40-row regression extract in `data/raw/wigan_excerpt.csv` contains public sector information from Wigan Council, licensed under the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/). Its source and extraction are described in `docs/provenance.md`.

**Synthetic data.** The bank, general-ledger and demo upload files in `data/synthetic/` are fictional. They are labelled synthetic wherever they appear and are never included in real expenditure figures.

**Code.** The software is released under the MIT License (see `LICENSE`). The MIT License does not cover the source data, which keeps its OGL terms, or third-party packages, which keep their own licences.

This is an independent portfolio project. It implies no affiliation with or endorsement by City of York Council, Wigan Council or any audit firm, and it provides no assurance on the validity of any payment.
