"""Markers for tests that need the outputs of the real-data pipeline.

The two York source files are not stored in the repository. Without them, these
tests are skipped with a reason instead of failing; see docs/reproduce.md.
"""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REASON = "needs {} from the real-data pipeline on the York source files (see docs/reproduce.md)"


def needs(relative_path: str):
    return pytest.mark.skipif(
        not (ROOT / relative_path).exists(), reason=REASON.format(relative_path)
    )


annual_outputs = needs("outputs_v3/summary.json")
calibration_outputs = needs("outputs_v31/summary.json")
app_outputs = needs("outputs_v4/summary.json")
