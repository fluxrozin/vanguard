"""予測 API のユニットテスト."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from tests.conftest import patch_portfolio_params
from vanguard.analysis.portfolio_simulator import GradeSpecialConfig, PortfolioParams
from vanguard.main import app
from vanguard.models.prediction import PredictionTicket, RealtimeMlDiagnostics
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.services import prediction_service


def _sample_race_detail() -> RaceDetail:
    return RaceDetail(
        race_id="202605010811",
        race_name="テストレース",
        race_number=11,
        race_date=date(2026, 5, 10),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        grade="G1",
        starter_count=3,
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="テストホースA",
                sex="牡",
                age=4,
                jockey_name="騎手A",
                trainer_name="調教師A",
                impost_weight=57.0,
                body_weight=500,
                weight_diff="+2",
                odds=4.2,
                popularity=2,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="テストホースB",
                sex="牝",
                age=4,
                jockey_name="騎手B",
                trainer_name="調教師B",
                impost_weight=55.0,
                body_weight=470,
                weight_diff="-2",
                odds=3.1,
                popularity=1,
            ),
            RaceEntry(
                bracket_number=3,
                horse_number=3,
                horse_name="テストホースC",
                sex="牡",
                age=5,
                jockey_name="騎手C",
                trainer_name="調教師C",
                impost_weight=57.0,
                body_weight=490,
                weight_diff="0",
                odds=8.5,
                popularity=3,
            ),
        ],
    )


def _sample_no_bet_race_detail() -> RaceDetail:
    return RaceDetail(
        race_id="202605010812",
        race_name="見送りテスト",
        race_number=12,
        race_date=date(2026, 5, 10),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        grade="G2",
        starter_count=3,
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="見送りホースA",
                sex="牡",
                age=4,
                jockey_name="騎手A",
                trainer_name="調教師A",
                impost_weight=57.0,
                body_weight=500,
                weight_diff="+2",
                odds=2.1,
                popularity=1,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="見送りホースB",
                sex="牡",
                age=4,
                jockey_name="騎手B",
                trainer_name="調教師B",
                impost_weight=57.0,
                body_weight=498,
                weight_diff="+0",
                odds=3.2,
                popularity=2,
            ),
            RaceEntry(
                bracket_number=3,
                horse_number=3,
                horse_name="見送りホースC",
                sex="牝",
                age=4,
                jockey_name="騎手C",
                trainer_name="調教師C",
                impost_weight=55.0,
                body_weight=470,
                weight_diff="-2",
                odds=4.5,
                popularity=3,
            ),
        ],
    )


def _sample_no_odds_race_detail() -> RaceDetail:
    return RaceDetail(
        race_id="202605010813",
        race_name="オッズ欠損テスト",
        race_number=9,
        race_date=date(2026, 5, 10),
        course_name="東京",
        track_type="芝",
        distance=1400,
        track_condition="良",
        weather="晴",
        grade="",
        starter_count=2,
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="NoOddsA",
                sex="牡",
                age=4,
                jockey_name="騎手A",
                trainer_name="調教師A",
                impost_weight=57.0,
                body_weight=500,
                weight_diff="+2",
                odds=None,
                popularity=None,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="NoOddsB",
                sex="牝",
                age=4,
                jockey_name="騎手B",
                trainer_name="調教師B",
                impost_weight=55.0,
                body_weight=470,
                weight_diff="-2",
                odds=None,
                popularity=None,
            ),
        ],
    )


def _sample_empty_entries_race_detail() -> RaceDetail:
    return RaceDetail(
        race_id="202605010814",
        race_name="出馬なしテスト",
        race_number=10,
        race_date=date(2026, 5, 10),
        course_name="東京",
        track_type="芝",
        distance=1800,
        track_condition="良",
        weather="晴",
        grade="",
        starter_count=0,
        entries=[],
    )


def test_refresh_predict_and_latest_flow(monkeypatch) -> None:
    """更新 -> 予測 -> latest 取得の導線が成立すること."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: _sample_race_detail(),
    )
    client = TestClient(app)
    race_id = "202605010811"

    refresh_res = client.post(f"/api/races/{race_id}/refresh", json={})
    assert refresh_res.status_code == 200
    refresh_body = refresh_res.json()
    assert refresh_body["race_id"] == race_id
    assert refresh_body["refresh_status"] == "success"
    assert "data_version" in refresh_body

    predict_res = client.post(
        f"/api/races/{race_id}/predict",
        json={"use_latest_data": True, "allow_fallback": True},
    )
    assert predict_res.status_code == 202
    predict_body = predict_res.json()
    job_id = str(predict_body["job_id"])
    assert predict_body["race_id"] == race_id

    job_res = client.get(f"/api/jobs/{job_id}")
    assert job_res.status_code == 200
    job_body = job_res.json()
    assert job_body["status"] == "succeeded"
    assert job_body["result"] is not None
    assert job_body["result"]["decision"] == "BET"
    assert 1 <= job_body["result"]["bet_recommendation_stars"] <= 5
    assert 1 <= job_body["result"]["bet_recommendation_score"] <= 100
    assert job_body["result"]["no_bet_reason_code"] is None
    assert job_body["result"]["no_bet_reason_label"] is None
    assert job_body["result"]["no_bet_next_action"] is None
    assert job_body["result"]["no_bet_reason_code_by_bet_type"] is None
    assert job_body["result"]["no_bet_reason_label_by_bet_type"] is None
    assert job_body["result"]["no_bet_next_action_by_bet_type"] is None
    assert job_body["result"]["no_bet_status_by_bet_type"] is None
    assert job_body["result"]["no_bet_reason"] is None
    assert job_body["result"]["reference_tickets"] is None
    assert len(job_body["result"]["tickets"]) >= 1
    assert all(
        t["bet_type"] in {"win", "show", "wide", "frame_quinella", "quinella", "exacta", "trio", "trifecta"}
        for t in job_body["result"]["tickets"]
    )
    assert job_body["result"]["strategy_summary"]["budget_per_race"] == 2000
    assert job_body["result"]["strategy_summary"]["budget_per_day"] == 30000
    assert job_body["result"]["strategy_summary"]["strategy_mode"] == "long_horizon"
    assert job_body["result"]["strategy_summary"]["objective_name"] == "long_horizon_survivability"
    assert job_body["result"]["single_race_applied_options"] is None
    wide_tickets = [t for t in job_body["result"]["tickets"] if t["bet_type"] == "wide"]
    assert all(t.get("horse_number_2") is not None for t in wide_tickets)

    latest_res = client.get(f"/api/races/{race_id}/prediction/latest")
    assert latest_res.status_code == 200
    latest_body = latest_res.json()
    assert latest_body["race_id"] == race_id
    assert latest_body["decision"] == "BET"
    assert 1 <= latest_body["bet_recommendation_stars"] <= 5
    assert 1 <= latest_body["bet_recommendation_score"] <= 100
    assert latest_body["no_bet_reason_code"] is None
    assert latest_body["no_bet_reason_label"] is None
    assert latest_body["no_bet_next_action"] is None
    assert latest_body["no_bet_reason_code_by_bet_type"] is None
    assert latest_body["no_bet_reason_label_by_bet_type"] is None
    assert latest_body["no_bet_next_action_by_bet_type"] is None
    assert latest_body["no_bet_status_by_bet_type"] is None
    assert latest_body["no_bet_reason"] is None
    assert latest_body["reference_tickets"] is None
    assert len(latest_body["tickets"]) >= 1
    assert latest_body["strategy_summary"]["strategy_mode"] == "long_horizon"
    assert latest_body["strategy_summary"]["objective_name"] == "long_horizon_survivability"
    assert latest_body["single_race_applied_options"] is None

    version_res = client.get(f"/api/races/{race_id}/prediction/{latest_body['prediction_version']}")
    assert version_res.status_code == 200
    version_body = version_res.json()
    assert version_body["prediction_version"] == latest_body["prediction_version"]
    assert version_body["race_id"] == race_id


