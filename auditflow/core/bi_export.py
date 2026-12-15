from pathlib import Path
import pandas as pd


def export(out):
    p = Path(__file__).resolve().parents[2] / "powerbi/baseline/data"
    p.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(out / "transactions.csv", keep_default_na=False)
    e = pd.read_csv(out / "exceptions.csv", keep_default_na=False)
    m = pd.read_csv(out / "test_matrix.csv", keep_default_na=False)
    supplier = pd.DataFrame({"supplier": sorted(t.supplier.unique())})
    supplier["supplier_key"] = range(1, len(supplier) + 1)
    dates = pd.DataFrame({"date": sorted(t.date.unique())})
    dates["date_key"] = range(1, len(dates) + 1)
    dates["month"] = dates.date.str[:7]
    categories = pd.DataFrame({"category": sorted(t.category.unique())})
    categories["category_key"] = range(1, len(categories) + 1)
    t = (
        t.merge(supplier, on="supplier", validate="many_to_one")
        .merge(dates[["date", "date_key"]], on="date", validate="many_to_one")
        .merge(categories, on="category", validate="many_to_one")
    )
    fact = t[
        [
            "transaction_id",
            "supplier_key",
            "date_key",
            "category_key",
            "amount_gbp",
            "amount_minor",
            "invalid",
            "source_line",
            "source_sha256",
        ]
    ]
    findings = e.merge(
        fact[["transaction_id", "supplier_key", "date_key", "category_key"]],
        on="transaction_id",
        validate="many_to_one",
    )
    tables = {
        "FactTransaction": fact,
        "FactException": findings,
        "DimSupplier": supplier,
        "DimDate": dates,
        "DimCategory": categories,
        "DimTest": m,
        "FactReconciliation": pd.read_csv(out / "reconciliation.csv", keep_default_na=False),
    }
    for name, d in tables.items():
        d.to_csv(p / f"{name}.csv", index=False)


if __name__ == "__main__":
    export(Path(__file__).resolve().parents[2] / "examples/baseline")
