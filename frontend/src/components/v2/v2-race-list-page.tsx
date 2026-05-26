"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { format, isValid, parseISO } from "date-fns";
import { useSearchParams } from "next/navigation";
import { DateSelector } from "@/components/date-selector";
import { V2RaceList } from "@/components/v2/v2-race-list";
import { Skeleton } from "@/components/ui/skeleton";
import { TooltipProvider } from "@/components/ui/tooltip";
import {
  fetchRaceDates,
  fetchRaceOperationalStatus,
  fetchRacesByDate,
} from "@/lib/api-client";
import type { RaceOperationalStatusItem, RaceSummary } from "@/lib/types";

function parseInitialDateFromParams(params: {
  get(name: string): string | null;
}): Date {
  const queryDate = params.get("date");
  if (queryDate) {
    const parsed = parseISO(queryDate);
    if (isValid(parsed)) {
      return parsed;
    }
  }
  return new Date();
}

function V2RaceListPageSkeleton() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 px-4 sm:flex-row sm:items-center sm:justify-between md:px-0">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-10 w-full max-w-xs rounded-md" />
      </div>
      <div className="divide-y md:overflow-hidden md:rounded-lg md:border">
        {Array.from({ length: 6 }).map((_, i) => (
          <Skeleton key={i} className="h-20 w-full rounded-none" />
        ))}
      </div>
    </div>
  );
}

interface V2RaceListPageProps {
  title: string;
  description?: string;
  buildRaceHref: (raceId: string, date: string, courseCd: string) => string;
  sessionMode?: "pro" | "play";
  playSessionId?: string;
}

function V2RaceListPageContent({
  title,
  description,
  buildRaceHref,
  sessionMode = "pro",
  playSessionId,
}: V2RaceListPageProps) {
  const searchParams = useSearchParams();
  const [date, setDate] = useState<Date>(() =>
    parseInitialDateFromParams(searchParams),
  );
  const [selectedCourseCd, setSelectedCourseCd] = useState<string>(
    () => searchParams.get("course") ?? "",
  );
  const [races, setRaces] = useState<RaceSummary[]>([]);
  const [operationalStatuses, setOperationalStatuses] = useState<
    RaceOperationalStatusItem[]
  >([]);
  const [availableDates, setAvailableDates] = useState<string[]>([]);
  const [resolvedDateStr, setResolvedDateStr] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const dateStr = format(date, "yyyy-MM-dd");
  const loading = resolvedDateStr !== dateStr;

  const courseCodes = useMemo(
    () => Array.from(new Set(races.map((r) => r.course_cd))).sort(),
    [races],
  );
  const activeCourseCd =
    selectedCourseCd && courseCodes.includes(selectedCourseCd)
      ? selectedCourseCd
      : (courseCodes[0] ?? "");

  const operationalStatusByRaceId = useMemo(() => {
    return operationalStatuses.reduce<
      Record<string, RaceOperationalStatusItem>
    >((acc, row) => {
      acc[row.race_id] = row;
      return acc;
    }, {});
  }, [operationalStatuses]);

  useEffect(() => {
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
  }, [dateStr, activeCourseCd]);

  useEffect(() => {
    void fetchRaceDates()
      .then((dates) => {
        setAvailableDates(dates.map((d) => d.race_date));
      })
      .catch(() => {
        // 日付一覧取得失敗時は日付制限なしで動作させる
      });
  }, []);

  useEffect(() => {
    const ac = new AbortController();
    void fetchRacesByDate(dateStr, { signal: ac.signal })
      .then((data) => {
        if (!ac.signal.aborted) {
          setRaces(data);
          setError(null);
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
          setResolvedDateStr(dateStr);
        }
      });
    return () => ac.abort();
  }, [dateStr]);

  useEffect(() => {
    if (sessionMode === "play" && !playSessionId) {
      return;
    }
    const ac = new AbortController();
    void fetchRaceOperationalStatus(
      {
        date: dateStr,
        sessionMode,
        playSessionId,
      },
      { signal: ac.signal },
    )
      .then((rows) => {
        if (!ac.signal.aborted) {
          setOperationalStatuses(rows);
        }
      })
      .catch(() => {
        if (!ac.signal.aborted) {
          setOperationalStatuses([]);
        }
      });
    return () => ac.abort();
  }, [dateStr, sessionMode, playSessionId]);

  return (
    <TooltipProvider>
      <div className="space-y-6">
        <div className="flex flex-col gap-4 px-4 sm:flex-row sm:items-start sm:justify-between md:px-0">
          <div className="space-y-1">
            <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
            {description && (
              <p className="text-muted-foreground text-sm">{description}</p>
            )}
          </div>
          <DateSelector
            date={date}
            onDateChange={setDate}
            availableDates={availableDates}
          />
        </div>

        {loading && (
          <div className="divide-y md:overflow-hidden md:rounded-lg md:border">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-20 w-full rounded-none" />
            ))}
          </div>
        )}

        {error && (
          <div className="border-destructive/50 bg-destructive/10 text-destructive w-full border-y px-4 py-4 text-sm md:rounded-lg md:border md:px-6">
            {error}
          </div>
        )}

        {!loading && !error && (
          <V2RaceList
            races={races}
            date={dateStr}
            selectedCourseCd={activeCourseCd}
            onCourseChange={setSelectedCourseCd}
            buildRaceHref={buildRaceHref}
            operationalStatusByRaceId={operationalStatusByRaceId}
          />
        )}
      </div>
    </TooltipProvider>
  );
}

export function V2RaceListPage(props: V2RaceListPageProps) {
  return (
    <Suspense fallback={<V2RaceListPageSkeleton />}>
      <V2RaceListPageContent {...props} />
    </Suspense>
  );
}
