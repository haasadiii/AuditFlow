"""Calendar spine. Missing/unverified periods are never silently zero-filled."""

import pandas as pd


def monthly(d, start=None, end=None, certified=False):
    actual = d[d.date.notna()].copy()
    actual["positive"] = actual.amount_minor.where(~actual.invalid & actual.amount_minor.gt(0), 0)
    actual["credits"] = actual.amount_minor.where(actual.amount_minor.lt(0), 0)
    if start is None:
        start = actual.date.min().strftime("%Y-%m") if len(actual) else None
    if end is None:
        end = actual.date.max().strftime("%Y-%m") if len(actual) else None
    cols = [
        "month",
        "rows",
        "numeric_rows",
        "signed_minor",
        "positive_minor",
        "credit_minor",
        "invalid_rows",
        "coverage",
        "positive_change_pct",
        "signed_ytd_minor",
        "change_basis",
    ]
    if not start or not end:
        return pd.DataFrame(columns=cols)
    spine = pd.DataFrame({"month": pd.period_range(start, end, freq="M").astype(str)})
    g = (
        actual.groupby("month")
        .agg(
            rows=("transaction_id", "size"),
            numeric_rows=("amount_minor", "count"),
            signed_minor=("amount_minor", lambda x: x.sum(min_count=1)),
            positive_minor=("positive", "sum"),
            credit_minor=("credits", "sum"),
            invalid_rows=("invalid", "sum"),
        )
        .reset_index()
    )
    z = spine.merge(g, on="month", how="left")
    z["coverage"] = "Unverified observed"
    z.loc[z.rows.isna(), "coverage"] = "Missing / unverified"
    if certified:
        z["coverage"] = "Certified published scope"
        z[
            [
                "rows",
                "numeric_rows",
                "signed_minor",
                "positive_minor",
                "credit_minor",
                "invalid_rows",
            ]
        ] = z[
            [
                "rows",
                "numeric_rows",
                "signed_minor",
                "positive_minor",
                "credit_minor",
                "invalid_rows",
            ]
        ].fillna(0)
    prev = z.positive_minor.shift()
    z["positive_change_pct"] = (
        (z.positive_minor / prev.where(prev > 0) - 1) * 100 if certified else float("nan")
    )
    z["signed_ytd_minor"] = z.signed_minor.cumsum() if certified else float("nan")
    z["change_basis"] = "Unverified coverage"
    if certified:
        z["change_basis"] = "Comparable positive prior"
        z.loc[prev.isna(), "change_basis"] = "First month"
        z.loc[prev.eq(0), "change_basis"] = "Zero prior; percentage undefined"
    return z[cols]
