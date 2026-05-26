"use client";

import Link from "next/link";
import { useMemo } from "react";
import { isSameDay, parse, setHours, setMinutes } from "date-fns";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableRow } from "@/components/ui/table";
import { formatRaceDisplayName } from "@/lib/format-utils";
import { raceNumberBadgeClassName } from "@/lib/race-number-badge";
import type { RaceOperationalStatusItem, RaceSummary } from "@/lib/types";
import { cn } from "@/lib/utils";
import { V2RaceOperationalStatusIcon } from "@/components/v2/v2-race-operational-status-icon";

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
                return (
                  <TableRow
                    key={race.race_id}
                    className={cn(
                      "border-b transition-colors",
                      isNextRace
                        ? "bg-amber-50/90 hover:bg-amber-100 dark:bg-amber-950/35 dark:hover:bg-amber-950/50"
                        : hasGradeBadge
                          ? "bg-yellow-50/95 hover:bg-yellow-100 dark:bg-yellow-950/30 dark:hover:bg-yellow-950/45"
                          : "hover:bg-muted/50 data-[state=selected]:bg-muted",
                    )}
                  >
                    <TableCell className="text-center">
                      <div
                        className={cn(
                          "mx-auto",
                          raceNumberBadgeClassName(
                            isNextRace,
                            race.data_division,
                          ),
                        )}
                      >
                        {race.race_number}R
                      </div>
                    </TableCell>
                    <TableCell>
                      <Link
                        href={buildRaceHref(race.race_id, date, activeCourseCd)}
                        className="block space-y-1"
                      >
                        <div className="flex items-center gap-2">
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
                        </div>
                        <p className="text-muted-foreground text-xs">
                          {race.start_time} 発走 / {race.track_type}
                          {race.distance}m / {race.starter_count}頭
                        </p>
                      </Link>
                    </TableCell>
                    <TableCell className="w-12 text-center">
                      <V2RaceOperationalStatusIcon
                        status={operationalStatusByRaceId?.[race.race_id]}
                      />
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
