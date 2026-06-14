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
from vanguard.models.prediction import (
    BetType,
    EntryMarkKind,
    EvaluatedTicketResult,
    LatestPredictionResponse,
    PredictionEvaluationResponse,
    PredictionTicket,
)
from vanguard.models.race import RaceEntry, RaceSummary

type DayInvestigationRow = tuple[
    str,
    RaceSummary | None,
    list[RaceEntry],
    LatestPredictionResponse | None,
    RaceDevInspectionResponse,
    PredictionEvaluationResponse | None,
]

_ENTRY_MARK_LABELS: dict[EntryMarkKind, str] = {
    "honmei": "◎",
    "aite": "○",
    "sankou": "△",
}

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
        f"- inference_success: {diag.inference_success}",
        f"- ticket_candidates_built: {diag.ticket_candidates_built}",
        f"- success (後方互換): {diag.success}",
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
    from vanguard.analysis.guardrail_multiplier import (
        build_live_guardrail_snapshot,
        build_weekly_guardrail_monitoring_snapshot,
        is_live_weekly_guardrail_enabled,
    )

    nb = params.no_bet
    snapshot = {
        "skip_if_feature_missing_rate_gt": nb.skip_if_feature_missing_rate_gt,
        "min_confidence_gap": nb.min_confidence_gap,
        "min_race_ev": nb.min_race_ev,
        "skip_if_odds_drop_gt": nb.skip_if_odds_drop_gt,
        "skip_if_volatility_gt": nb.skip_if_volatility_gt,
        "decision_score_threshold": params.decision_score_threshold,
        "staking_mode": params.staking_mode,
        "guardrail_multiplier": params.guardrail_multiplier,
        "max_bet_per_race": params.max_bet_per_race,
        "max_bet_per_day": params.max_bet_per_day,
        "live_weekly_guardrail_enabled": is_live_weekly_guardrail_enabled(),
    }
    lines = [
        "## ポートフォリオ戦略パラメータ (本番 TOML + runtime override)",
        "",
        _json_block(snapshot),
        "",
    ]
    if is_live_weekly_guardrail_enabled():
        guardrail = build_live_guardrail_snapshot(params=params)
        lines.extend(
            [
                "## 週次ガードレール状態 (本番予測に適用中)",
                "",
                _json_block(guardrail),
                "",
                "購入停止中 (`staking_mode=halt`) のとき、ML 推論は成功していても候補チケットは 0 件になる。"
                "見送り理由が `EV_BELOW_THRESHOLD` だけでは halt 主因を見落としうる。",
                "",
            ]
        )
    else:
        monitoring = build_weekly_guardrail_monitoring_snapshot()
        lines.extend(
            [
                "## 週次ガードレール監視 (本番予測には未適用)",
                "",
                _json_block(monitoring),
                "",
                "`VANGUARD_LIVE_GUARDRAIL_ENABLED=0` のため、週次の停止・縮小信号はダッシュボード監視のみ。"
                "本番予測の賭け金には反映されない。",
                "",
            ]
        )
    return "\n".join(lines)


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


def _format_popularity(popularity: int | None) -> str:
    if popularity is None or popularity <= 0:
        return "—"
    return f"{popularity}人気"


def _format_odds(odds: float | None) -> str:
    if odds is None or odds <= 0:
        return "—"
    return f"{odds:.1f}"


def _entries_by_horse(entries: list[RaceEntry]) -> dict[int, RaceEntry]:
    return {entry.horse_number: entry for entry in entries}


def _race_list_label(race: RaceSummary | None, race_id: str) -> str:
    if race is None:
        return "—"
    name = race.race_name.replace("|", "\\|")
    return f"{race.race_number}R {name}"


def _race_summary_section(race: RaceSummary | None, race_id: str) -> str:
    if race is None:
        return "## レースサマリー\n\n(取得不可)\n\n"
    grade = f" · **{race.grade}**" if race.grade.strip() else ""
    return "\n".join(
        [
            "## レースサマリー",
            "",
            f"- **レース**: {race.race_number}R {race.race_name}{grade}",
            f"- **競馬場**: {race.course_name} (`{race.course_cd}`)",
            f"- **発走**: {race.start_time} · **コース**: {race.track_type} {race.distance}m",
            f"- **馬場 / 天気**: {race.track_condition} / {race.weather}",
            f"- **頭数**: {race.starter_count} · **結果確定**: {'はい' if race.result_confirmed else 'いいえ'}",
            "",
        ]
    )


