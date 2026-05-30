"use client";

import Link from "next/link";
import { useMemo } from "react";
import { isSameDay, parse, setHours, setMinutes } from "date-fns";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableRow } from "@/components/ui/table";
import { formatRaceDisplayName } from "@/lib/format-utils";
import { raceNumberBadgeClassName } from "@/lib/race-number-badge";
import type { RaceSummary } from "@/lib/types";
import { cn } from "@/lib/utils";

/** レース日 (yyyy-MM-dd) と発走時刻 (HH:mm) からローカル日時を組み立てる */
function raceStartLocal(raceDateYmd: string, startTime: string): Date | null {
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

const gradeColors: Record<string, string> = {
  G1: "bg-red-600 text-white hover:bg-red-700",
  G2: "bg-blue-600 text-white hover:bg-blue-700",
  G3: "bg-green-600 text-white hover:bg-green-700",
};

interface RaceListProps {
  races: RaceSummary[];
  date: string;
  selectedCourseCd: string;
  onCourseChange: (courseCd: string) => void;
  /** レース詳細のパス接頭辞（legacy は `/legacy/race`） */
  raceBasePath?: string;
}

export function RaceList({
  races,
  date,
  selectedCourseCd,
  onCourseChange,
  raceBasePath = "/legacy/race",
}: RaceListProps) {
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

  const isListingToday = isSameDay(
    parse(date, "yyyy-MM-dd", new Date()),
    new Date(),
  );

  const nextRaceId = useMemo(() => {
    if (!isListingToday || sortedActiveRaces.length === 0) return null;
    const now = new Date();
    for (const r of sortedActiveRaces) {
      const dt = raceStartLocal(date, r.start_time);
      if (dt && dt > now) return r.race_id;
    }
    return null;
  }, [date, isListingToday, sortedActiveRaces]);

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

      <div className="py-4">
        <div className="overflow-hidden rounded-lg border">
          <Table>
            <TableBody>
              {sortedActiveRaces.map((race) => {
                const hasGradeBadge = Boolean(race.grade?.trim());
                const isNextRace = race.race_id === nextRaceId;
                const raceHref = `${raceBasePath}/${race.race_id}?date=${date}&course=${activeCourseCd}`;
                return (
                  <TableRow
                    key={race.race_id}
                    className={cn(
                      "border-b",
                      isNextRace
                        ? "bg-amber-50/90 dark:bg-amber-950/35"
                        : hasGradeBadge
                          ? "bg-yellow-50/95 dark:bg-yellow-950/30"
                          : undefined,
                    )}
                  >
                    <TableCell colSpan={2} className="p-0">
                      <Link
                        href={raceHref}
                        className={cn(
                          "flex w-full items-center transition-colors hover:no-underline",
                          isNextRace
                            ? "hover:bg-amber-100 dark:hover:bg-amber-950/50"
                            : hasGradeBadge
                              ? "hover:bg-yellow-100 dark:hover:bg-yellow-950/45"
                              : "hover:bg-muted/50",
                        )}
                        aria-label={`${race.race_number}R ${formatRaceDisplayName(race)}の出馬表`}
                      >
                        <span className="flex shrink-0 justify-center px-2 py-2">
                          <span
                            className={cn(
                              raceNumberBadgeClassName(
                                isNextRace,
                                race.data_division,
                                race.result_confirmed,
                              ),
                            )}
                          >
                            {race.race_number}R
                          </span>
                        </span>
                        <span className="min-w-0 flex-1 space-y-1 px-2 py-2">
                          <span className="flex items-center gap-2">
                            <span className="font-medium">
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
                          <span className="text-muted-foreground block text-xs">
                            {race.start_time} 発走 / {race.track_type}
                            {race.distance}m / {race.starter_count}頭
                          </span>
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
    </div>
  );
}
