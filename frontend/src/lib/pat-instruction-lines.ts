import { getBetTypeLabel } from "@/lib/bet-types";
import {
  buildTicketKey,
  formatPatInstruction,
  formatYen,
  PAT_HYPHEN_HORSE_SEP,
  PAT_ORDERED_HORSE_SEP,
} from "@/lib/format-utils";
import type { LatestPredictionResponse } from "@/lib/types";

export type PatInstructionLine = {
  key: string;
  compact: string;
  label: string;
  amountText: string;
  betType: BetType;
};

type BetType = LatestPredictionResponse["tickets"][number]["bet_type"];

/** 1点のみのときは「1,200円」、複数点のときは「各1,200円」 */
function formatPatAmountText(unit: number, purchaseCount: number): string {
  const yenLabel = formatYen(unit);
  return purchaseCount > 1 ? `各${yenLabel}` : yenLabel;
}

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
        amountText: formatPatAmountText(
          group.units[0]!,
          isSecondFlow ? sortedSecond.length : 1,
        ),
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
        amountText: formatPatAmountText(
          unit,
          isSecondFlow ? sortedSecond.length : 1,
        ),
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
        amountText: formatPatAmountText(
          group.units[0]!,
          isFirstFlow ? sortedFirst.length : 1,
        ),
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
        amountText: formatPatAmountText(
          unit,
          isFirstFlow ? sortedFirst.length : 1,
        ),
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
          amountText: formatPatAmountText(group.units[0]!, 1),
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
        amountText: formatPatAmountText(group.units[0]!, sortedPartners.length),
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
          amountText: formatPatAmountText(unit, 1),
          betType,
        };
      }
      const partnerText = sortedPartners.join(",");
      return {
        key: `pat-${betType}-${axis}-u${unit}`,
        compact: `${axis}${connector}${partnerText}`,
        label: `${betTypeLabel} 軸${axis}番${connector}相手${partnerText}番`,
        amountText: formatPatAmountText(unit, sortedPartners.length),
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
          amountText: formatPatAmountText(group.units[0]!, 1),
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
        amountText: formatPatAmountText(group.units[0]!, sortedAxes.length),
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
          amountText: formatPatAmountText(unit, 1),
          betType,
        };
      }
      const axesText = sortedAxes.join(",");
      return {
        key: `pat-${betType}-pfx${fixedPartner}-u${unit}-${axesText}`,
        compact: `${axesText}${connector}${fixedPartner}`,
        label: `${betTypeLabel} 軸${fixedPartner}番${connector}相手${axesText}番`,
        amountText: formatPatAmountText(unit, sortedAxes.length),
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
        amountText: formatPatAmountText(
          group.units[0]!,
          sortedSelections.length,
        ),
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
        amountText: formatPatAmountText(unit, nums.length),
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
        amountText: formatPatAmountText(group.units[0]!, sortedThirds.length),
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
        amountText: formatPatAmountText(unit, thirds.length),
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

export function buildPatInstructionLines(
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
        amountText: formatPatAmountText(ticket.recommended_bet_unit, 1),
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
