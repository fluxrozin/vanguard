"""敗因タクソノミーの単体テスト."""

from __future__ import annotations

from vanguard.analysis.loss_reason import LOSS_REASON_CODES, loss_reason_one_hot, loss_reason_taxonomy


class TestLossReasonTaxonomy:
    def test_win_is_normal(self) -> None:
        assert loss_reason_taxonomy({"finish_position": 1, "n_horses": 12}) == "NORMAL"

    def test_large_margin_is_trouble(self) -> None:
        assert loss_reason_taxonomy({"finish_position": 8, "n_horses": 12, "margin_lengths": 5.0}) == "TROUBLE"

    def test_close_third_is_position_loss(self) -> None:
        assert loss_reason_taxonomy({"finish_position": 3, "n_horses": 12, "margin_lengths": 0.3}) == "POSITION_LOSS"

    def test_heavy_track_mid_pack_is_track_bias(self) -> None:
        assert (
            loss_reason_taxonomy({"finish_position": 10, "n_horses": 14, "margin_lengths": 2.0, "track_condition": "3"})
            == "TRACK_BIAS"
        )

    def test_high_pace_back_is_pace_unfavor(self) -> None:
        assert loss_reason_taxonomy({"finish_position": 12, "n_horses": 14, "pace_scenario": "HIGH"}) == "PACE_UNFAVOR"

    def test_invalid_finish_is_condition_off(self) -> None:
        assert loss_reason_taxonomy({"finish_position": 0, "n_horses": 12}) == "CONDITION_OFF"

    def test_one_hot_sums_single_true(self) -> None:
        oh = loss_reason_one_hot("TROUBLE")
        assert sum(1 for v in oh.values() if v) == 1
        assert oh["prev_loss_trouble"] is True

    def test_all_codes_defined(self) -> None:
        assert len(LOSS_REASON_CODES) == 6
