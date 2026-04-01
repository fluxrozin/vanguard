import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getBetTypeLabel } from "@/lib/bet-types";
import {
  buildTicketKey,
  formatDataVersionTimestamp,
  formatJstTimestamp,
  formatPatInstruction,
  formatTicketSelection,
  formatYen,
  getNoBetStatusClass,
  getNoBetStatusLabel,
  type NoBetStatus,
} from "@/lib/format-utils";
import type { LatestPredictionResponse } from "@/lib/types";

type ExtendedStrategySummary = LatestPredictionResponse["strategy_summary"] & {
  strategy_mode?: "long_horizon" | "single_race_opt";
  objective_name?: string;
  objective_score?: number | null;
  budget_per_race?: number;
  budget_per_day?: number;
  grade_special_target?: boolean;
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

type PatInstructionLine = {
  key: string;
  compact: string;
  label: string;
  amountText: string;
};

type BetType = LatestPredictionResponse["tickets"][number]["bet_type"];

const PAT_BET_TYPE_ORDER: Record<BetType, number> = {
  win: 0,
  show: 1,
  quinella: 2,
  wide: 3,
  exacta: 4,
  trio: 5,
  trifecta: 6,
};

type PairGroup = {
  partners: number[];
  units: number[];
  order: number;
};

type TripleGroup = {
  thirds: number[];
  units: number[];
  order: number;
};

type SingleGroup = {
  selections: number[];
  units: number[];
  order: number;
};

function formatSelectionsGroupedByUnit(
  selections: number[],
  units: number[],
): string {
  const grouped = new Map<number, number[]>();

  selections.forEach((selection, idx) => {
    const unit = units[idx];
    const existing = grouped.get(unit);
    if (existing) {
      existing.push(selection);
      return;
    }
    grouped.set(unit, [selection]);
  });

  return [...grouped.entries()]
    .sort(([unitA], [unitB]) => unitA - unitB)
    .map(
      ([unit, nums]) => `${[...nums].sort((a, b) => a - b).join(",")}(${unit})`,
    )
    .join(",");
}

function buildPairLine(
  betType: "quinella" | "wide" | "exacta",
  axis: number,
  group: PairGroup,
): PatInstructionLine {
  const isExacta = betType === "exacta";
  const allSameUnit = group.units.every((unit) => unit === group.units[0]);
  const sortedPartners = [...group.partners].sort((a, b) => a - b);
  const partnerText = sortedPartners.join(",");
  const connector = isExacta ? "→" : "-";
  const betTypeLabel = getBetTypeLabel(betType);

  if (allSameUnit) {
    return {
      key: `pat-${betType}-${axis}`,
      compact: `${axis}${connector}${partnerText}`,
      label: `${betTypeLabel} 軸${axis}番→相手${partnerText}番`,
      amountText: `各${group.units[0]}円`,
    };
  }
  const mixedUnitText = formatSelectionsGroupedByUnit(
    group.partners,
    group.units,
  );
  return {
    key: `pat-${betType}-${axis}`,
    compact: `${axis}${connector}${mixedUnitText}`,
    label: `${betTypeLabel} 軸${axis}番→相手別`,
    amountText: "金額別",
  };
}

function buildSingleLine(
  betType: "win" | "show",
  group: SingleGroup,
): PatInstructionLine {
  const allSameUnit = group.units.every((unit) => unit === group.units[0]);
  const betTypeLabel = getBetTypeLabel(betType);
  const sortedSelections = [...group.selections].sort((a, b) => a - b);
  if (allSameUnit) {
    const compact = sortedSelections.join(",");
    return {
      key: `pat-${betType}`,
      compact,
      label: `${betTypeLabel} ${compact}`,
      amountText: `各${group.units[0]}円`,
    };
  }
  const mixedUnitText = formatSelectionsGroupedByUnit(
    group.selections,
    group.units,
  );
  return {
    key: `pat-${betType}`,
    compact: mixedUnitText,
    label: `${betTypeLabel} 馬番別`,
    amountText: "金額別",
  };
}

function buildTripleLine(
  betType: "trio" | "trifecta",
  axis: number,
  second: number,
  group: TripleGroup,
): PatInstructionLine {
  const isTrifecta = betType === "trifecta";
  const allSameUnit = group.units.every((unit) => unit === group.units[0]);
  const sortedThirds = [...group.thirds].sort((a, b) => a - b);
  const thirdText = sortedThirds.join(",");
  const connector = isTrifecta ? "→" : "-";
  const betTypeLabel = getBetTypeLabel(betType);

  if (allSameUnit) {
    return {
      key: `pat-${betType}-${axis}-${second}`,
      compact: `${axis}${connector}${second}${connector}${thirdText}`,
      label: `${betTypeLabel} ${axis}${connector}${second}${connector}${thirdText}`,
      amountText: `各${group.units[0]}円`,
    };
  }
  const mixedUnitText = formatSelectionsGroupedByUnit(
    group.thirds,
    group.units,
  );
  return {
    key: `pat-${betType}-${axis}-${second}`,
    compact: `${axis}${connector}${second}${connector}${mixedUnitText}`,
    label: `${betTypeLabel} ${axis}${connector}${second}${connector}相手別`,
    amountText: "金額別",
  };
}

function buildPatInstructionLines(
  tickets: LatestPredictionResponse["tickets"],
): PatInstructionLine[] {
  const singleGroups = new Map<"win" | "show", SingleGroup>();
  const pairGroups = new Map<string, PairGroup>();
  const tripleGroups = new Map<string, TripleGroup>();
  const nonGroupedTickets: LatestPredictionResponse["tickets"] = [];

  tickets.forEach((ticket, index) => {
    if (ticket.bet_type === "win" || ticket.bet_type === "show") {
      const existing = singleGroups.get(ticket.bet_type);
      if (existing) {
        existing.selections.push(ticket.horse_number);
        existing.units.push(ticket.recommended_bet_unit);
      } else {
        singleGroups.set(ticket.bet_type, {
          selections: [ticket.horse_number],
          units: [ticket.recommended_bet_unit],
          order: index,
        });
      }
      return;
    }

    const partner = ticket.horse_number_2;
    if (
      (ticket.bet_type === "quinella" ||
        ticket.bet_type === "wide" ||
        ticket.bet_type === "exacta") &&
      partner != null
    ) {
      const key = `${ticket.bet_type}:${ticket.horse_number}`;
      const existing = pairGroups.get(key);
      if (existing) {
        existing.partners.push(partner);
        existing.units.push(ticket.recommended_bet_unit);
      } else {
        pairGroups.set(key, {
          partners: [partner],
          units: [ticket.recommended_bet_unit],
          order: index,
        });
      }
      return;
    }

    const third = ticket.horse_number_3;
    if (
      (ticket.bet_type === "trio" || ticket.bet_type === "trifecta") &&
      partner != null &&
      third != null
    ) {
      const key = `${ticket.bet_type}:${ticket.horse_number}:${partner}`;
      const existing = tripleGroups.get(key);
      if (existing) {
        existing.thirds.push(third);
        existing.units.push(ticket.recommended_bet_unit);
      } else {
        tripleGroups.set(key, {
          thirds: [third],
          units: [ticket.recommended_bet_unit],
          order: index,
        });
      }
      return;
    }

    nonGroupedTickets.push(ticket);
  });

  const groupedLines: Array<{
    betType: BetType;
    order: number;
    line: PatInstructionLine;
  }> = [];

  singleGroups.forEach((group, betType) => {
    groupedLines.push({
      betType,
      order: group.order,
      line: buildSingleLine(betType, group),
    });
  });

  pairGroups.forEach((group, key) => {
    const [betType, axisText] = key.split(":");
    if (
      (betType === "quinella" || betType === "wide" || betType === "exacta") &&
      axisText
    ) {
      groupedLines.push({
        betType,
        order: group.order,
        line: buildPairLine(betType, Number.parseInt(axisText, 10), group),
      });
    }
  });

  tripleGroups.forEach((group, key) => {
    const [betType, axisText, secondText] = key.split(":");
    if (
      (betType === "trio" || betType === "trifecta") &&
      axisText &&
      secondText
    ) {
      groupedLines.push({
        betType,
        order: group.order,
        line: buildTripleLine(
          betType,
          Number.parseInt(axisText, 10),
          Number.parseInt(secondText, 10),
          group,
        ),
      });
    }
  });

  nonGroupedTickets.forEach((ticket, index) => {
    const { compact, label } = formatPatInstruction(ticket);
    groupedLines.push({
      betType: ticket.bet_type,
      order: tickets.length + index,
      line: {
        key: `pat-${buildTicketKey(ticket)}`,
        compact,
        label,
        amountText: `${ticket.recommended_bet_unit}円`,
      },
    });
  });

  return groupedLines
    .sort((a, b) => {
      const typeOrderDiff =
        PAT_BET_TYPE_ORDER[a.betType] - PAT_BET_TYPE_ORDER[b.betType];
      if (typeOrderDiff !== 0) return typeOrderDiff;
      return a.order - b.order;
    })
    .map((item) => item.line);
}

function PatInstructionPanel({
  tickets,
  isReference,
}: {
  tickets: LatestPredictionResponse["tickets"];
  isReference: boolean;
}) {
  if (tickets.length === 0) return null;
  const lines = buildPatInstructionLines(tickets);
  return (
    <div
      className={
        isReference
          ? "rounded-md border border-amber-200 bg-amber-50/60 p-3"
          : "rounded-md border-2 border-emerald-200 bg-emerald-50/80 p-3"
      }
    >
      <p className="text-muted-foreground mb-2 text-xs font-semibold tracking-wide uppercase">
        {isReference
          ? "PAT買い方（参考・購入非推奨）"
          : "PAT買い方指示 ― 場外でそのまま入力"}
      </p>
      <div className="space-y-2 font-mono">
        {lines.map((line) => {
          return (
            <div
              key={line.key}
              className="flex flex-wrap items-baseline gap-2 rounded border bg-white/70 px-2 py-1.5"
            >
              <span className="text-foreground text-lg font-bold tracking-wide tabular-nums">
                {line.compact}
              </span>
              <span className="text-muted-foreground text-xs">
                {line.label}
              </span>
              <span className="ml-auto text-xs">{line.amountText}</span>
            </div>
          );
        })}
      </div>
      <p className="text-muted-foreground mt-1.5 text-[10px]">
        軸馬・着順を省略記法で表示する。場外 PAT で馬番をそのまま入力できる。
      </p>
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
          <div className="space-y-2 rounded border border-amber-300 bg-white/70 p-2">
            <div className="flex items-center gap-2">
              <p className="text-xs font-semibold">参考候補（見送り中）</p>
              <Badge variant="destructive" className="text-[10px]">
                購入非推奨
              </Badge>
            </div>
            {prediction.reference_tickets.map((ticket) => (
              <div
                key={`ref-${buildTicketKey(ticket)}`}
                className="rounded border border-amber-200 bg-amber-50/40 p-2"
              >
                <p className="flex items-center gap-2 font-medium">
                  <span>{formatTicketSelection(ticket)}</span>
                  <Badge variant="secondary">
                    {getBetTypeLabel(ticket.bet_type)}
                  </Badge>
                </p>
                <p className="text-xs text-amber-900">
                  参考指標: 信頼度 {(ticket.confidence * 100).toFixed(1)}% /
                  期待値指数 {ticket.expected_return_index.toFixed(2)} /
                  想定投資 {ticket.recommended_bet_unit}円
                </p>
              </div>
            ))}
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
        extended.objective_name);
  return (
    <div className="bg-muted/40 rounded-md border p-3">
      <div className="flex flex-wrap items-center gap-2">
        <p className="font-medium">{summary.strategy_name}</p>
        {extended.grade_special_target && (
          <Badge variant="outline" className="text-[10px]">
            重賞特例対象
          </Badge>
        )}
        {extended.grade_special_applied && (
          <Badge className="bg-emerald-600 text-[10px] text-white hover:bg-emerald-600">
            重賞特例適用
          </Badge>
        )}
      </div>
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
      {extended.grade_special_target && gradeSpecialReasonLabel && (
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
  );
}

export function PredictionResultCard({
  prediction,
}: {
  prediction: LatestPredictionResponse;
}) {
  const ticketsToShow =
    prediction.decision === "BET"
      ? prediction.tickets
      : (prediction.reference_tickets ?? []);

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          {prediction.decision === "NO_BET" ? "レース見送り" : "購入候補馬券"}
          {prediction.fallback_used && (
            <Badge variant="secondary">フォールバック実行</Badge>
          )}
          {prediction.computed_minutes_before != null &&
            prediction.computed_minutes_before <= 0 && (
              <Badge variant="destructive">発走超過</Badge>
            )}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <PatInstructionPanel
          tickets={ticketsToShow}
          isReference={prediction.decision === "NO_BET"}
        />
        <div className="text-muted-foreground hidden space-y-1 sm:block">
          <p>
            データ世代: {formatDataVersionTimestamp(prediction.data_version)}
          </p>
          <p>スナップショット: {formatJstTimestamp(prediction.snapshot_at)}</p>
          {(prediction.computed_minutes_before != null ||
            prediction.applied_minutes_before != null) && (
            <p>
              時点推定: 計算{" "}
              {prediction.computed_minutes_before != null
                ? `${prediction.computed_minutes_before}分前`
                : "不明"}{" "}
              / 適用{" "}
              {prediction.applied_minutes_before != null
                ? `${prediction.applied_minutes_before}分前`
                : "不明"}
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
            prediction.tickets.map((ticket) => (
              <div
                key={buildTicketKey(ticket)}
                className="rounded-md border p-3"
              >
                <p className="flex items-center gap-2 font-medium">
                  <span>{formatTicketSelection(ticket)}</span>
                  <Badge variant="secondary">
                    {getBetTypeLabel(ticket.bet_type)}
                  </Badge>
                </p>
                <p className="text-muted-foreground">
                  推奨投資: {ticket.recommended_bet_unit}円 / 信頼度:{" "}
                  {(ticket.confidence * 100).toFixed(1)}% / 期待値指数:{" "}
                  {ticket.expected_return_index.toFixed(2)}
                </p>
              </div>
            ))
          )}
        </div>
        <StrategySummarySection summary={prediction.strategy_summary} />
      </CardContent>
    </Card>
  );
}
