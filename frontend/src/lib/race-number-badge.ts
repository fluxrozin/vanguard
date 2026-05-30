import { cn } from "@/lib/utils";

/** レース番号バッジの operational 状態（netkeiba 同型: 赤=確定 / 青=未確定） */
export type RaceNumberBadgeOperationalState =
  | "next"
  | "confirmed"
  | "pending"
  | "default";

/** API の result_confirmed を正本とする結果確定判定 */
export function isRaceResultConfirmed(
  resultConfirmed: boolean | null | undefined,
): boolean {
  return resultConfirmed === true;
}

/**
 * レース番号バッジの operational 状態を決定する。
 *
 * - next: 当日の次走レース（最優先）
 * - confirmed: result_confirmed=true（または data_division 3–7 のフォールバック）
 * - pending: 未確定かつ data_division 1/2
 */
export function resolveRaceNumberBadgeOperationalState(
  isNextRace: boolean,
  dataDivision: string | null | undefined,
  resultConfirmed?: boolean | null,
): RaceNumberBadgeOperationalState {
  if (isNextRace) {
    return "next";
  }
  if (resultConfirmed === true) {
    return "confirmed";
  }
  const d = (dataDivision ?? "").trim();
  if (d === "1" || d === "2") {
    return "pending";
  }
  if (/^[3-7]$/.test(d)) {
    return "confirmed";
  }
  return "default";
}

/** operational 状態に対応する配色クラス（サイズは含まない） */
export function raceNumberBadgeOperationalColorClassName(
  state: RaceNumberBadgeOperationalState,
): string {
  switch (state) {
    case "next":
      return cn(
        "border-amber-700/45 bg-amber-400 text-black",
        "dark:border-amber-500 dark:bg-amber-500 dark:text-black",
      );
    case "confirmed":
      return cn(
        "border-red-950/40 bg-red-600 text-white",
        "dark:border-red-300/30 dark:bg-red-700 dark:text-white",
      );
    case "pending":
      return cn(
        "border-blue-950/35 bg-[#4169E1] text-white",
        "dark:border-blue-200/25 dark:bg-[#4169E1] dark:text-white",
      );
    default:
      return cn("border-border bg-muted text-foreground");
  }
}

export function raceNumberBadgeOperationalClassName(
  isNextRace: boolean,
  dataDivision: string | null | undefined,
  resultConfirmed?: boolean | null,
): string {
  return raceNumberBadgeOperationalColorClassName(
    resolveRaceNumberBadgeOperationalState(
      isNextRace,
      dataDivision,
      resultConfirmed,
    ),
  );
}

/** レース番号バッジ: 次走 > result_confirmed / data_division による色分け */
export function raceNumberBadgeClassName(
  isNextRace: boolean,
  dataDivision: string | null | undefined,
  resultConfirmed?: boolean | null,
): string {
  const base =
    "inline-flex h-8 w-12 items-center justify-center rounded-md border px-2 text-xs font-semibold tabular-nums";
  return cn(
    base,
    raceNumberBadgeOperationalClassName(
      isNextRace,
      dataDivision,
      resultConfirmed,
    ),
  );
}
