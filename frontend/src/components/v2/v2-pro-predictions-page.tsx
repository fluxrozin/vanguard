"use client";

import Link from "next/link";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { format, isValid, parseISO } from "date-fns";
import { useSearchParams } from "next/navigation";
import { DateSelector } from "@/components/date-selector";
import { PredictionTimelinePanel } from "@/components/v2/prediction-timeline-panel";
import { RaceNumberBadge } from "@/components/v2/race-number-badge";
import { V2RaceOperationalStatusIcon } from "@/components/v2/v2-race-operational-status-icon";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableRow } from "@/components/ui/table";
import {
  fetchRaceDates,
  fetchRaceOperationalStatus,
  fetchRacesByDate,
} from "@/lib/api-client";
import { formatRaceDisplayName } from "@/lib/format-utils";
import { useV2RacePredict } from "@/lib/use-v2-race-predict";
import type { RaceOperationalStatusItem, RaceSummary } from "@/lib/types";
import { cn } from "@/lib/utils";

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

function buildRaceDetailHref(
  raceId: string,
  date: string,
  courseCd: string,
  pv: string | null,
  raceDetailBasePath: string,
): string {
  const params = new URLSearchParams({ date, course: courseCd });
  if (pv) {
    params.set("pv", pv);
  }
  return `${raceDetailBasePath}/${raceId}?${params.toString()}`;
}

interface V2ProPredictionsRaceHistoryProps {
  raceId: string;
  dateStr: string;
  courseCd: string;
  readOnly?: boolean;
  raceDetailBasePath: string;
}

function V2ProPredictionsRaceHistory({
  raceId,
  dateStr,
  courseCd,
  readOnly = false,
  raceDetailBasePath,
}: V2ProPredictionsRaceHistoryProps) {
  const searchParams = useSearchParams();
  const predictionVersionFromUrl = searchParams.get("pv");

  const predictRequest = useMemo(
    () => ({
      session_mode: "pro" as const,
      strategy_mode: "long_horizon" as const,
      pro_race_tactic: null,
    }),
    [],
  );

  const {
    race,
    loading,
    error,
    predictionSnapshots,
    snapshotsLoading,
    snapshotsDeleting,
    snapshotsDeleteError,
    selectPredictionVersion,
    deleteSelectedSnapshot,
    deleteAllSnapshots,
    adoptPredictionVersion,
    adoptingPrediction,
    adoptPredictionError,
    defaultSnapshotVersion,
  } = useV2RacePredict({
    raceId,
    vessel: "pro",
    predictRequest,
  });

  const handleSelectPredictionVersion = useCallback(
    (predictionVersion: string | null) => {
      selectPredictionVersion(predictionVersion);
    },
    [selectPredictionVersion],
  );

  if (loading) {
    return (
      <div className="space-y-3 px-4 md:px-0">
        <Skeleton className="h-8 w-full max-w-md" />
        <Skeleton className="h-24 w-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="border-destructive/50 bg-destructive/10 text-destructive w-full border-y px-4 py-4 text-sm md:rounded-lg md:border md:px-6">
        {error}
      </div>
    );
  }

  if (!race) {
    return null;
  }

  const detailHref = buildRaceDetailHref(
    raceId,
    dateStr,
    courseCd,
    predictionVersionFromUrl,
    raceDetailBasePath,
  );

  return (
    <section
      aria-label="選択レースの予測履歴"
      className="space-y-4 border-t pt-4"
    >
      <div className="flex flex-col gap-3 px-4 sm:flex-row sm:items-start sm:justify-between md:px-0">
        <div className="space-y-1">
          <p className="text-muted-foreground text-xs font-medium">
            選択中のレース
          </p>
          <h2 className="text-lg font-semibold">
            {formatRaceDisplayName(race)}
          </h2>
          <p className="text-muted-foreground font-numeric text-xs tabular-nums">
            {race.start_time} 発走 · {race.course_name}
          </p>
        </div>
        <Button variant="outline" size="sm" asChild className="shrink-0">
          <Link href={detailHref}>出馬表・予測へ</Link>
        </Button>
      </div>

      {!snapshotsLoading && (
        <PredictionTimelinePanel
          items={predictionSnapshots}
          selectedVersion={predictionVersionFromUrl}
          onSelect={handleSelectPredictionVersion}
          deleting={readOnly ? false : snapshotsDeleting}
          deleteError={readOnly ? null : snapshotsDeleteError}
          onDeleteSelected={readOnly ? undefined : deleteSelectedSnapshot}
          onDeleteAll={readOnly ? undefined : deleteAllSnapshots}
          defaultVersion={defaultSnapshotVersion}
          enableAdopt={!readOnly}
          onAdopt={readOnly ? undefined : adoptPredictionVersion}
          adopting={readOnly ? false : adoptingPrediction}
          adoptError={readOnly ? null : adoptPredictionError}
        />
      )}
      {snapshotsLoading && (
        <div className="px-4 md:px-0">
          <Skeleton className="h-20 w-full" />
        </div>
      )}
    </section>
  );
}

