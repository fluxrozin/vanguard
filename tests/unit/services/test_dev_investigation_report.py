"""dev_investigation_report の単体テスト."""

from __future__ import annotations

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.dev_inspection import (
    GateWaterfallItem,
    InferencePathStep,
    PredictionDataQualityDebug,
    PredictionModelHealthDebug,
    RaceDevInspectionResponse,
)
from vanguard.models.prediction import (
    EvaluatedTicketResult,
    EvaluationResultPlace,
    LatestPredictionResponse,
    PredictionEvaluationResponse,
    PredictionStrategySummary,
    PredictionTicket,
    RealtimeMlDiagnostics,
)
from vanguard.models.race import RaceEntry, RaceSummary
from vanguard.services.dev_investigation_report import (
    DayInvestigationRow,
    _format_ml_status,
    attach_investigation_artifacts,
    render_day_investigation_markdown,
    render_investigation_markdown,
)


def _minimal_inspection() -> RaceDevInspectionResponse:
    return RaceDevInspectionResponse(
        race_id="202601010101",
        data_quality=PredictionDataQualityDebug(
            feature_missing_rate=0.136,
            feature_columns_total=59,
            feature_columns_present=57,
            feature_columns_missing=["te_jockey_cd", "te_trainer_cd"],
            audit_status="ok",
        ),
        model_health=PredictionModelHealthDebug(
            models_dir="artifacts/models",
            ui_prediction_mode="realtime_first",
            stage1_model_available=True,
            meta_model_live_available=False,
            pipeline_predictions_available=False,
            pipeline_race_row_available=False,
            ranking_aux_enabled=False,
        ),
        gate_waterfall=[
            GateWaterfallItem(
                gate_id="FEATURE_MISSING_SKIP",
                label="特徴量が欠損しているため",
                status="fail",
                detail="特徴量が欠損しているため",
            ),
            GateWaterfallItem(
                gate_id="skip_if_feature_missing_rate_gt",
                label="特徴量欠損率",
                status="pass",
                detail="13.6% ≤ 21.1%",
            ),
        ],
        batch_sim_gates=[
            GateWaterfallItem(
                gate_id="min_race_ev",
                label="レース最大 EV",
                status="fail",
            ),
        ],
        inference_path=[
            InferencePathStep(
                step_id="realtime_ml",
                label="リアルタイム ML",
                status="ok",
            ),
        ],
    )


def _minimal_prediction() -> LatestPredictionResponse:
    return LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        no_bet_reason_code="FEATURE_MISSING_SKIP",
        no_bet_reason_label="特徴量が欠損しているため",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )


def test_render_investigation_markdown_includes_key_sections() -> None:
    """Markdown に推論経路・ゲート・チェックリストが含まれること."""
    inspection = _minimal_inspection()
    latest = _minimal_prediction()
    params = PortfolioParams()
    env: dict[str, object] = {"VANGUARD_UI_PREDICTION_MODE": "realtime_first"}
    bundle = {
        "generated_at": "2026-06-02T12:00:00+00:00",
        "race_id": inspection.race_id,
        "prediction": latest.model_dump(mode="json"),
    }
    md = render_investigation_markdown(
        race_id=inspection.race_id,
        inspection=inspection,
        latest=latest,
        params=params,
        env=env,
        bundle=bundle,
    )
    assert "# Vanguard 予測デバッグレポート" in md
    assert "## 推論経路" in md
    assert "ライブゲート" in md
    assert "バッチ sim プレビュー" in md
    assert "原因究明チェックリスト" in md
    assert "FEATURE_MISSING_SKIP" in md
    assert "13.6%" in md


