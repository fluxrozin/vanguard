"""Phase I5 preset backtest ユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd
import pytest
from pytest_mock import MockerFixture

from vanguard.analysis.layer1_t6_i5_preset_backtest import (
    ADOPTED_CALIBRATION_METHOD,
    ADOPTED_OOF_SOURCE,
    EVAL_WINDOWS,
    I5PresetBacktestArtifact,
    adopted_i5_pipeline_spec,
    build_i5_d6_gate_artifact,
    build_i5_preset_comparison,
    default_i5_oof_window_paths,
    freeze_i5_adopted_oof,
    render_layer1_t6_i5_preset_backtest_markdown,
)


def test_adopted_pipeline_spec() -> None:
    """採用パイプラインが I2-0 + c8 LOO であること."""
    spec = adopted_i5_pipeline_spec()
    assert spec["oof_source"] == ADOPTED_OOF_SOURCE
    assert spec["calibration_method"] == ADOPTED_CALIBRATION_METHOD
    assert "leave_one_eval_window_out" in spec["calibration_protocol"]


def test_default_i5_oof_window_paths() -> None:
    paths = default_i5_oof_window_paths()
    assert set(paths.keys()) == set(EVAL_WINDOWS)
    for key in EVAL_WINDOWS:
        assert paths[key].name == f"oof_predictions_{key}.csv"


def test_freeze_i5_adopted_oof_writes_csv(tmp_path: Path, mocker: MockerFixture) -> None:
    """I5 OOF 凍結が eval 窓 CSV と manifest を生成すること. OOF 実体はモック."""
    root = tmp_path / "i5"
    i3b_root = tmp_path / "i3b"

    def _fake_write_i3b(
        _pool: pd.DataFrame,
        _proba: np.ndarray,
        *,
        source: str,
        method_id: str,
        output_root: Path = i3b_root,
    ) -> dict[str, Path]:
        out: dict[str, Path] = {}
        for key in EVAL_WINDOWS:
            path = output_root / source / method_id / f"oof_predictions_{key}.csv"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("race_id,horse_number,window\n1,1,eval\n", encoding="utf-8")
            out[key] = path
        return out

    mocker.patch(
        "vanguard.analysis.layer1_t6_i5_preset_backtest.load_i3_calibration_pool",
        return_value=pd.DataFrame({"window": list(EVAL_WINDOWS), "pred_proba_raw": [0.5, 0.5]}),
    )
    mocker.patch(
        "vanguard.analysis.layer1_t6_i5_preset_backtest.apply_i3b_holdout_calibration",
        return_value=np.array([0.5, 0.5]),
    )
    mocker.patch(
        "vanguard.analysis.layer1_t6_i5_preset_backtest.write_i3b_calibrated_oof_windows",
        side_effect=_fake_write_i3b,
    )

    paths = freeze_i5_adopted_oof(
        output_root=root,
        manifest_path=root / "baseline_t6_native_i5_metrics.json",
        force_rewrite=True,
    )
    assert len(paths) == 2
    for path in paths.values():
        assert path.is_file()
        assert path.stat().st_size > 0
    manifest = root / "baseline_t6_native_i5_metrics.json"
    assert manifest.is_file()
    manifest_doc = json.loads(manifest.read_text(encoding="utf-8"))
    assert manifest_doc["pipeline"]["oof_source"] == ADOPTED_OOF_SOURCE
    assert manifest_doc["pipeline"]["calibration_method"] == ADOPTED_CALIBRATION_METHOD


def test_build_i5_preset_comparison(tmp_path: Path) -> None:
    """4 preset ROI 差分表が生成されること."""
    i5_doc = {
        "presets": [
            {"key": "standard", "roi": 0.75},
            {"key": "candidate_standard_v3", "roi": 0.70},
            {"key": "v31_d3", "roi": 0.48},
            {"key": "v31_d6", "roi": 0.879},
        ]
    }
    g2_doc = {
        "presets": [
            {"key": "standard", "roi": 0.748},
            {"key": "candidate_standard_v3", "roi": 0.695},
            {"key": "v31_d3", "roi": 0.477},
            {"key": "v31_d6", "roi": 0.687},
        ]
    }
    i5_path = tmp_path / "i5_unified.json"
    g2_path = tmp_path / "g2_unified.json"
    i5_path.write_text(json.dumps(i5_doc), encoding="utf-8")
    g2_path.write_text(json.dumps(g2_doc), encoding="utf-8")

    rows = build_i5_preset_comparison(i5_unified_path=i5_path, g2_unified_path=g2_path)
    assert len(rows) == 4
    d6 = next(row for row in rows if row["key"] == "v31_d6")
    assert d6["i5_roi_pct"] == 87.9
    assert d6["g2_roi_pct"] == 68.7
    assert d6["delta_pt"] == pytest.approx(19.2)


def test_build_i5_d6_gate_artifact_pass(tmp_path: Path) -> None:
    unified = tmp_path / "unified.json"
    compliance = tmp_path / "compliance.json"
    out = tmp_path / "gate.json"
    unified.write_text(
        json.dumps(
            {
                "presets": [
                    {"key": "v31_d6", "roi": 1.05, "purchase_rate": 0.08, "max_drawdown": -0.12},
                    {"key": "candidate_standard_v3", "max_drawdown": -0.15},
                ],
                "by_window": {
                    "eval_2025H2": [{"key": "v31_d6", "roi": 1.02}],
                    "eval_2026H1": [{"key": "v31_d6", "roi": 1.08}],
                },
            }
        ),
        encoding="utf-8",
    )
    compliance.write_text(json.dumps({"compliance_passed": True}), encoding="utf-8")

    artifact = build_i5_d6_gate_artifact(
        unified_path=unified,
        compliance_path=compliance,
        output_path=out,
    )
    assert artifact["all_passed"] is True
    assert artifact["phase"] == "I5_preset_backtest"
    assert out.is_file()


def test_render_i5_markdown_smoke() -> None:
    artifact = {
        "generated_at": "2026-06-03T00:00:00+00:00",
        "pipeline": adopted_i5_pipeline_spec(),
        "layer1_metrics": {
            "g2_raw": {"win_auc": 0.79, "ece": 0.02, "ranking": {"ndcg_at_3_mean": 0.47, "top1_win_rate": 0.29}},
            "i5_calibrated": {
                "win_auc": 0.80,
                "ece": 0.015,
                "ranking": {"ndcg_at_3_mean": 0.47, "top1_win_rate": 0.28},
            },
        },
        "preset_comparison": [
            {"label": "D6", "g2_roi_pct": 68.7, "i5_roi_pct": 87.9, "delta_pt": 19.2},
        ],
        "gate": {
            "all_passed": False,
            "verdict": "test verdict",
            "gates": [{"metric": "D6 ROI (%)", "minimum": ">= 100", "value": 87.9, "passed": False}],
        },
        "judgment": {"proceed_e5_if_gate_pass": False},
        "prohibition": ["本番投入禁止"],
    }
    md = render_layer1_t6_i5_preset_backtest_markdown(cast(I5PresetBacktestArtifact, artifact))
    assert "Layer1 I5" in md
    assert "D6" in md