function V2ProPredictionsPageContent({
  readOnly = false,
  raceDetailBasePath = "/pro/race",
}: V2ProPredictionsPageProps) {
  const searchParams = useSearchParams();
  const [date, setDate] = useState<Date>(() =>
    parseInitialDateFromParams(searchParams),
  );
  const [selectedCourseCd, setSelectedCourseCd] = useState<string>(
    () => searchParams.get("course") ?? "",
  );
  const selectedRaceId = searchParams.get("race_id") ?? "";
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

  const sortedActiveRaces = useMemo(() => {
    const course = grouped[activeCourseCd];
    if (!course) {
      return [];
    }
    return course.races.slice().sort((a, b) => a.race_number - b.race_number);
  }, [activeCourseCd, grouped]);

  const replaceSearchParams = useCallback(
    (updates: Record<string, string | null>) => {
      const next = new URLSearchParams(searchParams.toString());
      next.set("date", dateStr);
      if (activeCourseCd) {
        next.set("course", activeCourseCd);
      }
      for (const [key, value] of Object.entries(updates)) {
        if (value === null) {
          next.delete(key);
        } else {
          next.set(key, value);
        }
      }
      const query = next.toString();
      window.history.replaceState(
        null,
        "",
        query
          ? `${window.location.pathname}?${query}`
          : window.location.pathname,
      );
    },
    [activeCourseCd, dateStr, searchParams],
  );

  const handleSelectRace = useCallback(
    (raceId: string) => {
      replaceSearchParams({ race_id: raceId, pv: null });
    },
    [replaceSearchParams],
  );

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
    const ac = new AbortController();
    void fetchRaceOperationalStatus(
      { date: dateStr, sessionMode: "pro" },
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
  }, [dateStr]);

  const raceIdInList = sortedActiveRaces.some(
    (r) => r.race_id === selectedRaceId,
  );
  const effectiveRaceId = raceIdInList ? selectedRaceId : "";

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 px-4 sm:flex-row sm:items-start sm:justify-between md:px-0">
        <div className="space-y-1">
          <h1 className="text-2xl font-bold tracking-tight">予測履歴</h1>
          <p className="text-muted-foreground text-sm">
            日付とレースを選び、PRO の予測 run
            履歴を確認する。詳細・再予測は出馬表画面へ進む。
          </p>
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
            <Skeleton key={i} className="h-16 w-full rounded-none" />
          ))}
        </div>
      )}

      {error && (
        <div className="border-destructive/50 bg-destructive/10 text-destructive w-full border-y px-4 py-4 text-sm md:rounded-lg md:border md:px-6">
          {error}
        </div>
      )}

      {!loading && !error && races.length === 0 && (
        <div className="text-muted-foreground flex items-center justify-center py-16">
          この日のレースデータはない
        </div>
      )}

      {!loading && !error && races.length > 0 && (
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
                  onClick={() => setSelectedCourseCd(courseCd)}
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

          <div className="w-full md:my-4 md:overflow-hidden md:rounded-lg md:border">
            <Table>
              <TableBody>
                {sortedActiveRaces.map((race) => {
                  const status = operationalStatusByRaceId[race.race_id];
                  const isSelected = race.race_id === effectiveRaceId;
                  const hasHistory = status?.has_prediction === true;
                  return (
                    <TableRow
                      key={race.race_id}
                      className={cn(
                        "border-b",
                        isSelected && "bg-vg-pro-subtle-bg",
                      )}
                    >
                      <TableCell colSpan={3} className="p-0">
                        <button
                          type="button"
                          onClick={() => handleSelectRace(race.race_id)}
                          className={cn(
                            "flex w-full items-center text-left transition-colors",
                            hasHistory
                              ? "hover:bg-muted/50"
                              : "hover:bg-muted/30 opacity-80",
                          )}
                          aria-label={`${race.race_number}R ${formatRaceDisplayName(race)}の予測履歴`}
                          aria-pressed={isSelected}
                        >
                          <span className="flex w-14 shrink-0 justify-center px-2 py-2">
                            <RaceNumberBadge
                              vessel="pro"
                              label={race.race_number}
                              size="md"
                              className="font-medium"
                            />
                          </span>
                          <span className="min-w-0 flex-1 space-y-1 px-2 py-2">
                            <span className="text-sm font-semibold md:text-base">
                              {formatRaceDisplayName(race)}
                            </span>
                            <span className="text-muted-foreground font-numeric block text-xs tabular-nums">
                              {race.start_time} 発走
                              {status?.snapshot_count
                                ? ` · 予測 ${status.snapshot_count} 件`
                                : hasHistory
                                  ? " · 予測あり"
                                  : " · 履歴なし"}
                            </span>
                          </span>
                          <span className="flex w-12 shrink-0 justify-center px-3 py-2">
                            <V2RaceOperationalStatusIcon status={status} />
                          </span>
                        </button>
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </div>
        </div>
      )}

      {effectiveRaceId ? (
        <V2ProPredictionsRaceHistory
          raceId={effectiveRaceId}
          dateStr={dateStr}
          courseCd={activeCourseCd}
          readOnly={readOnly}
          raceDetailBasePath={raceDetailBasePath}
        />
      ) : (
        <p className="text-muted-foreground px-4 text-sm md:px-0">
          上の一覧からレースを選ぶと、予測履歴が表示される。
        </p>
      )}
    </div>
  );
}

function V2ProPredictionsPageSkeleton() {
  return (
    <div className="space-y-6">
      <Skeleton className="h-10 w-64" />
      <Skeleton className="h-48 w-full" />
    </div>
  );
}

export interface V2ProPredictionsPageProps {
  readOnly?: boolean;
  raceDetailBasePath?: string;
}

export function V2ProPredictionsPage({
  readOnly = false,
  raceDetailBasePath = "/pro/race",
}: V2ProPredictionsPageProps = {}) {
  return (
    <Suspense fallback={<V2ProPredictionsPageSkeleton />}>
      <V2ProPredictionsPageContent
        readOnly={readOnly}
        raceDetailBasePath={raceDetailBasePath}
      />
    </Suspense>
  );
}
