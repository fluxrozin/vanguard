"use client";

import { format, parseISO } from "date-fns";
import { useCallback, useEffect, useMemo, useState } from "react";
import { fetchDefaultRaceDate, fetchRaceDates } from "@/lib/api-client";
import {
  useRaceListContext,
  writeRaceListContext,
} from "@/lib/race-list-context";
import {
  parseRaceDateQueryParam,
  resolveDefaultRaceDate,
} from "@/lib/resolve-default-race-date";

interface SearchParamsLike {
  get(name: string): string | null;
}

export function useRaceListDate(searchParams: SearchParamsLike) {
  const persistedContext = useRaceListContext();
  const explicitDate = useMemo(
    () => parseRaceDateQueryParam(searchParams),
    [searchParams],
  );
  const persistedDate = useMemo(() => {
    if (explicitDate !== null) {
      return null;
    }
    const dateStr = persistedContext?.date;
    if (!dateStr) {
      return null;
    }
    const parsed = parseISO(dateStr);
    return Number.isNaN(parsed.getTime()) ? null : parsed;
  }, [explicitDate, persistedContext]);

  const resolvedExplicitDate = explicitDate ?? persistedDate;
  const referenceDateStr = format(new Date(), "yyyy-MM-dd");
  const [overrideDate, setOverrideDate] = useState<Date | null>(null);
  const [autoDate, setAutoDate] = useState<Date | null>(null);
  const [availableDates, setAvailableDates] = useState<string[]>([]);
  const [autoDateReady, setAutoDateReady] = useState(
    resolvedExplicitDate !== null,
  );
  const [trackedExplicitDate, setTrackedExplicitDate] =
    useState(resolvedExplicitDate);

  if (resolvedExplicitDate !== trackedExplicitDate) {
    setTrackedExplicitDate(resolvedExplicitDate);
    if (resolvedExplicitDate !== null) {
      setOverrideDate(null);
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

    if (resolvedExplicitDate) {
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
  }, [resolvedExplicitDate, referenceDateStr]);

  const date = overrideDate ?? resolvedExplicitDate ?? autoDate ?? new Date();
  const dateReady = resolvedExplicitDate !== null || autoDateReady;
  const setDate = useCallback((next: Date) => {
    setOverrideDate(next);
  }, []);

  const dateStr = format(date, "yyyy-MM-dd");

  useEffect(() => {
    if (!dateReady) {
      return;
    }
    writeRaceListContext({ date: dateStr });
  }, [dateReady, dateStr]);

  return {
    date,
    setDate,
    dateStr,
    availableDates,
    dateReady,
  };
}
