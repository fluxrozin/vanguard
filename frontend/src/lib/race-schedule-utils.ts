import { isSameDay, parse, setHours, setMinutes } from "date-fns";

/** 発走日時（ローカル）を解釈する。形式不正時は null。 */
export function raceStartLocal(
  raceDateYmd: string,
  startTime: string,
): Date | null {
  const trimmed = startTime.trim();
  const m = /^(\d{1,2}):(\d{2})$/.exec(trimmed);
  if (!m) return null;
  const hh = Number(m[1]);
  const mm = Number(m[2]);
  if (!Number.isFinite(hh) || !Number.isFinite(mm)) return null;
  const base = parse(raceDateYmd, "yyyy-MM-dd", new Date());
  if (Number.isNaN(base.getTime())) return null;
  return setMinutes(setHours(base, hh), mm);
}

export function isRaceListingToday(dateYmd: string): boolean {
  return isSameDay(parse(dateYmd, "yyyy-MM-dd", new Date()), new Date());
}

interface RaceScheduleRow {
  race_id: string;
  start_time: string;
  race_number: number;
}

/**
 * 当日一覧で「次のレース」の race_id。該当なし・当日以外は null。
 */
export function computeNextRaceId(
  races: readonly RaceScheduleRow[],
  dateYmd: string,
): string | null {
  if (!isRaceListingToday(dateYmd) || races.length === 0) {
    return null;
  }
  const sorted = [...races].sort((a, b) => a.race_number - b.race_number);
  const now = new Date();
  for (const r of sorted) {
    const dt = raceStartLocal(dateYmd, r.start_time);
    if (dt && dt > now) {
      return r.race_id;
    }
  }
  return null;
}
