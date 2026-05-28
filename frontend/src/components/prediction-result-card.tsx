import { Star } from "lucide-react";
import { PatInstructionPanel } from "@/components/pat-instruction-panel";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { getStrategyNameLabel } from "@/constants/prediction-source-labels";
import { getBetTypeLabel } from "@/lib/bet-types";
import {
  buildTicketKey,
  formatDataVersionTimestamp,
  formatJstTimestamp,
  formatMinutesBeforeStartWithJst,
  formatTicketSelection,
  formatTicketSelectionCompact,
  formatYen,
  getNoBetStatusClass,
  getNoBetStatusLabel,
  type NoBetStatus,
} from "@/lib/format-utils";
import { buildPatInstructionLines } from "@/lib/pat-instruction-lines";
import type {
  LatestPredictionResponse,
  PredictionEvaluationResponse,
  RaceDetail,
  SingleRaceOptionPreset,
} from "@/lib/types";

type ExtendedStrategySummary = LatestPredictionResponse["strategy_summary"] & {
  strategy_mode?: "long_horizon" | "single_race_opt";
  objective_name?: string;
  objective_score?: number | null;
  budget_per_race?: number;
  budget_per_day?: number;
  grade_special_applied?: boolean;
  grade_special_reason?: string | null;
};

const GRADE_SPECIAL_REASON_LABELS: Record<string, string> = {
  grade_special_bet_sizing: "重賞特例の賭け額調整を適用",
  grade_special_day_budget_scaled: "重賞特例の日次枠で賭け額を調整",
  grade_special_day_budget_exhausted: "重賞特例の日次枠上限に到達",
  grade_special_bet_sizing_scaled_to_zero: "重賞特例調整後に購入候補が0件",
};
const OBJECTIVE_NAME_LABELS: Record<string, string> = {
  long_horizon_survivability: "長期生存性重視",
  single_race_ev_max: "単体レース期待利益最大化",
};

function BetRecommendationStars({
  score,
  stars,
  decision,
}: {
  score: number;
  stars: number;
  decision: LatestPredictionResponse["decision"];
}) {
  const filled =
    decision === "BET" ? Math.max(0, Math.min(5, Math.round(stars))) : 0;
  const displayScore =
    decision === "BET" ? Math.max(0, Math.min(100, Math.round(score))) : 0;
  const label =
    decision === "BET"
      ? `BET推奨総合 ${displayScore} 点満点中、星 ${filled} / 5（期待利益・MLまたはオッズ由来の勝率で着順シミュレーションした的中確率とばらつきから算出）`
      : "BET推奨なし（見送り）";
  return (
    <div
      className="flex flex-wrap items-center gap-2"
      role="img"
      aria-label={label}
    >
      <span className="text-muted-foreground text-xs font-medium whitespace-nowrap">
        BET推奨度数
      </span>
      <div className="flex items-center gap-0.5">
        {Array.from({ length: 5 }, (_, i) => (
          <Star
            key={i}
            className={cn(
              "h-4 w-4 shrink-0",
              i < filled
                ? "fill-amber-400 text-amber-500"
                : "text-muted-foreground/35",
            )}
            aria-hidden
          />
        ))}
      </div>
      {decision === "BET" ? (
        <span className="text-foreground text-sm font-bold tabular-nums">
          ({displayScore}/100)
        </span>
      ) : null}
    </div>
  );
}

type PredictionTicketRow = LatestPredictionResponse["tickets"][number];

/** 期待回収の超過分（円相当）= (期待値指数 - 1) × 推奨投資額（単体レース最適化の期待利益定義と同じ）。 */
function ticketExpectedExcessJpy(ticket: PredictionTicketRow): number {
  return (ticket.expected_return_index - 1) * ticket.recommended_bet_unit;
}

