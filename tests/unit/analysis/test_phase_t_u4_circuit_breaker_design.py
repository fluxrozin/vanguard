"""Phase T U4 サーキットブレーカー設計のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.phase_t_u4_circuit_breaker_design import (
    REGISTERED_TRIGGERS,
    build_breaker_state_example,
    detect_trigger_episodes,
    diagnose_cause_type,
    rolling_hit_z,
    trigger_distance,
)


def test_rolling_hit_z_underperformance() -> None:
    """実績が固定基準率を下回ると hit-z が負になる."""
    hits = [0.0] * 50
    z = rolling_hit_z(hits, end_exclusive=50, window=50, baseline_hit_rate=0.079)
    assert z is not None
    assert z < -1.0


def test_trigger_distance_hit_z_watch_band() -> None:
    """WATCH 帯では距離ゲージが 0〜100% の範囲に収まる."""
    trig = next(t for t in REGISTERED_TRIGGERS if t.trigger_id == "rolling_50_hit_z")
    out = trigger_distance(
        metric="hit_z",
        value=-1.6,
        watch_threshold=trig.watch_threshold,
        fire_threshold=trig.fire_threshold,
    )
    assert out["in_watch"] is True
    assert out["fired"] is False
    dist = out.get("distance_pct")
    assert isinstance(dist, (int, float))
    assert 0.0 <= dist <= 100.0


def test_diagnose_cause_calibration_drift() -> None:
    """PSI 悪化と hit-z 悪化が同時なら較正劣化型と判定する."""
    cause = diagnose_cause_type(
        hit_z=-2.1,
        rolling_roi_50=0.70,
        rolling_dd_100=-0.05,
        daily_loss=0.0,
        consecutive_losses=0,
        psi_proxy=0.22,
    )
    assert cause == "calibration_drift"


def test_detect_trigger_episodes_finds_fire_window() -> None:
    """発火メトリクスを含む系列からトリガー期間を抽出する."""
    timeline: list[dict[str, object]] = []
    for i in range(1, 61):
        timeline.append(
            {
                "ticket_index": i,
                "race_date": "2025-10-01",
                "hit_z_50": -2.2 if i >= 50 else -0.5,
                "rolling_roi_50": 0.70 if i >= 50 else 0.95,
                "rolling_dd_100": -0.09 if i >= 55 else -0.02,
                "daily_loss_jpy": 0.0,
                "consecutive_loss_races": 0,
                "psi_proxy": 0.05,
            }
        )
    episodes = detect_trigger_episodes(timeline)
    assert len(episodes) >= 1
    assert episodes[0].get("cause_type") is not None


def test_breaker_state_example_has_required_fields() -> None:
    """breaker_state サンプルに監査必須フィールドが含まれる."""
    example = build_breaker_state_example()
    for key in (
        "current_state",
        "trigger_id",
        "cause_type",
        "recovery_conditions",
        "shadow_results",
        "registered_threshold_version",
    ):
        assert key in example