def test_apply_runtime_snapshot_odds_uses_pre_race_history_latest(monkeypatch) -> None:
    """odds_win_history の pre-race 最新オッズを優先適用できること."""
    detail = _sample_no_odds_race_detail().model_copy(update={"start_time": "15:40"})
    monkeypatch.setattr(prediction_service, "_compute_minutes_before_start", lambda _detail: 58)
    monkeypatch.setattr(
        prediction_service,
        "get_race_pre_race_win_odds_for_prediction",
        lambda _race_id: ({1: 6.2, 2: 4.7}, 36, []),
    )

    updated, computed_minutes_before, applied_minutes_before, observations = (
        prediction_service._apply_runtime_snapshot_odds(detail)
    )

    assert computed_minutes_before == 58
    assert applied_minutes_before == 36
    assert updated.entries[0].odds == 6.2
    assert updated.entries[1].odds == 4.7
    assert updated.entries[1].popularity == 1
    assert updated.entries[0].popularity == 2
    assert len(observations) == 2
    assert all(obs.source == "history" for obs in observations)


def test_apply_runtime_snapshot_odds_falls_back_to_anomaly_when_history_empty(monkeypatch) -> None:
    """history が空のとき odds_anomaly スナップショットへフォールバックすること."""
    detail = _sample_no_odds_race_detail().model_copy(update={"start_time": "15:40"})
    monkeypatch.setattr(prediction_service, "_compute_minutes_before_start", lambda _detail: 58)
    monkeypatch.setattr(
        prediction_service,
        "get_race_pre_race_win_odds_for_prediction",
        lambda _race_id: ({}, None, []),
    )
    monkeypatch.setattr(
        prediction_service,
        "get_race_snapshot_odds_by_minute",
        lambda _race_id: {
            1: {60: 6.2, 30: 5.1},
            2: {60: 4.7, 30: 4.0},
        },
    )

    updated, computed_minutes_before, applied_minutes_before, observations = (
        prediction_service._apply_runtime_snapshot_odds(detail)
    )

    assert computed_minutes_before == 58
    assert applied_minutes_before == 60
    assert all(obs.source == "anomaly_snapshot" for obs in observations)
    assert updated.entries[0].odds == 6.2
    assert updated.entries[1].odds == 4.7


def test_apply_runtime_snapshot_odds_returns_none_when_start_time_invalid(monkeypatch) -> None:
    """発走時刻が不正かつ history も無い場合は odds_anomaly フォールバックで継続できること."""
    detail = _sample_no_odds_race_detail().model_copy(update={"start_time": "--:--"})
    monkeypatch.setattr(
        prediction_service,
        "get_race_pre_race_win_odds_for_prediction",
        lambda _race_id: ({}, None, []),
    )
    monkeypatch.setattr(
        prediction_service,
        "get_race_snapshot_odds_by_minute",
        lambda _race_id: {
            1: {60: 6.2},
            2: {60: 4.7},
        },
    )

    _updated, computed_minutes_before, applied_minutes_before, _observations = (
        prediction_service._apply_runtime_snapshot_odds(detail)
    )

    assert computed_minutes_before is None
    assert applied_minutes_before == 60


def test_apply_runtime_snapshot_odds_after_post_uses_history_not_computed(monkeypatch) -> None:
    """発走後予測でも applied は履歴の発走前分数を使い computed を流用しないこと."""
    detail = _sample_no_odds_race_detail().model_copy(update={"start_time": "15:40"})
    monkeypatch.setattr(prediction_service, "_compute_minutes_before_start", lambda _detail: -483)
    monkeypatch.setattr(
        prediction_service,
        "get_race_pre_race_win_odds_for_prediction",
        lambda _race_id: ({1: 6.2, 2: 4.7}, 30, []),
    )

    _updated, computed_minutes_before, applied_minutes_before, _observations = (
        prediction_service._apply_runtime_snapshot_odds(detail)
    )

    assert computed_minutes_before == -483
    assert applied_minutes_before == 30


def test_resolve_target_snapshot_minute_after_post_picks_nearest_pre_race() -> None:
    """発走後は odds_anomaly のうち発走に最も近い pre-race 分前を採用すること."""
    selected = prediction_service._resolve_target_snapshot_minute(
        computed_minutes_before=-483,
        odds_by_horse_and_minute={
            1: {30: 4.5, 60: 4.8, 120: 5.0},
            2: {30: 5.0, 60: 5.2, 120: 5.5},
        },
    )
    assert selected == 30


def test_resolve_target_snapshot_minute_prefers_more_coverage_on_tie() -> None:
    """距離同点時はカバレッジが高い分前を採用すること."""
    selected = prediction_service._resolve_target_snapshot_minute(
        computed_minutes_before=45,
        odds_by_horse_and_minute={
            1: {30: 4.5, 60: 4.8},
            2: {30: 5.0},
        },
    )
    assert selected == 30


def test_resolve_target_snapshot_minute_prefers_smaller_minute_on_full_tie() -> None:
    """距離・カバレッジ同点時は発走に近い分前を採用すること."""
    selected = prediction_service._resolve_target_snapshot_minute(
        computed_minutes_before=45,
        odds_by_horse_and_minute={
            1: {30: 4.5, 60: 4.8},
            2: {30: 5.0, 60: 5.2},
        },
    )
    assert selected == 30


def test_resolve_runtime_adjustments_uses_t30_profile(monkeypatch) -> None:
    """runtime補正プロファイルで t30 バケットを適用できること."""
    monkeypatch.setenv(
        "VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE",
        "\n".join(
            [
                "t30_max_minutes = 40",
                "t60_max_minutes = 70",
                "t30_odds_factor = 0.92",
                "t30_slippage_scale = 1.2",
                "t60_odds_factor = 0.97",
                "t60_slippage_scale = 1.1",
            ]
        ),
    )
    odds_factor, slippage_rate, minute_bucket = prediction_service._resolve_runtime_adjustments(
        applied_minutes_before=30,
        base_slippage_rate=0.03,
    )
    assert minute_bucket == "t30"
    assert odds_factor == 0.92
    assert slippage_rate == 0.036


