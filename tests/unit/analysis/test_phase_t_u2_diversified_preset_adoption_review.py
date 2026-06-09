"""Phase T U2 分散プリセット採用レビューの単体テスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.phase_t_u2_diversified_preset_adoption_review import (
    _judgement_correlation,
    _judgement_ten_twenty,
    s04_analysis,
)


def test_s04_analysis_pass() -> None:
    """購入 ROI > 見送り仮想 ROI のとき pass になること."""
    metrics = cast("dict[str, object]", {"roi": 1.05})
    skip = cast(
        "dict[str, object]",
        {"virtual_skipped_executable": {"roi": 0.97, "n_bets": 100}},
    )
    out = s04_analysis(metrics=metrics, skip_metrics=skip)
    assert out["judgement"] == "pass"


def test_s04_analysis_fail() -> None:
    """見送り仮想 ROI >= 購入 ROI のとき fail になること."""
    metrics = cast("dict[str, object]", {"roi": 1.00})
    skip = cast(
        "dict[str, object]",
        {"virtual_skipped_executable": {"roi": 1.02, "n_bets": 50}},
    )
    out = s04_analysis(metrics=metrics, skip_metrics=skip)
    assert out["judgement"] == "fail"


def test_judgement_ten_twenty_band() -> None:
    """10〜20倍帯の判定閾値が期待どおりであること."""
    assert _judgement_ten_twenty(103.0) == "pass"
    assert _judgement_ten_twenty(97.0) == "caution"
    assert _judgement_ten_twenty(90.0) == "fail"


def test_judgement_correlation() -> None:
    """標準との相関判定閾値が期待どおりであること."""
    assert _judgement_correlation(0.169) == "pass"
    assert _judgement_correlation(0.40) == "caution"
    assert _judgement_correlation(0.55) == "fail"
