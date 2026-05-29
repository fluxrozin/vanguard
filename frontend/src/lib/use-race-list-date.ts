"use client";

import { format } from "date-fns";
import { useCallback, useEffect, useMemo, useState } from "react";
import { fetchRaceDates } from "@/lib/api-client";
import {
  parseRaceDateQueryParam,
  resolveDefaultRaceDate,
} from "@/lib/resolve-default-race-date";

interface SearchParamsLike {
  get(name: string): string | null;
}

export function useRaceListDate(searchParams: SearchParamsLike) {
  const explicitDate = useMemo(
    () => parseRaceDateQueryParam(searchParams),
    [searchParams],
  );
  const [overrideDate, setOverrideDate] = useState<Date | null>(null);
  const [autoDate, setAutoDate] = useState<Date | null>(null);
  const [availableDates, setAvailableDates] = useState<string[]>([]);
  const [autoDateReady, setAutoDateReady] = useState(explicitDate !== null);
  const [trackedExplicitDate, setTrackedExplicitDate] = useState(explicitDate);

  if (explicitDate !== trackedExplicitDate) {
    setTrackedExplicitDate(explicitDate);
    setOverrideDate(null);
    if (explicitDate) {
      setAutoDateReady(true);
    }
  }

  useEffect(() => {
    let cancelled = false;
    void fetchRaceDates()
      .then((rows) => {
        if (cancelled) {
          return;
        }
        const dates = rows.map((row) => row.race_date);
        setAvailableDates(dates);
        if (!explicitDate) {
          setAutoDate(resolveDefaultRaceDate(dates));
        }
      })
      .catch(() => {
        // 日付一覧取得失敗時は基準日（今日）のまま動作させる
      })
      .finally(() => {
        if (!cancelled) {
          setAutoDateReady(true);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [explicitDate]);

  const date = overrideDate ?? explicitDate ?? autoDate ?? new Date();
  const dateReady = explicitDate !== null || autoDateReady;
  const setDate = useCallback((next: Date) => {
    setOverrideDate(next);
  }, []);

  const dateStr = format(date, "yyyy-MM-dd");

  return {
    date,
    setDate,
    dateStr,
    availableDates,
    dateReady,
  };
}
