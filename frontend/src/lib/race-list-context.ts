const STORAGE_KEY = "vanguard.race-list-context";

export interface RaceListContext {
  date: string;
  course?: string;
}

/** レース一覧の date/course を sessionStorage に保持する（他画面から戻る際の復元用）。 */
export function readRaceListContext(): RaceListContext | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw) as RaceListContext;
    const date = parsed.date?.trim();
    if (!date) {
      return null;
    }
    const course = parsed.course?.trim();
    return course ? { date, course } : { date };
  } catch {
    return null;
  }
}

export function writeRaceListContext(context: RaceListContext): void {
  if (typeof window === "undefined") {
    return;
  }
  const date = context.date.trim();
  if (!date) {
    return;
  }
  const course = context.course?.trim();
  const payload: RaceListContext = course ? { date, course } : { date };
  try {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
  } catch {
    // sessionStorage が使えない環境では無視する
  }
}
