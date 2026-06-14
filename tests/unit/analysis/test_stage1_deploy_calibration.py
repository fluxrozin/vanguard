"""stage1_deploy_calibration の単体テスト."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.stage1_deploy_calibration import (
    DEPLOY_CALIBRATED_COLUMN,
    apply_foldwise_deploy_calibration,
    apply_full_deploy_calibrator,
    build_deploy_calibrated_audit_csv,
    fit_full_deploy_calibrator,
    select_deploy_calibration_method,
)


def _sample_frame(*, n_per_fold: int = 40) -> pd.DataFrame:
    rows: list[dict[str, float | int | str]] = []
    for fold_id in (0, 1):
        for i in range(n_per_fold):
            target = 1 if i == 0 else 0
            raw = 0.7 if target else 0.1 + 0.01 * i
            rows.append(
                {
                    "race_id": f"2025010{fold_id + 1}0101",
                    "horse_number": i + 1,
                    "race_date": f"2025-0{fold_id + 1}-15",
                    "fold_id": fold_id,
                    DEPLOY_PROBA_COLUMN: raw,
                    "target_win": target,
                }
            )
    return pd.DataFrame(rows)


class TestApplyFoldwiseDeployCalibration:
    """apply_foldwise_deploy_calibration のテスト."""

    def test_adds_calibrated_column(self) -> None:
        """fold-wise 校正列が付与されること."""
        out = apply_foldwise_deploy_calibration(_sample_frame(), method="platt")
        assert DEPLOY_CALIBRATED_COLUMN in out.columns
        assert out[DEPLOY_CALIBRATED_COLUMN].notna().all()

    def test_holdout_fold_does_not_use_own_labels_for_fit(self) -> None:
        """holdout fold の校正値が入力生値と完全一致にならないこと (fit が効いている)."""
        frame = _sample_frame(n_per_fold=80)
        out = apply_foldwise_deploy_calibration(frame, method="isotonic")
        fold0 = out[out["fold_id"] == 0]
        assert not np.allclose(
            fold0[DEPLOY_PROBA_COLUMN].to_numpy(),
            fold0[DEPLOY_CALIBRATED_COLUMN].to_numpy(),
        )


class TestSelectDeployCalibrationMethod:
    """select_deploy_calibration_method のテスト."""

    def test_returns_selected_method(self) -> None:
        """比較窓評価で方式が選ばれること."""
        result = select_deploy_calibration_method(
            _sample_frame(n_per_fold=120),
            comparison_start="2025-01-01",
            comparison_end="2025-02-28",
        )
        assert result["selected_method"] in {"platt", "isotonic"}
        assert DEPLOY_CALIBRATED_COLUMN in result["selected_calibrated_frame"].columns


class TestFullDeployCalibrator:
    """full fit / apply のテスト."""

    def test_fit_and_apply_roundtrip(self) -> None:
        """全量 fit した校正器を適用できること."""
        frame = _sample_frame(n_per_fold=120)
        model = fit_full_deploy_calibrator(frame, method="platt")
        raw = frame[DEPLOY_PROBA_COLUMN].to_numpy()
        calibrated = apply_full_deploy_calibrator(raw, calibrator=model, method="platt")
        assert len(calibrated) == len(raw)
        assert calibrated.min() >= 0.0
        assert calibrated.max() <= 1.0

    def test_requires_minimum_rows(self) -> None:
        """行数不足で ValueError になること."""
        tiny = _sample_frame(n_per_fold=5)
        with pytest.raises(ValueError, match="行数"):
            fit_full_deploy_calibrator(tiny, method="platt")


class TestApplyTrainWindowDeployCalibration:
    """apply_train_window_deploy_calibration のテスト."""

    def test_applies_train_window_fit(self) -> None:
        """学習窓 fit の校正列が付与されること."""
        from vanguard.analysis.stage1_deploy_calibration import apply_train_window_deploy_calibration

        frame = _sample_frame(n_per_fold=120)
        out = apply_train_window_deploy_calibration(frame, train_end="2025-02-28", method="platt")
        assert DEPLOY_CALIBRATED_COLUMN in out.columns
        assert out[DEPLOY_CALIBRATED_COLUMN].notna().all()


class TestBuildDeployCalibratedAuditCsv:
    """build_deploy_calibrated_audit_csv のテスト."""

    def test_writes_calibrated_score_column(self) -> None:
        """監査 CSV に calibrated_score 列が deploy 校正値で埋まること."""
        frame = pd.DataFrame(
            {
                DEPLOY_PROBA_COLUMN: [0.2, 0.3],
                DEPLOY_CALIBRATED_COLUMN: [0.15, 0.25],
            }
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "src.csv"
            dst = Path(tmpdir) / "dst.csv"
            frame.to_csv(src, index=False)
            stats = build_deploy_calibrated_audit_csv(src_path=src, dst_path=dst)
            out = pd.read_csv(dst)
        assert stats["rows"] == 2
        assert list(out["calibrated_score"]) == pytest.approx([0.15, 0.25])
