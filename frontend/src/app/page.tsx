"use client";

import { useCallback, useEffect, useState } from "react";
import { format, isValid, parseISO } from "date-fns";
import { DateSelector } from "@/components/date-selector";
import { RaceList } from "@/components/race-list";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchRaceDates, fetchRacesByDate } from "@/lib/api-client";
import type { RaceSummary } from "@/lib/types";

export default function HomePage() {
  const [date, setDate] = useState<Date>(new Date());
  const [races, setRaces] = useState<RaceSummary[]>([]);
  const [availableDates, setAvailableDates] = useState<string[]>([]);
  const [selectedCourseCd, setSelectedCourseCd] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const dateStr = format(date, "yyyy-MM-dd");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const queryDate = params.get("date");
    if (queryDate) {
      const parsed = parseISO(queryDate);
      if (isValid(parsed)) {
        setDate(parsed);
      }
    }
    const queryCourse = params.get("course");
    if (queryCourse) {
      setSelectedCourseCd(queryCourse);
    }
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    params.set("date", dateStr);
    if (selectedCourseCd) {
      params.set("course", selectedCourseCd);
    } else {
      params.delete("course");
    }
    const nextUrl = `${window.location.pathname}?${params.toString()}`;
    if (nextUrl !== `${window.location.pathname}${window.location.search}`) {
      window.history.replaceState(null, "", nextUrl);
    }
  }, [dateStr, selectedCourseCd]);

  useEffect(() => {
    if (races.length === 0) {
      return;
    }
    const codes = Array.from(new Set(races.map((r) => r.course_cd))).sort();
    if (!selectedCourseCd || !codes.includes(selectedCourseCd)) {
      setSelectedCourseCd(codes[0] ?? "");
    }
  }, [races, selectedCourseCd]);

  useEffect(() => {
    async function loadAvailableDates() {
      try {
        const dates = await fetchRaceDates();
        setAvailableDates(dates.map((d) => d.race_date));
      } catch {
        // 日付一覧取得失敗時は日付制限なしで動作させる
      }
    }
    loadAvailableDates();
  }, []);

  const loadRaces = useCallback(async (d: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchRacesByDate(d);
      setRaces(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "データの取得に失敗しました");
      setRaces([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadRaces(dateStr);
  }, [dateStr, loadRaces]);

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

      {loading && (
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

      {!loading && !error && (
        <RaceList
          races={races}
          date={dateStr}
          selectedCourseCd={selectedCourseCd}
          onCourseChange={setSelectedCourseCd}
        />
      )}
    </div>
  );
}