def test_runtime_minute_correction_profile_loads_from_path(tmp_path, monkeypatch) -> None:
    """runtime補正プロファイルをファイルから読み込めること."""
    profile_path = tmp_path / "runtime_minute_profile.toml"
    profile_path.write_text(
        "\n".join(
            [
                "t30_max_minutes = 40",
                "t60_max_minutes = 80",
                "t60_odds_factor = 0.91",
                "t60_slippage_scale = 1.25",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH", str(profile_path))
    monkeypatch.setenv(
        "VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE",
        "t60_odds_factor = 0.99\nt60_slippage_scale = 1.01",
    )

    profile = prediction_service._runtime_minute_correction_profile()

    assert profile["t60_odds_factor"] == 0.91
    assert profile["t60_slippage_scale"] == 1.25


def test_build_ticket_candidates_applies_runtime_odds_factor() -> None:
    """runtimeオッズ係数が候補の期待値に反映されること."""
    params = PortfolioParams()
    runners = [(1, "A", 0.2, 10.0, 1.0)]
    base_candidates = prediction_service._build_ticket_candidates(
        race_id="202605010801",
        runners=runners,
        reason_suffix="test",
        params=params,
        runtime_odds_factor=1.0,
        runtime_slippage_rate=0.03,
    )
    scaled_candidates = prediction_service._build_ticket_candidates(
        race_id="202605010801",
        runners=runners,
        reason_suffix="test",
        params=params,
        runtime_odds_factor=0.8,
        runtime_slippage_rate=0.03,
    )
    base_win = next(ticket for ticket in base_candidates if ticket.bet_type == "win")
    scaled_win = next(ticket for ticket in scaled_candidates if ticket.bet_type == "win")
    assert scaled_win.expected_return_index < base_win.expected_return_index


def test_build_ticket_candidates_skips_sub_minimum_kelly_stake() -> None:
    """fractional_kelly で 100 円未満の購入額候補は除外され ValidationError にならないこと."""
    params = PortfolioParams(
        staking_mode="fractional_kelly",
        kelly_fraction=0.125,
        kelly_bankroll=100_000,
    )
    runners = [(1, "A", 0.02, 8.0, 5.0)]
    candidates = prediction_service._build_ticket_candidates(
        race_id="202605010803",
        runners=runners,
        reason_suffix="test",
        params=params,
    )
    assert candidates == []
    params_fixed = PortfolioParams(staking_mode="fixed", fixed_bet_amount=1500)
    fixed_candidates = prediction_service._build_ticket_candidates(
        race_id="202605010803",
        runners=runners,
        reason_suffix="test",
        params=params_fixed,
    )
    assert fixed_candidates
    assert all(ticket.recommended_bet_unit >= 100 for ticket in fixed_candidates)


def test_build_ticket_candidates_applies_runtime_odds_band_profile() -> None:
    """分前バケット+オッズ帯の係数が候補生成に反映されること."""
    params = PortfolioParams()
    runners = [(1, "A", 0.2, 20.0, 1.0)]
    base_profile = prediction_service._runtime_minute_correction_profile()
    band_profile = dict(base_profile)
    band_profile["t60_odds_factor"] = 1.0
    band_profile["t60_odds_factor_band_10_30"] = 0.5

    base_candidates = prediction_service._build_ticket_candidates(
        race_id="202605010802",
        runners=runners,
        reason_suffix="test",
        params=params,
        runtime_minute_bucket="t60",
        runtime_correction_profile=base_profile,
    )
    adjusted_candidates = prediction_service._build_ticket_candidates(
        race_id="202605010802",
        runners=runners,
        reason_suffix="test",
        params=params,
        runtime_minute_bucket="t60",
        runtime_correction_profile=band_profile,
    )
    base_win = next(ticket for ticket in base_candidates if ticket.bet_type == "win")
    adjusted_win = next(ticket for ticket in adjusted_candidates if ticket.bet_type == "win")
    assert adjusted_win.expected_return_index < base_win.expected_return_index


def test_predict_returns_no_bet_when_threshold_not_met(monkeypatch) -> None:
    """期待値しきい値未達時に見送り結果を返すこと."""
    monkeypatch.setattr(
        prediction_service,
        "_portfolio_params_cache",
        PortfolioParams(ev_threshold_win=99.0, ev_threshold_show=99.0, ev_threshold_wide=99.0),
    )
    monkeypatch.setattr(
        prediction_service,
        "_load_pipeline_predictions",
        lambda: None,
    )
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: _sample_no_bet_race_detail(),
    )
    client = TestClient(app)
    race_id = "202605010812"

    predict_res = client.post(
        f"/api/races/{race_id}/predict",
        json={"use_latest_data": True, "allow_fallback": True},
    )
    assert predict_res.status_code == 202
    job_id = str(predict_res.json()["job_id"])

    job_res = client.get(f"/api/jobs/{job_id}")
    assert job_res.status_code == 200
    job_body = job_res.json()
    assert job_body["status"] == "succeeded"
    assert job_body["result"]["decision"] == "NO_BET"
    assert job_body["result"]["bet_recommendation_stars"] == 0
    assert job_body["result"]["bet_recommendation_score"] == 0
    assert job_body["result"]["no_bet_reason_code"] == "EV_BELOW_THRESHOLD"
    assert job_body["result"]["no_bet_reason_label"] == "現時点では優位性が低いため"
    assert job_body["result"]["no_bet_next_action"] is None
    assert job_body["result"]["no_bet_reason_code_by_bet_type"] == {
        "win": "WIN_EV_BELOW_THRESHOLD",
        "show": "SHOW_EV_BELOW_THRESHOLD",
        "wide": "WIDE_EV_BELOW_THRESHOLD",
        "frame_quinella": "FRAME_QUINELLA_EV_BELOW_THRESHOLD",
        "quinella": "QUINELLA_EV_BELOW_THRESHOLD",
        "exacta": "EXACTA_EV_BELOW_THRESHOLD",
        "trio": "TRIO_EV_BELOW_THRESHOLD",
        "trifecta": "TRIFECTA_EV_BELOW_THRESHOLD",
    }
    assert job_body["result"]["no_bet_reason_label_by_bet_type"] == {
        "win": "優位性が低いため",
        "show": "優位性が低いため",
        "wide": "優位性が低いため",
        "frame_quinella": "優位性が低いため",
        "quinella": "優位性が低いため",
        "exacta": "優位性が低いため",
        "trio": "優位性が低いため",
        "trifecta": "優位性が低いため",
    }
    assert job_body["result"]["no_bet_next_action_by_bet_type"] is None
    assert job_body["result"]["no_bet_status_by_bet_type"] == {
        "win": "warn",
        "show": "warn",
        "wide": "warn",
        "frame_quinella": "warn",
        "quinella": "warn",
        "exacta": "warn",
        "trio": "warn",
        "trifecta": "warn",
    }
    assert job_body["result"]["no_bet_reason"] == "期待値しきい値未達のため見送り"
    assert job_body["result"]["tickets"] == []
    assert len(job_body["result"]["reference_tickets"]) >= 1
    budget_per_race = job_body["result"]["strategy_summary"]["budget_per_race"]
    assert budget_per_race == 2000
    ref_total = sum(t["recommended_bet_unit"] for t in job_body["result"]["reference_tickets"])
    assert ref_total <= budget_per_race
    assert job_body["result"]["strategy_summary"]["budget_per_day"] == 30000
    assert all(
        t["bet_type"] in {"win", "show", "wide", "frame_quinella", "quinella", "exacta", "trio", "trifecta"}
        for t in job_body["result"]["reference_tickets"]
    )


def test_predict_accepts_single_race_mode_and_reflects_summary(monkeypatch) -> None:
    """単体レース最適化モード指定を受け取り、サマリーへ反映すること."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: _sample_race_detail(),
    )
    client = TestClient(app)
    race_id = "202605010811"

    predict_res = client.post(
        f"/api/races/{race_id}/predict",
        json={
            "use_latest_data": True,
            "allow_fallback": True,
            "strategy_mode": "single_race_opt",
            "single_race_overrides": {
                "max_bet_per_race": 1800,
                "max_tickets_total": 3,
                "max_tickets_per_bet_type": 2,
                "min_expected_return_index": 1.01,
                "max_share_per_bet_type": 0.7,
                "min_total_expected_profit_jpy": 0,
            },
            "single_race_preset": "standard",
        },
    )
    assert predict_res.status_code == 202
    job_id = str(predict_res.json()["job_id"])

    job_res = client.get(f"/api/jobs/{job_id}")
    assert job_res.status_code == 200
    assert job_res.json()["result"]["single_race_preset"] == "standard"
    summary = job_res.json()["result"]["strategy_summary"]
    assert summary["strategy_mode"] == "single_race_opt"
    assert summary["objective_name"] == "single_race_ev_max"
    assert summary["budget_per_race"] == 1800
    applied = job_res.json()["result"]["single_race_applied_options"]
    assert applied is not None
    assert applied["max_bet_per_race"] == 1800
    assert applied["max_tickets_total"] == 3
    assert applied["max_tickets_per_bet_type"] == 2
    assert applied["min_expected_return_index"] == 1.01
    assert applied["max_share_per_bet_type"] == 0.7
    assert applied["min_total_expected_profit_jpy"] == 0


def test_build_prediction_payload_single_race_mode_applies_constraints(monkeypatch) -> None:
    """単体レース最適化モードでは単体制約に基づいて選抜されること."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    monkeypatch.setattr(
        prediction_service,
        "_portfolio_params_cache",
        PortfolioParams(
            max_bet_per_race=3000,
            single_race_max_bet_per_race=3000,
            single_race_max_tickets_total=2,
            single_race_max_tickets_per_bet_type=1,
            single_race_max_share_per_bet_type=0.6,
            single_race_min_expected_return_index=1.01,
            single_race_min_total_expected_profit_jpy=0,
            ev_threshold_win=0.0,
            ev_threshold_show=0.0,
            ev_threshold_wide=0.0,
        ),
    )
    detail = _sample_race_detail()
    candidates = [
        PredictionTicket(
            race_id=detail.race_id,
            horse_number=1,
            horse_name="A",
            bet_type="win",
            confidence=0.6,
            expected_return_index=1.20,
            recommended_bet_unit=1000,
        ),
        PredictionTicket(
            race_id=detail.race_id,
            horse_number=2,
            horse_name="B",
            bet_type="win",
            confidence=0.55,
            expected_return_index=1.15,
            recommended_bet_unit=1000,
        ),
        PredictionTicket(
            race_id=detail.race_id,
            horse_number=3,
            horse_name="C",
            bet_type="show",
            confidence=0.5,
            expected_return_index=1.10,
            recommended_bet_unit=1000,
        ),
    ]
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            candidates,
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 0.50, 2: 0.30, 3: 0.20},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([], None),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
        strategy_mode="single_race_opt",
    )
    assert payload.decision == "BET"
    assert len(payload.tickets) == 2
    assert sum(ticket.recommended_bet_unit for ticket in payload.tickets) <= 3000
    assert payload.strategy_summary.strategy_mode == "single_race_opt"
    assert payload.strategy_summary.objective_name == "single_race_ev_max"
    assert payload.strategy_summary.objective_score is not None
    assert payload.single_race_applied_options is not None
    assert payload.single_race_applied_options.max_bet_per_race == 3000
    assert payload.single_race_applied_options.max_tickets_total == 2
    assert payload.single_race_applied_options.max_tickets_per_bet_type == 1


