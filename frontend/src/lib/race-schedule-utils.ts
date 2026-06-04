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

interface RaceCourseRow {
  course_cd: string;
  course_name: string;
  race_id: string;
  race_number: number;
}

export interface CourseNavTarget {
  courseCd: string;
  courseName: string;
  raceId: string;
}

/** 競馬場切替時の遷移先: 同一 R があればそれ、なければ当該場の先頭 R。 */
export function pickRaceForCourseSwitch(
  targetCourseRaces: readonly Pick<RaceCourseRow, "race_id" | "race_number">[],
  currentRaceNumber: number,
): Pick<RaceCourseRow, "race_id"> | null {
  if (targetCourseRaces.length === 0) {
    return null;
  }
  const sorted = [...targetCourseRaces].sort(
    (a, b) => a.race_number - b.race_number,
  );
  return (
    sorted.find((race) => race.race_number === currentRaceNumber) ?? sorted[0]
  );
}

/**
 * 同日開催の前後競馬場ナビ先。
 * 競馬場コード昇順（レース一覧タブと同順）で隣接場を解決する。
 */
export function resolveAdjacentCourseNav(
  sameDayRaces: readonly RaceCourseRow[],
  currentCourseCd: string,
  currentRaceNumber: number,
): { prevCourse: CourseNavTarget | null; nextCourse: CourseNavTarget | null } {
  const grouped = new Map<
    string,
    { courseName: string; races: RaceCourseRow[] }
  >();
  for (const race of sameDayRaces) {
    const existing = grouped.get(race.course_cd);
    if (existing) {
      existing.races.push(race);
    } else {
      grouped.set(race.course_cd, {
        courseName: race.course_name,
        races: [race],
      });
    }
  }

  const sortedCourseCodes = Array.from(grouped.keys()).sort();
  if (sortedCourseCodes.length < 2) {
    return { prevCourse: null, nextCourse: null };
  }

  const currentIdx = sortedCourseCodes.indexOf(currentCourseCd);
  if (currentIdx < 0) {
    return { prevCourse: null, nextCourse: null };
  }

  const buildTarget = (courseCd: string): CourseNavTarget | null => {
    const group = grouped.get(courseCd);
    if (!group) {
      return null;
    }
    const targetRace = pickRaceForCourseSwitch(group.races, currentRaceNumber);
    if (!targetRace) {
      return null;
    }
    return {
      courseCd,
      courseName: group.courseName,
      raceId: targetRace.race_id,
    };
  };

  return {
    prevCourse:
      currentIdx > 0 ? buildTarget(sortedCourseCodes[currentIdx - 1]!) : null,
    nextCourse:
      currentIdx < sortedCourseCodes.length - 1
        ? buildTarget(sortedCourseCodes[currentIdx + 1]!)
        : null,
  };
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
