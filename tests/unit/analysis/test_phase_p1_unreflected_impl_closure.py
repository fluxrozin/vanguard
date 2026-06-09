"""P1 AUD-6〜10 クローズ (優先順 · 組み合わせ · 採否) の単体テスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.phase_p1_unreflected_impl_closure import (
    P1_COMBOS,
    P1_PRIORITY_ORDER,
    _adopt_individual,
    _bt_summary_from_artifact_file,
    render_phase_p1_closure_markdown,
    resolve_combo_params,
)


def test_priority_order_matches_spec() -> None:
    """優先順が AUD-8 → 7 → 10 → 6 → 9 であること."""
    assert P1_PRIORITY_ORDER == ("AUD-8", "AUD-7", "AUD-10", "AUD-6", "AUD-9")


def test_resolve_combo_params_enables_flags() -> None:
    """COMBO-8710 が zone + race_type を有効化すること."""
    combo = next(c for c in P1_COMBOS if c.combo_id == "COMBO-8710")
    params = resolve_combo_params(combo.aud_ids)
    assert params.zone_filter_enabled is True
    assert params.race_type_filter_enabled is True


def test_adopt_individual_rejects_aud_9() -> None:
    """AUD-9 は正の delta でも REJECT であること."""
    assert _adopt_individual(aud_id="AUD-9", delta_pp=10.0) == "REJECT"


def test_adopt_individual_positive_delta() -> None:
    """正の delta は DEV_ADOPT_SHADOW であること."""
    assert _adopt_individual(aud_id="AUD-8", delta_pp=5.0) == "DEV_ADOPT_SHADOW"


def test_bt_summary_from_milp_artifact(tmp_path: Path) -> None:
    """MILP 形式 artifact から ROI を抽出できること."""
    milp_path = tmp_path / "aud9.json"
    milp_path.write_text(
        '{"combined": {"roi": 1.075}, "per_window": [{"window_key": "eval_2023_2024"}]}',
        encoding="utf-8",
    )
    summary = _bt_summary_from_artifact_file(milp_path)
    assert summary["standard_combined_roi"] == 1.075
    assert summary["standard_combined_roi_pct"] == 107.5


def test_render_closure_markdown() -> None:
    """Markdown に採否表が含まれること."""
    md = render_phase_p1_closure_markdown(
        {
            "generated_at": "2026-06-09",
            "closure_status": "COMPLETE",
            "priority_order": list(P1_PRIORITY_ORDER),
            "baseline": {"standard_combined_roi_pct": 121.0},
            "individuals": [
                {
                    "priority_rank": 1,
                    "aud_id": "AUD-8",
                    "feature": "firm_bounded",
                    "verdict": "BT_COMPLETE",
                    "bt": {"standard_combined_roi_pct": 160.0},
                    "delta_vs_baseline_std_roi_pp": 39.0,
                    "adoption_verdict": "DEV_ADOPT_SHADOW",
                }
            ],
            "combinations": [],
            "recommended_dev_stack": {"kind": "individual", "id": "AUD-8"},
            "notes": ["note"],
        }
    )
    assert "AUD-8" in md
    assert "DEV_ADOPT_SHADOW" in md
