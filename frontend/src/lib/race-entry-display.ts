import { fetchRaceSnapshotOddsByMinute } from "./api-client";
import {
  formatRaceEntryTableAsOfParenthetical,
  formatRaceEntryTableDbFreshnessParenthetical,
} from "./format-utils";
import { isRaceResultConfirmed } from "./race-number-badge";
import type { LatestPredictionResponse, RaceDetail, RaceEntry } from "./types";

export type RaceEntryFallbackNotice = "none" | "partial_odds" | "unavailable";

export type RaceEntryDisplayState = {
  entries: RaceEntry[];
  headingParenthetical: string;
  fallbackNotice: RaceEntryFallbackNotice;
};

function normalizeOddsByHorseAndMinute(
  raw: Record<string, Record<string, number>> | undefined,
): Record<number, Record<number, number>> {
  if (!raw) {
    return {};
  }
  const result: Record<number, Record<number, number>> = {};
  for (const [horseKey, minutes] of Object.entries(raw)) {
    const horseNumber = Number(horseKey);
    if (!Number.isFinite(horseNumber)) {
      continue;
    }
    const minuteMap: Record<number, number> = {};
    for (const [minuteKey, odds] of Object.entries(minutes)) {
      const minute = Number(minuteKey);
      if (Number.isFinite(minute) && odds > 0) {
        minuteMap[minute] = odds;
      }
    }
    if (Object.keys(minuteMap).length > 0) {
      result[horseNumber] = minuteMap;
    }
  }
  return result;
}

function derivePopularityFromWinOdds(entries: RaceEntry[]): RaceEntry[] {
  const ranked = entries
    .map((entry, index) => ({ index, odds: entry.odds }))
    .filter(
      (row): row is { index: number; odds: number } =>
        row.odds != null && row.odds > 0,
    )
    .sort((a, b) => a.odds - b.odds);
  if (ranked.length === 0) {
    return entries;
  }
  const result = entries.map((entry) => ({ ...entry }));
  let nextRank = 1;
  let tieStart = 0;
  while (tieStart < ranked.length) {
    const tieOdds = ranked[tieStart].odds;
    let tieEnd = tieStart + 1;
    while (tieEnd < ranked.length && ranked[tieEnd].odds === tieOdds) {
      tieEnd += 1;
    }
    for (let i = tieStart; i < tieEnd; i += 1) {
      result[ranked[i].index] = {
        ...result[ranked[i].index],
        popularity: nextRank,
      };
    }
    nextRank += tieEnd - tieStart;
    tieStart = tieEnd;
  }
  return result;
}

function applySnapshotOddsToEntries(
  entries: RaceEntry[],
  oddsByHorseAndMinute: Record<number, Record<number, number>>,
  appliedMinutesBefore: number,
): RaceEntry[] {
  const withOdds = entries.map((entry) => {
    const byMinute = oddsByHorseAndMinute[entry.horse_number];
    if (!byMinute) {
      return entry;
    }
    const appliedOdds = byMinute[appliedMinutesBefore];
    if (appliedOdds == null || appliedOdds <= 0) {
      return entry;
    }
    return { ...entry, odds: appliedOdds };
  });
  return derivePopularityFromWinOdds(withOdds);
}

function hasAnyAppliedOdds(
  entries: RaceEntry[],
  oddsByHorseAndMinute: Record<number, Record<number, number>>,
  appliedMinutesBefore: number,
): boolean {
  return entries.some((entry) => {
    const odds =
      oddsByHorseAndMinute[entry.horse_number]?.[appliedMinutesBefore];
    return odds != null && odds > 0;
  });
}

/**
 * 結果確定後は entry_snapshot の着順だけ DB 最新値で上書きする。
 * オッズ・人気・馬体重等の予測時点データは snapshot のまま維持する。
 */
export function overlayConfirmedFinishPositions(
  snapshotEntries: RaceEntry[],
  liveEntries: RaceEntry[],
  resultConfirmed: boolean | null | undefined,
): RaceEntry[] {
  if (!isRaceResultConfirmed(resultConfirmed)) {
    return snapshotEntries;
  }
  const finishByHorse = new Map<number, number>();
  for (const entry of liveEntries) {
    if (entry.finish_position != null) {
      finishByHorse.set(entry.horse_number, entry.finish_position);
    }
  }
  if (finishByHorse.size === 0) {
    return snapshotEntries;
  }
  return snapshotEntries.map((entry) => {
    const finishPosition = finishByHorse.get(entry.horse_number);
    if (finishPosition == null) {
      return entry;
    }
    return { ...entry, finish_position: finishPosition };
  });
}

function resolveSnapshotEntryDisplayState(
  race: RaceDetail,
  prediction: LatestPredictionResponse,
): RaceEntryDisplayState {
  return {
    entries: overlayConfirmedFinishPositions(
      prediction.entry_snapshot ?? [],
      race.entries,
      race.result_confirmed,
    ),
    headingParenthetical: formatRaceEntryTableAsOfParenthetical(prediction),
    fallbackNotice: "none",
  };
}

/** entry_snapshot あり / 未予測のみ同期解決。フォールバック要否は null。 */
export function resolveRaceEntryDisplayStateSync(
  race: RaceDetail,
  prediction: LatestPredictionResponse | null,
): RaceEntryDisplayState | null {
  if (prediction?.entry_snapshot && prediction.entry_snapshot.length > 0) {
    return resolveSnapshotEntryDisplayState(race, prediction);
  }
  if (!prediction) {
    return {
      entries: race.entries,
      headingParenthetical: formatRaceEntryTableDbFreshnessParenthetical(race),
      fallbackNotice: "none",
    };
  }
  return null;
}

/**
 * 表示中予測の entry_snapshot を優先し、無いときは DB + 分前オッズ再構成を試みる。
 */
export async function resolveRaceEntryDisplayState(
  race: RaceDetail,
  prediction: LatestPredictionResponse | null,
): Promise<RaceEntryDisplayState> {
  if (!prediction) {
    return {
      entries: race.entries,
      headingParenthetical: formatRaceEntryTableDbFreshnessParenthetical(race),
      fallbackNotice: "none",
    };
  }

  const headingParenthetical =
    formatRaceEntryTableAsOfParenthetical(prediction);

  if (prediction.entry_snapshot && prediction.entry_snapshot.length > 0) {
    return resolveSnapshotEntryDisplayState(race, prediction);
  }

  const applied = prediction.applied_minutes_before;
  if (applied != null && applied >= 0) {
    try {
      const oddsPayload = await fetchRaceSnapshotOddsByMinute(race.race_id);
      const oddsMap = normalizeOddsByHorseAndMinute(
        oddsPayload.odds_by_horse_and_minute,
      );
      if (hasAnyAppliedOdds(race.entries, oddsMap, applied)) {
        return {
          entries: applySnapshotOddsToEntries(race.entries, oddsMap, applied),
          headingParenthetical,
          fallbackNotice: "partial_odds",
        };
      }
    } catch {
      // 再構成不可時は最新 DB へフォールバック
    }
  }

  return {
    entries: race.entries,
    headingParenthetical,
    fallbackNotice: "unavailable",
  };
}
