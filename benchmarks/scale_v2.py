"""Deterministic in-memory QA stress, not real transactions or financial findings."""

import sys, json, time, platform, statistics
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from auditflow.core.engine import clean, audit as v1
from auditflow.screening.engine import audit as v2

cfg = json.loads((ROOT / "config/settings.json").read_text())
results = []
for n in [40, 100, 1000, 10000, 50000]:
    if n == 40:
        raw = pd.read_csv(ROOT / "data/raw/wigan_excerpt.csv", dtype=str, keep_default_na=False)
        scope = "Real Wigan excerpt"
    else:
        raw = pd.DataFrame(
            {
                "source_line": range(1, n + 1),
                "supplier": "QA Test Entity",
                "date": [f"{1 + i % 28:02d}/04/2025" for i in range(n)],
                "category": "QA ONLY",
                "amount": "500.00",
                "currency": "GBP",
            }
        )
        scope = "Synthetic QA stress only"
    t = time.perf_counter()
    d = clean(raw, cfg, "benchmark-qa" if n != 40 else "benchmark-real")
    etl = time.perf_counter() - t
    for version, fn in [("V1", v1), ("V2", v2)]:
        if version == "V1" and n > 100:
            continue
        timings = []
        for trial in range(3):
            t = time.perf_counter()
            f, m, *rest = fn(d, cfg)
            timings.append(time.perf_counter() - t)
        results.append(
            dict(
                scope=scope,
                rows=n,
                version=version,
                etl_seconds=round(etl, 6),
                audit_median_seconds=round(statistics.median(timings), 6),
                audit_trials_seconds="|".join(f"{x:.6f}" for x in timings),
                unique_pairs=len(f),
                fuzzy_comparisons=rest[0]["fuzzy_comparisons"] if rest else None,
            )
        )
# Distinct supplier stress: bounded comparison count, actual observed runtime.
n = 10000
raw = pd.DataFrame(
    {
        "source_line": range(1, n + 1),
        "supplier": [f"QA NAME {i:05d}" for i in range(n)],
        "date": "01/04/2025",
        "category": "QA ONLY",
        "amount": [str(i + 1) for i in range(n)],
        "currency": "GBP",
    }
)
t = time.perf_counter()
d = clean(raw, cfg, "benchmark-qa")
etl = time.perf_counter() - t
timings = []
for _ in range(3):
    t = time.perf_counter()
    f, m, stats = v2(d, cfg)
    timings.append(time.perf_counter() - t)
results.append(
    dict(
        scope="Synthetic QA distinct names only",
        rows=n,
        version="V2",
        etl_seconds=round(etl, 6),
        audit_median_seconds=round(statistics.median(timings), 6),
        audit_trials_seconds="|".join(f"{x:.6f}" for x in timings),
        unique_pairs=len(f),
        fuzzy_comparisons=stats["fuzzy_comparisons"],
    )
)
pd.DataFrame(results).to_csv(ROOT / "benchmarks/scale_v2.csv", index=False)
print(pd.DataFrame(results).to_string(index=False))
print(platform.platform())
