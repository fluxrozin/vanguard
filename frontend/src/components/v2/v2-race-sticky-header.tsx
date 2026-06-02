import Link from "next/link";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { RaceNumberBadge } from "@/components/v2/race-number-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  formatRaceDisplayName,
  formatRaceStickyHeaderConditionLine,
  formatRaceStickyHeaderMetaBase,
  formatRaceStickyHeaderRaceSubtitle,
  gradeColors,
} from "@/lib/format-utils";
import type { RaceDetail, RaceSummary } from "@/lib/types";
import { cn } from "@/lib/utils";

interface V2RaceStickyHeaderProps {
  race: RaceDetail;
  vessel: "pro" | "play";
  prevRace: RaceSummary | null;
  nextRace: RaceSummary | null;
  buildSiblingHref: (raceId: string) => string;
  /** 当日の次走レースか（R バッジ operational 色用） */
  isNextRace?: boolean;
  /** Dev: 左右マージンを最小化 */
  compactMargins?: boolean;
  className?: string;
}

/**
 * レース詳細のスクロール追従ヘッダ（2 行）。
 *
 * 1 行目: 日時 + 開催表記 +（md 以上）条件行（クラス・年齢・牝限定等）
 * 2 行目: R バッジ + レース名（2 段: 名称 + 芝/ダ・距離・コース・頭数・天候・馬場）+ グレード + 前後レース
 */
export function V2RaceStickyHeader({
  race,
  vessel,
  prevRace,
  nextRace,
  buildSiblingHref,
  isNextRace = false,
  compactMargins = false,
  className,
}: V2RaceStickyHeaderProps) {
  const isPlay = vessel === "play";
  const metaBase = formatRaceStickyHeaderMetaBase(race);
  const conditionLine = formatRaceStickyHeaderConditionLine(race);
  const raceSubtitle = formatRaceStickyHeaderRaceSubtitle(race);
  const metaAriaLabel = conditionLine
    ? `${metaBase}\u3000${conditionLine}`
    : metaBase;
  const gradeLabel = race.grade?.trim() ?? "";

  return (
    <div
      className={cn(
        "bg-background sticky top-[var(--v2-site-header-height)] z-30 -mt-px w-full border-t-0 border-b",
        isPlay && "border-vg-play-primary/20",
        className,
      )}
    >
      <div
        className={cn(
          "space-y-2 py-3",
          compactMargins ? "px-0" : "px-4 md:px-0",
        )}
      >
        <p
          className="text-muted-foreground truncate text-sm md:overflow-visible md:whitespace-normal"
          aria-label={metaAriaLabel}
        >
          <span className="font-numeric tabular-nums">{metaBase}</span>
          {conditionLine ? (
            <span className="hidden md:inline">
              {"\u3000"}
              {conditionLine}
            </span>
          ) : null}
        </p>

        <div className="flex min-w-0 items-center gap-3">
          <RaceNumberBadge
            colorMode="operational"
            isNextRace={isNextRace}
            dataDivision={race.data_division}
            resultConfirmed={race.result_confirmed}
            size="lg"
            label={race.race_number}
            className="h-10 w-12 text-xl"
          />
          <div className="flex min-w-0 flex-1 flex-col gap-0.5">
            <div className="flex min-w-0 items-center gap-2">
              <h1 className="min-w-0 truncate text-lg font-semibold">
                {formatRaceDisplayName(race)}
              </h1>
              {gradeLabel ? (
                <Badge
                  className={cn(
                    "shrink-0",
                    gradeColors[gradeLabel] ?? "bg-gray-500 text-white",
                  )}
                >
                  {gradeLabel}
                </Badge>
              ) : null}
            </div>
            <p
              className="text-muted-foreground font-numeric truncate text-xs tabular-nums"
              aria-label={raceSubtitle}
            >
              {raceSubtitle}
            </p>
          </div>
          <div className="ml-auto flex shrink-0 items-center gap-1.5">
            <Button
              variant="outline"
              size="sm"
              asChild
              disabled={!prevRace}
              aria-label="前のレース"
            >
              {prevRace ? (
                <Link href={buildSiblingHref(prevRace.race_id)}>
                  <ArrowLeft className="hidden size-4 md:block" />
                  <span className="font-numeric tabular-nums">
                    {prevRace.race_number}R
                  </span>
                </Link>
              ) : (
                <span aria-disabled="true" className="opacity-40">
                  <ArrowLeft className="hidden size-4 md:block" />
                  <span>前</span>
                </span>
              )}
            </Button>
            <Button
              variant="outline"
              size="sm"
              asChild
              disabled={!nextRace}
              aria-label="次のレース"
            >
              {nextRace ? (
                <Link href={buildSiblingHref(nextRace.race_id)}>
                  <span className="font-numeric tabular-nums">
                    {nextRace.race_number}R
                  </span>
                  <ArrowRight className="hidden size-4 md:block" />
                </Link>
              ) : (
                <span aria-disabled="true" className="opacity-40">
                  <span>次</span>
                  <ArrowRight className="hidden size-4 md:block" />
                </span>
              )}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