/** 詳細行用: 投資額を踏まえた期待超過が大きい順。同値時は期待値指数→信頼度→券キー。 */
function sortTicketsByRecoveryExpectation(
  tickets: PredictionTicketRow[],
): PredictionTicketRow[] {
  return [...tickets].sort((a, b) => {
    const excessDiff = ticketExpectedExcessJpy(b) - ticketExpectedExcessJpy(a);
    if (excessDiff !== 0) return excessDiff;
    const eriDiff = b.expected_return_index - a.expected_return_index;
    if (eriDiff !== 0) return eriDiff;
    const confDiff = b.confidence - a.confidence;
    if (confDiff !== 0) return confDiff;
    return buildTicketKey(a).localeCompare(buildTicketKey(b));
  });
}

function formatEvaluationResultPlaceSegment(
  place: NonNullable<PredictionEvaluationResponse["result_places"]>[number],
  race: RaceDetail | null | undefined,
): string {
  const popularity = race?.entries.find(
    (e) => e.horse_number === place.horse_number,
  )?.popularity;
  const popSuffix =
    typeof popularity === "number" &&
    Number.isFinite(popularity) &&
    popularity > 0
      ? ` (${popularity}人気)`
      : "";
  return `${place.finish_position}着 ${place.horse_number}${popSuffix}`;
}

function PredictionEvaluationPanel({
  prediction,
  evaluation,
  evaluating,
  evaluationError,
  race,
}: {
  prediction: LatestPredictionResponse;
  evaluation: PredictionEvaluationResponse | null;
  evaluating: boolean;
  evaluationError: string | null;
  race?: RaceDetail | null;
}) {
  if (prediction.decision !== "BET") {
    return null;
  }
  if (!evaluating && evaluation == null && evaluationError == null) {
    return null;
  }
  return (
    <div className="rounded-md border border-slate-300 bg-slate-50/90 p-3 dark:border-slate-600 dark:bg-slate-900/40">
      <p className="mb-2 text-sm font-semibold">
        評価結果（確定払戻との突合せ）
      </p>
      {evaluating ? (
        <p className="text-muted-foreground text-xs">算出中である…</p>
      ) : null}
      {evaluationError ? (
        <p className="text-destructive text-sm">{evaluationError}</p>
      ) : null}
      {evaluation != null && !evaluating ? (
        <>
          <div className="mb-3 flex flex-wrap gap-x-4 gap-y-1 text-xs">
            <span>
              投資計{" "}
              <span className="font-numeric font-semibold tabular-nums">
                {formatYen(evaluation.total_stake_jpy)}
              </span>
            </span>
            <span>
              損益{" "}
              <span
                className={cn(
                  "font-numeric font-semibold tabular-nums",
                  evaluation.total_profit_jpy >= 0
                    ? "text-emerald-700 dark:text-emerald-400"
                    : "text-rose-700 dark:text-rose-400",
                )}
              >
                {evaluation.total_profit_jpy >= 0 ? "+" : ""}
                {formatYen(evaluation.total_profit_jpy)}
              </span>
            </span>
            <span>
              回収率{" "}
              <span className="font-numeric font-semibold tabular-nums">
                {(evaluation.recovery_rate * 100).toFixed(1)}%
              </span>
            </span>
          </div>
          {(evaluation.result_places ?? []).length > 0 ? (
            <p className="text-muted-foreground mb-2 text-xs leading-relaxed">
              <span className="text-foreground font-medium">着順</span>{" "}
              {(evaluation.result_places ?? [])
                .map((p) => formatEvaluationResultPlaceSegment(p, race))
                .join(" ― ")}
            </p>
          ) : null}
          {evaluation.tickets.some((t) => t.is_hit) ? (
            <>
              <div className="font-numeric space-y-2">
                {[...evaluation.tickets]
                  .filter((row) => row.is_hit)
                  .sort((a, b) => a.ticket_index - b.ticket_index)
                  .map((row) => {
                    const ticket = prediction.tickets[row.ticket_index];
                    const compact = (() => {
                      if (!ticket) return `(#${row.ticket_index})`;
                      const patLines = buildPatInstructionLines([ticket]);
                      const c = patLines[0]?.compact?.trim();
                      return c && c.length > 0
                        ? c
                        : String(ticket.horse_number);
                    })();
                    const payoutMultipleText = (
                      row.payout_amount_per_100 / 100
                    ).toFixed(1);
                    return (
                      <div
                        key={row.ticket_index}
                        className="flex flex-wrap items-baseline gap-2 rounded border bg-white/70 px-2 py-1.5 dark:bg-slate-950/40"
                      >
                        <span className="text-foreground text-lg font-bold tracking-wide tabular-nums">
                          {compact}
                        </span>
                        <span className="text-muted-foreground ml-auto text-right text-xs">
                          {getBetTypeLabel(row.bet_type)}{" "}
                          <span className="tabular-nums">
                            払戻倍率{payoutMultipleText}倍
                          </span>{" "}
                          <span className="font-semibold text-emerald-800 tabular-nums dark:text-emerald-400">
                            {formatYen(row.return_jpy)}
                          </span>
                        </span>
                      </div>
                    );
                  })}
              </div>
              <div className="mt-2 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                <span className="text-muted-foreground text-xs font-medium">
                  合計払戻金額（的中馬券の合計）
                </span>
                <span className="text-foreground font-numeric text-sm font-semibold tabular-nums">
                  {formatYen(evaluation.total_return_jpy)}
                </span>
              </div>
            </>
          ) : (
            <p className="text-muted-foreground text-xs">的中なし</p>
          )}
        </>
      ) : null}
    </div>
  );
}

