/** レース詳細「予測実行」周りの UI 状態（localStorage） */

export const SINGLE_RACE_OPT_ACCORDION_VALUE = "single-race-opt" as const;

export type RacePredictUiStrategyMode = "long_horizon" | "single_race_opt";

export type RacePredictUiPresetKey =
  | "conservative"
  | "standard"
  | "diversify"
  | "aggressive"
  | "gamble";

const STORAGE_KEY = "vanguard:race-predict-ui-prefs";
const PREFS_VERSION = 1;

const STRATEGY_MODES = new Set<RacePredictUiStrategyMode>([
  "long_horizon",
  "single_race_opt",
]);

const PRESET_KEYS = new Set<RacePredictUiPresetKey>([
  "conservative",
  "standard",
  "diversify",
  "aggressive",
  "gamble",
]);

export type RacePredictUiPrefsPayload = {
  strategy_mode: RacePredictUiStrategyMode;
  single_race_preset: RacePredictUiPresetKey;
  /** 空文字はアコーディオンを閉じた状態 */
  single_race_accordion: typeof SINGLE_RACE_OPT_ACCORDION_VALUE | "";
};

type StoredV1 = {
  v: number;
  strategy_mode?: unknown;
  single_race_preset?: unknown;
  single_race_accordion?: unknown;
};

function isAccordionValue(
  value: unknown,
): value is typeof SINGLE_RACE_OPT_ACCORDION_VALUE | "" {
  return value === "" || value === SINGLE_RACE_OPT_ACCORDION_VALUE;
}

function isStrategyMode(value: unknown): value is RacePredictUiStrategyMode {
  return (
    typeof value === "string" &&
    STRATEGY_MODES.has(value as RacePredictUiStrategyMode)
  );
}

function isPresetKey(value: unknown): value is RacePredictUiPresetKey {
  return (
    typeof value === "string" &&
    PRESET_KEYS.has(value as RacePredictUiPresetKey)
  );
}

/** 保存済みの UI 設定を読み込む。不正な場合は null */
export function loadRacePredictUiPrefs(): RacePredictUiPrefsPayload | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    const rawText = window.localStorage.getItem(STORAGE_KEY);
    if (rawText == null || rawText === "") {
      return null;
    }
    const parsed = JSON.parse(rawText) as StoredV1;
    if (parsed.v !== PREFS_VERSION) {
      return null;
    }
    if (
      !isStrategyMode(parsed.strategy_mode) ||
      !isPresetKey(parsed.single_race_preset) ||
      !isAccordionValue(parsed.single_race_accordion)
    ) {
      return null;
    }
    return {
      strategy_mode: parsed.strategy_mode,
      single_race_preset: parsed.single_race_preset,
      single_race_accordion: parsed.single_race_accordion,
    };
  } catch {
    return null;
  }
}

/** UI 設定を保存する */
export function saveRacePredictUiPrefs(prefs: RacePredictUiPrefsPayload): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ v: PREFS_VERSION, ...prefs }),
    );
  } catch {
    // 容量超過・プライベートモード等は握り潰す
  }
}
