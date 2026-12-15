"""Acquire the exact V3 published files; fail closed if the publisher has revised them."""

import argparse, hashlib, json, shutil
from pathlib import Path
from urllib.request import urlopen
from auditflow.annual.ingest import ingest

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "baseline/v3/source_manifest.json"


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(path, expected):
    if path.stat().st_size != expected["bytes"] or sha(path) != expected["sha256"]:
        raise ValueError(
            f"File differs from frozen V3 snapshot: {path}. Expected {expected['sha256']}. Do not replace the original baseline."
        )
    _, m, _ = ingest(path, int(expected["period_start"][:4]))
    for k in [
        "source_rows",
        "signed_minor",
        "positive_minor",
        "negative_minor",
        "absolute_minor",
        "months_observed",
        "invalid_amounts",
        "invalid_dates",
        "outside_period",
    ]:
        if m[k] != expected[k]:
            raise ValueError(f"{path}: {k} does not match V3")
    return {
        "file": expected["source"],
        "sha256": m["sha256"],
        "rows": m["source_rows"],
        "signed_minor": m["signed_minor"],
        "controls": "PASS",
    }


def acquire(dest, from_dir=None, check_only=False):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    results = []
    for expected in json.loads(MANIFEST.read_text()):
        target = dest / expected["source"]
        if target.exists():
            results.append(verify(target, expected))
            continue
        if check_only:
            raise FileNotFoundError(
                f"{target} missing; get {expected['source_url']} or copy frozen originals"
            )
        temp = target.with_suffix(".partial")
        try:
            with temp.open("xb") as f:
                if from_dir:
                    with (Path(from_dir) / expected["source"]).open("rb") as r:
                        shutil.copyfileobj(r, f)
                else:
                    with urlopen(expected["source_url"], timeout=90) as r:
                        shutil.copyfileobj(r, f)
            result = verify(temp, expected)
            # Rename only after full hash/schema/pence validation. Never overwrite an existing original.
            if target.exists():
                raise FileExistsError(target)
            temp.rename(target)
            results.append(result)
        except Exception as exc:
            raise RuntimeError(
                f"Could not acquire exact snapshot {expected['source']}. Official link: {expected['source_url']}. Use --from-dir with exact frozen CSVs; do not silently substitute revisions."
            ) from exc
        finally:
            temp.unlink(missing_ok=True)
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dest", type=Path, default=ROOT / "data/raw/york")
    ap.add_argument("--from-dir", type=Path)
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    print(json.dumps(acquire(a.dest, a.from_dir, a.check_only), indent=2))