def test_build_prediction_payload_single_race_mode_budget_is_independent_from_long_horizon_cap(
    monkeypatch,
) -> None:
    """単体モード予算が max_bet_per_race とは独立に適用されること."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    monkeypatch.setattr(
        prediction_service,
        "_portfolio_params_cache",
        PortfolioParams(
            max_bet_per_race=500,
            single_race_max_bet_per_race=3000,
            single_race_max_tickets_total=3,
            single_race_max_tickets_per_bet_type=3,
            single_race_max_share_per_bet_type=1.0,
            single_race_min_expected_return_index=1.01,
            ev_threshold_win=0.0,
            ev_threshold_show=0.0,
            ev_threshold_wide=0.0,
        ),
    )
    detail = _sample_race_detail()
    candidates = [
        PredictionTicket(
            race_id=detail.race_id,
            horse_number=1,
            horse_name="A",
            bet_type="win",
            confidence=0.6,
            expected_return_index=1.2,
            recommended_bet_unit=1000,
        ),
        PredictionTicket(
            race_id=detail.race_id,
            horse_number=2,
            horse_name="B",
            bet_type="show",
            confidence=0.58,
            expected_return_index=1.15,
            recommended_bet_unit=1000,
        ),
        PredictionTicket(
            race_id=detail.race_id,
            horse_number=3,
            horse_name="C",
            bet_type="wide",
            confidence=0.55,
            expected_return_index=1.1,
            recommended_bet_unit=1000,
        ),
    ]
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            candidates,
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 0.50, 2: 0.30, 3: 0.20},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([], None),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
        strategy_mode="single_race_opt",
    )
    assert payload.decision == "BET"
    total_recommended = sum(ticket.recommended_bet_unit for ticket in payload.tickets)
    assert total_recommended == 3000
    assert total_recommended > 500
    assert payload.strategy_summary.budget_per_race == 3000


def test_build_prediction_payload_single_race_mode_returns_no_bet_when_profit_too_low(monkeypatch) -> None:
    """単体レース最適化モードで期待利益下限を満たさない場合は見送りになること."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    patch_portfolio_params(
        monkeypatch,
        PortfolioParams(
            max_bet_per_race=3000,
            single_race_max_bet_per_race=3000,
            single_race_max_tickets_total=3,
            single_race_min_expected_return_index=1.01,
            single_race_min_total_expected_profit_jpy=500,
            ev_threshold_win=0.0,
            ev_threshold_show=0.0,
            ev_threshold_wide=0.0,
        ),
    )
    detail = _sample_race_detail()
    low_profit_candidates = [
        PredictionTicket(
            race_id=detail.race_id,
            horse_number=1,
            horse_name="A",
            bet_type="win",
            confidence=0.6,
            expected_return_index=1.02,
            recommended_bet_unit=100,
        ),
        PredictionTicket(
            race_id=detail.race_id,
            horse_number=2,
            horse_name="B",
            bet_type="show",
            confidence=0.55,
            expected_return_index=1.03,
            recommended_bet_unit=100,
        ),
    ]
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            low_profit_candidates,
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 0.60, 2: 0.40},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([], None),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
        strategy_mode="single_race_opt",
    )
    assert payload.decision == "NO_BET"
    assert payload.no_bet_reason_code == "SINGLE_RACE_PROFIT_GATE"
    assert payload.no_bet_reason_label == "期待利益が不足しているため"
    assert payload.no_bet_reason is not None
    assert "期待利益しきい値未達" in payload.no_bet_reason
    assert payload.no_bet_reason_code_by_bet_type is not None
    assert all(code == "SINGLE_RACE_PROFIT_GATE" for code in payload.no_bet_reason_code_by_bet_type.values())
    assert payload.no_bet_reason_label_by_bet_type is not None
    assert all(label == "期待利益が不足しているため" for label in payload.no_bet_reason_label_by_bet_type.values())
    assert payload.reference_tickets is not None
    assert len(payload.reference_tickets) >= 1
    assert payload.strategy_summary.strategy_mode == "single_race_opt"
    assert payload.strategy_summary.objective_name == "single_race_ev_max"


def test_predict_returns_no_bet_when_odds_unavailable_and_fallback_disabled(monkeypatch) -> None:
    """オッズ欠損かつフォールバック不可なら見送りになること."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: _sample_no_odds_race_detail(),
    )
    client = TestClient(app)
    race_id = "202605010813"

    predict_res = client.post(
        f"/api/races/{race_id}/predict",
        json={"use_latest_data": True, "allow_fallback": False},
    )
    assert predict_res.status_code == 202
    job_id = str(predict_res.json()["job_id"])

    job_res = client.get(f"/api/jobs/{job_id}")
    assert job_res.status_code == 200
    job_body = job_res.json()
    assert job_body["status"] == "succeeded"
    assert job_body["result"]["decision"] == "NO_BET"
    assert job_body["result"]["no_bet_reason_code"] == "ODDS_UNAVAILABLE"
    assert job_body["result"]["no_bet_reason_label"] == "オッズを取得できなかったため"
    assert job_body["result"]["no_bet_next_action"] == "最新データを取得してから再予測する"
    assert job_body["result"]["no_bet_reason_code_by_bet_type"] == {
        "win": "ODDS_UNAVAILABLE",
        "show": "ODDS_UNAVAILABLE",
        "wide": "ODDS_UNAVAILABLE",
        "frame_quinella": "ODDS_UNAVAILABLE",
        "quinella": "ODDS_UNAVAILABLE",
        "exacta": "ODDS_UNAVAILABLE",
        "trio": "ODDS_UNAVAILABLE",
        "trifecta": "ODDS_UNAVAILABLE",
    }
    assert job_body["result"]["no_bet_reason_label_by_bet_type"] == {
        "win": "オッズを取得できなかったため",
        "show": "オッズを取得できなかったため",
        "wide": "オッズを取得できなかったため",
        "frame_quinella": "オッズを取得できなかったため",
        "quinella": "オッズを取得できなかったため",
        "exacta": "オッズを取得できなかったため",
        "trio": "オッズを取得できなかったため",
        "trifecta": "オッズを取得できなかったため",
    }
    assert job_body["result"]["no_bet_next_action_by_bet_type"] == {
        "win": "最新データを取得してから再予測する",
        "show": "最新データを取得してから再予測する",
        "wide": "最新データを取得してから再予測する",
        "frame_quinella": "最新データを取得してから再予測する",
        "quinella": "最新データを取得してから再予測する",
        "exacta": "最新データを取得してから再予測する",
        "trio": "最新データを取得してから再予測する",
        "trifecta": "最新データを取得してから再予測する",
    }
    assert job_body["result"]["no_bet_status_by_bet_type"] == {
        "win": "stop",
        "show": "stop",
        "wide": "stop",
        "frame_quinella": "stop",
        "quinella": "stop",
        "exacta": "stop",
        "trio": "stop",
        "trifecta": "stop",
    }
    assert job_body["result"]["no_bet_reason"] == "オッズ情報が取得できないため見送り"
    assert job_body["result"]["tickets"] == []
    assert job_body["result"]["reference_tickets"] is None


def test_predict_returns_no_bet_when_entries_empty(monkeypatch) -> None:
    """出馬情報なしの場合に見送りになること."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: _sample_empty_entries_race_detail(),
    )
    client = TestClient(app)
    race_id = "202605010814"

    predict_res = client.post(
        f"/api/races/{race_id}/predict",
        json={"use_latest_data": True, "allow_fallback": True},
    )
    assert predict_res.status_code == 202
    job_id = str(predict_res.json()["job_id"])

    job_res = client.get(f"/api/jobs/{job_id}")
    assert job_res.status_code == 200
    job_body = job_res.json()
    assert job_body["status"] == "succeeded"
    assert job_body["result"]["decision"] == "NO_BET"
    assert job_body["result"]["no_bet_reason_code"] == "EMPTY_ENTRIES"
    assert job_body["result"]["no_bet_reason_label"] == "出馬情報がないため"
    assert job_body["result"]["no_bet_next_action"] == "出馬情報の更新後に再予測する"
    assert job_body["result"]["no_bet_reason_code_by_bet_type"] == {
        "win": "EMPTY_ENTRIES",
        "show": "EMPTY_ENTRIES",
        "wide": "EMPTY_ENTRIES",
        "frame_quinella": "EMPTY_ENTRIES",
        "quinella": "EMPTY_ENTRIES",
        "exacta": "EMPTY_ENTRIES",
        "trio": "EMPTY_ENTRIES",
        "trifecta": "EMPTY_ENTRIES",
    }
    assert job_body["result"]["no_bet_reason_label_by_bet_type"] == {
        "win": "出馬情報がないため",
        "show": "出馬情報がないため",
        "wide": "出馬情報がないため",
        "frame_quinella": "出馬情報がないため",
        "quinella": "出馬情報がないため",
        "exacta": "出馬情報がないため",
        "trio": "出馬情報がないため",
        "trifecta": "出馬情報がないため",
    }
    assert job_body["result"]["no_bet_next_action_by_bet_type"] == {
        "win": "出馬情報の更新後に再予測する",
        "show": "出馬情報の更新後に再予測する",
        "wide": "出馬情報の更新後に再予測する",
        "frame_quinella": "出馬情報の更新後に再予測する",
        "quinella": "出馬情報の更新後に再予測する",
        "exacta": "出馬情報の更新後に再予測する",
        "trio": "出馬情報の更新後に再予測する",
        "trifecta": "出馬情報の更新後に再予測する",
    }
    assert job_body["result"]["no_bet_status_by_bet_type"] == {
        "win": "stop",
        "show": "stop",
        "wide": "stop",
        "frame_quinella": "stop",
        "quinella": "stop",
        "exacta": "stop",
        "trio": "stop",
        "trifecta": "stop",
    }
    assert job_body["result"]["no_bet_reason"] == "出馬情報が存在しないため見送り"
    assert job_body["result"]["tickets"] == []
    assert job_body["result"]["reference_tickets"] is None


