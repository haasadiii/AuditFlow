"""Deterministic reviewer queue; no changes to underlying findings or heuristic scores."""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def build(out=ROOT / "outputs_v3"):
    out = Path(out)
    e = pd.read_csv(out / "exceptions.csv", keep_default_na=False)
    q = (
        e[e.severity.eq("High")]
        .sort_values(["score", "amount_gbp", "finding_id"], ascending=[False, False, True])
        .copy()
    )
    q.insert(0, "review_rank", range(1, len(q) + 1))
    q.to_csv(out / "priority_review.csv", index=False)
    # Distinct transaction exposure, not aggregate of duplicated finding values.
    d = pd.read_csv(out / "transactions.csv", usecols=["transaction_id", "amount_minor"])
    x = e[["transaction_id", "severity"]].drop_duplicates()
    x["rank"] = x.severity.map({"High": 3, "Medium": 2, "Low": 1})
    rank = x.groupby("transaction_id")["rank"].max()
    exposure = (
        d.assign(
            priority=d.transaction_id.map(rank)
            .map({3: "High", 2: "Medium", 1: "Low"})
            .fillna("Not flagged")
        )
        .groupby("priority", as_index=False)
        .agg(rows=("transaction_id", "size"), signed_minor=("amount_minor", "sum"))
    )
    exposure.to_csv(out / "distinct_priority_exposure.csv", index=False)
    return len(q), q.transaction_id.nunique()


if __name__ == "__main__":
    print(build())