def test_render_investigation_markdown_includes_recommended_tickets() -> None:
    """推奨馬券セクションに採用券・参考候補の表が含まれること."""
    latest = _minimal_prediction().model_copy(
        update={
            "decision": "BET",
            "tickets": [
                PredictionTicket(
                    race_id="202601010101",
                    horse_number=10,
                    horse_name="テスト10",
                    bet_type="win",
                    confidence=0.6,
                    expected_return_index=1.25,
                    recommended_bet_unit=500,
                    reason="win EV",
                ),
                PredictionTicket(
                    race_id="202601010101",
                    horse_number=3,
                    horse_name="テスト3",
                    horse_number_2=7,
                    horse_name_2="テスト7",
                    bet_type="quinella",
                    confidence=0.2,
                    expected_return_index=1.1,
                    recommended_bet_unit=300,
                    reason="quinella EV",
                ),
            ],
            "strategy_summary": PredictionStrategySummary(
                strategy_name="portfolio_opt_realtime",
                n_tickets=2,
                total_recommended_bet=800,
                budget_per_race=5000,
                budget_per_day=180000,
                caution_message="",
            ),
            "entry_marks": {10: "honmei", 7: "taikou"},
        }
    )
    md = render_investigation_markdown(
        race_id="202601010101",
        inspection=_minimal_inspection(),
        latest=latest,
        params=PortfolioParams(),
        env={},
        bundle={"generated_at": "2026-06-02T12:00:00+00:00", "prediction": latest.model_dump(mode="json")},
    )
    assert "## 推奨馬券" in md
    assert "### 採用券 (BET)" in md
    assert "| 単勝 | 10番 テスト10 |" in md
    assert "| 馬連 |" in md
    assert "### 印 (entry_marks)" in md

    no_bet = latest.model_copy(
        update={
            "decision": "NO_BET",
            "tickets": [],
            "reference_tickets": [
                PredictionTicket(
                    race_id="202601010101",
                    horse_number=10,
                    horse_name="テスト10",
                    bet_type="win",
                    confidence=0.6,
                    expected_return_index=1.05,
                    recommended_bet_unit=200,
                    reason="ref win",
                ),
            ],
            "strategy_summary": PredictionStrategySummary(
                strategy_name="portfolio_opt_realtime",
                n_tickets=0,
                total_recommended_bet=0,
                budget_per_race=5000,
                budget_per_day=180000,
                caution_message="",
            ),
        }
    )
    md_no_bet = render_investigation_markdown(
        race_id="202601010101",
        inspection=_minimal_inspection(),
        latest=no_bet,
        params=PortfolioParams(),
        env={},
        bundle={"generated_at": "2026-06-02T12:00:00+00:00", "prediction": no_bet.model_dump(mode="json")},
    )
    assert "### 参考候補 (分析・画面表示用)" in md_no_bet
    assert "見送りのため採用券はない" in md_no_bet


def _sample_race_summary() -> RaceSummary:
    return RaceSummary(
        race_id="202601010101",
        race_name="テストステークス",
        race_number=1,
        course_cd="05",
        course_name="東京",
        start_time="15:40",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        grade="G3",
        starter_count=16,
        result_confirmed=True,
    )


def _sample_entries() -> list[RaceEntry]:
    return [
        RaceEntry(
            bracket_number=7,
            horse_number=10,
            horse_name="テスト10",
            sex="牡",
            age=4,
            jockey_name="騎手A",
            trainer_name="調教師A",
            impost_weight=57.0,
            odds=3.2,
            popularity=2,
            finish_position=1,
        ),
        RaceEntry(
            bracket_number=3,
            horse_number=5,
            horse_name="テスト5",
            sex="牝",
            age=3,
            jockey_name="騎手B",
            trainer_name="調教師B",
            impost_weight=55.0,
            odds=8.5,
            popularity=5,
            finish_position=3,
        ),
    ]


def test_render_day_investigation_markdown_is_compact() -> None:
    """日次レポートはサマリー表を含み、レースごとの JSON ダンプを省略すること."""
    inspection = _minimal_inspection()
    latest = _minimal_prediction()
    params = PortfolioParams()
    env: dict[str, object] = {"VANGUARD_UI_PREDICTION_MODE": "realtime_first"}
    rows: list[DayInvestigationRow] = [
        (inspection.race_id, _sample_race_summary(), _sample_entries(), latest, inspection, None),
    ]
    md = render_day_investigation_markdown(
        race_date="2026-01-01",
        rows=rows,
        params=params,
        env=env,
        model_health=inspection.model_health,
    )
    assert "# Vanguard 日次デバッグレポート" in md
    assert "## レースサマリー一覧" in md
    assert "## レース詳細" in md
    assert "`202601010101`" in md
    assert "## 予測レスポンス (JSON)" not in md
    assert "## 調査用 JSON バンドル (完全)" not in md
    assert "原因究明チェックリスト" in md
    assert "## レースサマリー" in md
    assert "## 出馬表" in md
    assert "週次ガードレール" in md
    assert "2人気" in md


