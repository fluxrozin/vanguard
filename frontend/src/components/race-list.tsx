"use client";

import Link from "next/link";
import { useMemo } from "react";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableRow } from "@/components/ui/table";
import type { RaceSummary } from "@/lib/types";
import { cn } from "@/lib/utils";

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
}

export function RaceList({
  races,
  date,
  selectedCourseCd,
  onCourseChange,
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
              {activeCourse.races
                .slice()
                .sort((a, b) => a.race_number - b.race_number)
                .map((race) => (
                  <TableRow key={race.race_id} className="hover:bg-accent/40">
                    <TableCell className="text-center">
                      <div className="bg-muted text-foreground mx-auto inline-flex h-8 min-w-12 items-center justify-center rounded-md border px-2 text-xs font-semibold">
                        {race.race_number}R
                      </div>
                    </TableCell>
                    <TableCell>
                      <Link
                        href={`/race/${race.race_id}?date=${date}&course=${activeCourseCd}`}
                        className="block space-y-1"
                      >
                        <div className="flex items-center gap-2">
                          <span className="font-medium">{race.race_name}</span>
                          {race.grade && (
                            <Badge
                              className={
                                gradeColors[race.grade] ??
                                "bg-gray-500 text-white"
                              }
                            >
                              {race.grade}
                            </Badge>
                          )}
                        </div>
                        <p className="text-muted-foreground text-xs">
                          {race.start_time} 発走 / {race.track_type}
                          {race.distance}m / {race.starter_count}頭
                        </p>
                      </Link>
                    </TableCell>
                  </TableRow>
                ))}
            </TableBody>
          </Table>
        </div>
      </div>
    </div>
  );
}
