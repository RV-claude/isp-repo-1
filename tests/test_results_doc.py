"""docs/results.md matches what the 7 scenarios really give today (#21)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_results_doc_is_up_to_date_and_every_scenario_passes():
    run = subprocess.run(
        [sys.executable, "scripts/score_scenarios.py", "--check"], cwd=ROOT, capture_output=True, text=True
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert "7 of 7 scenarios fully correct" in (ROOT / "docs" / "results.md").read_text("utf-8")