def _entries_summary_table(
    entries: list[RaceEntry],
    *,
    entry_marks: dict[int, EntryMarkKind] | None = None,
) -> str:
    if not entries:
        return "## 出馬表\n\n(なし)\n\n"
    lines = [
        "## 出馬表",
        "",
        "| 馬番 | 枠 | 馬名 | 人気 | 単勝 | 着順 | 印 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for entry in sorted(entries, key=lambda row: row.horse_number):
        horse_name = entry.horse_name.replace("|", "\\|")
        finish = str(entry.finish_position) if entry.finish_position is not None else "—"
        mark = "—"
        if entry_marks and entry.horse_number in entry_marks:
            mark = _ENTRY_MARK_LABELS.get(entry_marks[entry.horse_number], "—")
        lines.append(
            f"| {entry.horse_number} | {entry.bracket_number} | {horse_name} | "
            f"{_format_popularity(entry.popularity)} | {_format_odds(entry.odds)} | {finish} | {mark} |"
        )
    lines.append("")
    return "\n".join(lines)


def _evaluation_outcome_label(evaluation: PredictionEvaluationResponse | None) -> str:
    if evaluation is None or not evaluation.tickets:
        return "—"
    return "的中" if any(ticket.is_hit for ticket in evaluation.tickets) else "外れ"


def _evaluation_summary_cell(
    latest: LatestPredictionResponse | None,
    evaluation: PredictionEvaluationResponse | None,
) -> str:
    if latest is None:
        return "—"
    if latest.decision != "BET":
        return "—"
    if evaluation is None:
        return "未評価"
    outcome = _evaluation_outcome_label(evaluation)
    profit = f"{evaluation.total_profit_jpy:+,}"
    return f"{outcome} ({profit})"


def _evaluation_tickets_table(
    tickets: list[EvaluatedTicketResult],
    *,
    by_horse: dict[int, RaceEntry] | None = None,
) -> str:
    if not tickets:
        return "(なし)\n\n"
    lines = [
        "| # | 券種 | 馬番 | 人気 | 的中 | 損益(円) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for ticket in tickets:
        bet_label = _BET_TYPE_LABELS.get(ticket.bet_type, ticket.bet_type)
        horses = str(ticket.horse_number)
        if ticket.horse_number_2 is not None:
            horses += f"-{ticket.horse_number_2}"
        if ticket.horse_number_3 is not None:
            horses += f"-{ticket.horse_number_3}"
        entry = by_horse.get(ticket.horse_number) if by_horse else None
        popularity = _format_popularity(entry.popularity if entry else ticket.payout_popularity)
        hit = "的中" if ticket.is_hit else "外れ"
        lines.append(
            f"| {ticket.ticket_index + 1} | {bet_label} | {horses} | {popularity} | {hit} | {ticket.profit_jpy:+,} |"
        )
    lines.append("")
    return "\n".join(lines)


def _compact_evaluation_section(
    evaluation: PredictionEvaluationResponse | None,
    latest: LatestPredictionResponse | None,
    entries: list[RaceEntry] | None = None,
) -> str:
    if latest is None or latest.decision != "BET":
        return ""
    if evaluation is None:
        return "## 評価結果\n\n(払戻未確定または未保存)\n\n"
    by_horse = _entries_by_horse(entries or [])
    outcome = _evaluation_outcome_label(evaluation)
    lines = [
        "## 評価結果",
        "",
        f"- **判定**: {outcome}",
        f"- **投資 / 払戻 / 損益**: {evaluation.total_stake_jpy:,} / {evaluation.total_return_jpy:,} / "
        f"{evaluation.total_profit_jpy:+,} 円",
        f"- **回収率**: {evaluation.recovery_rate * 100:.1f}%",
    ]
    if evaluation.result_places:
        place_parts: list[str] = []
        for place in evaluation.result_places:
            entry = by_horse.get(place.horse_number)
            pop = _format_popularity(entry.popularity if entry else None)
            place_parts.append(f"{place.finish_position}着 {place.horse_number}番 {place.horse_name} ({pop})".strip())
        lines.append(f"- **確定着順**: {', '.join(place_parts)}")
    lines.extend(["", _evaluation_tickets_table(evaluation.tickets, by_horse=by_horse)])
    return "\n".join(lines)


def _format_ml_status(latest: LatestPredictionResponse, *, params: PortfolioParams | None = None) -> str:
    from vanguard.models.prediction import (
        is_realtime_ml_inference_failure,
        is_realtime_ml_inference_success,
        is_realtime_ml_ticket_candidates_built,
    )

    diag = latest.realtime_ml_diagnostics
    if not diag.attempted:
        return "未試行"
    if is_realtime_ml_inference_failure(diag):
        return diag.failure_code or "推論NG"
    if is_realtime_ml_ticket_candidates_built(diag):
        if params is not None and params.staking_mode == "halt":
            return "推論OK(購入停止)"
        return "推論OK"
    if is_realtime_ml_inference_success(diag):
        if params is not None and params.staking_mode == "halt":
            return "推論OK(購入停止)"
        return "推論OK(候補0)"
    return diag.failure_code or "推論NG"


def _compact_prediction_line(latest: LatestPredictionResponse | None, *, params: PortfolioParams | None = None) -> str:
    if latest is None:
        return "**予測なし**"
    ml = _format_ml_status(latest, params=params)
    guardrail_note = ""
    if params is not None and params.staking_mode == "halt":
        guardrail_note = " · **購入停止中**"
    elif params is not None and params.guardrail_multiplier < 1.0:
        guardrail_note = f" · 購入縮小({params.guardrail_multiplier:.0%})"
    reason_code = latest.no_bet_reason_code or "—"
    reason_label = latest.no_bet_reason_label or "—"
    if params is not None and params.staking_mode == "halt" and reason_code == "EV_BELOW_THRESHOLD":
        reason_code = "STAKING_HALT"
        reason_label = "週次の安全装置により購入停止中のため"
    return (
        f"`{latest.decision}` · {reason_code} · "
        f"{reason_label} · ML={ml}{guardrail_note} · "
        f"fallback={latest.fallback_used} · source=`{latest.prediction_source}` · "
        f"v=`{latest.prediction_version}`"
    )


def _compact_source_divergence_section(sd: SourceDivergenceDebug | None) -> str:
    if sd is None:
        return "- **ソース乖離**: 未評価\n"
    return (
        f"- **ソース乖離**: pipeline={sd.pipeline_available}, "
        f"realtime={sd.realtime_attempted}/{sd.realtime_success}, "
        f"1位一致={sd.top_horse_match}, "
        f"pipeline/realtime 1位={sd.pipeline_top_horse}/{sd.realtime_top_horse}, "
        f"L1={sd.l1_win_prob}\n"
    )


def _compact_bet_rating_line(bd: BetRecommendationDecomposition | None) -> str:
    if bd is None:
        return "- **購入推奨スコア**: (なし)\n"
    return (
        f"- **購入推奨スコア**: {bd.score} 星({bd.stars}) · "
        f"ev={bd.ev_total_jpy} · stake={bd.total_stake_jpy} · "
        f"p_hit={bd.p_any_hit}\n"
    )


def _day_prediction_source_section(rows: list[DayInvestigationRow]) -> str:
    """発走前 auto 予測と確定後手動再予測の区別を日次レポート先頭に明示する."""
    auto_count = 0
    manual_count = 0
    none_count = 0
    for _race_id, _race, _entries, latest, _inspection, _evaluation in rows:
        if latest is None:
            none_count += 1
            continue
        if latest.prediction_source == "auto":
            auto_count += 1
        else:
            manual_count += 1

    lines = [
        "## 予測ソースと本番検証の注意",
        "",
        f"- **自動予測 (source=auto)**: {auto_count} 件 — 発走前ウィンドウで保存されたスナップショット",
        f"- **手動再予測 (source=manual)**: {manual_count} 件 — UI から押下した時点のオッズ・区分で再評価",
        f"- **予測なし**: {none_count} 件",
        "",
        "**本番相当の検証**は、次開催日の **発走前自動予測** (または発走前の手動予測) のみ有効である。",
        "確定後の手動再予測は **デバッグ・修正確認用** とし、採用券の有無や損益を本番成績と混同しないこと。",
        "古い `source=auto` が残ると見送り理由が修正前のまま表示されうる。"
        " **発走前に再予測するか、手動で上書き**すること。",
        "",
    ]
    return "\n".join(lines)


def _day_summary_table(rows: list[DayInvestigationRow], *, params: PortfolioParams) -> str:
    lines = [
        "## レースサマリー一覧",
        "",
        "| race_id | レース | decision | no_bet_reason | source | 欠損率 | ML | ガードレール | 採用券 | 評価 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    guardrail_header = (
        "停止"
        if params.staking_mode == "halt"
        else (f"縮小{params.guardrail_multiplier:.0%}" if params.guardrail_multiplier < 1.0 else "通常")
    )
    for race_id, race, _entries, latest, inspection, evaluation in rows:
        dq = inspection.data_quality
        missing = _pct(dq.feature_missing_rate)
        eval_cell = _evaluation_summary_cell(latest, evaluation)
        race_label = _race_list_label(race, race_id)
        if latest is None:
            lines.append(
                f"| `{race_id}` | {race_label} | — | — | — | {missing} | — | {guardrail_header} | — | {eval_cell} |"
            )
            continue
        ml = _format_ml_status(latest, params=params)
        reason_code = latest.no_bet_reason_code or "—"
        if params.staking_mode == "halt" and reason_code == "EV_BELOW_THRESHOLD":
            reason_code = "STAKING_HALT"
        n_tickets = len(latest.tickets)
        source = latest.prediction_source or "—"
        lines.append(
            f"| `{race_id}` | {race_label} | `{latest.decision}` | `{reason_code}` | "
            f"`{source}` | {missing} | {ml} | {guardrail_header} | {n_tickets} | {eval_cell} |"
        )
    lines.append("")
    return "\n".join(lines)


def render_compact_race_section(
    *,
    race_id: str,
    race: RaceSummary | None = None,
    entries: list[RaceEntry] | None = None,
    inspection: RaceDevInspectionResponse,
    latest: LatestPredictionResponse | None,
    evaluation: PredictionEvaluationResponse | None = None,
    params: PortfolioParams | None = None,
) -> str:
    """日次レポート用のコンパクトなレース節 (JSON ダンプ・共通メタは省略)."""
    entry_rows = list(entries or [])
    parts: list[str] = [
        f"### `{race_id}`",
        "",
        _race_summary_section(race, race_id),
        _entries_summary_table(entry_rows, entry_marks=latest.entry_marks if latest else None),
        _compact_prediction_line(latest, params=params),
        "",
        _compact_evaluation_section(evaluation, latest, entry_rows),
        _inference_path_section(inspection.inference_path),
        _gate_table(inspection.gate_waterfall, title="ライブゲート"),
        _gate_table(inspection.batch_sim_gates, title="バッチ sim プレビュー"),
        _data_quality_section(inspection.data_quality),
        _compact_source_divergence_section(inspection.source_divergence),
        _compact_bet_rating_line(inspection.bet_rating_decomposition),
        _recommended_tickets_section(latest),
    ]
    return "\n".join(parts)


def render_day_investigation_markdown(
    *,
    race_date: str,
    rows: list[DayInvestigationRow],
    params: PortfolioParams,
    env: dict[str, object],
    model_health: PredictionModelHealthDebug | None,
) -> str:
    """指定日の全レースを1つのコンパクト Markdown にまとめる."""
    generated = datetime.now(tz=UTC).isoformat()
    parts: list[str] = [
        "# Vanguard 日次デバッグレポート",
        "",
        f"開催日 **{race_date}** の全レース ({len(rows)} 件) を1ファイルにまとめたものである。"
        "共通設定は先頭に1回だけ記載し、レースごとの JSON ダンプは省略している。",
        "",
        "## 共通メタ情報",
        "",
        f"- **race_date**: `{race_date}`",
        f"- **レース数**: {len(rows)}",
        f"- **レポート生成時刻 (UTC)**: {generated}",
        "- **env**:",
        "",
        _json_block(env),
        "",
    ]
    if model_health is not None:
        parts.append(_model_health_section(model_health))
    parts.extend(
        [
            _portfolio_params_section(params),
            "## 原因究明チェックリスト",
            "",
            "0. **週次ガードレール**: `staking_mode` / `guardrail_multiplier` / `auto_halt_status`"
            " — halt 時は EV 以前に候補 0",
            "1. **推論経路**: ML 成功か、pipeline / fallback か",
            "2. **予測ソース**: `source=auto` は発走前、`manual` は押下時点 — 確定後再予測は本番検証にならない",
            "3. **ライブゲート先頭行**: 保存された `no_bet_reason_code` (再判定ではない)",
            "4. **特徴量欠損率ゲート**: 欠損率と `skip_if_feature_missing_rate_gt` の比較"
            " (新馬戦は `RACE_TYPE_SKIP` を優先)",
            "5. **バッチ sim のレース最大 EV**: 参考券が渡っているか (halt 時は購入停止行のみ)",
            "6. **推論キャッシュ**: 古い `feature_missing_rate` が残っていないか (再予測で更新される)",
            "",
            _day_prediction_source_section(rows),
            _day_summary_table(rows, params=params),
            "## レース詳細",
            "",
        ]
    )
    for race_id, race, entries, latest, inspection, evaluation in rows:
        parts.append(
            render_compact_race_section(
                race_id=race_id,
                race=race,
                entries=entries,
                inspection=inspection,
                latest=latest,
                evaluation=evaluation,
                params=params,
            )
        )
        parts.append("")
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
