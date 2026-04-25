"""`scripts/phase_a_decision_r_d_smoke.py` の E2E (DB マージはモック)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import pytest


def _load_phase_a_module() -> Any:
    root = Path(__file__).resolve().parents[2]
    script = root / "scripts" / "phase_a_decision_r_d_smoke.py"
    if not script.is_file():
        pytest.skip(f"script not found: {script}")
    spec = importlib.util.spec_from_file_location("phase_a_decision_r_d_smoke", script)
    if spec is None or spec.loader is None:
        pytest.fail("could not load phase_a_decision_r_d_smoke")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fake_db_merge(
    pred: pd.DataFrame,
    *,
    snapshot_key: str = "t6",
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    out = pred.copy()
    n = len(out)
    out["db_pre_race_odds"] = 3.5
    out["db_minutes_before_snapshot"] = 6
    out["db_odds_snapshot_key"] = "t6"
    return out.head(n)


def _minimal_predictions(n: int = 16) -> pd.DataFrame:
    """R&D スタブ (min_rows=8) 用の最低行数."""
    rows = []
    for i in range(n):
        r = f"R{i // 4}"
        rows.append(
            {
                "race_id": r,
                "horse_number": (i % 4) + 1,
                "race_date": "2025-04-01" if i % 2 == 0 else "2025-04-02",
                "pred_proba": 0.1 + 0.02 * (i % 5),
                "odds": 2.0 + 0.1 * i,
                "target_win": 1 if i == 0 else 0,
                "win_payout": 0.0,
            }
        )
    return pd.DataFrame(rows)


def test_phase_a_r_d_smoke_main_stubs_and_json_ok(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """DB 到達前に同梱ロジックを置換し、スタブ学習まで完走し JSON へ ok を記録する。"""
    mod = _load_phase_a_module()
    monkeypatch.setattr(
        mod,
        "merge_db_pre_race_odds_snapshot_into_predictions",
        _fake_db_merge,
    )
    pcsv = tmp_path / "pred.csv"
    _minimal_predictions(20).to_csv(pcsv, index=False)
    outd = tmp_path / "out"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "phase_a_decision_r_d_smoke",
            "--predictions-path",
            str(pcsv),
            "--output-dir",
            str(outd),
        ],
    )
    mod.main()
    js = outd / "phase_a_r_d_smoke.json"
    assert js.is_file()
    payload = json.loads(js.read_text(encoding="utf-8"))
    assert payload.get("status") == "ok"
    assert (outd / "predictions_with_db_bundle.csv").is_file()
    assert (outd / "decision_v0_bundled.csv").is_file()


def test_phase_a_r_d_smoke_includes_v0_1_stubs_and_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mod = _load_phase_a_module()
    monkeypatch.setattr(
        mod,
        "merge_db_pre_race_odds_snapshot_into_predictions",
        _fake_db_merge,
    )
    pcsv = tmp_path / "pred.csv"
    _minimal_predictions(20).to_csv(pcsv, index=False)
    outd = tmp_path / "v01"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "phase_a_decision_r_d_smoke",
            "--predictions-path",
            str(pcsv),
            "--output-dir",
            str(outd),
            "--include-v0-1-extras",
        ],
    )
    mod.main()
    payload = json.loads((outd / "phase_a_r_d_smoke.json").read_text(encoding="utf-8"))
    assert payload.get("status") == "ok"
    assert "stub_metrics_bundled_v0_1" in payload
    assert (outd / "decision_v0_1_bundled.csv").is_file()


def test_phase_a_r_d_smoke_lgbm_shadow_mocks_lgbm(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """LGBM 学習を置換し、Phase B 分岐が例外なく通る (CI で LightGBM 必須にしない)."""
    mod = _load_phase_a_module()
    monkeypatch.setattr(
        mod,
        "merge_db_pre_race_odds_snapshot_into_predictions",
        _fake_db_merge,
    )

    def _train_stub(_df: pd.DataFrame, **kwargs: object) -> dict[str, object]:
        p = kwargs.get("model_output_path")
        if p is not None:
            Path(p).write_bytes(b"")
        return {"status": "ok"}

    def _score_stub(
        p: pd.DataFrame,
        _pkl: object,
        *,
        feature_set: str = "v0",
        threshold: float = 0.5,
    ) -> pd.DataFrame:
        return p.assign(decision_score=0.1)

    mod.train_decision_lgbm = _train_stub  # type: ignore[assignment, misc]
    mod.score_predictions = _score_stub  # type: ignore[assignment]
    pcsv = tmp_path / "pred.csv"
    _minimal_predictions(20).to_csv(pcsv, index=False)
    outd = tmp_path / "lgbm"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "phase_a_decision_r_d_smoke",
            "--predictions-path",
            str(pcsv),
            "--output-dir",
            str(outd),
            "--lgbm-shadow",
            "--include-v0-1-extras",
        ],
    )
    mod.main()
    payload = json.loads((outd / "phase_a_r_d_smoke.json").read_text(encoding="utf-8"))
    assert payload.get("status") == "ok"
    assert (outd / "predictions_with_decision_score.csv").is_file()
    assert (outd / "predictions_with_decision_score_v0_1.csv").is_file()