def test_prediction_endpoints_return_structured_not_found(monkeypatch) -> None:
    """対象がない場合に構造化エラーを返すこと."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: None,
    )
    client = TestClient(app)
    race_id = "not_found_race"

    refresh_res = client.post(f"/api/races/{race_id}/refresh", json={})
    assert refresh_res.status_code == 404
    refresh_error = refresh_res.json()["detail"]
    assert refresh_error["code"] == "RACE_NOT_FOUND"
    assert refresh_error["details"]["race_id"] == race_id

    predict_res = client.post(f"/api/races/{race_id}/predict", json={})
    assert predict_res.status_code == 404
    predict_error = predict_res.json()["detail"]
    assert predict_error["code"] == "RACE_NOT_FOUND"
    assert predict_error["details"]["race_id"] == race_id


def test_prediction_by_version_returns_not_found(monkeypatch) -> None:
    """存在しない予測バージョン指定時に 404 を返すこと."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: _sample_race_detail(),
    )
    client = TestClient(app)
    race_id = "202605010811"

    predict_res = client.post(
        f"/api/races/{race_id}/predict",
        json={"use_latest_data": True, "allow_fallback": True},
    )
    assert predict_res.status_code == 202

    not_found_res = client.get(f"/api/races/{race_id}/prediction/pred_not_exists")
    assert not_found_res.status_code == 404
    detail = not_found_res.json()["detail"]
    assert detail["code"] == "PREDICTION_NOT_FOUND"
    assert detail["details"]["race_id"] == race_id
    assert detail["details"]["prediction_version"] == "pred_not_exists"


def test_fetch_single_race_option_presets_endpoint() -> None:
    """P17 Stage 4: 旧 single_race_opt 専用 API は 410 Gone であること."""
    client = TestClient(app)
    response = client.get("/api/predictions/single-race-options")
    assert response.status_code == 410
    detail = response.json()["detail"]
    assert detail["code"] == "SINGLE_RACE_OPT_RETIRED"


def test_fetch_single_race_option_presets_can_use_env_profile(monkeypatch) -> None:
    """単体モードのプリセット係数を環境変数から上書きできること."""
    monkeypatch.setenv(
        "VANGUARD_SINGLE_RACE_PRESET_PROFILE",
        """
conservative_budget_scale = 0.5
aggressive_budget_scale = 2.0
conservative_min_profit_floor_jpy = 300
        """.strip(),
    )
    patch_portfolio_params(
        monkeypatch,
        PortfolioParams(
            max_bet_per_race=2000,
            single_race_max_bet_per_race=2000,
            single_race_max_tickets_total=5,
            single_race_max_tickets_per_bet_type=3,
            single_race_min_expected_return_index=1.04,
            single_race_max_share_per_bet_type=0.55,
            single_race_min_total_expected_profit_jpy=80,
        ),
    )
    body = prediction_service.get_single_race_option_presets().model_dump()
    assert body["conservative"]["max_bet_per_race"] == 1000
    assert body["aggressive"]["max_bet_per_race"] == 4500
    assert body["conservative"]["min_total_expected_profit_jpy"] == 300
    assert body["gamble"]["max_bet_per_race"] == 5000
    assert body["gamble"]["max_tickets_total"] == 20


def test_fetch_single_race_ui_overrides_returns_gone() -> None:
    """P17 Stage 4: 旧 single_race UI overrides GET は 410 Gone であること."""
    client = TestClient(app)
    response = client.get("/api/predictions/single-race-ui-overrides")
    assert response.status_code == 410
    assert response.json()["detail"]["code"] == "SINGLE_RACE_OPT_RETIRED"


def test_put_single_race_ui_overrides_returns_gone() -> None:
    """P17 Stage 4: 旧 single_race UI overrides PUT は 410 Gone であること."""
    client = TestClient(app)
    presets = prediction_service.get_single_race_option_presets().model_dump(mode="json")
    response = client.put("/api/predictions/single-race-ui-overrides", json=presets)
    assert response.status_code == 410
    assert response.json()["detail"]["code"] == "SINGLE_RACE_OPT_RETIRED"


def test_single_race_selector_mode_can_switch_to_milp(monkeypatch) -> None:
    """selector mode を milp に切り替えた場合に MILP 側結果を返すこと."""
    monkeypatch.setenv("VANGUARD_SINGLE_RACE_SELECTOR_MODE", "milp")
    params = PortfolioParams(
        single_race_max_bet_per_race=300,
        single_race_max_tickets_total=2,
        single_race_max_tickets_per_bet_type=2,
        single_race_max_share_per_bet_type=1.0,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
    )
    candidates = [
        PredictionTicket(
            race_id="r1",
            horse_number=1,
            horse_name="A",
            bet_type="win",
            confidence=0.6,
            expected_return_index=1.4,
            recommended_bet_unit=300,
        ),
        PredictionTicket(
            race_id="r1",
            horse_number=2,
            horse_name="B",
            bet_type="win",
            confidence=0.6,
            expected_return_index=1.7,
            recommended_bet_unit=100,
        ),
        PredictionTicket(
            race_id="r1",
            horse_number=3,
            horse_name="C",
            bet_type="win",
            confidence=0.6,
            expected_return_index=1.7,
            recommended_bet_unit=100,
        ),
    ]
    selected, objective_score, gate_reasons = prediction_service._select_tickets_by_strategy_mode(
        candidates=candidates,
        params=params,
        strategy_mode="single_race_opt",
    )
    assert len(selected) == 2
    assert objective_score == 140.0
    assert gate_reasons == ()