def test_render_day_investigation_markdown_includes_evaluation() -> None:
    """BET レースの評価結果がサマリー表と詳細節に含まれること."""
    inspection = _minimal_inspection()
    latest = _minimal_prediction().model_copy(
        update={
            "decision": "BET",
            "tickets": [
                PredictionTicket(
                    race_id="202601010101",
                    horse_number=10,
                    horse_name="テスト10",
                    bet_type="win",
                    confidence=0.6,
                    expected_return_index=1.25,
                    recommended_bet_unit=500,
                    reason="win EV",
                ),
            ],
        }
    )
    evaluation = PredictionEvaluationResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        total_stake_jpy=500,
        total_return_jpy=1200,
        total_profit_jpy=700,
        recovery_rate=2.4,
        result_places=[
            EvaluationResultPlace(
                finish_position=1,
                horse_number=10,
                horse_name="テスト10",
            ),
        ],
        tickets=[
            EvaluatedTicketResult(
                ticket_index=0,
                bet_type="win",
                horse_number=10,
                recommended_bet_unit=500,
                is_hit=True,
                payout_amount_per_100=240,
                payout_popularity=2,
                return_jpy=1200,
                profit_jpy=700,
            ),
        ],
    )
    rows: list[DayInvestigationRow] = [
        (
            inspection.race_id,
            _sample_race_summary(),
            _sample_entries(),
            latest,
            inspection,
            evaluation,
        ),
    ]
    md = render_day_investigation_markdown(
        race_date="2026-01-01",
        rows=rows,
        params=PortfolioParams(),
        env={},
        model_health=inspection.model_health,
    )
    assert "| 評価 |" in md
    assert "的中 (+700)" in md
    assert "## 評価結果" in md
    assert "**判定**: 的中" in md
    assert "回収率**: 240.0%" in md
    assert "| 人気 |" in md
    assert "2人気" in md
    assert "1着 10番 テスト10 (2人気)" in md


def test_attach_investigation_artifacts_sets_markdown() -> None:
    """attach が investigation_markdown を非空で付与すること."""
    inspection = _minimal_inspection()
    enriched = attach_investigation_artifacts(
        inspection=inspection,
        latest=_minimal_prediction(),
        params=PortfolioParams(),
        env={},
    )
    assert enriched.investigation_markdown.strip()
    assert enriched.investigation_bundle.get("race_id") == "202601010101"
    assert enriched.investigation_bundle.get("gate_waterfall")


def test_format_ml_status_halt_empty_ticket_artifact() -> None:
    """購入停止+古い diagnostics は推論OK(購入停止) と表示すること."""
    latest = _minimal_prediction().model_copy(
        update={
            "realtime_ml_diagnostics": RealtimeMlDiagnostics(
                attempted=True,
                success=False,
                failure_code="empty_ticket_candidates",
            ),
        }
    )
    params = PortfolioParams(staking_mode="halt", guardrail_multiplier=0.0)
    assert _format_ml_status(latest, params=params) == "推論OK(購入停止)"


def test_format_ml_status_empty_ticket_without_halt() -> None:
    """候補0かつ推論成功は推論OK(候補0) と表示すること."""
    latest = _minimal_prediction().model_copy(
        update={
            "realtime_ml_diagnostics": RealtimeMlDiagnostics(
                attempted=True,
                success=False,
                failure_code="empty_ticket_candidates",
            ),
        }
    )
    assert _format_ml_status(latest, params=PortfolioParams()) == "推論OK(候補0)"
