"""Dev 監査・予測を Cursor 向け単一 Markdown に集約する."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.dev_inspection import (
    BetRecommendationDecomposition,
    GateWaterfallItem,
    InferencePathStep,
    PredictionDataQualityDebug,
    PredictionModelHealthDebug,
    RaceDevInspectionResponse,
    SourceDivergenceDebug,
)
from vanguard.models.prediction import BetType, LatestPredictionResponse, PredictionTicket

_BET_TYPE_LABELS: dict[BetType, str] = {
    "win": "単勝",
    "show": "複勝",
    "wide": "ワイド",
    "frame_quinella": "枠連",
    "quinella": "馬連",
    "exacta": "馬単",
    "trio": "三連複",
    "trifecta": "三連単",
}


def _pct(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.1f}%"


def _json_block(payload: object) -> str:
    text = json.dumps(payload, ensure_ascii=False, indent=2, default=str)
    return f"```json\n{text}\n```\n"


def _gate_table(items: list[GateWaterfallItem], *, title: str) -> str:
    if not items:
        return f"### {title}\n\n(なし)\n\n"
    lines = [
        f"### {title}",
        "",
        "| 状態 | ゲート | 詳細 |",
        "| --- | --- | --- |",
    ]
    status_ja = {
        "pass": "通過",
        "fail": "不通過",
        "skip": "スキップ",
        "not_evaluated": "未評価",
    }
    for item in items:
        status = status_ja.get(item.status, item.status)
        detail = (item.detail or "").replace("|", "\\|")
        lines.append(f"| {status} | {item.label} (`{item.gate_id}`) | {detail} |")
    lines.append("")
    return "\n".join(lines)


def _inference_path_section(steps: list[InferencePathStep]) -> str:
    if not steps:
        return "## 推論経路\n\n(なし)\n\n"
    lines = ["## 推論経路", ""]
    for step in steps:
        detail = f" — {step.detail}" if step.detail else ""
        lines.append(f"- **{step.label}** (`{step.step_id}`): `{step.status}`{detail}")
    lines.append("")
    return "\n".join(lines)


def _data_quality_section(dq: PredictionDataQualityDebug) -> str:
    missing = ", ".join(dq.feature_columns_missing[:20]) or "—"
    if len(dq.feature_columns_missing) > 20:
        missing += " …"
    return "\n".join(
        [
            "## データ品質監査",
            "",
            f"- **監査ステータス**: `{dq.audit_status}`" + (f" — {dq.audit_message}" if dq.audit_message else ""),
            f"- **特徴量欠損率**: {_pct(dq.feature_missing_rate)}",
            f"- **特徴量列 (存在/全体)**: {dq.feature_columns_present} / {dq.feature_columns_total}",
            f"- **欠損列**: {missing}",
            f"- **entry_stats 結合率**: {_pct(dq.optional_join_entry_stats_rate)}",
            f"- **前走結合率**: {_pct(dq.optional_join_previous_races_rate)}",
            f"- **談話結合率**: {_pct(dq.optional_join_discourse_rate)}",
            "",
        ]
    )


def _model_health_section(mh: PredictionModelHealthDebug) -> str:
    return "\n".join(
        [
            "## モデル・パイプライン健全性",
            "",
            f"- **models_dir**: `{mh.models_dir}`",
            f"- **UI 予測モード**: `{mh.ui_prediction_mode}`",
            f"- **stage1 モデル**: {'あり' if mh.stage1_model_available else 'なし'}",
            f"- **meta ライブ**: {'あり' if mh.meta_model_live_available else 'なし'}",
            f"- **pipeline CSV**: {'あり' if mh.pipeline_predictions_available else 'なし'}"
            + (f" (`{mh.pipeline_predictions_path}`)" if mh.pipeline_predictions_path else ""),
            f"- **当該レース pipeline 行**: {'あり' if mh.pipeline_race_row_available else 'なし'}",
            f"- **ranking 補助**: {'有効' if mh.ranking_aux_enabled else '無効'}",
            "",
        ]
    )


def _source_divergence_section(sd: SourceDivergenceDebug | None) -> str:
    if sd is None:
        return "## ソース乖離 (pipeline vs realtime)\n\n(未評価)\n\n"
    return "\n".join(
        [
            "## ソース乖離 (pipeline vs realtime)",
            "",
            f"- **pipeline 利用可**: {sd.pipeline_available}",
            f"- **realtime 試行/成功**: {sd.realtime_attempted} / {sd.realtime_success}",
            f"- **1位馬一致**: {sd.top_horse_match}",
            f"- **pipeline 1位 / realtime 1位**: {sd.pipeline_top_horse} / {sd.realtime_top_horse}",
            f"- **L1 勝率 (realtime)**: {sd.l1_win_prob}",
            "",
            "### pipeline 勝率 (馬番 → 確率)",
            "",
            _json_block(sd.pipeline_win_probs),
            "### realtime 勝率 (馬番 → 確率)",
            "",
            _json_block(sd.realtime_win_probs),
        ]
    )


def _format_ticket_selection(ticket: PredictionTicket) -> str:
    """券種に応じた組み合わせ表示 (画面の formatTicketSelection に準拠)."""
    n1 = f"{ticket.horse_number}番 {ticket.horse_name}".strip()
    bt = ticket.bet_type
    n2 = ticket.horse_number_2
    n3 = ticket.horse_number_3
    name2 = (ticket.horse_name_2 or "").strip()
    name3 = (ticket.horse_name_3 or "").strip()

    if bt in ("trio", "trifecta") and n2 is not None and n3 is not None:
        sep = " → " if bt == "trifecta" else " - "
        parts = [n1, f"{n2}番 {name2}".strip(), f"{n3}番 {name3}".strip()]
        return sep.join(parts)

    if bt in ("wide", "quinella", "frame_quinella") and n2 is not None:
        a_num, a_name = ticket.horse_number, ticket.horse_name
        b_label = f"{n2}番 {name2}".strip() if bt != "frame_quinella" else f"{n2}枠 {name2}".strip()
        if a_num <= n2:
            return f"{a_num}番 {a_name} - {b_label}"
        return f"{n2}番 {name2} - {a_num}番 {a_name}".strip()

    if bt == "exacta" and n2 is not None:
        return f"{n1} → {n2}番 {name2}".strip()

    return n1


def _tickets_markdown_table(tickets: list[PredictionTicket]) -> str:
    if not tickets:
        return "(なし)\n\n"
    lines = [
        "| # | 券種 | 組み合わせ | ERI | 推奨額(円) |",
        "| --- | --- | --- | --- | --- |",
    ]
    for idx, ticket in enumerate(tickets, start=1):
        selection = _format_ticket_selection(ticket).replace("|", "\\|")
        bet_label = _BET_TYPE_LABELS.get(ticket.bet_type, ticket.bet_type)
        eri = f"{ticket.expected_return_index:.3f}"
        lines.append(f"| {idx} | {bet_label} | {selection} | {eri} | {ticket.recommended_bet_unit:,} |")
    lines.append("")
    return "\n".join(lines)


def _recommended_tickets_section(latest: LatestPredictionResponse | None) -> str:
    if latest is None:
        return "## 推奨馬券\n\n**予測なし**\n\n"

    tickets = list(latest.tickets)
    reference = list(latest.reference_tickets or [])
    total_stake = sum(t.recommended_bet_unit for t in tickets)
    ref_stake = sum(t.recommended_bet_unit for t in reference)

    lines = [
        "## 推奨馬券",
        "",
        f"- **decision**: `{latest.decision}`",
        f"- **採用券 点数 / 合計**: {len(tickets)} 点 / {total_stake:,} 円",
        f"- **参考候補 点数 / 合計**: {len(reference)} 点 / {ref_stake:,} 円",
        "",
    ]

    if latest.decision == "BET":
        lines.extend(["### 採用券 (BET)", "", _tickets_markdown_table(tickets)])
        if reference:
            lines.extend(
                [
                    "### 参考候補 (併記)",
                    "",
                    "採用に至らなかった候補がある場合の参考一覧である。",
                    "",
                    _tickets_markdown_table(reference),
                ]
            )
    else:
        lines.extend(
            [
                "### 採用券",
                "",
                "見送りのため採用券はない。",
                "",
                "### 参考候補 (分析・画面表示用)",
                "",
                _tickets_markdown_table(reference),
            ]
        )

    if latest.entry_marks:
        marks = ", ".join(f"{hn}={mark}" for hn, mark in sorted(latest.entry_marks.items()))
        lines.extend(["### 印 (entry_marks)", "", marks, ""])

    return "\n".join(lines)


def _bet_rating_section(bd: BetRecommendationDecomposition | None) -> str:
    if bd is None:
        return "## 購入推奨スコア分解\n\n(なし)\n\n"
    return "\n".join(
        [
            "## 購入推奨スコア分解",
            "",
            f"- ev_total_jpy: {bd.ev_total_jpy}",
            f"- std_total_jpy: {bd.std_total_jpy}",
            f"- p_any_hit: {bd.p_any_hit}",
            f"- total_stake_jpy: {bd.total_stake_jpy}",
            f"- composite_0_1: {bd.composite_0_1}",
            f"- score / stars: {bd.score} / {bd.stars}",
            f"- fallback_penalty: {bd.fallback_penalty_applied}",
            f"- plackett_luce: {bd.plackett_luce_used}",
            "",
        ]
    )


def _prediction_summary(latest: LatestPredictionResponse | None) -> str:
    if latest is None:
        return "## 予測サマリー\n\n**直近予測なし**\n\n"
    diag = latest.realtime_ml_diagnostics
    summary = latest.strategy_summary
    lines = [
        "## 予測サマリー",
        "",
        f"- **decision**: `{latest.decision}`",
        f"- **no_bet_reason_code**: `{latest.no_bet_reason_code}`",
        f"- **no_bet_reason_label**: {latest.no_bet_reason_label or '—'}",
        f"- **no_bet_reason (詳細)**: {latest.no_bet_reason or '—'}",
        f"- **prediction_version**: `{latest.prediction_version}`",
        f"- **generated_at**: {latest.generated_at}",
        f"- **data_version**: {latest.data_version}",
        f"- **snapshot_at**: {latest.snapshot_at}",
        f"- **fallback_used**: {latest.fallback_used}",
        f"- **prediction_source**: `{latest.prediction_source}`",
        f"- **pro_race_tactic**: `{latest.pro_race_tactic}`",
        f"- **computed/applied minutes_before**: {latest.computed_minutes_before} / {latest.applied_minutes_before}",
        f"- **prediction_confidence**: {latest.prediction_confidence_score} ({latest.prediction_confidence_stars} 星)",
        f"- **bet_recommendation**: {latest.bet_recommendation_score} ({latest.bet_recommendation_stars} 星)",
        "",
        "### リアルタイム ML",
        "",
        f"- attempted: {diag.attempted}",
        f"- success: {diag.success}",
        f"- failure_code: `{diag.failure_code}`",
        f"- failure_message: {diag.failure_message or '—'}",
        "",
        "### 戦略サマリー",
        "",
        f"- strategy_name: `{summary.strategy_name}`",
        f"- strategy_mode: `{summary.strategy_mode}`",
        f"- objective_name: `{summary.objective_name}`",
        f"- n_tickets / total_bet: {summary.n_tickets} / {summary.total_recommended_bet}",
        f"- source_path: `{summary.source_path}`",
        f"- grade_special_target: {summary.grade_special_target}",
        "",
    ]
    return "\n".join(lines)


def _portfolio_params_section(params: PortfolioParams) -> str:
    nb = params.no_bet
    snapshot = {
        "skip_if_feature_missing_rate_gt": nb.skip_if_feature_missing_rate_gt,
        "min_confidence_gap": nb.min_confidence_gap,
        "min_race_ev": nb.min_race_ev,
        "skip_if_odds_drop_gt": nb.skip_if_odds_drop_gt,
        "skip_if_volatility_gt": nb.skip_if_volatility_gt,
        "decision_score_threshold": params.decision_score_threshold,
        "staking_mode": params.staking_mode,
        "max_bet_per_race": params.max_bet_per_race,
        "max_bet_per_day": params.max_bet_per_day,
    }
    return "\n".join(
        [
            "## ポートフォリオ戦略パラメータ (本番 TOML)",
            "",
            _json_block(snapshot),
        ]
    )


def build_full_investigation_bundle(
    *,
    race_id: str,
    inspection: RaceDevInspectionResponse,
    latest: LatestPredictionResponse | None,
    params: PortfolioParams,
    env: dict[str, object],
) -> dict[str, object]:
    """調査用 JSON バンドル (画面・API 全フィールドを含む)."""
    prediction_payload: dict[str, object] | None = None
    dev_debug: dict[str, object] | None = None
    if latest is not None:
        prediction_payload = latest.model_dump(mode="json")
        if latest.dev_debug is not None:
            dev_debug = latest.dev_debug.model_dump(mode="json")

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "race_id": race_id,
        "env": env,
        "portfolio_params": {
            "skip_if_feature_missing_rate_gt": params.no_bet.skip_if_feature_missing_rate_gt,
            "min_confidence_gap": params.no_bet.min_confidence_gap,
            "min_race_ev": params.no_bet.min_race_ev,
        },
        "data_quality": inspection.data_quality.model_dump(mode="json"),
        "model_health": inspection.model_health.model_dump(mode="json"),
        "gate_waterfall": [g.model_dump(mode="json") for g in inspection.gate_waterfall],
        "batch_sim_gates": [g.model_dump(mode="json") for g in inspection.batch_sim_gates],
        "inference_path": [s.model_dump(mode="json") for s in inspection.inference_path],
        "bet_rating_decomposition": (
            inspection.bet_rating_decomposition.model_dump(mode="json") if inspection.bet_rating_decomposition else None
        ),
        "source_divergence": (
            inspection.source_divergence.model_dump(mode="json") if inspection.source_divergence else None
        ),
        "prediction": prediction_payload,
        "dev_debug": dev_debug,
    }


def render_investigation_markdown(
    *,
    race_id: str,
    inspection: RaceDevInspectionResponse,
    latest: LatestPredictionResponse | None,
    params: PortfolioParams,
    env: dict[str, object],
    bundle: dict[str, object],
) -> str:
    """Cursor 向けデバッグ Markdown を生成する."""
    generated = bundle.get("generated_at", datetime.now(tz=UTC).isoformat())
    parts: list[str] = [
        "# Vanguard 予測デバッグレポート",
        "",
        "このファイルは開発者モードの **予測結果** と **Dev 監査** を単一化したものである。"
        "推論経路・ゲート・データ品質・予測ペイロードを含み、見送り理由の原因究明に用いる。",
        "",
        "## メタ情報",
        "",
        f"- **race_id**: `{race_id}`",
        f"- **レポート生成時刻 (UTC)**: {generated}",
        "- **env**:",
        "",
        _json_block(env),
        "",
        _prediction_summary(latest),
        "",
        _recommended_tickets_section(latest),
        "",
        _inference_path_section(inspection.inference_path),
        _gate_table(inspection.gate_waterfall, title="ライブゲート"),
        _gate_table(inspection.batch_sim_gates, title="バッチ sim プレビュー"),
        _data_quality_section(inspection.data_quality),
        _model_health_section(inspection.model_health),
        _source_divergence_section(inspection.source_divergence),
        _bet_rating_section(inspection.bet_rating_decomposition),
        _portfolio_params_section(params),
        "## 原因究明チェックリスト",
        "",
        "1. **推論経路**: ML 成功か、pipeline / fallback か",
        "2. **ライブゲート先頭行**: 保存された `no_bet_reason_code` (再判定ではない)",
        "3. **特徴量欠損率ゲート**: 欠損率と `skip_if_feature_missing_rate_gt` の比較",
        "4. **バッチ sim のレース最大 EV**: 参考券が渡っているか (空だと常に不通過表示になりうる)",
        "5. **推論キャッシュ**: 古い `feature_missing_rate` が残っていないか (再予測で更新される)",
        "",
        "## 予測レスポンス (JSON)",
        "",
        _json_block(bundle.get("prediction")),
        "",
        "## dev_debug (JSON)",
        "",
        _json_block(bundle.get("dev_debug")),
        "",
        "## 調査用 JSON バンドル (完全)",
        "",
        _json_block(bundle),
        "",
    ]
    return "\n".join(parts)


def attach_investigation_artifacts(
    *,
    inspection: RaceDevInspectionResponse,
    latest: LatestPredictionResponse | None,
    params: PortfolioParams,
    env: dict[str, object],
) -> RaceDevInspectionResponse:
    """investigation_bundle と investigation_markdown を付与する."""
    bundle = build_full_investigation_bundle(
        race_id=inspection.race_id,
        inspection=inspection,
        latest=latest,
        params=params,
        env=env,
    )
    markdown = render_investigation_markdown(
        race_id=inspection.race_id,
        inspection=inspection,
        latest=latest,
        params=params,
        env=env,
        bundle=bundle,
    )
    return inspection.model_copy(
        update={
            "investigation_bundle": bundle,
            "investigation_markdown": markdown,
        }
    )
