import { useSyncExternalStore } from "react";

const STORAGE_KEY = "vanguard.race-list-context";
const RACE_LIST_CONTEXT_CHANGE = "race-list-context-change";

export interface RaceListContext {
  date: string;
  course?: string;
}

let raceListContextCache: {
  raw: string | null;
  context: RaceListContext | null;
} | null = null;

function invalidateRaceListContextCache(): void {
  raceListContextCache = null;
}

function parseRaceListContextRaw(raw: string | null): RaceListContext | null {
  if (!raw) {
    return null;
  }
  try {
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

/** レース一覧の date/course を sessionStorage に保持する（他画面から戻る際の復元用）。 */
export function readRaceListContext(): RaceListContext | null {
  if (typeof window === "undefined") {
    return null;
  }
  const raw = sessionStorage.getItem(STORAGE_KEY);
  if (raceListContextCache != null && raceListContextCache.raw === raw) {
    return raceListContextCache.context;
  }
  const context = parseRaceListContextRaw(raw);
  raceListContextCache = { raw, context };
  return context;
}

export function subscribeRaceListContext(
  onStoreChange: () => void,
): () => void {
  const handler = () => onStoreChange();
  window.addEventListener(RACE_LIST_CONTEXT_CHANGE, handler);
  return () => window.removeEventListener(RACE_LIST_CONTEXT_CHANGE, handler);
}

export function getRaceListContextServerSnapshot(): RaceListContext | null {
  return null;
}

/** SSR と hydration で sessionStorage を読まず、クライアント確定後に同期する。 */
export function useRaceListContext(): RaceListContext | null {
  return useSyncExternalStore(
    subscribeRaceListContext,
    readRaceListContext,
    getRaceListContextServerSnapshot,
  );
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
    invalidateRaceListContextCache();
    window.dispatchEvent(new Event(RACE_LIST_CONTEXT_CHANGE));
  } catch {
    // sessionStorage が使えない環境では無視する
  }
}
