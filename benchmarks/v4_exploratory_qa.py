"""Known labels in fictional QA scenarios only. Not a real-world performance estimate."""

import numpy as np, pandas as pd, json
from auditflow.app.core import analyse, ROOT

rng = np.random.default_rng(42)
n = 1000
amounts = rng.integers(10000, 30000, n)
amounts[-10:] = 1000000
raw = pd.DataFrame(
    {
        "supplier": ["QA ONLY"] * n,
        "date": ["2025-01-15"] * n,
        "amount": [f"{x / 100:.2f}" for x in amounts],
        "category": ["QA CATEGORY"] * n,
        "reference": [f"QA{i}" for i in range(n)],
        "currency": ["GBP"] * n,
    }
)
d, f, m, c = analyse(raw, {k: k for k in raw.columns}, "synthetic-qa-42")
truth = set(d.transaction_id.tail(10))
metrics = {}
for t in ["T08", "A01"]:
    hits = set(f[f.test_id.eq(t)].transaction_id)
    tp = len(hits & truth)
    fp = len(hits - truth)
    fn = len(truth - hits)
    tn = n - tp - fp - fn
    metrics[t] = dict(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        precision=tp / (tp + fp) if tp + fp else None,
        recall=tp / (tp + fn),
        false_positive_rate=fp / (fp + tn),
    )
result = {
    "origin": "SYNTHETIC QA ONLY",
    "seed": 42,
    "records": n,
    "injected": 10,
    "scenario": "Ten extreme high values in bounded uniform ordinary amounts; intentionally easy, no external validity",
    "metrics": metrics,
}
(ROOT / "benchmarks/v4_anomaly_qa.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
