"""generate_ensemble_three_leg_profitability_configs.py の --only-run-names 絞り込み."""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.timeout(60)
def test_generate_three_leg_only_run_names_writes_subset_manifest(tmp_path: Path) -> None:
    """--only-run-names 指定時に manifest が指定セル数だけになること."""
    out = tmp_path / "gen_out"
    script = _REPO_ROOT / "scripts" / "generate_ensemble_three_leg_profitability_configs.py"
    names = [
        "unified_opt_best_t67_fsd21_3leg_w090_s030",
        "unified_opt_best_t67_fsd21_3leg_w098_s070",
    ]
    r = subprocess.run(
        [
            sys.executable,
            str(script),
            "--repo-root",
            str(_REPO_ROOT),
            "--output-dir",
            str(out),
            "--strategy-1x1",
            "--only-run-names",
            *names,
        ],
        cwd=_REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=55,
    )
    assert r.returncode == 0, r.stderr + r.stdout
    manifest = out / "manifest.csv"
    assert manifest.is_file()
    with manifest.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2
    got = {row["run_name"] for row in rows}
    assert got == set(names)
    for n in names:
        assert (out / f"{n}.toml").is_file()