function NoBetSection({
  prediction,
}: {
  prediction: LatestPredictionResponse;
}) {
  return (
    <div className="space-y-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-900">
      <div>
        見送り理由: {prediction.no_bet_reason ?? "理由未設定"}
        {prediction.no_bet_reason_code && (
          <span className="ml-2 text-xs opacity-80">
            ({prediction.no_bet_reason_label ?? prediction.no_bet_reason_code})
          </span>
        )}
      </div>
      {prediction.no_bet_reason_code_by_bet_type && (
        <div className="space-y-1 rounded border border-amber-200 bg-amber-100/60 p-2 text-xs">
          <p className="font-medium">券種別見送り理由</p>
          {Object.entries(prediction.no_bet_reason_code_by_bet_type).map(
            ([betType, code]) => {
              const statusMap = prediction.no_bet_status_by_bet_type ?? {};
              const labelMap = prediction.no_bet_reason_label_by_bet_type ?? {};
              const nextActionMap =
                prediction.no_bet_next_action_by_bet_type ?? {};
              const status =
                (statusMap[betType as keyof typeof statusMap] as NoBetStatus) ??
                "warn";
              const nextAction =
                (nextActionMap[
                  betType as keyof typeof nextActionMap
                ] as string) ?? "再予測条件を確認すること";
              return (
                <div
                  key={betType}
                  className="space-y-1 rounded border border-amber-200 bg-white/70 px-2 py-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium">
                      {getBetTypeLabel(betType)}
                    </span>
                    <span className="text-right">
                      {(labelMap[betType as keyof typeof labelMap] as string) ??
                        code}
                    </span>
                    <span
                      className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${getNoBetStatusClass(status)}`}
                    >
                      {getNoBetStatusLabel(status)}
                    </span>
                  </div>
                  <p className="text-[11px] text-amber-800">
                    次アクション: {nextAction}
                  </p>
                </div>
              );
            },
          )}
        </div>
      )}
      {prediction.no_bet_next_action && (
        <p className="text-xs">
          全体アクション: {prediction.no_bet_next_action}
        </p>
      )}
      {prediction.reference_tickets &&
        prediction.reference_tickets.length > 0 && (
          <div className="border-muted-foreground/25 bg-muted/20 space-y-2 rounded border border-dashed p-2 opacity-60">
            <div className="flex items-center gap-2">
              <p className="text-muted-foreground/80 text-xs font-medium">
                参考候補（見送り中）
              </p>
              <Badge
                variant="outline"
                className="text-muted-foreground/80 text-[10px]"
              >
                購入非推奨
              </Badge>
            </div>
            {sortTicketsByRecoveryExpectation(prediction.reference_tickets).map(
              (ticket) => {
                const betLabel = getBetTypeLabel(ticket.bet_type);
                return (
                  <div
                    key={`ref-${buildTicketKey(ticket)}`}
                    className="border-muted-foreground/20 bg-muted/10 rounded border p-2"
                  >
                    <div className="space-y-1 sm:hidden">
                      <p className="text-muted-foreground/75 text-xs leading-snug font-normal">
                        {formatTicketSelectionCompact(ticket)}
                      </p>
                      <p className="text-muted-foreground/70 text-[11px] leading-relaxed">
                        {betLabel} 想定: {ticket.recommended_bet_unit}円 /
                        信頼度: {(ticket.confidence * 100).toFixed(1)}% /
                        期待指数: {ticket.expected_return_index.toFixed(2)}
                      </p>
                    </div>
                    <div className="hidden sm:block">
                      <p className="text-muted-foreground/75 flex items-center gap-2 font-normal">
                        <span>{formatTicketSelection(ticket)}</span>
                        <Badge
                          variant="secondary"
                          className="text-muted-foreground/80 bg-muted/50"
                        >
                          {betLabel}
                        </Badge>
                      </p>
                      <p className="text-muted-foreground/70 text-xs">
                        参考指標: 信頼度 {(ticket.confidence * 100).toFixed(1)}%
                        / 期待値指数 {ticket.expected_return_index.toFixed(2)} /
                        想定投資 {ticket.recommended_bet_unit}円
                      </p>
                    </div>
                  </div>
                );
              },
            )}
          </div>
        )}
    </div>
  );
}

function StrategySummarySection({
  summary,
}: {
  summary: LatestPredictionResponse["strategy_summary"];
}) {
  const extended = summary as ExtendedStrategySummary;
  const gradeSpecialReasonLabel =
    extended.grade_special_reason == null
      ? null
      : (GRADE_SPECIAL_REASON_LABELS[extended.grade_special_reason] ??
        extended.grade_special_reason);
  const objectiveNameLabel =
    extended.objective_name == null
      ? null
      : (OBJECTIVE_NAME_LABELS[extended.objective_name] ??
        "目的を特定できない");
  const modeLineBase =
    extended.strategy_mode == null
      ? null
      : extended.strategy_mode === "single_race_opt"
        ? "単体レース最適化"
        : "長期運用";

  return (
    <div className="bg-muted/40 rounded-md border p-3">
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-medium break-all sm:break-normal">
          {getStrategyNameLabel(summary.strategy_name)}
        </p>
        {extended.grade_special_applied && (
          <Badge className="bg-emerald-600 text-[10px] text-white hover:bg-emerald-600">
            重賞特例適用
          </Badge>
        )}
      </div>
      {modeLineBase != null && (
        <p className="text-muted-foreground mt-1 text-sm sm:hidden">
          モード: {modeLineBase}
        </p>
      )}

      <div className="mt-1 hidden space-y-1 sm:block">
        {summary.source_path && (
          <p className="text-muted-foreground break-all">
            参照元: {summary.source_path}
          </p>
        )}
        {extended.strategy_mode && (
          <p className="text-muted-foreground">
            モード:{" "}
            {extended.strategy_mode === "single_race_opt"
              ? "単体レース最適化"
              : "長期運用"}
            {objectiveNameLabel ? ` / 目的: ${objectiveNameLabel}` : ""}
          </p>
        )}
        {extended.objective_score != null && (
          <p className="text-muted-foreground">
            目的スコア:{" "}
            {extended.objective_name === "single_race_ev_max"
              ? `${Math.round(extended.objective_score).toLocaleString()}円`
              : extended.objective_score.toFixed(3)}
          </p>
        )}
        {gradeSpecialReasonLabel && (
          <p className="text-muted-foreground">
            特例ステータス: {gradeSpecialReasonLabel}
          </p>
        )}
        {(extended.budget_per_race !== undefined ||
          extended.budget_per_day !== undefined) && (
          <p className="text-muted-foreground">
            予算上限: レース {formatYen(extended.budget_per_race)} / 日次{" "}
            {formatYen(extended.budget_per_day)}
          </p>
        )}
        <p className="text-muted-foreground">
          点数: {summary.n_tickets} / 合計投資:{" "}
          {formatYen(summary.total_recommended_bet)}
        </p>
        <p className="text-muted-foreground">{summary.caution_message}</p>
      </div>
    </div>
  );
}

function SingleRaceAppliedOptionsPanel({
  options,
}: {
  options: SingleRaceOptionPreset;
}) {
  const rows: { label: string; value: string }[] = [
    {
      label: "レース予算上限(第1段)",
      value: `${options.max_bet_per_race.toLocaleString()}円`,
    },
    { label: "総点数上限", value: String(options.max_tickets_total) },
    {
      label: "券種別点数上限",
      value: String(options.max_tickets_per_bet_type),
    },
    {
      label: "最低 ERI",
      value: options.min_expected_return_index.toFixed(3),
    },
    {
      label: "券種別比率上限",
      value: options.max_share_per_bet_type.toFixed(2),
    },
    {
      label: "最低期待利益",
      value: `${options.min_total_expected_profit_jpy.toLocaleString()}円`,
    },
    {
      label: "OR 目的重み",
      value: String(options.objective_or_hit_weight ?? 0),
    },
    {
      label: "残予算でカバー通過",
      value: options.cover_pass_enabled ? "ON" : "OFF",
    },
    {
      label: "カバー上乗せ予算",
      value: `${options.cover_pass_extra_budget_jpy.toLocaleString()}円`,
    },
  ];
  return (
    <div className="rounded-md border border-dashed border-slate-300 bg-slate-50/60 p-3 dark:border-slate-600 dark:bg-slate-900/30">
      <p className="mb-2 text-sm font-semibold">単体最適化の適用条件</p>
      <div className="space-y-1 text-xs">
        {rows.map((row) => (
          <div
            key={row.label}
            className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-0.5"
          >
            <span className="text-muted-foreground">{row.label}</span>
            <span className="font-numeric font-medium tabular-nums">
              {row.value}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function PredictionResultCard({
  prediction,
  race,
  predictionEvaluation,
  predictionEvaluationLoading,
  predictionEvaluationError,
}: {
  prediction: LatestPredictionResponse;
  /** 指定時は PAT 見出しをレース日時・レース名表記にする（レース詳細ページ想定） */
  race?: RaceDetail | null;
  predictionEvaluation?: PredictionEvaluationResponse | null;
  predictionEvaluationLoading?: boolean;
  predictionEvaluationError?: string | null;
}) {
  const ticketsToShow =
    prediction.decision === "BET"
      ? prediction.tickets
      : (prediction.reference_tickets ?? []);

  return (
    <Card>
      <CardHeader className="space-y-2 pb-3">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <CardTitle className="flex flex-wrap items-center gap-2 text-base">
            {prediction.decision === "NO_BET" ? "レース見送り" : "購入候補馬券"}
            {prediction.fallback_used && (
              <Badge variant="secondary">フォールバック実行</Badge>
            )}
            {prediction.computed_minutes_before != null &&
              prediction.computed_minutes_before <= 0 && (
                <Badge variant="destructive">発走超過</Badge>
              )}
          </CardTitle>
          <BetRecommendationStars
            score={prediction.bet_recommendation_score}
            stars={prediction.bet_recommendation_stars}
            decision={prediction.decision}
          />
        </div>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <PatInstructionPanel
          tickets={ticketsToShow}
          isReference={prediction.decision === "NO_BET"}
          race={race}
        />
        <PredictionEvaluationPanel
          prediction={prediction}
          evaluation={predictionEvaluation ?? null}
          evaluating={predictionEvaluationLoading ?? false}
          evaluationError={predictionEvaluationError ?? null}
          race={race}
        />
        <div className="text-muted-foreground hidden space-y-1 sm:block">
          <p>
            データ世代: {formatDataVersionTimestamp(prediction.data_version)}
          </p>
          <p>スナップショット: {formatJstTimestamp(prediction.snapshot_at)}</p>
          {(prediction.computed_minutes_before != null ||
            prediction.applied_minutes_before != null) && (
            <p>
              予測実行時（発走までの残り）:{" "}
              {formatMinutesBeforeStartWithJst(
                race ?? undefined,
                prediction.computed_minutes_before,
              )}{" "}
              / 参照した単勝オッズの時点:{" "}
              {formatMinutesBeforeStartWithJst(
                race ?? undefined,
                prediction.applied_minutes_before,
              )}
            </p>
          )}
          {prediction.computed_minutes_before != null &&
            prediction.computed_minutes_before <= 0 && (
              <p className="text-amber-700">
                発走時刻を超過しているため、最寄り取得可能な時点オッズを適用した。
              </p>
            )}
        </div>
        <div className="space-y-2">
          {prediction.decision === "NO_BET" ? (
            <NoBetSection prediction={prediction} />
          ) : (
            sortTicketsByRecoveryExpectation(prediction.tickets).map(
              (ticket) => {
                const betLabel = getBetTypeLabel(ticket.bet_type);
                return (
                  <div
                    key={buildTicketKey(ticket)}
                    className="rounded-md border p-3"
                  >
                    <div className="space-y-1 sm:hidden">
                      <p className="text-sm leading-snug font-medium">
                        {formatTicketSelectionCompact(ticket)}
                      </p>
                      <p className="text-muted-foreground text-xs leading-relaxed">
                        {betLabel} 推奨: {ticket.recommended_bet_unit}円 /
                        信頼度: {(ticket.confidence * 100).toFixed(1)}% /
                        期待指数: {ticket.expected_return_index.toFixed(2)}
                      </p>
                    </div>
                    <div className="hidden sm:block">
                      <p className="flex items-center gap-2 font-medium">
                        <span>{formatTicketSelection(ticket)}</span>
                        <Badge variant="secondary">{betLabel}</Badge>
                      </p>
                      <p className="text-muted-foreground">
                        推奨投資: {ticket.recommended_bet_unit}円 / 信頼度:{" "}
                        {(ticket.confidence * 100).toFixed(1)}% / 期待値指数:{" "}
                        {ticket.expected_return_index.toFixed(2)}
                      </p>
                    </div>
                  </div>
                );
              },
            )
          )}
        </div>
        <StrategySummarySection summary={prediction.strategy_summary} />
        {prediction.single_race_applied_options != null ? (
          <SingleRaceAppliedOptionsPanel
            options={prediction.single_race_applied_options}
          />
        ) : null}
        <RealtimeMlDiagnosticsNotice
          diagnostics={prediction.realtime_ml_diagnostics}
        />
      </CardContent>
    </Card>
  );
}

function RealtimeMlDiagnosticsNotice({
  diagnostics,
}: {
  diagnostics: LatestPredictionResponse["realtime_ml_diagnostics"];
}) {
  if (!diagnostics?.attempted || diagnostics.success) {
    return null;
  }
  return (
    <div className="rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-100">
      <p className="font-medium">リアルタイムMLが利用できなかった理由</p>
      {diagnostics.failure_message ? (
        <p className="text-muted-foreground mt-1 dark:text-amber-100/90">
          {diagnostics.failure_message}
        </p>
      ) : null}
      {diagnostics.failure_detail_message ? (
        <p className="text-foreground/90 mt-2 text-sm leading-relaxed dark:text-amber-50/95">
          {diagnostics.failure_detail_message}
        </p>
      ) : null}
      {diagnostics.failure_code ? (
        <p className="font-numeric mt-2 text-xs opacity-80">
          コード: {diagnostics.failure_code}
          {diagnostics.failure_detail_code
            ? ` / ${diagnostics.failure_detail_code}`
            : ""}
        </p>
      ) : null}
    </div>
  );
}
