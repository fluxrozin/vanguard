"use client";

import { useEffect, useMemo, useState } from "react";
import {
  resolveRaceEntryDisplayState,
  resolveRaceEntryDisplayStateSync,
  type RaceEntryDisplayState,
} from "@/lib/race-entry-display";
import { formatRaceEntryTableAsOfParenthetical } from "@/lib/format-utils";
import type { LatestPredictionResponse, RaceDetail } from "@/lib/types";

const EMPTY_STATE: RaceEntryDisplayState = {
  entries: [],
  headingParenthetical: "",
  fallbackNotice: "none",
};

function buildLoadingFallbackState(
  race: RaceDetail,
  prediction: LatestPredictionResponse,
): RaceEntryDisplayState {
  return {
    entries: race.entries,
    headingParenthetical: formatRaceEntryTableAsOfParenthetical(prediction),
    fallbackNotice: "none",
  };
}

export function useRaceEntryDisplay(
  race: RaceDetail | null,
  prediction: LatestPredictionResponse | null,
): RaceEntryDisplayState {
  const syncState = useMemo(() => {
    if (!race) {
      return EMPTY_STATE;
    }
    return resolveRaceEntryDisplayStateSync(race, prediction);
  }, [race, prediction]);

  const asyncKey =
    race && prediction && syncState === null
      ? `${race.race_id}:${prediction.prediction_version}`
      : null;

  const [asyncState, setAsyncState] = useState<{
    key: string;
    state: RaceEntryDisplayState;
  } | null>(null);

  useEffect(() => {
    if (!asyncKey || !race || !prediction) {
      return;
    }
    let canceled = false;
    void resolveRaceEntryDisplayState(race, prediction).then((resolved) => {
      if (!canceled) {
        setAsyncState({ key: asyncKey, state: resolved });
      }
    });
    return () => {
      canceled = true;
    };
  }, [asyncKey, race, prediction]);

  if (!race) {
    return EMPTY_STATE;
  }
  if (syncState) {
    return syncState;
  }
  if (prediction && asyncState?.key === asyncKey) {
    return asyncState.state;
  }
  if (prediction) {
    return buildLoadingFallbackState(race, prediction);
  }
  return EMPTY_STATE;
}
