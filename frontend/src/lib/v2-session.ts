/** P17 v2 UI — セッション宣言（PRO / PLAY vessel）のクライアント保持。 */

export type V2Vessel = "pro" | "play";

const STORAGE_KEY = "vanguard.v2.session";

export interface V2SessionState {
  vessel: V2Vessel;
  /** PLAY 時: POST /api/play/sessions で発行 */
  playSessionId?: string;
  declaredAt: string;
}

function isV2SessionState(value: unknown): value is V2SessionState {
  if (!value || typeof value !== "object") {
    return false;
  }
  const candidate = value as Partial<V2SessionState>;
  return (
    (candidate.vessel === "pro" || candidate.vessel === "play") &&
    typeof candidate.declaredAt === "string"
  );
}

let sessionSnapshotCache: {
  raw: string | null;
  state: V2SessionState | null;
} | null = null;

function invalidateSessionSnapshotCache(): void {
  sessionSnapshotCache = null;
}

function parseV2SessionRaw(raw: string | null): V2SessionState | null {
  if (!raw) {
    return null;
  }
  try {
    const parsed: unknown = JSON.parse(raw);
    return isV2SessionState(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

/** sessionStorage の内容を読む。同一 raw 文字列では同一オブジェクト参照を返す（useSyncExternalStore 用）。 */
export function readV2Session(): V2SessionState | null {
  if (typeof window === "undefined") {
    return null;
  }
  const raw = window.sessionStorage.getItem(STORAGE_KEY);
  if (sessionSnapshotCache != null && sessionSnapshotCache.raw === raw) {
    return sessionSnapshotCache.state;
  }
  const state = parseV2SessionRaw(raw);
  sessionSnapshotCache = { raw, state };
  return state;
}

export function writeV2Session(state: V2SessionState): void {
  if (typeof window === "undefined") {
    return;
  }
  window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  invalidateSessionSnapshotCache();
  window.dispatchEvent(new Event("v2-session-change"));
}

export function clearV2Session(): void {
  if (typeof window === "undefined") {
    return;
  }
  window.sessionStorage.removeItem(STORAGE_KEY);
  invalidateSessionSnapshotCache();
  window.dispatchEvent(new Event("v2-session-change"));
}

export function declareProSession(): V2SessionState {
  const state: V2SessionState = {
    vessel: "pro",
    declaredAt: new Date().toISOString(),
  };
  writeV2Session(state);
  return state;
}

export function declarePlaySession(playSessionId: string): V2SessionState {
  const state: V2SessionState = {
    vessel: "play",
    playSessionId,
    declaredAt: new Date().toISOString(),
  };
  writeV2Session(state);
  return state;
}
