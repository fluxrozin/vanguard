import type { LatestPredictionResponse, PredictionTicket } from "@/lib/types";

/** Vanguard 独自の推奨印（netkeiba 印とは無関係） */
export type VanguardPredictionMark = "◎" | "○" | "△";

export function vanguardPredictionMarkAriaLabel(
  mark: VanguardPredictionMark | null,
): string {
  if (mark === "◎") {
    return "本推奨の軸";
  }
  if (mark === "○") {
    return "本推奨の相手";
  }
  if (mark === "△") {
    return "参考";
  }
  return "推奨なし";
}

function accumulateTicketHorses(
  tickets: PredictionTicket[],
  primaryStake: Map<number, number>,
  betHorses: Set<number>,
): void {
  for (const ticket of tickets) {
    betHorses.add(ticket.horse_number);
    primaryStake.set(
      ticket.horse_number,
      (primaryStake.get(ticket.horse_number) ?? 0) +
        ticket.recommended_bet_unit,
    );
    if (ticket.horse_number_2 != null) {
      betHorses.add(ticket.horse_number_2);
    }
    if (ticket.horse_number_3 != null) {
      betHorses.add(ticket.horse_number_3);
    }
  }
}

function pickPrimaryHorse(primaryStake: Map<number, number>): number | null {
  let bestHorse: number | null = null;
  let bestStake = -1;
  for (const [horseNumber, stake] of primaryStake) {
    if (stake > bestStake) {
      bestStake = stake;
      bestHorse = horseNumber;
    }
  }
  return bestHorse;
}

/**
 * 表示中予測 run から馬番ごとの Vanguard 推奨印を導出する。
 *
 * - ◎: 本推奨チケットの軸（`horse_number`）のうち推奨額合計最大
 * - ○: 本推奨に含まれるが ◎ 以外
 * - △: 見送り時の参考券のみに含まれる
 */
export function buildVanguardPredictionMarksByHorse(
  prediction: LatestPredictionResponse,
): Map<number, VanguardPredictionMark> {
  const result = new Map<number, VanguardPredictionMark>();
  const isBet = prediction.decision === "BET";
  const betTickets = isBet ? prediction.tickets : [];
  const referenceTickets =
    !isBet && prediction.reference_tickets?.length
      ? prediction.reference_tickets
      : [];

  const primaryStake = new Map<number, number>();
  const betHorses = new Set<number>();
  const referenceHorses = new Set<number>();

  accumulateTicketHorses(betTickets, primaryStake, betHorses);
  for (const ticket of referenceTickets) {
    referenceHorses.add(ticket.horse_number);
    if (ticket.horse_number_2 != null) {
      referenceHorses.add(ticket.horse_number_2);
    }
    if (ticket.horse_number_3 != null) {
      referenceHorses.add(ticket.horse_number_3);
    }
  }

  const primaryHorse = pickPrimaryHorse(primaryStake);

  const horseNumbers = new Set<number>([...betHorses, ...referenceHorses]);

  for (const horseNumber of horseNumbers) {
    let mark: VanguardPredictionMark | null = null;
    if (betHorses.has(horseNumber)) {
      mark = horseNumber === primaryHorse ? "◎" : "○";
    } else if (referenceHorses.has(horseNumber)) {
      mark = "△";
    }
    if (mark != null) {
      result.set(horseNumber, mark);
    }
  }

  return result;
}

export function getVanguardPredictionMark(
  marksByHorse: Map<number, VanguardPredictionMark>,
  horseNumber: number,
): VanguardPredictionMark | null {
  return marksByHorse.get(horseNumber) ?? null;
}

/** 予想列を出すか（予測 run が読み込まれている） */
export function shouldShowPredictionMarkColumn(
  prediction: LatestPredictionResponse | null | undefined,
): prediction is LatestPredictionResponse {
  return prediction != null;
}
