"""Optional real annual York download; preserve original and normalize to adapter CSV."""

from pathlib import Path
from urllib.request import urlopen
import pandas as pd

URL = "https://data.yorkopendata.org/dataset/27bc1dc6-d62f-4b93-a326-13989f5bfb56/resource/87260305-e43a-40a4-866e-ef5e050a3426/download/over250payments2025.csv"


def acquire(root: Path):
    raw = root / "data/raw/york_original.csv"
    dest = root / "data/raw/york_adapter.csv"
    if not raw.exists():
        with urlopen(URL, timeout=60) as response:
            payload = response.read()
        raw.write_bytes(payload)
    d = pd.read_csv(raw, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    required = [
        "Creditor_Name",
        "Payment_Date",
        "Subjective_Detail",
        "Net_Amount",
        "Transaction_No",
    ]
    if not set(required) <= set(d):
        raise ValueError(f"Unexpected York schema: {list(d)}")
    dates = pd.to_datetime(d.Payment_Date, dayfirst=True, errors="coerce")
    formatted = dates.dt.strftime("%d/%m/%Y").fillna(d.Payment_Date)
    pd.DataFrame(
        dict(
            source_line=range(2, len(d) + 2),
            supplier=d.Creditor_Name,
            date=formatted,
            category=d.Subjective_Detail,
            amount=d.Net_Amount,
            currency="GBP",
            publisher_transaction_no=d.Transaction_No,
        )
    ).to_csv(dest, index=False)
    return dest
