"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { DateSelector } from "@/components/date-selector";
import { RaceList } from "@/components/race-list";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchRacesByDate } from "@/lib/api-client";
import type { RaceSummary } from "@/lib/types";
import { useRaceListDate } from "@/lib/use-race-list-date";

function HomePageSkeleton() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <h2 className="text-xl font-bold tracking-tight">中央競馬レース一覧</h2>
        <Skeleton className="h-10 w-full max-w-xs rounded-md" />
      </div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <Skeleton key={i} className="h-28 w-full rounded-xl" />
        ))}
      </div>
    </div>
  );
}

function HomePageContent() {
  const searchParams = useSearchParams();
  const { date, setDate, dateStr, availableDates, dateReady } =
    useRaceListDate(searchParams);
  const [selectedCourseCd, setSelectedCourseCd] = useState<string>(
    () => searchParams.get("course") ?? "",
  );
  const [races, setRaces] = useState<RaceSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const courseCodes = useMemo(
    () => Array.from(new Set(races.map((r) => r.course_cd))).sort(),
    [races],
  );
  const activeCourseCd =
    selectedCourseCd && courseCodes.includes(selectedCourseCd)
      ? selectedCourseCd
      : (courseCodes[0] ?? "");

  const [fetchDateStr, setFetchDateStr] = useState(dateStr);
  if (dateReady && dateStr !== fetchDateStr) {
    setFetchDateStr(dateStr);
    setLoading(true);
    setError(null);
  }

  useEffect(() => {
    if (!dateReady) {
      return;
    }
    const params = new URLSearchParams(window.location.search);
    params.set("date", dateStr);
    if (activeCourseCd) {
      params.set("course", activeCourseCd);
    } else {
      params.delete("course");
    }
    const nextUrl = `${window.location.pathname}?${params.toString()}`;
    if (nextUrl !== `${window.location.pathname}${window.location.search}`) {
      window.history.replaceState(null, "", nextUrl);
    }
  }, [dateReady, dateStr, activeCourseCd]);

  useEffect(() => {
    if (!dateReady) {
      return;
    }
    const ac = new AbortController();
    void fetchRacesByDate(dateStr, { signal: ac.signal })
      .then((data) => {
        if (!ac.signal.aborted) {
          setRaces(data);
        }
      })
      .catch((e) => {
        if (ac.signal.aborted) {
          return;
        }
        setError(e instanceof Error ? e.message : "データの取得に失敗しました");
        setRaces([]);
      })
      .finally(() => {
        if (!ac.signal.aborted) {
          setLoading(false);
        }
      });
    return () => ac.abort();
  }, [dateReady, dateStr]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <h2 className="text-xl font-bold tracking-tight">中央競馬レース一覧</h2>
        <DateSelector
          date={date}
          onDateChange={setDate}
          availableDates={availableDates}
        />
      </div>

      {(loading || !dateReady) && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-28 w-full rounded-xl" />
          ))}
        </div>
      )}

      {error && (
        <div className="border-destructive/50 bg-destructive/10 text-destructive rounded-lg border p-4 text-sm">
          {error}
        </div>
      )}

      {!loading && dateReady && !error && (
        <RaceList
          races={races}
          date={dateStr}
          selectedCourseCd={activeCourseCd}
          onCourseChange={setSelectedCourseCd}
        />
      )}
    </div>
  );
}

export default function HomePage() {
  return (
    <Suspense fallback={<HomePageSkeleton />}>
      <HomePageContent />
    </Suspense>
  );
}
