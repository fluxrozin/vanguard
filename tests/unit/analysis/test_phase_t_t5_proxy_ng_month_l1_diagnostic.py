"""Phase T proxy NG 月 L1 診断の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.phase_t_t5_proxy_ng_month_l1_diagnostic import (
    _merge_calibrated_proba,
    _ng_vs_pass_summary,
    _top2_selection_metrics,
    render_proxy_ng_month_l1_markdown,
    run_proxy_ng_month_l1_diagnostic,
)


def _synthetic_oof() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for day, race_suffix in ((1, "a"), (15, "b"), (1, "c")):
        month = "2024-03" if race_suffix != "c" else "2024-04"
        race_id = f"r_{race_suffix}"
        for horse in (1, 2, 3):
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": f"{month}-{day:02d}",
                    "odds": 3.0 + horse,
                    "popularity": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "target_show": 1 if horse <= 2 else 0,
                    "post_final_position": horse,
                    "implied_prob_norm": 0.2,
                    "residual_win": 0.8 if horse == 1 else -0.1,
                    "pred_r_lift": 0.05 if horse == 1 else -0.02,
                    "pred_proba": 0.35 if horse == 1 else 0.15,
                }
            )
    return pd.DataFrame(rows)


def test_top2_selection_metrics_winner_capture() -> None:
    """top2 ポリシーで勝ち馬を捕捉できること."""
    frame = _synthetic_oof()
    metrics = _top2_selection_metrics(frame)
    assert metrics["n_races_top2_evaluated"] == 3
    assert cast(float, metrics["winner_in_top2_rate"]) == 1.0


def test_ng_vs_pass_summary_splits_months() -> None:
    """NG/PASS 月の集計が分かれること."""
    monthly: list[dict[str, object]] = [
        {"month": "2024-03", "doctrine_bt_pass_90pct": True, "horse_metrics": {"delta_auc_vs_implied_norm": 0.01}},
        {"month": "2024-04", "doctrine_bt_pass_90pct": False, "horse_metrics": {"delta_auc_vs_implied_norm": -0.02}},
    ]
    summary = _ng_vs_pass_summary(monthly)
    assert summary["pass_months"] == ["2024-03"]
    assert summary["ng_months"] == ["2024-04"]


def test_run_proxy_ng_month_l1_diagnostic_monkeypatch(tmp_path, monkeypatch) -> None:
    """合成 OOF で診断 artifact が生成できること."""
    raw_path = tmp_path / "raw.csv"
    cal_path = tmp_path / "cal.csv"
    frame = _synthetic_oof()
    frame.to_csv(raw_path, index=False)
    cal = frame[["race_id", "horse_number", "pred_proba"]].copy()
    cal["pred_proba"] = cal["pred_proba"] + 0.01
    cal.to_csv(cal_path, index=False)

    monkeypatch.setattr(
        "vanguard.analysis.phase_t_t5_proxy_ng_month_l1_diagnostic._load_monthly_doctrine_roi",
        lambda **kwargs: {
            "2024-03": {"doctrine_bt_roi_pct": 120.0, "doctrine_bt_pass_90pct": True},
            "2024-04": {"doctrine_bt_roi_pct": 0.0, "doctrine_bt_pass_90pct": False},
        },
    )

    artifact = run_proxy_ng_month_l1_diagnostic(raw_oof_path=raw_path, calibrated_oof_path=cal_path)
    assert artifact.get("candidate_id")
    monthly = artifact.get("monthly_l1") or []
    assert len(monthly) >= 2
    md = render_proxy_ng_month_l1_markdown(artifact)
    assert "proxy NG 月 L1 診断" in md


def test_merge_calibrated_proba_overrides_score() -> None:
    """校正 pred_proba が raw にマージされること."""
    raw = _synthetic_oof()
    cal = raw[["race_id", "horse_number"]].copy()
    cal["pred_proba"] = 0.99
    merged = _merge_calibrated_proba(raw, cal)
    assert float(merged["pred_proba"].iloc[0]) == 0.99
