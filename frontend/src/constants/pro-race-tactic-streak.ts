/** PRO 戦術別最大連敗指標（UI-19 · 過去検証） */

export type ProRaceTacticStreakRow = {
  key: string;
  label: string;
  maxLosingStreakBets: number | null;
  maxLosingStreakRaces: number | null;
  longestSlumpDays: number | null;
};

export type ProRaceTacticStreakReference = {
  available: boolean;
  reason: string | null;
  note: string | null;
  rows: ProRaceTacticStreakRow[];
};

export const PRO_RACE_TACTIC_STREAK_COPY = {
  hintTitle: "想定最大連敗（過去検証）",
  raceUnit: "レース",
  betUnit: "購入",
  dayUnit: "日",
  unavailable: "過去検証データを読み込めない",
  missingTactic: "この戦術の過去検証データは未整備",
  disclaimer:
    "数値は過去の検証結果であり、今後も同じとは限らない。配分は自動では変わらない。",
} as const;

function toNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

export function parseProRaceTacticStreakReference(
  raw: unknown,
): ProRaceTacticStreakReference | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const block = raw as Record<string, unknown>;
  const rowsRaw = block.rows;
  const rows: ProRaceTacticStreakRow[] = Array.isArray(rowsRaw)
    ? rowsRaw
        .map((item): ProRaceTacticStreakRow | null => {
          if (!item || typeof item !== "object") {
            return null;
          }
          const row = item as Record<string, unknown>;
          const key = typeof row.key === "string" ? row.key : "";
          if (!key) {
            return null;
          }
          return {
            key,
            label: typeof row.label === "string" ? row.label : key,
            maxLosingStreakBets: toNumber(row.max_losing_streak_bets),
            maxLosingStreakRaces: toNumber(row.max_losing_streak_races),
            longestSlumpDays: toNumber(row.longest_slump_days),
          };
        })
        .filter((row): row is ProRaceTacticStreakRow => row != null)
    : [];

  return {
    available: Boolean(block.available) && rows.length > 0,
    reason: typeof block.reason === "string" ? block.reason : null,
    note: typeof block.note === "string" ? block.note : null,
    rows,
  };
}

export function resolveProRaceTacticStreakRow(
  reference: ProRaceTacticStreakReference | null | undefined,
  tacticKey: string,
): ProRaceTacticStreakRow | null {
  if (!reference?.available) {
    return null;
  }
  const direct = reference.rows.find((row) => row.key === tacticKey);
  if (direct) {
    return direct;
  }
  if (tacticKey === "focus") {
    return reference.rows.find((row) => row.key === "gamble") ?? null;
  }
  return null;
}

export function formatProRaceTacticStreakSummary(
  row: ProRaceTacticStreakRow | null,
): string | null {
  if (!row) {
    return null;
  }
  const parts: string[] = [];
  if (row.maxLosingStreakRaces != null) {
    parts.push(
      `最大 ${row.maxLosingStreakRaces} ${PRO_RACE_TACTIC_STREAK_COPY.raceUnit}`,
    );
  }
  if (row.maxLosingStreakBets != null) {
    parts.push(
      `最大 ${row.maxLosingStreakBets} ${PRO_RACE_TACTIC_STREAK_COPY.betUnit}`,
    );
  }
  if (row.longestSlumpDays != null) {
    parts.push(
      `最長低迷 ${row.longestSlumpDays} ${PRO_RACE_TACTIC_STREAK_COPY.dayUnit}`,
    );
  }
  return parts.length > 0 ? parts.join(" · ") : null;
}
