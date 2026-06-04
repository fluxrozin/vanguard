"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { fetchRacesByDate } from "@/lib/api-client";
import {
  computeNextRaceId,
  resolveAdjacentCourseNav,
  type CourseNavTarget,
} from "@/lib/race-schedule-utils";
import type { RaceSummary } from "@/lib/types";
import { buildV2RaceListHref } from "@/lib/v2-race-list-href";
import { syncRaceListUrl } from "@/lib/sync-race-list-url";

interface UseV2RaceSiblingNavOptions {
  raceId: string;
  backDate: string;
  backCourse: string;
  /** 例: `/pro/race` */
  raceBasePath: string;
  /** URL に date が無いときの fallback（RaceDetail.race_date） */
  raceDate?: string | null;
}

/**
 * 同日・同競馬場の前後レースナビ + レース一覧戻り URL。
 * date/course クエリが欠けている場合は raceDate / 一覧 API から補完し URL を同期する。
 */
export function useV2RaceSiblingNav({
  raceId,
  backDate,
  backCourse,
  raceBasePath,
  raceDate,
}: UseV2RaceSiblingNavOptions) {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [sameDayRaces, setSameDayRaces] = useState<RaceSummary[]>([]);

  const effectiveDate = backDate.trim() || raceDate?.trim() || "";

  useEffect(() => {
    if (!effectiveDate) return;
    let cancelled = false;
    void fetchRacesByDate(effectiveDate)
      .then((rows) => {
        if (!cancelled) setSameDayRaces(rows);
      })
      .catch(() => {
        if (!cancelled) setSameDayRaces([]);
      });
    return () => {
      cancelled = true;
    };
  }, [effectiveDate]);

  const currentSummary = useMemo(
    () => sameDayRaces.find((r) => r.race_id === raceId) ?? null,
    [raceId, sameDayRaces],
  );

  const resolvedCourse = backCourse.trim() || currentSummary?.course_cd || "";

  const sameCourseRaces = useMemo(
    () =>
      currentSummary
        ? sameDayRaces.filter((r) => r.course_cd === currentSummary.course_cd)
        : [],
    [currentSummary, sameDayRaces],
  );

  const isCurrentNextRace = useMemo(() => {
    const nextId = computeNextRaceId(sameCourseRaces, effectiveDate);
    return nextId != null && nextId === raceId;
  }, [effectiveDate, raceId, sameCourseRaces]);

  const listHref = useMemo(
    () =>
      buildV2RaceListHref({
        date: effectiveDate || undefined,
        course: resolvedCourse || undefined,
      }),
    [effectiveDate, resolvedCourse],
  );

  const { prevRace, nextRace } = useMemo(() => {
    const sortedSameCourse = [...sameCourseRaces].sort(
      (a, b) => a.race_number - b.race_number,
    );
    const currentIdx = sortedSameCourse.findIndex((r) => r.race_id === raceId);
    return {
      prevRace: currentIdx > 0 ? sortedSameCourse[currentIdx - 1] : null,
      nextRace:
        currentIdx >= 0 && currentIdx < sortedSameCourse.length - 1
          ? sortedSameCourse[currentIdx + 1]
          : null,
    };
  }, [raceId, sameCourseRaces]);

  const buildSiblingHref = (raceIdToGo: string): string => {
    const p = new URLSearchParams();
    if (effectiveDate) p.set("date", effectiveDate);
    if (resolvedCourse) p.set("course", resolvedCourse);
    const query = p.toString();
    return query
      ? `${raceBasePath}/${raceIdToGo}?${query}`
      : `${raceBasePath}/${raceIdToGo}`;
  };

  const buildCourseHref = (target: CourseNavTarget): string => {
    const p = new URLSearchParams();
    if (effectiveDate) p.set("date", effectiveDate);
    p.set("course", target.courseCd);
    const query = p.toString();
    return query
      ? `${raceBasePath}/${target.raceId}?${query}`
      : `${raceBasePath}/${target.raceId}`;
  };

  const { prevCourse, nextCourse } = useMemo(() => {
    if (!resolvedCourse || currentSummary == null) {
      return { prevCourse: null, nextCourse: null };
    }
    return resolveAdjacentCourseNav(
      sameDayRaces,
      resolvedCourse,
      currentSummary.race_number,
    );
  }, [currentSummary, resolvedCourse, sameDayRaces]);

  // 一覧から遷移時に付与された date/course を維持。欠けていれば race 情報から補完する。
  useEffect(() => {
    if (!effectiveDate && !resolvedCourse) {
      return;
    }

    const needsDate =
      effectiveDate && searchParams.get("date") !== effectiveDate;
    const needsCourse =
      resolvedCourse && searchParams.get("course") !== resolvedCourse;
    if (!needsDate && !needsCourse) {
      return;
    }

    syncRaceListUrl(router, pathname, searchParams, {
      date: effectiveDate || undefined,
      course: resolvedCourse || undefined,
    });
  }, [effectiveDate, pathname, resolvedCourse, router, searchParams]);

  return {
    prevRace,
    nextRace,
    prevCourse,
    nextCourse,
    buildSiblingHref,
    buildCourseHref,
    listHref,
    effectiveDate,
    resolvedCourse,
    isCurrentNextRace,
  };
}