def test_predict_limited_release_disables_show_wide_outside_target(monkeypatch) -> None:
    """限定開放モードで対象外レースは単勝のみになること."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    monkeypatch.setenv("VANGUARD_LIMITED_RELEASE_MODE", "1")
    monkeypatch.setenv("VANGUARD_LIMITED_RELEASE_ALLOWED_RACE_IDS", "other_race_id")
    prediction_service._daily_budget_usage_jpy.clear()
    monkeypatch.setattr(
        prediction_service,
        "get_race_detail",
        lambda _race_id: _sample_race_detail(),
    )
    client = TestClient(app)
    race_id = "202605010811"

    predict_res = client.post(
        f"/api/races/{race_id}/predict",
        json={"use_latest_data": True, "allow_fallback": True},
    )
    assert predict_res.status_code == 202
    job_id = str(predict_res.json()["job_id"])
    job_res = client.get(f"/api/jobs/{job_id}")
    assert job_res.status_code == 200
    body = job_res.json()
    assert body["status"] == "succeeded"
    tickets = body["result"]["tickets"] or []
    references = body["result"]["reference_tickets"] or []
    all_tickets = [*tickets, *references]
    assert all(t["bet_type"] == "win" for t in all_tickets)


def test_grade_special_target_detected_from_grade_name() -> None:
    """重賞特例の対象判定がグレード名でも一致すること."""
    detail = _sample_race_detail()
    params = PortfolioParams(
        grade_special=GradeSpecialConfig(
            enabled=True,
            target_grade_cds=["A", "B", "C", "D"],
        )
    )
    assert prediction_service._is_grade_special_target_for_race(detail=detail, params=params) is True


def test_grade_special_bet_sizing_and_day_cap() -> None:
    """重賞特例の賭け額倍率・上限・日次枠が適用されること."""
    prediction_service._grade_special_daily_budget_usage_jpy.clear()
    params = PortfolioParams(
        max_bet_per_race=5000,
        max_bet_per_day=180_000,
        grade_special=GradeSpecialConfig(
            enabled=True,
            target_grade_cds=["A", "B", "C", "D"],
            bet_amount_multiplier=1.25,
            max_bet_per_ticket_grade=260,
            max_bet_per_race_grade=600,
            max_bet_per_day_grade=500,
            grade_budget_ratio_per_day=0.0,
        ),
    )
    tickets = [
        PredictionTicket(
            race_id="202605010811",
            horse_number=1,
            horse_name="A",
            bet_type="win",
            confidence=0.4,
            expected_return_index=1.2,
            recommended_bet_unit=200,
        ),
        PredictionTicket(
            race_id="202605010811",
            horse_number=2,
            horse_name="B",
            bet_type="show",
            confidence=0.3,
            expected_return_index=1.1,
            recommended_bet_unit=200,
        ),
        PredictionTicket(
            race_id="202605010811",
            horse_number=3,
            horse_name="C",
            bet_type="wide",
            confidence=0.2,
            expected_return_index=1.05,
            recommended_bet_unit=200,
        ),
    ]

    sized = prediction_service._apply_grade_special_bet_sizing(tickets=tickets, params=params)
    assert [ticket.recommended_bet_unit for ticket in sized] == [200, 200, 200]

    limited = prediction_service._apply_grade_special_day_budget_limit(
        race_date=date(2026, 5, 10),
        tickets=sized,
        params=params,
    )
    assert [ticket.recommended_bet_unit for ticket in limited] == [100, 100, 100]


def test_resolve_live_race_budget_cap_v2_uses_pro_max_bet_without_grade_special() -> None:
    """v2 では重賞特例 cap を使わず PRO 1 レース上限をそのまま budget_per_race とする。"""
    params = PortfolioParams(
        max_bet_per_race=8000,
        max_bet_per_day=180_000,
        grade_special=GradeSpecialConfig(
            enabled=True,
            target_grade_cds=["A"],
            max_bet_per_race_grade=1875,
        ),
    )
    cap = prediction_service._resolve_live_race_budget_cap(
        params=params,
        strategy_mode="long_horizon",
        grade_special_target=False,
        budget_override=None,
    )
    assert cap == 8000


def test_build_reference_tickets_respects_race_budget_cap() -> None:
    """参考候補の合計がレース上限を超えないこと."""
    candidates = [
        PredictionTicket(
            race_id="202605010811",
            horse_number=i,
            horse_name=f"H{i}",
            bet_type="win",
            confidence=0.5,
            expected_return_index=2.0 - i * 0.1,
            recommended_bet_unit=500,
        )
        for i in range(1, 7)
    ]
    assert sum(t.recommended_bet_unit for t in candidates) == 3000
    refs = prediction_service._build_reference_tickets(
        candidates=candidates,
        budget_per_race=2000,
        race_id="202605010811",
    )
    assert refs is not None
    assert sum(t.recommended_bet_unit for t in refs) <= 2000
    assert len(refs) == 4


def test_build_reference_tickets_scales_when_single_ticket_exceeds_budget() -> None:
    """1 点のみで上限超過のときは比例縮小で参考候補を返すこと."""
    candidates = [
        PredictionTicket(
            race_id="202605010811",
            horse_number=1,
            horse_name="A",
            bet_type="win",
            confidence=0.5,
            expected_return_index=1.5,
            recommended_bet_unit=3000,
        ),
    ]
    refs = prediction_service._build_reference_tickets(
        candidates=candidates,
        budget_per_race=2000,
        race_id="202605010811",
    )
    assert refs is not None
    assert len(refs) == 1
    assert refs[0].recommended_bet_unit <= 2000


def test_finalize_selected_tickets_budget_caps_after_grade_special_multiplier() -> None:
    """重賞倍率等で 2600 円になった推奨合計を 1 レース上限 1000 円以下に収めること."""
    tickets = [
        PredictionTicket(
            race_id="202605010811",
            horse_number=1,
            horse_name="A",
            bet_type="win",
            confidence=0.5,
            expected_return_index=1.2,
            recommended_bet_unit=1300,
        ),
        PredictionTicket(
            race_id="202605010811",
            horse_number=2,
            horse_name="B",
            bet_type="show",
            confidence=0.4,
            expected_return_index=1.1,
            recommended_bet_unit=1300,
        ),
    ]
    assert sum(t.recommended_bet_unit for t in tickets) == 2600
    finalized = prediction_service._finalize_selected_tickets_budget(
        tickets=tickets,
        budget_per_race=1000,
        race_id="202605010811",
    )
    assert sum(t.recommended_bet_unit for t in finalized) <= 1000
    assert finalized


def test_build_prediction_payload_prefers_realtime_candidates(monkeypatch) -> None:
    """UI予測は既定でリアルタイム候補を優先すること."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    detail = _sample_race_detail()
    realtime_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="リアルタイム",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    pipeline_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=2,
        horse_name="パイプライン",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            [realtime_ticket],
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 1.0},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([pipeline_ticket], Path("/tmp/predictions_meta.csv")),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
    )
    assert payload.strategy_summary.strategy_name == "portfolio_opt_realtime"
    assert payload.strategy_summary.source_path is None
    assert payload.fallback_used is False
    assert payload.tickets
    assert payload.tickets[0].horse_name == "リアルタイム"


def test_build_prediction_payload_falls_back_to_pipeline_when_realtime_missing(monkeypatch) -> None:
    """リアルタイム候補がない場合はパイプライン候補へフォールバックすること."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())
    detail = _sample_race_detail()
    pipeline_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=2,
        horse_name="パイプライン",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            None,
            RealtimeMlDiagnostics(
                attempted=True,
                success=False,
                failure_code="engine_unavailable",
                failure_message="モック: リアルタイム未使用",
            ),
            None,
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([pipeline_ticket], Path("/tmp/predictions_meta.csv")),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
    )
    assert payload.strategy_summary.strategy_name == "portfolio_opt_pipeline"
    assert payload.strategy_summary.source_path == "/tmp/predictions_meta.csv"
    assert payload.fallback_used is True
    assert payload.tickets
    assert payload.tickets[0].horse_name == "パイプライン"
    assert payload.realtime_ml_diagnostics.attempted is True
    assert payload.realtime_ml_diagnostics.success is False
    assert payload.realtime_ml_diagnostics.failure_code == "engine_unavailable"


def test_build_prediction_payload_v2_pro_skips_grade_special(monkeypatch) -> None:
    """v2 pro では重賞レースでも特例を適用せず PRO 予算のみとすること."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    monkeypatch.setattr(
        prediction_service,
        "_portfolio_params_cache",
        PortfolioParams(
            grade_special=GradeSpecialConfig(
                enabled=True,
                target_grade_cds=["A", "B", "C", "D"],
                bet_amount_multiplier=1.25,
            )
        ),
    )
    detail = _sample_race_detail()
    realtime_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="リアルタイム",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            [realtime_ticket],
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 1.0},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([], None),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
        session_mode="pro",
    )
    assert payload.strategy_summary.grade_special_target is False
    assert payload.strategy_summary.grade_special_applied is False
    assert payload.strategy_summary.grade_special_reason is None
    assert payload.tickets[0].recommended_bet_unit == 100


