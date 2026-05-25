import { Star } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { getBetTypeLabel } from "@/lib/bet-types";
import {
  buildTicketKey,
  formatDataVersionTimestamp,
  formatJstTimestamp,
  formatMinutesBeforeStartWithJst,
  formatPatInstruction,
  formatPatPanelRaceHeading,
  formatRaceDisplayName,
  formatTicketSelection,
  formatTicketSelectionCompact,
  PAT_HYPHEN_HORSE_SEP,
  PAT_ORDERED_HORSE_SEP,
  formatYen,
  getNoBetStatusClass,
  getNoBetStatusLabel,
  type NoBetStatus,
} from "@/lib/format-utils";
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

type PatInstructionLine = {
  key: string;
  compact: string;
  label: string;
  amountText: string;
  betType: BetType;
};

type BetType = LatestPredictionResponse["tickets"][number]["bet_type"];

const PAT_BET_TYPE_ORDER: Record<BetType, number> = {
  win: 0,
  show: 1,
  wide: 2,
  frame_quinella: 3,
  quinella: 4,
  exacta: 5,
  trio: 6,
  trifecta: 7,
};

type PairGroup = {
  partners: number[];
  units: number[];
  order: number;
};

/** 馬連・ワイド: 同一相手（horse_number_2）への軸（horse_number）候補をまとめる。 */
type PairPartnerFlowGroup = {
  axes: number[];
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

/** 各馬番（または相手番）に対応する単価でグループ化する。 */
function groupSelectionsByUnit(
  selections: number[],
  units: number[],
): Map<number, number[]> {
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
  return grouped;
}

/** 馬単: 同一2着への1着候補をまとめる（1着流し・2着固定の PAT 表記用）。 */
type ExactaSecondFlowGroup = {
  firstPlacings: number[];
  units: number[];
  order: number;
};

/** 馬単: 同一1着への2着候補をまとめる（2着流し・1着固定の PAT 表記用）。 */
type ExactaFirstFlowGroup = {
  secondPlacings: number[];
  units: number[];
  order: number;
};

function buildExactaFirstFlowLines(
  first: number,
  group: ExactaFirstFlowGroup,
): PatInstructionLine[] {
  const allSameUnit = group.units.every((unit) => unit === group.units[0]);
  const betTypeLabel = getBetTypeLabel("exacta");
  const sep = PAT_ORDERED_HORSE_SEP;

  if (allSameUnit) {
    const sortedSecond = [...group.secondPlacings].sort((a, b) => a - b);
    const secondText = sortedSecond.join(",");
    const isSecondFlow = sortedSecond.length > 1;
    const singleSecond = sortedSecond[0]!;
    return [
      {
        key: `pat-exacta-f${first}-s${secondText}`,
        compact: `${first}${sep}${secondText}`,
        label: isSecondFlow
          ? `${betTypeLabel} 軸${first}番${sep}相手${secondText}番`
          : `${betTypeLabel} ${first}番${sep}${singleSecond}番`,
        amountText: `各${group.units[0]}円`,
        betType: "exacta",
      },
    ];
  }
  const byUnit = groupSelectionsByUnit(group.secondPlacings, group.units);
  return [...byUnit.entries()]
    .sort(([unitA], [unitB]) => unitA - unitB)
    .map(([unit, seconds]) => {
      const sortedSecond = [...seconds].sort((a, b) => a - b);
      const secondText = sortedSecond.join(",");
      const isSecondFlow = sortedSecond.length > 1;
      const singleSecond = sortedSecond[0]!;
      return {
        key: `pat-exacta-f${first}-u${unit}-s${secondText}`,
        compact: `${first}${sep}${secondText}`,
        label: isSecondFlow
          ? `${betTypeLabel} 軸${first}番${sep}相手${secondText}番`
          : `${betTypeLabel} ${first}番${sep}${singleSecond}番`,
        amountText: `各${unit}円`,
        betType: "exacta",
      };
    });
}

function buildExactaSecondFlowLines(
  second: number,
  group: ExactaSecondFlowGroup,
): PatInstructionLine[] {
  const allSameUnit = group.units.every((unit) => unit === group.units[0]);
  const betTypeLabel = getBetTypeLabel("exacta");
  const sep = PAT_ORDERED_HORSE_SEP;

  if (allSameUnit) {
    const sortedFirst = [...group.firstPlacings].sort((a, b) => a - b);
    const firstText = sortedFirst.join(",");
    const isFirstFlow = sortedFirst.length > 1;
    return [
      {
        key: `pat-exacta-s${second}-f${firstText}`,
        compact: `${firstText}${sep}${second}`,
        label: isFirstFlow
          ? `${betTypeLabel} 相手${sortedFirst.join(",")}番${PAT_HYPHEN_HORSE_SEP}軸${second}番`
          : `${betTypeLabel} ${firstText}番${sep}${second}番`,
        amountText: `各${group.units[0]}円`,
        betType: "exacta",
      },
    ];
  }
  const byUnit = groupSelectionsByUnit(group.firstPlacings, group.units);
  return [...byUnit.entries()]
    .sort(([unitA], [unitB]) => unitA - unitB)
    .map(([unit, firsts]) => {
      const sortedFirst = [...firsts].sort((a, b) => a - b);
      const firstText = sortedFirst.join(",");
      const isFirstFlow = sortedFirst.length > 1;
      return {
        key: `pat-exacta-s${second}-u${unit}-f${firstText}`,
        compact: `${firstText}${sep}${second}`,
        label: isFirstFlow
          ? `${betTypeLabel} 相手${sortedFirst.join(",")}番${PAT_HYPHEN_HORSE_SEP}軸${second}番`
          : `${betTypeLabel} ${firstText}番${sep}${second}番`,
        amountText: `各${unit}円`,
        betType: "exacta",
      };
    });
}

function buildPairLine(
  betType: "quinella" | "wide",
  axis: number,
  group: PairGroup,
): PatInstructionLine[] {
  const connector = PAT_HYPHEN_HORSE_SEP;
  const betTypeLabel = getBetTypeLabel(betType);
  const allSameUnit = group.units.every((unit) => unit === group.units[0]);

  if (allSameUnit) {
    const sortedPartners = [...group.partners].sort((a, b) => a - b);
    if (sortedPartners.length === 1) {
      const partner = sortedPartners[0]!;
      const lo = Math.min(axis, partner);
      const hi = Math.max(axis, partner);
      return [
        {
          key: `pat-${betType}-${lo}-${hi}`,
          compact: `${lo}${connector}${hi}`,
          label: `${betTypeLabel} ${lo}番${connector}${hi}番`,
          amountText: `各${group.units[0]}円`,
          betType,
        },
      ];
    }
    const partnerText = sortedPartners.join(",");
    return [
      {
        key: `pat-${betType}-${axis}`,
        compact: `${axis}${connector}${partnerText}`,
        label: `${betTypeLabel} 軸${axis}番${connector}相手${partnerText}番`,
        amountText: `各${group.units[0]}円`,
        betType,
      },
    ];
  }
  const byUnit = groupSelectionsByUnit(group.partners, group.units);
  return [...byUnit.entries()]
    .sort(([unitA], [unitB]) => unitA - unitB)
    .map(([unit, partners]) => {
      const sortedPartners = [...partners].sort((a, b) => a - b);
      if (sortedPartners.length === 1) {
        const partner = sortedPartners[0]!;
        const lo = Math.min(axis, partner);
        const hi = Math.max(axis, partner);
        return {
          key: `pat-${betType}-${lo}-${hi}-u${unit}`,
          compact: `${lo}${connector}${hi}`,
          label: `${betTypeLabel} ${lo}番${connector}${hi}番`,
          amountText: `各${unit}円`,
          betType,
        };
      }
      const partnerText = sortedPartners.join(",");
      return {
        key: `pat-${betType}-${axis}-u${unit}`,
        compact: `${axis}${connector}${partnerText}`,
        label: `${betTypeLabel} 軸${axis}番${connector}相手${partnerText}番`,
        amountText: `各${unit}円`,
        betType,
      };
    });
}

function buildPairPartnerFixedLine(
  betType: "quinella" | "wide",
  fixedPartner: number,
  group: PairPartnerFlowGroup,
): PatInstructionLine[] {
  const connector = PAT_HYPHEN_HORSE_SEP;
  const betTypeLabel = getBetTypeLabel(betType);
  const allSameUnit = group.units.every((unit) => unit === group.units[0]);

  if (allSameUnit) {
    const sortedAxes = [...group.axes].sort((a, b) => a - b);
    if (sortedAxes.length === 1) {
      const axisVal = sortedAxes[0]!;
      const lo = Math.min(axisVal, fixedPartner);
      const hi = Math.max(axisVal, fixedPartner);
      return [
        {
          key: `pat-${betType}-${lo}-${hi}-pfx${fixedPartner}`,
          compact: `${lo}${connector}${hi}`,
          label: `${betTypeLabel} ${lo}番${connector}${hi}番`,
          amountText: `各${group.units[0]}円`,
          betType,
        },
      ];
    }
    const axesText = sortedAxes.join(",");
    return [
      {
        key: `pat-${betType}-pfx${fixedPartner}-${axesText}`,
        compact: `${axesText}${connector}${fixedPartner}`,
        label: `${betTypeLabel} 軸${fixedPartner}番${connector}相手${axesText}番`,
        amountText: `各${group.units[0]}円`,
        betType,
      },
    ];
  }
  const byUnit = groupSelectionsByUnit(group.axes, group.units);
  return [...byUnit.entries()]
    .sort(([unitA], [unitB]) => unitA - unitB)
    .map(([unit, axes]) => {
      const sortedAxes = [...axes].sort((a, b) => a - b);
      if (sortedAxes.length === 1) {
        const axisVal = sortedAxes[0]!;
        const lo = Math.min(axisVal, fixedPartner);
        const hi = Math.max(axisVal, fixedPartner);
        return {
          key: `pat-${betType}-${lo}-${hi}-pfx${fixedPartner}-u${unit}`,
          compact: `${lo}${connector}${hi}`,
          label: `${betTypeLabel} ${lo}番${connector}${hi}番`,
          amountText: `各${unit}円`,
          betType,
        };
      }
      const axesText = sortedAxes.join(",");
      return {
        key: `pat-${betType}-pfx${fixedPartner}-u${unit}-${axesText}`,
        compact: `${axesText}${connector}${fixedPartner}`,
        label: `${betTypeLabel} 軸${fixedPartner}番${connector}相手${axesText}番`,
        amountText: `各${unit}円`,
        betType,
      };
    });
}

function buildSingleLine(
  betType: "win" | "show",
  group: SingleGroup,
): PatInstructionLine[] {
  const allSameUnit = group.units.every((unit) => unit === group.units[0]);
  const betTypeLabel = getBetTypeLabel(betType);
  if (allSameUnit) {
    const sortedSelections = [...group.selections].sort((a, b) => a - b);
    const compact = sortedSelections.join(",");
    return [
      {
        key: `pat-${betType}`,
        compact,
        label: `${betTypeLabel} ${compact}番`,
        amountText: `各${group.units[0]}円`,
        betType,
      },
    ];
  }
  const byUnit = groupSelectionsByUnit(group.selections, group.units);
  return [...byUnit.entries()]
    .sort(([unitA], [unitB]) => unitA - unitB)
    .map(([unit, nums]) => {
      const compact = [...nums].sort((a, b) => a - b).join(",");
      return {
        key: `pat-${betType}-u${unit}`,
        compact,
        label: `${betTypeLabel} ${compact}番`,
        amountText: `各${unit}円`,
        betType,
      };
    });
}

function buildTripleLine(
  betType: "trio" | "trifecta",
  axis: number,
  second: number,
  group: TripleGroup,
): PatInstructionLine[] {
  const isTrifecta = betType === "trifecta";
  const allSameUnit = group.units.every((unit) => unit === group.units[0]);
  const connector = isTrifecta ? PAT_ORDERED_HORSE_SEP : PAT_HYPHEN_HORSE_SEP;
  const betTypeLabel = getBetTypeLabel(betType);

  if (allSameUnit) {
    const sortedThirds = [...group.thirds].sort((a, b) => a - b);
    const thirdText = sortedThirds.join(",");
    const horsesWithBan = `${axis}番${connector}${second}番${connector}${thirdText}番`;
    const labelBody = isTrifecta ? horsesWithBan : `${horsesWithBan}(順不同)`;
    return [
      {
        key: `pat-${betType}-${axis}-${second}`,
        compact: `${axis}${connector}${second}${connector}${thirdText}`,
        label: `${betTypeLabel} ${labelBody}`,
        amountText: `各${group.units[0]}円`,
        betType,
      },
    ];
  }
  const byUnit = groupSelectionsByUnit(group.thirds, group.units);
  return [...byUnit.entries()]
    .sort(([unitA], [unitB]) => unitA - unitB)
    .map(([unit, thirds]) => {
      const thirdText = [...thirds].sort((a, b) => a - b).join(",");
      const horsesWithBan = `${axis}番${connector}${second}番${connector}${thirdText}番`;
      const labelBody = isTrifecta ? horsesWithBan : `${horsesWithBan}(順不同)`;
      return {
        key: `pat-${betType}-${axis}-${second}-u${unit}`,
        compact: `${axis}${connector}${second}${connector}${thirdText}`,
        label: `${betTypeLabel} ${labelBody}`,
        amountText: `各${unit}円`,
        betType,
      };
    });
}

type ExactaTicketEntry = {
  ticket: LatestPredictionResponse["tickets"][number];
  index: number;
};

/** 馬単: 2着共有（1着流し）を優先し、残りを1着共有（2着流し）でまとめる。 */
function partitionExactaGroups(entries: ExactaTicketEntry[]): {
  secondGroups: Map<number, ExactaSecondFlowGroup>;
  firstGroups: Map<number, ExactaFirstFlowGroup>;
  orphanTickets: LatestPredictionResponse["tickets"];
} {
  const bySecond = new Map<number, ExactaTicketEntry[]>();
  for (const e of entries) {
    const s = e.ticket.horse_number_2!;
    const bucket = bySecond.get(s);
    if (bucket) bucket.push(e);
    else bySecond.set(s, [e]);
  }

  const consumed = new Set<number>();
  const secondGroups = new Map<number, ExactaSecondFlowGroup>();
  for (const [second, list] of bySecond) {
    if (list.length >= 2) {
      secondGroups.set(second, {
        firstPlacings: list.map((x) => x.ticket.horse_number),
        units: list.map((x) => x.ticket.recommended_bet_unit),
        order: Math.min(...list.map((x) => x.index)),
      });
      for (const x of list) consumed.add(x.index);
    }
  }

  const remaining = entries.filter((e) => !consumed.has(e.index));
  const byFirst = new Map<number, ExactaTicketEntry[]>();
  for (const e of remaining) {
    const f = e.ticket.horse_number;
    const bucket = byFirst.get(f);
    if (bucket) bucket.push(e);
    else byFirst.set(f, [e]);
  }

  const firstGroups = new Map<number, ExactaFirstFlowGroup>();
  for (const [first, list] of byFirst) {
    if (list.length >= 2) {
      firstGroups.set(first, {
        secondPlacings: list.map((x) => x.ticket.horse_number_2!),
        units: list.map((x) => x.ticket.recommended_bet_unit),
        order: Math.min(...list.map((x) => x.index)),
      });
      for (const x of list) consumed.add(x.index);
    }
  }

  const orphanTickets = entries
    .filter((e) => !consumed.has(e.index))
    .map((e) => e.ticket);

  return { secondGroups, firstGroups, orphanTickets };
}

type PairTicketEntry = {
  ticket: LatestPredictionResponse["tickets"][number];
  index: number;
};

/** 馬連・ワイド: 軸（horse_number）共有を優先し、残りを相手（horse_number_2）共有でまとめる。 */
function partitionPairBetGroups(entries: PairTicketEntry[]): {
  axisGroups: Map<number, PairGroup>;
  partnerGroups: Map<number, PairPartnerFlowGroup>;
  orphanTickets: LatestPredictionResponse["tickets"];
} {
  const byAxis = new Map<number, PairTicketEntry[]>();
  for (const e of entries) {
    const a = e.ticket.horse_number;
    const bucket = byAxis.get(a);
    if (bucket) bucket.push(e);
    else byAxis.set(a, [e]);
  }

  const consumed = new Set<number>();
  const axisGroups = new Map<number, PairGroup>();
  for (const [axis, list] of byAxis) {
    if (list.length >= 2) {
      axisGroups.set(axis, {
        partners: list.map((x) => x.ticket.horse_number_2!),
        units: list.map((x) => x.ticket.recommended_bet_unit),
        order: Math.min(...list.map((x) => x.index)),
      });
      for (const x of list) consumed.add(x.index);
    }
  }

  const remaining = entries.filter((e) => !consumed.has(e.index));
  const byPartner = new Map<number, PairTicketEntry[]>();
  for (const e of remaining) {
    const p = e.ticket.horse_number_2!;
    const bucket = byPartner.get(p);
    if (bucket) bucket.push(e);
    else byPartner.set(p, [e]);
  }

  const partnerGroups = new Map<number, PairPartnerFlowGroup>();
  for (const [partner, list] of byPartner) {
    if (list.length >= 2) {
      partnerGroups.set(partner, {
        axes: list.map((x) => x.ticket.horse_number),
        units: list.map((x) => x.ticket.recommended_bet_unit),
        order: Math.min(...list.map((x) => x.index)),
      });
      for (const x of list) consumed.add(x.index);
    }
  }

  const orphanTickets = entries
    .filter((e) => !consumed.has(e.index))
    .map((e) => e.ticket);

  return { axisGroups, partnerGroups, orphanTickets };
}

function buildPatInstructionLines(
  tickets: LatestPredictionResponse["tickets"],
): PatInstructionLine[] {
  const singleGroups = new Map<"win" | "show", SingleGroup>();
  const pairBuffer: PairTicketEntry[] = [];
  const exactaBuffer: ExactaTicketEntry[] = [];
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

    if (ticket.bet_type === "exacta" && partner != null) {
      exactaBuffer.push({ ticket, index });
      return;
    }

    if (
      (ticket.bet_type === "quinella" || ticket.bet_type === "wide") &&
      partner != null
    ) {
      pairBuffer.push({ ticket, index });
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

  const wideEntries = pairBuffer.filter((e) => e.ticket.bet_type === "wide");
  const quinellaEntries = pairBuffer.filter(
    (e) => e.ticket.bet_type === "quinella",
  );
  const widePairPart = partitionPairBetGroups(wideEntries);
  const quinellaPairPart = partitionPairBetGroups(quinellaEntries);
  nonGroupedTickets.push(
    ...widePairPart.orphanTickets,
    ...quinellaPairPart.orphanTickets,
  );

  const { secondGroups, firstGroups, orphanTickets } =
    partitionExactaGroups(exactaBuffer);
  nonGroupedTickets.push(...orphanTickets);

  const groupedLines: Array<{
    betType: BetType;
    order: number;
    line: PatInstructionLine;
  }> = [];

  singleGroups.forEach((group, betType) => {
    for (const line of buildSingleLine(betType, group)) {
      groupedLines.push({ betType, order: group.order, line });
    }
  });

  widePairPart.axisGroups.forEach((group, axis) => {
    for (const line of buildPairLine("wide", axis, group)) {
      groupedLines.push({ betType: "wide", order: group.order, line });
    }
  });
  widePairPart.partnerGroups.forEach((group, fixedPartner) => {
    for (const line of buildPairPartnerFixedLine("wide", fixedPartner, group)) {
      groupedLines.push({ betType: "wide", order: group.order, line });
    }
  });

  quinellaPairPart.axisGroups.forEach((group, axis) => {
    for (const line of buildPairLine("quinella", axis, group)) {
      groupedLines.push({ betType: "quinella", order: group.order, line });
    }
  });
  quinellaPairPart.partnerGroups.forEach((group, fixedPartner) => {
    for (const line of buildPairPartnerFixedLine(
      "quinella",
      fixedPartner,
      group,
    )) {
      groupedLines.push({ betType: "quinella", order: group.order, line });
    }
  });

  secondGroups.forEach((group, second) => {
    for (const line of buildExactaSecondFlowLines(second, group)) {
      groupedLines.push({ betType: "exacta", order: group.order, line });
    }
  });

  firstGroups.forEach((group, first) => {
    for (const line of buildExactaFirstFlowLines(first, group)) {
      groupedLines.push({ betType: "exacta", order: group.order, line });
    }
  });

  tripleGroups.forEach((group, key) => {
    const [betType, axisText, secondText] = key.split(":");
    if (
      (betType === "trio" || betType === "trifecta") &&
      axisText &&
      secondText
    ) {
      for (const line of buildTripleLine(
        betType,
        Number.parseInt(axisText, 10),
        Number.parseInt(secondText, 10),
        group,
      )) {
        groupedLines.push({ betType, order: group.order, line });
      }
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
        betType: ticket.bet_type,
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
  race,
}: {
  tickets: LatestPredictionResponse["tickets"];
  isReference: boolean;
  race?: RaceDetail | null;
}) {
  if (tickets.length === 0) return null;
  const lines = buildPatInstructionLines(tickets);
  const totalRecommendedJpy = tickets.reduce(
    (sum, t) => sum + t.recommended_bet_unit,
    0,
  );
  const headingDesktop =
    race != null
      ? formatPatPanelRaceHeading(race)
      : isReference
        ? "PAT買い方（参考・購入非推奨）"
        : "PAT買い方指示 ― 場外でそのまま入力";
  const headingDesktopSub =
    race != null
      ? isReference
        ? "購入非推奨（参考表示）"
        : "場外 PAT でそのまま入力"
      : null;
  const headingMobile =
    race != null
      ? formatPatPanelRaceHeading(race)
      : isReference
        ? "PAT買い方（参考）"
        : "PAT買い方指示";
  return (
    <div
      className={
        isReference
          ? "rounded-md border border-amber-200 bg-amber-50/60 p-3"
          : "rounded-md border-2 border-emerald-200 bg-emerald-50/80 p-3"
      }
    >
      {race != null ? (
        <>
          <p className="text-foreground mb-1 hidden text-sm leading-snug font-semibold sm:block">
            {formatRaceDisplayName(race)}
          </p>
          <p className="text-foreground mb-1 hidden text-xs leading-snug font-semibold sm:block">
            {headingDesktop}
          </p>
          {headingDesktopSub ? (
            <p className="text-muted-foreground mb-2 hidden text-[10px] font-medium sm:block">
              {headingDesktopSub}
            </p>
          ) : null}
        </>
      ) : (
        <p className="text-muted-foreground mb-2 hidden text-xs font-semibold tracking-wide uppercase sm:block">
          {headingDesktop}
        </p>
      )}
      <div className="mb-2 space-y-1 sm:hidden">
        {race != null ? (
          <p className="text-foreground text-base leading-snug font-semibold">
            {formatRaceDisplayName(race)}
          </p>
        ) : null}
        <p className="text-foreground text-sm leading-snug font-semibold">
          {headingMobile}
        </p>
      </div>
      <div className="space-y-2 font-mono">
        {lines.map((line) => (
          <div
            key={line.key}
            className="flex flex-wrap items-baseline gap-2 rounded border bg-white/70 px-2 py-1.5"
          >
            <span className="text-foreground text-lg font-bold tracking-wide tabular-nums">
              {line.compact}
            </span>
            <span className="text-muted-foreground hidden text-xs sm:inline">
              {line.label}
            </span>
            <span className="text-muted-foreground ml-auto text-right text-xs sm:hidden">
              {getBetTypeLabel(line.betType)} {line.amountText}
            </span>
            <span className="ml-auto hidden text-xs sm:inline">
              {line.amountText}
            </span>
          </div>
        ))}
      </div>
      <div className="mt-2 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <span className="text-muted-foreground text-xs font-medium">
          合計購入金額（推奨投資の合計）
        </span>
        <span className="text-foreground font-mono text-sm font-semibold tabular-nums">
          {formatYen(totalRecommendedJpy)}
        </span>
      </div>
    </div>
  );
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
              <span className="font-mono font-semibold tabular-nums">
                {formatYen(evaluation.total_stake_jpy)}
              </span>
            </span>
            <span>
              損益{" "}
              <span
                className={cn(
                  "font-mono font-semibold tabular-nums",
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
              <span className="font-mono font-semibold tabular-nums">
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
              <div className="space-y-2 font-mono">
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
                <span className="text-foreground font-mono text-sm font-semibold tabular-nums">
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
          <div className="space-y-2 rounded border border-amber-300 bg-white/70 p-2">
            <div className="flex items-center gap-2">
              <p className="text-xs font-semibold">参考候補（見送り中）</p>
              <Badge variant="destructive" className="text-[10px]">
                購入非推奨
              </Badge>
            </div>
            {sortTicketsByRecoveryExpectation(prediction.reference_tickets).map(
              (ticket) => {
                const betLabel = getBetTypeLabel(ticket.bet_type);
                return (
                  <div
                    key={`ref-${buildTicketKey(ticket)}`}
                    className="rounded border border-amber-200 bg-amber-50/40 p-2"
                  >
                    <div className="space-y-1 sm:hidden">
                      <p className="text-xs leading-snug font-medium text-amber-950">
                        {formatTicketSelectionCompact(ticket)}
                      </p>
                      <p className="text-[11px] leading-relaxed text-amber-900">
                        {betLabel} 想定: {ticket.recommended_bet_unit}円 /
                        信頼度: {(ticket.confidence * 100).toFixed(1)}% /
                        期待指数: {ticket.expected_return_index.toFixed(2)}
                      </p>
                    </div>
                    <div className="hidden sm:block">
                      <p className="flex items-center gap-2 font-medium">
                        <span>{formatTicketSelection(ticket)}</span>
                        <Badge variant="secondary">{betLabel}</Badge>
                      </p>
                      <p className="text-xs text-amber-900">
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
        extended.objective_name);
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
          {summary.strategy_name}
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
            <span className="font-mono font-medium tabular-nums">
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
        <p className="mt-2 font-mono text-xs opacity-80">
          コード: {diagnostics.failure_code}
          {diagnostics.failure_detail_code
            ? ` / ${diagnostics.failure_detail_code}`
            : ""}
        </p>
      ) : null}
    </div>
  );
}
