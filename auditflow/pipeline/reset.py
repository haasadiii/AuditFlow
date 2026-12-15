"""Remove only documented local derived directories, never raw or baseline."""

import argparse, shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument("--confirm", action="store_true")
a = p.parse_args()
if not a.confirm:
    p.error("Export reviews first; pass --confirm to remove generated directories")
for name in ["outputs_v3", "outputs_v31", "outputs_v4", "powerbi/annual/data"]:
    x = root / name
    if x.is_symlink() or not x.resolve().is_relative_to(root):
        raise ValueError("Unsafe path")
    if x.exists():
        shutil.rmtree(x)
        print("Removed", name)