def test_v2_pro_race_tactic_uses_pro_max_bet_not_single_race_default(monkeypatch) -> None:
    """v2 戦術プリセットでは single_race デフォルト 3000 円ではなく PRO 有効予算を使うこと."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    patch_portfolio_params(
        monkeypatch,
        PortfolioParams(max_bet_per_race=1000, single_race_max_bet_per_race=3000),
    )
    detail = _sample_race_detail()
    realtime_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="リアルタイム",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            [realtime_ticket],
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 1.0},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([], None),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
        session_mode="pro",
        strategy_mode="single_race_opt",
        pro_race_tactic="standard",
    )
    assert payload.strategy_summary.budget_per_race == 1000
    assert payload.single_race_applied_options is not None
    assert payload.single_race_applied_options.max_bet_per_race == 1000


def test_v2_pro_race_tactic_conservative_scales_pro_budget(monkeypatch) -> None:
    """v2 戦術「保守」は PRO 有効予算を基準に縮小 cap を使うこと."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    patch_portfolio_params(
        monkeypatch,
        PortfolioParams(max_bet_per_race=1000, single_race_max_bet_per_race=3000),
    )
    detail = _sample_race_detail()
    realtime_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="リアルタイム",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            [realtime_ticket],
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 1.0},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([], None),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
        session_mode="pro",
        strategy_mode="single_race_opt",
        pro_race_tactic="conservative",
    )
    assert payload.strategy_summary.budget_per_race == 600
    assert payload.single_race_applied_options is not None
    assert payload.single_race_applied_options.max_bet_per_race == 600


def test_v2_pro_race_tactic_diversify_respects_pro_ceiling(monkeypatch) -> None:
    """v2 戦術「分散」は PRO 有効予算を超えないこと (legacy: カバー ON / v2: カバー OFF)."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_TACTIC_PROFILE_V2", raising=False)
    monkeypatch.setenv("VANGUARD_TACTIC_PROFILE_V2", "0")
    monkeypatch.setattr(
        prediction_service,
        "_portfolio_params_cache",
        PortfolioParams(max_bet_per_race=5000, single_race_max_bet_per_race=3000),
    )
    detail = _sample_race_detail()
    realtime_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="リアルタイム",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            [realtime_ticket],
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 1.0},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([], None),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
        session_mode="pro",
        strategy_mode="single_race_opt",
        pro_race_tactic="diversify",
    )
    assert payload.strategy_summary.budget_per_race == 5000
    assert payload.single_race_applied_options is not None
    assert payload.single_race_applied_options.cover_pass_enabled is True


def test_v2_pro_race_tactic_diversify_v2_profile_cover_off(monkeypatch) -> None:
    """TacticProfile v2 有効時は分散でカバー通過 OFF であること."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    monkeypatch.setenv("VANGUARD_TACTIC_PROFILE_V2", "1")
    monkeypatch.setattr(
        prediction_service,
        "_portfolio_params_cache",
        PortfolioParams(max_bet_per_race=5000, single_race_max_bet_per_race=3000),
    )
    detail = _sample_race_detail()
    realtime_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="リアルタイム",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            [realtime_ticket],
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 1.0},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([], None),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
        session_mode="pro",
        strategy_mode="single_race_opt",
        pro_race_tactic="diversify",
    )
    assert payload.strategy_summary.budget_per_race == 5000
    assert payload.single_race_applied_options is not None
    assert payload.single_race_applied_options.cover_pass_enabled is False
    assert payload.single_race_applied_options.max_tickets_total == 25


def test_get_pro_race_tactic_budget_caps_respects_pro_ceiling(monkeypatch) -> None:
    """戦術別 cap 一覧は PRO 有効予算を絶対天井とすること."""
    monkeypatch.setattr(
        prediction_service,
        "_portfolio_params_cache",
        PortfolioParams(max_bet_per_race=5000, single_race_max_bet_per_race=3000),
    )
    caps = prediction_service.get_pro_race_tactic_budget_caps()
    assert caps == {
        "standard": 5000,
        "conservative": 3000,
        "diversify": 5000,
        "aggressive": 5000,
        "gamble": 5000,
    }


def test_single_race_opt_skips_grade_special_bet_sizing(monkeypatch) -> None:
    """単体レース最適化では重賞特例の賭け額調整を行わないこと."""
    monkeypatch.delenv("VANGUARD_UI_PREDICTION_MODE", raising=False)
    monkeypatch.delenv("VANGUARD_LIMITED_RELEASE_MODE", raising=False)
    monkeypatch.setattr(
        prediction_service,
        "_portfolio_params_cache",
        PortfolioParams(
            grade_special=GradeSpecialConfig(
                enabled=True,
                target_grade_cds=["A", "B", "C", "D"],
                bet_amount_multiplier=1.25,
            )
        ),
    )
    detail = _sample_race_detail()
    realtime_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="リアルタイム",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            [realtime_ticket],
            RealtimeMlDiagnostics(attempted=True, success=True),
            {1: 1.0},
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([], None),
    )

    payload = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
        strategy_mode="single_race_opt",
    )
    assert payload.strategy_summary.grade_special_target is False
    assert payload.strategy_summary.grade_special_applied is False
    assert payload.strategy_summary.grade_special_reason is None
    assert payload.tickets
    assert payload.tickets[0].recommended_bet_unit != 125


def test_apply_liquidity_hard_cap_scales_ticket_amount() -> None:
    """流動性ハードキャップが推奨購入額を縮小できること."""
    params = PortfolioParams(
        liquidity_cap_enabled=True,
        liquidity_max_pool_share_per_ticket=0.01,
        liquidity_default_pool_size_by_bet_type={
            "win": 50_000,
            "show": 50_000,
            "wide": 50_000,
            "frame_quinella": 50_000,
            "quinella": 50_000,
            "exacta": 50_000,
            "trio": 50_000,
            "trifecta": 50_000,
        },
    )
    candidates = [
        PredictionTicket(
            race_id="202605010811",
            horse_number=1,
            horse_name="A",
            bet_type="win",
            confidence=0.6,
            expected_return_index=1.2,
            recommended_bet_unit=1000,
        )
    ]
    adjusted = prediction_service._apply_liquidity_hard_cap(candidates=candidates, params=params)
    assert len(adjusted) == 1
    assert adjusted[0].recommended_bet_unit == 500


def test_build_prediction_payload_stops_when_fallback_circuit_opens(monkeypatch) -> None:
    """fallback 連発時にサーキットブレーカーで自動停止すること."""
    monkeypatch.setenv("VANGUARD_FALLBACK_CIRCUIT_ENABLED", "1")
    monkeypatch.setenv("VANGUARD_FALLBACK_CIRCUIT_WINDOW", "3")
    monkeypatch.setenv("VANGUARD_FALLBACK_CIRCUIT_MAX_EVENTS", "2")
    monkeypatch.setenv("VANGUARD_FALLBACK_CIRCUIT_MAX_CONSECUTIVE", "2")
    monkeypatch.setattr(prediction_service, "_fallback_circuit_open", False)
    monkeypatch.setattr(prediction_service, "_fallback_consecutive_count", 0)
    prediction_service._fallback_events.clear()
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", PortfolioParams())

    detail = _sample_race_detail()
    pipeline_ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=2,
        horse_name="パイプライン",
        bet_type="win",
        confidence=0.6,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_realtime_candidates",
        lambda _d, params, **_kwargs: (
            None,
            RealtimeMlDiagnostics(
                attempted=True,
                success=False,
                failure_code="engine_unavailable",
                failure_message="モック",
            ),
            None,
        ),
    )
    monkeypatch.setattr(
        prediction_service,
        "_build_pipeline_candidates",
        lambda _d, params, **_kwargs: ([pipeline_ticket], Path("/tmp/predictions_meta.csv")),
    )

    first = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:00:00+00:00",
        allow_fallback=True,
    )
    assert first.decision == "BET"
    assert first.fallback_used is True

    second = prediction_service._build_prediction_payload(
        detail=detail,
        data_version="v1",
        snapshot_at="2026-03-31T12:01:00+00:00",
        allow_fallback=True,
    )
    assert second.decision == "NO_BET"
    assert second.bet_recommendation_stars == 0
    assert second.bet_recommendation_score == 0
    assert second.no_bet_reason_code == "FALLBACK_CIRCUIT_OPEN"
    assert second.no_bet_status_by_bet_type == {
        "win": "stop",
        "show": "stop",
        "wide": "stop",
        "frame_quinella": "stop",
        "quinella": "stop",
        "exacta": "stop",
        "trio": "stop",
        "trifecta": "stop",
    }


