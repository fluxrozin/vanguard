"""run_ensemble_three_leg_pipeline.py の dry-run が異常終了しないこと."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]


def test_ensemble_three_leg_pipeline_dry_run_all_steps() -> None:
    script = _REPO_ROOT / "scripts" / "run_ensemble_three_leg_pipeline.py"
    r = subprocess.run(
        [
            sys.executable,
            str(script),
            "--dry-run",
            "--repo-root",
            str(_REPO_ROOT),
            "--steps",
            "phase0,screening,generate,phase2",
        ],
        cwd=_REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r.returncode == 0, r.stderr


def test_ensemble_three_leg_pipeline_dry_run_phase2_offset() -> None:
    script = _REPO_ROOT / "scripts" / "run_ensemble_three_leg_pipeline.py"
    r = subprocess.run(
        [
            sys.executable,
            str(script),
            "--dry-run",
            "--repo-root",
            str(_REPO_ROOT),
            "--steps",
            "phase2",
            "--phase2-offset",
            "2",
            "--phase2-limit",
            "1",
        ],
        cwd=_REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r.returncode == 0, r.stderr


def test_ensemble_three_leg_pipeline_dry_run_default_steps() -> None:
    script = _REPO_ROOT / "scripts" / "run_ensemble_three_leg_pipeline.py"
    r = subprocess.run(
        [sys.executable, str(script), "--dry-run", "--repo-root", str(_REPO_ROOT)],
        cwd=_REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r.returncode == 0, r.stderr
