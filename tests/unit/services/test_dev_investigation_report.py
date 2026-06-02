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
    LatestPredictionResponse,
    PredictionStrategySummary,
    PredictionTicket,
    RealtimeMlDiagnostics,
)
from vanguard.services.dev_investigation_report import (
    attach_investigation_artifacts,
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
