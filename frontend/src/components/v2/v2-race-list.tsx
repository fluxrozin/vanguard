"use client";

import Link from "next/link";
import { useMemo } from "react";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableRow } from "@/components/ui/table";
import { formatRaceDisplayName } from "@/lib/format-utils";
import { computeNextRaceId } from "@/lib/race-schedule-utils";
import type { RaceOperationalStatusItem, RaceSummary } from "@/lib/types";
import { cn } from "@/lib/utils";
import { RaceNumberBadge } from "@/components/v2/race-number-badge";
import { V2RaceOperationalStatusIcon } from "@/components/v2/v2-race-operational-status-icon";

const gradeColors: Record<string, string> = {
  G1: "bg-red-600 text-white hover:bg-red-700",
  G2: "bg-blue-600 text-white hover:bg-blue-700",
  G3: "bg-green-600 text-white hover:bg-green-700",
};

interface V2RaceListProps {
  races: RaceSummary[];
  date: string;
  selectedCourseCd: string;
  onCourseChange: (courseCd: string) => void;
  buildRaceHref: (raceId: string, date: string, courseCd: string) => string;
  operationalStatusByRaceId?: Record<string, RaceOperationalStatusItem>;
}

export function V2RaceList({
  races,
  date,
  selectedCourseCd,
  onCourseChange,
  buildRaceHref,
  operationalStatusByRaceId,
}: V2RaceListProps) {
  const grouped = useMemo(() => {
    return races.reduce<
      Record<string, { courseName: string; races: RaceSummary[] }>
    >((acc, race) => {
      if (!acc[race.course_cd]) {
        acc[race.course_cd] = { courseName: race.course_name, races: [] };
      }
      acc[race.course_cd].races.push(race);
      return acc;
    }, {});
  }, [races]);

  const sortedCourseCodes = useMemo(
    () => Object.keys(grouped).sort(),
    [grouped],
  );

  const activeCourseCd = sortedCourseCodes.includes(selectedCourseCd)
    ? selectedCourseCd
    : (sortedCourseCodes[0] ?? "");
  const activeCourse = grouped[activeCourseCd];

  const sortedActiveRaces = useMemo(() => {
    if (!activeCourse) return [];
    return activeCourse.races
      .slice()
      .sort((a, b) => a.race_number - b.race_number);
  }, [activeCourse]);

  const nextRaceId = useMemo(
    () => computeNextRaceId(sortedActiveRaces, date),
    [date, sortedActiveRaces],
  );

  if (races.length === 0) {
    return (
      <div className="text-muted-foreground flex items-center justify-center py-16">
        この日のレースデータはありません
      </div>
    );
  }
  if (!activeCourse) {
    return null;
  }

  return (
    <div className="space-y-0">
      <div className="border-b">
        <div
          className="grid"
          style={{
            gridTemplateColumns: `repeat(${Math.max(sortedCourseCodes.length, 1)}, minmax(0, 1fr))`,
          }}
        >
          {sortedCourseCodes.map((courseCd) => (
            <button
              key={courseCd}
              type="button"
              onClick={() => onCourseChange(courseCd)}
              className={cn(
                "relative h-11 w-full px-2 text-center text-sm tracking-[0.06em] transition-colors duration-200",
                "after:bg-foreground after:absolute after:right-4 after:bottom-0 after:left-4 after:h-[2px] after:origin-center after:transition-transform after:duration-300 after:content-['']",
                courseCd === activeCourseCd
                  ? "text-foreground font-medium after:scale-x-100"
                  : "text-muted-foreground hover:bg-muted/30 hover:text-foreground font-light after:scale-x-0",
              )}
            >
              {grouped[courseCd].courseName}
            </button>
          ))}
        </div>
      </div>

      {/*
       * Stage 3b §5.2 / §3.3.3: モバイルは edge-to-edge + 行 border-b のみ。
       * PC 時は max-width 内で角丸 + border のテーブル。
       */}
      <div className="w-full md:my-4 md:overflow-hidden md:rounded-lg md:border">
        <Table>
          <TableBody>
            {sortedActiveRaces.map((race) => {
              const hasGradeBadge = Boolean(race.grade?.trim());
              const isNextRace = race.race_id === nextRaceId;
              const raceHref = buildRaceHref(
                race.race_id,
                date,
                activeCourseCd,
              );
              return (
                <TableRow
                  key={race.race_id}
                  className={cn(
                    "border-b",
                    isNextRace
                      ? "bg-amber-50/90"
                      : hasGradeBadge
                        ? "bg-yellow-50/95"
                        : undefined,
                  )}
                >
                  <TableCell colSpan={3} className="p-0">
                    <Link
                      href={raceHref}
                      prefetch={false}
                      className={cn(
                        "flex w-full items-center transition-colors hover:no-underline",
                        isNextRace
                          ? "hover:bg-amber-100"
                          : hasGradeBadge
                            ? "hover:bg-yellow-100"
                            : "hover:bg-muted/50",
                      )}
                      aria-label={`${race.race_number}R ${formatRaceDisplayName(race)}の出馬表`}
                    >
                      <span className="flex w-14 shrink-0 justify-center px-2 py-2">
                        <RaceNumberBadge
                          colorMode="operational"
                          isNextRace={isNextRace}
                          dataDivision={race.data_division}
                          resultConfirmed={race.result_confirmed}
                          size="md"
                          label={race.race_number}
                          className="font-medium"
                        />
                      </span>
                      <span className="min-w-0 flex-1 space-y-1 px-2 py-2">
                        <span className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-semibold md:text-base">
                            {formatRaceDisplayName(race)}
                          </span>
                          {hasGradeBadge && (
                            <Badge
                              className={
                                gradeColors[race.grade.trim()] ??
                                "bg-gray-500 text-white"
                              }
                            >
                              {race.grade.trim()}
                            </Badge>
                          )}
                        </span>
                        <span className="text-muted-foreground font-numeric block text-xs tabular-nums">
                          {race.start_time} 発走 / {race.track_type}
                          {race.distance}m / {race.starter_count}頭
                        </span>
                      </span>
                      <span className="flex w-12 shrink-0 justify-center px-3 py-2">
                        <V2RaceOperationalStatusIcon
                          status={operationalStatusByRaceId?.[race.race_id]}
                        />
                      </span>
                    </Link>
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}
