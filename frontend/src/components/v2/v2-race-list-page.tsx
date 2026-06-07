"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { DevDayDebugReportDownloadButton } from "@/components/v2/dev-day-debug-report-download";
import {
  DevRaceListFilters,
  matchesDevRaceFilter,
  type DevRaceListFilter,
} from "@/components/v2/dev-race-list-filters";
import { DateSelector } from "@/components/date-selector";
import { V2RaceList } from "@/components/v2/v2-race-list";
import { V2RaceOperationalStatusHelpModal } from "@/components/v2/v2-race-operational-status-help-modal";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchRaceOperationalStatus, fetchRacesByDate } from "@/lib/api-client";
import type { DevRaceSummaryItem } from "@/lib/dev-inspection-types";
import type { RaceOperationalStatusItem, RaceSummary } from "@/lib/types";
import { useRaceListDate } from "@/lib/use-race-list-date";
import { syncRaceListUrl } from "@/lib/sync-race-list-url";
import { writeRaceListContext } from "@/lib/race-list-context";

function V2RaceListPageSkeleton() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 px-4 sm:flex-row sm:items-center sm:justify-between md:px-0">
        <Skeleton className="h-10 w-64" />
        <div className="flex w-full items-center gap-2 sm:w-auto">
          <Skeleton className="h-10 min-w-0 flex-1 rounded-md sm:w-[240px] sm:flex-none" />
          <Skeleton className="size-9 shrink-0 rounded-md" />
        </div>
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
  showDevFilters?: boolean;
}

function V2RaceListPageContent({
  title,
  description,
  buildRaceHref,
  showDevFilters = false,
}: V2RaceListPageProps) {
  const searchParams = useSearchParams();
  const pathname = usePathname();
  const router = useRouter();
  const { date, setDate, dateStr, availableDates, dateReady } =
    useRaceListDate(searchParams);
  const [devFilter, setDevFilter] = useState<DevRaceListFilter>("all");
  const [devSummaries, setDevSummaries] = useState<DevRaceSummaryItem[]>([]);
  const [selectedCourseCd, setSelectedCourseCd] = useState<string>(
    () => searchParams.get("course") ?? "",
  );
  const [races, setRaces] = useState<RaceSummary[]>([]);
  const [operationalStatuses, setOperationalStatuses] = useState<
    RaceOperationalStatusItem[]
  >([]);
  const [resolvedDateStr, setResolvedDateStr] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loading = !dateReady || resolvedDateStr !== dateStr;
  const racesLoaded = !loading;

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
    if (!dateReady) {
      return;
    }
    syncRaceListUrl(router, pathname, searchParams, {
      date: dateStr,
      course: activeCourseCd || null,
    });
    writeRaceListContext({
      date: dateStr,
      course: activeCourseCd || undefined,
    });
  }, [dateReady, dateStr, activeCourseCd, pathname, router, searchParams]);

  useEffect(() => {
    if (!dateReady) {
      return;
    }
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
  }, [dateReady, dateStr]);

  useEffect(() => {
    if (!racesLoaded) {
      return;
    }
    const ac = new AbortController();
    void fetchRaceOperationalStatus(dateStr, { signal: ac.signal })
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
  }, [racesLoaded, dateStr]);

  const filteredRaces = useMemo(() => {
    if (!showDevFilters || devFilter === "all") {
      return races;
    }
    return races.filter((r) =>
      matchesDevRaceFilter(r.race_id, devFilter, devSummaries),
    );
  }, [races, showDevFilters, devFilter, devSummaries]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 px-4 sm:flex-row sm:items-start sm:justify-between md:px-0">
        <div className="space-y-1">
          <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
          {description && (
            <p className="text-muted-foreground text-sm">{description}</p>
          )}
        </div>
        <div className="flex w-full flex-wrap items-center justify-end gap-2 sm:w-auto">
          {showDevFilters && dateReady ? (
            <DevDayDebugReportDownloadButton
              raceDate={dateStr}
              disabled={loading}
            />
          ) : null}
          <DateSelector
            date={date}
            onDateChange={setDate}
            availableDates={availableDates}
            className="min-w-0 flex-1 sm:flex-none"
          />
          <V2RaceOperationalStatusHelpModal />
        </div>
      </div>

      {showDevFilters && dateReady ? (
        <DevRaceListFilters
          dateStr={dateStr}
          filter={devFilter}
          onFilterChange={setDevFilter}
          onSummariesLoaded={setDevSummaries}
        />
      ) : null}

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
          races={filteredRaces}
          date={dateStr}
          selectedCourseCd={activeCourseCd}
          onCourseChange={setSelectedCourseCd}
          buildRaceHref={buildRaceHref}
          operationalStatusByRaceId={operationalStatusByRaceId}
        />
      )}
    </div>
  );
}

export function V2RaceListPage(props: V2RaceListPageProps) {
  return (
    <Suspense fallback={<V2RaceListPageSkeleton />}>
      <V2RaceListPageContent {...props} />
    </Suspense>
  );
}
