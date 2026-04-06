import { cn } from "@/lib/utils";

/** レース番号バッジ: 次走 > data_division による色分け (テキストは白または黒でコントラスト確保) */
export function raceNumberBadgeClassName(
  isNextRace: boolean,
  dataDivision: string | null | undefined,
): string {
  const base =
    "inline-flex h-8 min-w-12 items-center justify-center rounded-md border px-2 text-xs font-semibold";
  if (isNextRace) {
    return cn(
      base,
      "border-amber-700/45 bg-amber-400 text-black",
      "dark:border-amber-500 dark:bg-amber-500 dark:text-black",
    );
  }
  const d = (dataDivision ?? "").trim();
  if (d === "1" || d === "2") {
    return cn(
      base,
      "border-blue-950/35 bg-[#4169E1] text-white",
      "dark:border-blue-200/25 dark:bg-[#4169E1] dark:text-white",
    );
  }
  if (/^[3-7]$/.test(d)) {
    return cn(
      base,
      "border-red-950/40 bg-red-600 text-white",
      "dark:border-red-300/30 dark:bg-red-700 dark:text-white",
    );
  }
  return cn(base, "border-border bg-muted text-foreground");
}
