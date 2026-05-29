"use client";

import { format, parseISO } from "date-fns";
import { useCallback, useEffect, useMemo, useState } from "react";
import { fetchDefaultRaceDate, fetchRaceDates } from "@/lib/api-client";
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
  const referenceDateStr = format(new Date(), "yyyy-MM-dd");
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

    const datesPromise = fetchRaceDates()
      .then((rows) => {
        if (cancelled) {
          return rows;
        }
        setAvailableDates(rows.map((row) => row.race_date));
        return rows;
      })
      .catch(() => [] as { race_date: string }[]);

    if (explicitDate) {
      return () => {
        cancelled = true;
      };
    }

    void fetchDefaultRaceDate(referenceDateStr)
      .then((row) => {
        if (!cancelled) {
          setAutoDate(parseISO(row.race_date));
        }
      })
      .catch(async () => {
        const rows = await datesPromise;
        if (!cancelled && rows.length > 0) {
          setAutoDate(resolveDefaultRaceDate(rows.map((row) => row.race_date)));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setAutoDateReady(true);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [explicitDate, referenceDateStr]);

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