def test_compute_bet_recommendation_rating_nobet_empty_tickets() -> None:
    """見送りまたは空チケットではスコア・星ともに 0 であること."""
    out = prediction_service._compute_bet_recommendation_rating(
        race_id="unit_nobet",
        decision="NO_BET",
        tickets=[],
        fallback_used=False,
    )
    assert out.score == 0
    assert out.stars == 0


def test_compute_bet_recommendation_rating_fallback_reduces_one_star_band() -> None:
    """フォールバック時は raw を1段階下げ、スコアと星がそれに追随すること."""
    ticket = PredictionTicket(
        race_id="202605010811",
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=1.0,
        expected_return_index=1.12,
        recommended_bet_unit=100,
    )
    strong = prediction_service._compute_bet_recommendation_rating(
        race_id="unit_fb",
        decision="BET",
        tickets=[ticket],
        fallback_used=False,
        race_win_probs=None,
    )
    reduced = prediction_service._compute_bet_recommendation_rating(
        race_id="unit_fb",
        decision="BET",
        tickets=[ticket],
        fallback_used=True,
        race_win_probs=None,
    )
    assert strong.score == 83
    assert strong.stars == 5
    assert reduced.score == 58
    assert reduced.stars == 3


def test_p_any_exclusive_two_distinct_wins() -> None:
    """単勝のみ・馬番重複なしのとき P(1枚以上) が排他的和になること."""
    probs = {1: 0.3, 2: 0.3, 3: 0.4}
    t1 = PredictionTicket(
        race_id="r",
        horse_number=1,
        horse_name="a",
        bet_type="win",
        confidence=0.3,
        expected_return_index=1.0,
        recommended_bet_unit=100,
    )
    t2 = PredictionTicket(
        race_id="r",
        horse_number=2,
        horse_name="b",
        bet_type="win",
        confidence=0.3,
        expected_return_index=1.0,
        recommended_bet_unit=100,
    )
    p_exc = prediction_service._p_any_at_least_one_win_distinct_exclusive([t1, t2], probs)
    assert abs(p_exc - 0.6) < 1e-12
    p_indep = prediction_service._portfolio_p_at_least_one_hit_indep_approx([t1, t2])
    assert abs(p_indep - 0.51) < 1e-12


def test_ticket_is_hit_for_ranking_combo_bets() -> None:
    """着順ベクトルに対する券種別の的中判定が期待どおりであること."""
    rank = [2, 1, 3, 4]
    quin = PredictionTicket(
        race_id="r",
        horse_number=1,
        horse_name="a",
        horse_number_2=2,
        horse_name_2="b",
        bet_type="quinella",
        confidence=0.1,
        expected_return_index=1.0,
        recommended_bet_unit=100,
    )
    assert prediction_service._ticket_is_hit_for_ranking(quin, rank) is True
    ex = PredictionTicket(
        race_id="r",
        horse_number=2,
        horse_name="b",
        horse_number_2=1,
        horse_name_2="a",
        bet_type="exacta",
        confidence=0.1,
        expected_return_index=1.0,
        recommended_bet_unit=100,
    )
    assert prediction_service._ticket_is_hit_for_ranking(ex, rank) is True
    wide = PredictionTicket(
        race_id="r",
        horse_number=1,
        horse_name="a",
        horse_number_2=3,
        horse_name_2="c",
        bet_type="wide",
        confidence=0.1,
        expected_return_index=1.0,
        recommended_bet_unit=100,
    )
    assert prediction_service._ticket_is_hit_for_ranking(wide, rank) is True


def test_ticket_is_hit_for_ranking_frame_quinella_uses_bracket_map() -> None:
    """枠連は馬番着順と馬番→枠番対応から的中する。マップ無しでは偽であること。"""
    rank = [2, 1, 3, 4]
    horse_to_bracket = {1: 5, 2: 3, 3: 1, 4: 2}
    fq = PredictionTicket(
        race_id="r",
        horse_number=3,
        horse_name="枠3",
        horse_number_2=5,
        horse_name_2="枠5",
        bet_type="frame_quinella",
        confidence=0.1,
        expected_return_index=1.0,
        recommended_bet_unit=100,
    )
    assert prediction_service._ticket_is_hit_for_ranking(fq, rank) is False
    assert prediction_service._ticket_is_hit_for_ranking(fq, rank, horse_to_bracket=horse_to_bracket) is True
    fq_miss = fq.model_copy(update={"horse_number": 1, "horse_number_2": 2})
    assert prediction_service._ticket_is_hit_for_ranking(fq_miss, rank, horse_to_bracket=horse_to_bracket) is False


def test_race_win_probs_cover_tickets_skips_frame_quinella_numbers() -> None:
    """枠連の番号は枠番のため、勝率辞書の馬番キーとの一致を要求しないこと。"""
    probs = {1: 0.5, 2: 0.5}
    fq = PredictionTicket(
        race_id="r",
        horse_number=7,
        horse_name="枠7",
        horse_number_2=8,
        horse_name_2="枠8",
        bet_type="frame_quinella",
        confidence=0.1,
        expected_return_index=1.0,
        recommended_bet_unit=100,
    )
    assert prediction_service._race_win_probs_cover_tickets(probs, [fq]) is True


def test_compute_bet_recommendation_rating_frame_quinella_plackett_path() -> None:
    """枠連のみで勝率辞書と馬番→枠写像が揃うとき、Plackett-Luce 経路で正のスコアを返すこと."""
    fq = PredictionTicket(
        race_id="r_fq_pl",
        horse_number=3,
        horse_name="枠3",
        horse_number_2=5,
        horse_name_2="枠5",
        bet_type="frame_quinella",
        confidence=0.1,
        expected_return_index=1.15,
        recommended_bet_unit=100,
    )
    probs = {1: 0.25, 2: 0.25, 3: 0.25, 4: 0.25}
    horse_to_bracket = {1: 1, 2: 2, 3: 3, 4: 4}
    out = prediction_service._compute_bet_recommendation_rating(
        race_id="stable_fq_pl_test",
        decision="BET",
        tickets=[fq],
        fallback_used=False,
        race_win_probs=probs,
        horse_to_bracket=horse_to_bracket,
    )
    assert 1 <= out.score <= 100
    assert 1 <= out.stars <= 5


def test_portfolio_p_at_least_one_hit_independent_approx() -> None:
    """券間独立近似の P(少なくとも1枚的中)=1-Π(1-p) であること."""
    t1 = PredictionTicket(
        race_id="r",
        horse_number=1,
        horse_name="a",
        bet_type="win",
        confidence=0.5,
        expected_return_index=1.0,
        recommended_bet_unit=100,
    )
    t2 = PredictionTicket(
        race_id="r",
        horse_number=2,
        horse_name="b",
        bet_type="win",
        confidence=0.5,
        expected_return_index=1.0,
        recommended_bet_unit=100,
    )
    p_any = prediction_service._portfolio_p_at_least_one_hit_indep_approx([t1, t2])
    assert abs(p_any - 0.75) < 1e-12


def test_ticket_profit_mean_variance_two_point_distribution() -> None:
    """二点分布の損益の期待・分散が手計算と一致すること."""
    ticket = PredictionTicket(
        race_id="r",
        horse_number=3,
        horse_name="c",
        bet_type="win",
        confidence=0.5,
        expected_return_index=1.2,
        recommended_bet_unit=100,
    )
    mu, var = prediction_service._ticket_profit_mean_variance_jpy(ticket)
    assert abs(mu - 20.0) < 1e-9
    assert abs(var - 14400.0) < 1e-6
