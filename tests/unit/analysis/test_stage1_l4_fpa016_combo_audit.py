"""FPA016 3 系組み合わせ横並び監査の単体テスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.stage1_l4_fpa016_combo_audit import (
    DEFAULT_VARIANT_SPECS,
    normalize_variant_manifest,
    write_fpa016_comparison_md,
)


def _minimal_audit_manifest(*, tier: str = "B") -> dict[str, object]:
    return {
        "adoption_tier": tier,
        "objective_score": 120.0,
        "goal_assessment": {
            "g_roi": True,
            "g_year": False,
            "g_pr_product_order": True,
            "g_corr": True,
            "g_band_met": False,
            "purchase_rates": {"standard": 0.14, "focus": 0.29, "defensive": 0.075},
        },
        "tier_s_assessment": {"g_year": False, "g_corr": True},
        "per_preset_metrics": {
            "standard": {
                "overall_recovery_rate_pct": 103.0,
                "year_2025_recovery_rate_pct": 106.0,
                "year_2026_ytd_recovery_rate_pct": 97.0,
                "purchase_rate": 0.14,
            },
            "focus": {
                "overall_recovery_rate_pct": 101.2,
                "year_2025_recovery_rate_pct": 107.4,
                "year_2026_ytd_recovery_rate_pct": 89.9,
                "purchase_rate": 0.289,
            },
            "defensive": {
                "overall_recovery_rate_pct": 100.1,
                "year_2025_recovery_rate_pct": 99.0,
                "year_2026_ytd_recovery_rate_pct": 101.9,
                "purchase_rate": 0.075,
            },
        },
        "pairwise_stats": [
            {
                "label": "守備 vs 集中",
                "overlap_pct_of_a": 0.276,
                "overlap_pct_of_b": 0.127,
            },
            {
                "label": "集中 vs 標準",
                "overlap_pct_of_a": 0.12,
            },
        ],
    }


def test_normalize_variant_manifest_extracts_summary() -> None:
    """監査 JSON から FPA016 比較行を正規化できること."""
    spec = DEFAULT_VARIANT_SPECS[1]
    row = normalize_variant_manifest(_minimal_audit_manifest(), spec=spec)
    assert row["variant_id"] == "focus69_gate38"
    summary = row["summary"]
    assert summary["g_corr"] is True
    assert summary["focus_roi_2025"] == 107.4
    assert summary["overlap_def_vs_focus_pct_of_def"] == 0.276


def test_write_fpa016_comparison_md_includes_all_variants(tmp_path: Path) -> None:
    """比較 MD に 7 variant が含まれること."""
    variants = [
        normalize_variant_manifest(_minimal_audit_manifest(tier="B"), spec=spec) for spec in DEFAULT_VARIANT_SPECS
    ]
    variants[0]["focus_metrics"] = {
        "overall_recovery_rate_pct": 100.0,
        "year_2025_recovery_rate_pct": 99.0,
        "year_2026_ytd_recovery_rate_pct": 101.8,
        "purchase_rate": 0.343,
    }
    path = write_fpa016_comparison_md(
        review_dir=tmp_path,
        review_id="test_fpa016",
        variants=variants,
    )
    text = path.read_text(encoding="utf-8")
    assert "FPA015 本番正本" in text
    assert "PG-L4-7b #69" in text
    assert "PG-L4-7d" in text
    assert "PG-L4-7a #0" in text
    assert "PG-L4-7c #45" in text
    assert "Tier S 候補ランキング" in text
