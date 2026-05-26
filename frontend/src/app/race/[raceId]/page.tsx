"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import { PredictionResultCard } from "@/components/prediction-result-card";
import {
  evaluatePrediction,
  fetchJobStatus,
  fetchLatestPrediction,
  fetchPredictionByVersion,
  fetchPredictionSnapshots,
  fetchRaceDetail,
  fetchSingleRaceOptionPresets,
  fetchSingleRaceUiOverridesEnvelope,
  fetchStoredPredictionEvaluation,
  predictRace,
  putSingleRaceUiOverrides,
  refreshRaceData,
} from "@/lib/api-client";
import {
  formatJstTimestamp,
  formatDataVersionTimestamp,
  formatLastUpdatedText,
  getErrorMessage,
  gradeColors,
} from "@/lib/format-utils";
import type {
  LatestPredictionResponse,
  PredictionEvaluationResponse,
  PredictionSnapshotListItem,
  RaceDetail,
  RefreshRaceResponse,
  SingleRaceOptionPreset,
  SingleRaceOptionPresetsResponse,
  SingleRaceUiOverridesEnvelope,
} from "@/lib/types";
import {
  clearPredictionJobId,
  loadPredictionJobId,
  savePredictionJobId,
} from "@/lib/prediction-job";
import {
  loadRacePredictUiPrefs,
  saveRacePredictUiPrefs,
  SINGLE_RACE_OPT_ACCORDION_VALUE,
} from "@/lib/race-predict-ui-prefs";

const MAX_JOB_POLL_ATTEMPTS = 45;
const INITIAL_JOB_POLL_INTERVAL_MS = 500;
const MAX_JOB_POLL_INTERVAL_MS = 2000;
type StrategyMode = "long_horizon" | "single_race_opt";
type SingleRaceOptionForm = {
  max_bet_per_race: string;
  max_tickets_total: string;
  max_tickets_per_bet_type: string;
  min_expected_return_index: string;
  max_share_per_bet_type: string;
  min_total_expected_profit_jpy: string;
  cover_pass_enabled: boolean;
  cover_pass_extra_budget_jpy: string;
  objective_or_hit_weight: string;
};
type SingleRacePresetButtonKey =
  | "conservative"
  | "standard"
  | "diversify"
  | "aggressive"
  | "gamble";
type SingleRaceOptionNumeric = {
  max_bet_per_race: number;
  max_tickets_total: number;
  max_tickets_per_bet_type: number;
  min_expected_return_index: number;
  max_share_per_bet_type: number;
  min_total_expected_profit_jpy: number;
  cover_pass_enabled: boolean;
  cover_pass_extra_budget_jpy: number;
  objective_or_hit_weight: number;
};
const SINGLE_RACE_PRESET_KEYS: readonly SingleRacePresetButtonKey[] = [
  "conservative",
  "standard",
  "diversify",
  "aggressive",
  "gamble",
] as const;

const SAVE_SINGLE_RACE_UI_DEBOUNCE_MS = 450;

const SINGLE_RACE_PRESET_LABEL: Record<SingleRacePresetButtonKey, string> = {
  conservative: "保守",
  standard: "標準",
  diversify: "分散",
  aggressive: "攻め",
  gamble: "勝負",
};

function formatSnapshotSelectLabel(row: PredictionSnapshotListItem): string {
  const t = formatJstTimestamp(row.generated_at);
  const mode =
    row.strategy_mode === "single_race_opt" ? "単体最適化" : "長期運用";
  let presetPart = "";
  if (
    row.strategy_mode === "single_race_opt" &&
    row.single_race_preset != null &&
    SINGLE_RACE_PRESET_KEYS.includes(
      row.single_race_preset as SingleRacePresetButtonKey,
    )
  ) {
    const pk = row.single_race_preset as SingleRacePresetButtonKey;
    presetPart = ` · ${SINGLE_RACE_PRESET_LABEL[pk]}`;
  }
  return `${t} · ${row.decision} · ${mode}${presetPart}`;
}

const DEFAULT_SINGLE_RACE_PRESETS: Record<
  SingleRacePresetButtonKey,
  SingleRaceOptionNumeric
> = {
  conservative: {
    max_bet_per_race: 1500,
    max_tickets_total: 4,
    max_tickets_per_bet_type: 2,
    min_expected_return_index: 1.08,
    max_share_per_bet_type: 0.5,
    min_total_expected_profit_jpy: 100,
    cover_pass_enabled: false,
    cover_pass_extra_budget_jpy: 0,
    objective_or_hit_weight: 0,
  },
  standard: {
    max_bet_per_race: 3000,
    max_tickets_total: 6,
    max_tickets_per_bet_type: 4,
    min_expected_return_index: 1.03,
    max_share_per_bet_type: 0.6,
    min_total_expected_profit_jpy: 0,
    cover_pass_enabled: false,
    cover_pass_extra_budget_jpy: 0,
    objective_or_hit_weight: 0,
  },
  diversify: {
    max_bet_per_race: 3000,
    max_tickets_total: 6,
    max_tickets_per_bet_type: 4,
    min_expected_return_index: 1.03,
    max_share_per_bet_type: 0.6,
    min_total_expected_profit_jpy: 0,
    cover_pass_enabled: true,
    cover_pass_extra_budget_jpy: 1000,
    objective_or_hit_weight: 0,
  },
  aggressive: {
    max_bet_per_race: 5000,
    max_tickets_total: 10,
    max_tickets_per_bet_type: 6,
    min_expected_return_index: 1.01,
    max_share_per_bet_type: 0.8,
    min_total_expected_profit_jpy: 0,
    cover_pass_enabled: false,
    cover_pass_extra_budget_jpy: 0,
    objective_or_hit_weight: 0,
  },
  gamble: {
    max_bet_per_race: 5000,
    max_tickets_total: 20,
    max_tickets_per_bet_type: 20,
    min_expected_return_index: 1.0,
    max_share_per_bet_type: 0.95,
    min_total_expected_profit_jpy: 0,
    cover_pass_enabled: false,
    cover_pass_extra_budget_jpy: 0,
    objective_or_hit_weight: 0,
  },
};

function parseOptionalInt(value: string): number | undefined {
  const parsed = Number.parseInt(value, 10);
  return Number.isFinite(parsed) ? parsed : undefined;
}

function parseOptionalFloat(value: string): number | undefined {
  const parsed = Number.parseFloat(value);
  return Number.isFinite(parsed) ? parsed : undefined;
}

function validateSingleRaceOptions(
  options: SingleRaceOptionForm,
): string | null {
  const maxBet = parseOptionalInt(options.max_bet_per_race);
  const maxTicketsTotal = parseOptionalInt(options.max_tickets_total);
  const maxTicketsPerType = parseOptionalInt(options.max_tickets_per_bet_type);
  const minEri = parseOptionalFloat(options.min_expected_return_index);
  const maxShare = parseOptionalFloat(options.max_share_per_bet_type);
  const minProfit = parseOptionalInt(options.min_total_expected_profit_jpy);
  if (maxBet == null || maxBet < 100) {
    return "レース予算は 100 円以上で入力すること";
  }
  if (maxTicketsTotal == null || maxTicketsTotal < 1) {
    return "総点数上限は 1 以上で入力すること";
  }
  if (maxTicketsPerType == null || maxTicketsPerType < 1) {
    return "券種別点数上限は 1 以上で入力すること";
  }
  if (maxTicketsPerType > maxTicketsTotal) {
    return "券種別点数上限は総点数上限以下にすること";
  }
  if (minEri == null || minEri < 0) {
    return "最低 ERI は 0 以上で入力すること";
  }
  if (maxShare == null || maxShare < 0 || maxShare > 1) {
    return "券種別比率上限は 0.00 から 1.00 の範囲で入力すること";
  }
  if (minProfit == null || minProfit < 0) {
    return "最低期待利益は 0 円以上で入力すること";
  }
  const coverExtra = parseOptionalInt(options.cover_pass_extra_budget_jpy);
  if (coverExtra == null || coverExtra < 0) {
    return "カバー上乗せ予算は 0 円以上の整数で入力すること";
  }
  const orW = parseOptionalFloat(options.objective_or_hit_weight);
  if (orW == null || orW < 0) {
    return "OR 目的重みは 0 以上の数値で入力すること";
  }
  return null;
}

function numericOptionToForm(
  option: SingleRaceOptionNumeric,
): SingleRaceOptionForm {
  return {
    max_bet_per_race: String(option.max_bet_per_race),
    max_tickets_total: String(option.max_tickets_total),
    max_tickets_per_bet_type: String(option.max_tickets_per_bet_type),
    min_expected_return_index: String(option.min_expected_return_index),
    max_share_per_bet_type: String(option.max_share_per_bet_type),
    min_total_expected_profit_jpy: String(option.min_total_expected_profit_jpy),
    cover_pass_enabled: option.cover_pass_enabled,
    cover_pass_extra_budget_jpy: String(option.cover_pass_extra_budget_jpy),
    objective_or_hit_weight: String(option.objective_or_hit_weight),
  };
}

function apiPresetToForm(option: SingleRaceOptionPreset): SingleRaceOptionForm {
  return numericOptionToForm({
    max_bet_per_race: option.max_bet_per_race ?? 0,
    max_tickets_total: option.max_tickets_total ?? 0,
    max_tickets_per_bet_type: option.max_tickets_per_bet_type ?? 0,
    min_expected_return_index: option.min_expected_return_index ?? 0,
    max_share_per_bet_type: option.max_share_per_bet_type ?? 0,
    min_total_expected_profit_jpy: option.min_total_expected_profit_jpy ?? 0,
    cover_pass_enabled: option.cover_pass_enabled ?? false,
    cover_pass_extra_budget_jpy: option.cover_pass_extra_budget_jpy ?? 0,
    objective_or_hit_weight: option.objective_or_hit_weight ?? 0,
  });
}

function formToApiPreset(form: SingleRaceOptionForm): SingleRaceOptionPreset {
  return {
    max_bet_per_race: parseOptionalInt(form.max_bet_per_race)!,
    max_tickets_total: parseOptionalInt(form.max_tickets_total)!,
    max_tickets_per_bet_type: parseOptionalInt(form.max_tickets_per_bet_type)!,
    min_expected_return_index: parseOptionalFloat(
      form.min_expected_return_index,
    )!,
    max_share_per_bet_type: parseOptionalFloat(form.max_share_per_bet_type)!,
    min_total_expected_profit_jpy: parseOptionalInt(
      form.min_total_expected_profit_jpy,
    )!,
    cover_pass_enabled: form.cover_pass_enabled,
    cover_pass_extra_budget_jpy: parseOptionalInt(
      form.cover_pass_extra_budget_jpy,
    )!,
    objective_or_hit_weight: parseOptionalFloat(form.objective_or_hit_weight)!,
  };
}

function presetFormMapToApiResponse(
  forms: Record<SingleRacePresetButtonKey, SingleRaceOptionForm>,
): SingleRaceOptionPresetsResponse | null {
  for (const key of SINGLE_RACE_PRESET_KEYS) {
    if (validateSingleRaceOptions(forms[key])) {
      return null;
    }
  }
  return {
    conservative: formToApiPreset(forms.conservative),
    standard: formToApiPreset(forms.standard),
    diversify: formToApiPreset(forms.diversify),
    aggressive: formToApiPreset(forms.aggressive),
    gamble: formToApiPreset(forms.gamble),
  };
}

function presetsResponseToFormMap(
  presets: SingleRaceOptionPresetsResponse,
): Record<SingleRacePresetButtonKey, SingleRaceOptionForm> {
  return {
    conservative: apiPresetToForm(presets.conservative),
    standard: apiPresetToForm(presets.standard),
    diversify: apiPresetToForm(presets.diversify),
    aggressive: apiPresetToForm(presets.aggressive),
    gamble: apiPresetToForm(presets.gamble),
  };
}

function initialSingleRacePresetForms(): Record<
  SingleRacePresetButtonKey,
  SingleRaceOptionForm
> {
  return {
    conservative: numericOptionToForm(DEFAULT_SINGLE_RACE_PRESETS.conservative),
    standard: numericOptionToForm(DEFAULT_SINGLE_RACE_PRESETS.standard),
    diversify: numericOptionToForm(DEFAULT_SINGLE_RACE_PRESETS.diversify),
    aggressive: numericOptionToForm(DEFAULT_SINGLE_RACE_PRESETS.aggressive),
    gamble: numericOptionToForm(DEFAULT_SINGLE_RACE_PRESETS.gamble),
  };
}

export default function RaceDetailPage() {
  const params = useParams<{ raceId: string }>();
  const router = useRouter();
  const searchParams = useSearchParams();
  const raceId = params.raceId;
  const backDate = searchParams.get("date") ?? "";
  const backCourse = searchParams.get("course") ?? "";
  const predictionVersionFromUrl = searchParams.get("pv");
  const backHref = (() => {
    const p = new URLSearchParams();
    if (backDate) p.set("date", backDate);
    if (backCourse) p.set("course", backCourse);
    const query = p.toString();
    return query ? `/?${query}` : "/";
  })();

  const [race, setRace] = useState<RaceDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshInfo, setRefreshInfo] = useState<RefreshRaceResponse | null>(
    null,
  );
  const [refreshError, setRefreshError] = useState<string | null>(null);
  const [predicting, setPredicting] = useState(false);
  const [prediction, setPrediction] = useState<LatestPredictionResponse | null>(
    null,
  );
  const [predictionError, setPredictionError] = useState<string | null>(null);
  const [predictionQueryLoading, setPredictionQueryLoading] = useState(false);
  const [predictionSnapshots, setPredictionSnapshots] = useState<
    PredictionSnapshotListItem[]
  >([]);
  const [predictionEvaluation, setPredictionEvaluation] =
    useState<PredictionEvaluationResponse | null>(null);
  const [predictionEvaluationLoading, setPredictionEvaluationLoading] =
    useState(false);
  const [predictionEvaluationError, setPredictionEvaluationError] = useState<
    string | null
  >(null);
  const [pendingJobId, setPendingJobId] = useState<string | null>(null);
  const [jobNotice, setJobNotice] = useState<string | null>(null);
  const [strategyMode, setStrategyMode] =
    useState<StrategyMode>("long_horizon");
  const [singleRacePreset, setSingleRacePreset] =
    useState<SingleRacePresetButtonKey>("standard");
  const singleRacePresetRef = useRef<SingleRacePresetButtonKey>("standard");
  const [singleRacePresetForms, setSingleRacePresetForms] = useState<
    Record<SingleRacePresetButtonKey, SingleRaceOptionForm>
  >(() => initialSingleRacePresetForms());
  const singleRacePresetDefaultsRef = useRef<
    Record<SingleRacePresetButtonKey, SingleRaceOptionForm>
  >(initialSingleRacePresetForms());
  const [singleRaceOptions, setSingleRaceOptions] =
    useState<SingleRaceOptionForm>(
      numericOptionToForm(DEFAULT_SINGLE_RACE_PRESETS.standard),
    );
  const [singleRacePresetsHydrated, setSingleRacePresetsHydrated] =
    useState(false);
  const [singleRaceUiPersistenceEnabled, setSingleRaceUiPersistenceEnabled] =
    useState(false);
  const [singleRaceAccordionValue, setSingleRaceAccordionValue] =
    useState<string>(SINGLE_RACE_OPT_ACCORDION_VALUE);
  const [racePredictLocalPrefsReady, setRacePredictLocalPrefsReady] =
    useState(false);
  const singleRacePresetFormsRef = useRef(singleRacePresetForms);
  const [localPrefsApplied, setLocalPrefsApplied] = useState(false);
  const [syncedPredictionVersion, setSyncedPredictionVersion] = useState<
    string | null
  >(null);

  useEffect(() => {
    singleRacePresetRef.current = singleRacePreset;
  }, [singleRacePreset]);

  useEffect(() => {
    singleRacePresetFormsRef.current = singleRacePresetForms;
  }, [singleRacePresetForms]);
  const patchSingleRaceOptions = useCallback(
    (patch: Partial<SingleRaceOptionForm>) => {
      setSingleRaceOptions((prev) => {
        const next = { ...prev, ...patch };
        const key = singleRacePresetRef.current;
        setSingleRacePresetForms((forms) => ({
          ...forms,
          [key]: next,
        }));
        return next;
      });
    },
    [],
  );
  const singleRaceOptionError =
    strategyMode === "single_race_opt"
      ? validateSingleRaceOptions(singleRaceOptions)
      : null;
  /** URL の pv（または最新）と、表示中の prediction が一致しているときのみ評価実行を許可する */
  const predictionSyncedWithUrl =
    prediction != null &&
    !predictionQueryLoading &&
    (predictionVersionFromUrl == null ||
      prediction.prediction_version === predictionVersionFromUrl);
  const pollingTokenRef = useRef(0);
  const activeJobIdRef = useRef<string | null>(null);

  const predictionQueryKey = `${raceId ?? ""}:${predictionVersionFromUrl ?? ""}`;
  const latestSnapshotVersion =
    predictionSnapshots[0]?.prediction_version ?? null;
  const predictionCacheHit =
    raceId != null &&
    (predictionVersionFromUrl == null
      ? prediction?.race_id === raceId &&
        (latestSnapshotVersion == null ||
          prediction.prediction_version === latestSnapshotVersion)
      : prediction?.race_id === raceId &&
        prediction.prediction_version === predictionVersionFromUrl);
  const [syncedPredictionQueryKey, setSyncedPredictionQueryKey] =
    useState(predictionQueryKey);
  if (predictionQueryKey !== syncedPredictionQueryKey) {
    setSyncedPredictionQueryKey(predictionQueryKey);
    if (!predictionCacheHit) {
      setPredictionQueryLoading(true);
    }
  }
  if (predictionCacheHit && predictionQueryLoading) {
    setPredictionQueryLoading(false);
  }

  const evaluationSyncKey =
    raceId &&
    prediction &&
    prediction.race_id === raceId &&
    (predictionVersionFromUrl == null ||
      prediction.prediction_version === predictionVersionFromUrl)
      ? `${raceId}:${prediction.prediction_version}`
      : "";
  const [syncedEvaluationKey, setSyncedEvaluationKey] = useState("");
  if (evaluationSyncKey !== syncedEvaluationKey) {
    setSyncedEvaluationKey(evaluationSyncKey);
    setPredictionEvaluation(null);
    setPredictionEvaluationError(null);
    setPredictionEvaluationLoading(false);
  }

  const [loadedRaceId, setLoadedRaceId] = useState(raceId);
  if (raceId !== loadedRaceId) {
    setLoadedRaceId(raceId);
    setLoading(true);
    setError(null);
  }

  if (singleRacePresetsHydrated && !localPrefsApplied) {
    setLocalPrefsApplied(true);
    const prefs = loadRacePredictUiPrefs();
    if (prefs) {
      setStrategyMode(prefs.strategy_mode);
      setSingleRacePreset(prefs.single_race_preset);
      setSingleRaceAccordionValue(prefs.single_race_accordion);
      setSingleRaceOptions({
        ...singleRacePresetForms[prefs.single_race_preset],
      });
    }
    setRacePredictLocalPrefsReady(true);
  }

  if (prediction && prediction.prediction_version !== syncedPredictionVersion) {
    setSyncedPredictionVersion(prediction.prediction_version);
    const mode = prediction.strategy_summary.strategy_mode;
    setStrategyMode(mode);
    const preset = prediction.single_race_preset;
    if (
      mode === "single_race_opt" &&
      preset != null &&
      SINGLE_RACE_PRESET_KEYS.includes(preset as SingleRacePresetButtonKey)
    ) {
      const key = preset as SingleRacePresetButtonKey;
      setSingleRacePreset(key);
      setSingleRaceOptions({ ...singleRacePresetForms[key] });
    }
  }

  const loadDetail = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchRaceDetail(id);
      setRace(data);
    } catch (e) {
      setError(getErrorMessage(e, "データの取得に失敗しました"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!raceId) {
      return;
    }
    let canceled = false;
    void fetchRaceDetail(raceId)
      .then((data) => {
        if (!canceled) {
          setRace(data);
        }
      })
      .catch((e) => {
        if (!canceled) {
          setError(getErrorMessage(e, "データの取得に失敗しました"));
        }
      })
      .finally(() => {
        if (!canceled) {
          setLoading(false);
        }
      });
    return () => {
      canceled = true;
    };
  }, [raceId]);

  useEffect(() => {
    let canceled = false;
    async function loadSingleRacePresetsAndOverrides(): Promise<void> {
      const emptyEnvelope: SingleRaceUiOverridesEnvelope = {
        persistence_enabled: false,
        presets: null,
      };
      const [presetsResult, envelopeResult] = await Promise.allSettled([
        fetchSingleRaceOptionPresets(),
        fetchSingleRaceUiOverridesEnvelope(),
      ]);
      if (canceled) {
        return;
      }
      if (presetsResult.status !== "fulfilled") {
        setSingleRaceUiPersistenceEnabled(false);
        setSingleRacePresetsHydrated(true);
        return;
      }
      const mapped = presetsResponseToFormMap(presetsResult.value);
      singleRacePresetDefaultsRef.current = mapped;
      const envelope: SingleRaceUiOverridesEnvelope =
        envelopeResult.status === "fulfilled"
          ? envelopeResult.value
          : emptyEnvelope;
      setSingleRaceUiPersistenceEnabled(Boolean(envelope.persistence_enabled));
      let merged: Record<SingleRacePresetButtonKey, SingleRaceOptionForm> = {
        ...mapped,
      };
      if (envelope.persistence_enabled && envelope.presets) {
        const p = envelope.presets;
        merged = {
          conservative: apiPresetToForm(p.conservative),
          standard: apiPresetToForm(p.standard),
          diversify: apiPresetToForm(p.diversify),
          aggressive: apiPresetToForm(p.aggressive),
          gamble: apiPresetToForm(p.gamble),
        };
      }
      setSingleRacePresetForms(merged);
      const key = singleRacePresetRef.current;
      setSingleRaceOptions(merged[key]);
      setSingleRacePresetsHydrated(true);
    }
    void loadSingleRacePresetsAndOverrides();
    return () => {
      canceled = true;
    };
  }, []);

  useEffect(() => {
    if (!racePredictLocalPrefsReady) {
      return;
    }
    saveRacePredictUiPrefs({
      strategy_mode: strategyMode,
      single_race_preset: singleRacePreset,
      single_race_accordion:
        singleRaceAccordionValue === SINGLE_RACE_OPT_ACCORDION_VALUE
          ? SINGLE_RACE_OPT_ACCORDION_VALUE
          : "",
    });
  }, [
    racePredictLocalPrefsReady,
    strategyMode,
    singleRacePreset,
    singleRaceAccordionValue,
  ]);

  useEffect(() => {
    if (!singleRacePresetsHydrated || !singleRaceUiPersistenceEnabled) {
      return;
    }
    const body = presetFormMapToApiResponse(singleRacePresetForms);
    if (body == null) {
      return;
    }
    const timer = window.setTimeout(() => {
      void putSingleRaceUiOverrides(body).catch(() => {
        // 保存失敗は握り潰す（次回編集で再試行される）
      });
    }, SAVE_SINGLE_RACE_UI_DEBOUNCE_MS);
    return () => window.clearTimeout(timer);
  }, [
    singleRacePresetForms,
    singleRacePresetsHydrated,
    singleRaceUiPersistenceEnabled,
  ]);

  useEffect(
    () => () => {
      pollingTokenRef.current += 1;
      activeJobIdRef.current = null;
    },
    [],
  );

  useEffect(() => {
    if (!raceId || predictionCacheHit) {
      return;
    }
    let canceled = false;
    void (async () => {
      try {
        const loaded = predictionVersionFromUrl
          ? await fetchPredictionByVersion(raceId, predictionVersionFromUrl)
          : await fetchLatestPrediction(raceId);
        if (!canceled) {
          setPrediction(loaded);
          setPredictionError(null);
        }
      } catch (e) {
        if (predictionVersionFromUrl) {
          try {
            const latest = await fetchLatestPrediction(raceId);
            if (!canceled) {
              setPrediction(latest);
              setPredictionError(
                `指定バージョン(${predictionVersionFromUrl})が見つからないため最新予測を表示しました`,
              );
            }
            return;
          } catch {
            // latest 取得にも失敗した場合は下の共通処理に流す。
          }
        }
        if (!canceled) {
          setPrediction(null);
          setPredictionError(
            getErrorMessage(e, "予測結果の取得に失敗しました"),
          );
        }
      } finally {
        if (!canceled) {
          setPredictionQueryLoading(false);
        }
      }
    })();
    return () => {
      canceled = true;
    };
  }, [raceId, predictionVersionFromUrl, predictionCacheHit]);

  useEffect(() => {
    let canceled = false;

    if (!raceId || !prediction || prediction.race_id !== raceId) {
      return () => {
        canceled = true;
      };
    }

    const syncedWithUrl =
      predictionVersionFromUrl == null ||
      prediction.prediction_version === predictionVersionFromUrl;
    if (!syncedWithUrl) {
      return () => {
        canceled = true;
      };
    }

    if (prediction.decision !== "BET" || prediction.tickets.length === 0) {
      return () => {
        canceled = true;
      };
    }

    void fetchStoredPredictionEvaluation(raceId, prediction.prediction_version)
      .then((stored) => {
        if (!canceled) {
          setPredictionEvaluation(stored);
          setPredictionEvaluationError(null);
        }
      })
      .catch((e) => {
        if (!canceled) {
          setPredictionEvaluationError(
            getErrorMessage(e, "保存済み評価の取得に失敗しました"),
          );
        }
      });

    return () => {
      canceled = true;
    };
  }, [raceId, prediction, predictionVersionFromUrl]);

  const replaceQueryParams = useCallback(
    (updates: Record<string, string | null>): void => {
      if (!raceId) return;
      const nextParams = new URLSearchParams(searchParams.toString());
      for (const [key, value] of Object.entries(updates)) {
        if (value === null) {
          nextParams.delete(key);
        } else {
          nextParams.set(key, value);
        }
      }
      const query = nextParams.toString();
      router.replace(query ? `/race/${raceId}?${query}` : `/race/${raceId}`, {
        scroll: false,
      });
    },
    [raceId, router, searchParams],
  );

  useEffect(() => {
    if (!raceId) {
      return;
    }
    let canceled = false;
    void fetchPredictionSnapshots(raceId)
      .then((rows) => {
        if (!canceled) {
          setPredictionSnapshots(rows);
        }
      })
      .catch(() => {
        if (!canceled) {
          setPredictionSnapshots([]);
        }
      });
    return () => {
      canceled = true;
    };
  }, [raceId, prediction?.prediction_version]);

  const setPendingJob = useCallback(
    (jobId: string): void => {
      if (!raceId) return;
      savePredictionJobId(raceId, jobId);
      setPendingJobId(jobId);
      replaceQueryParams({ jid: jobId });
    },
    [raceId, replaceQueryParams],
  );

  const clearPendingJob = useCallback((): void => {
    if (!raceId) return;
    clearPredictionJobId(raceId);
    setPendingJobId(null);
    replaceQueryParams({ jid: null });
  }, [raceId, replaceQueryParams]);

  const monitorPredictionJob = useCallback(
    async (jobId: string, source: "new" | "resume"): Promise<void> => {
      if (!raceId) return;
      if (activeJobIdRef.current === jobId) return;
      activeJobIdRef.current = jobId;
      const token = ++pollingTokenRef.current;
      setPredicting(true);
      setPendingJobId(jobId);
      setJobNotice(
        source === "resume" ? "前回ジョブを復元して監視中である" : null,
      );

      let intervalMs = INITIAL_JOB_POLL_INTERVAL_MS;
      try {
        for (
          let attempts = 0;
          attempts < MAX_JOB_POLL_ATTEMPTS;
          attempts += 1
        ) {
          if (token !== pollingTokenRef.current) return;
          const status = await fetchJobStatus(jobId);
          if (status.status === "succeeded" && status.result) {
            clearPendingJob();
            replaceQueryParams({
              pv: status.result.prediction_version,
              jid: null,
            });
            setPrediction({
              race_id: status.result.race_id,
              prediction_version: status.result.prediction_version,
              generated_at: status.result.generated_at,
              data_version: status.result.data_version,
              snapshot_at: status.result.snapshot_at,
              fallback_used: status.result.fallback_used,
              realtime_ml_diagnostics: status.result
                .realtime_ml_diagnostics ?? {
                attempted: false,
                success: false,
              },
              computed_minutes_before: status.result.computed_minutes_before,
              applied_minutes_before: status.result.applied_minutes_before,
              decision: status.result.decision,
              no_bet_reason_code: status.result.no_bet_reason_code,
              no_bet_reason_label: status.result.no_bet_reason_label,
              no_bet_next_action: status.result.no_bet_next_action,
              no_bet_reason_code_by_bet_type:
                status.result.no_bet_reason_code_by_bet_type,
              no_bet_reason_label_by_bet_type:
                status.result.no_bet_reason_label_by_bet_type,
              no_bet_next_action_by_bet_type:
                status.result.no_bet_next_action_by_bet_type,
              no_bet_status_by_bet_type:
                status.result.no_bet_status_by_bet_type,
              no_bet_reason: status.result.no_bet_reason,
              tickets: status.result.tickets,
              reference_tickets: status.result.reference_tickets,
              strategy_summary: status.result.strategy_summary,
              bet_recommendation_score: status.result.bet_recommendation_score,
              bet_recommendation_stars: status.result.bet_recommendation_stars,
              single_race_preset: status.result.single_race_preset ?? null,
              single_race_applied_options:
                status.result.single_race_applied_options ?? null,
              session_mode: status.result.session_mode ?? "pro",
              play_session_id: status.result.play_session_id ?? null,
              pro_race_tactic: status.result.pro_race_tactic ?? null,
            });
            setPredictionError(null);
            setJobNotice(null);
            return;
          }
          if (status.status === "failed" || status.status === "canceled") {
            clearPendingJob();
            throw new Error(
              status.error?.message ?? "予測ジョブが失敗しました",
            );
          }
          await new Promise((resolve) => setTimeout(resolve, intervalMs));
          intervalMs = Math.min(intervalMs * 2, MAX_JOB_POLL_INTERVAL_MS);
        }
        setPredictionError(
          "予測ジョブは継続中の可能性がある。ページ再訪時に結果を復元できる。",
        );
        setJobNotice("ジョブ監視を一時停止した。後で再訪すれば再開できる。");
      } finally {
        if (token === pollingTokenRef.current) {
          setPredicting(false);
        }
        if (activeJobIdRef.current === jobId) {
          activeJobIdRef.current = null;
        }
      }
    },
    [raceId, clearPendingJob, replaceQueryParams],
  );

  useEffect(() => {
    if (!raceId) return;
    const jobIdFromQuery = searchParams.get("jid");
    const jobIdFromStorage = loadPredictionJobId(raceId);
    const restoredJobId = jobIdFromQuery ?? jobIdFromStorage;
    if (!restoredJobId) return;
    if (!jobIdFromQuery) {
      replaceQueryParams({ jid: restoredJobId });
    }
    if (activeJobIdRef.current === restoredJobId) return;
    void monitorPredictionJob(restoredJobId, "resume");
  }, [raceId, searchParams, monitorPredictionJob, replaceQueryParams]);

  const onPredict = useCallback(async (): Promise<void> => {
    if (!raceId) return;
    if (predicting) return;
    if (singleRaceOptionError) {
      setPredictionError(singleRaceOptionError);
      return;
    }
    setPredicting(true);
    setPredictionError(null);
    setRefreshError(null);
    setJobNotice(null);
    try {
      try {
        const info = await refreshRaceData(raceId);
        setRefreshInfo(info);
        await loadDetail(raceId);
      } catch (e) {
        setRefreshError(
          getErrorMessage(
            e,
            "最新データの取得に失敗したため、既存データで予測を継続しました",
          ),
        );
      }
      const accepted = await predictRace(raceId, {
        use_latest_data: true,
        allow_fallback: true,
        strategy_mode: strategyMode,
        single_race_preset:
          strategyMode === "single_race_opt" ? singleRacePreset : null,
        single_race_overrides:
          strategyMode === "single_race_opt"
            ? {
                max_bet_per_race: parseOptionalInt(
                  singleRaceOptions.max_bet_per_race,
                ),
                max_tickets_total: parseOptionalInt(
                  singleRaceOptions.max_tickets_total,
                ),
                max_tickets_per_bet_type: parseOptionalInt(
                  singleRaceOptions.max_tickets_per_bet_type,
                ),
                min_expected_return_index: parseOptionalFloat(
                  singleRaceOptions.min_expected_return_index,
                ),
                max_share_per_bet_type: parseOptionalFloat(
                  singleRaceOptions.max_share_per_bet_type,
                ),
                min_total_expected_profit_jpy: parseOptionalInt(
                  singleRaceOptions.min_total_expected_profit_jpy,
                ),
                cover_pass_enabled: singleRaceOptions.cover_pass_enabled,
                cover_pass_extra_budget_jpy: parseOptionalInt(
                  singleRaceOptions.cover_pass_extra_budget_jpy,
                ),
                objective_or_hit_weight: parseOptionalFloat(
                  singleRaceOptions.objective_or_hit_weight,
                ),
              }
            : undefined,
      });
      setPendingJob(accepted.job_id);
      await monitorPredictionJob(accepted.job_id, "new");
    } catch (e) {
      setPredictionError(getErrorMessage(e, "予測実行に失敗しました"));
      setPredicting(false);
    }
  }, [
    raceId,
    loadDetail,
    predicting,
    monitorPredictionJob,
    setPendingJob,
    strategyMode,
    singleRaceOptions,
    singleRaceOptionError,
    singleRacePreset,
  ]);

  const onEvaluatePrediction = useCallback(async (): Promise<void> => {
    if (!raceId || !prediction || prediction.decision !== "BET") {
      return;
    }
    if (!predictionSyncedWithUrl) {
      return;
    }
    if (prediction.tickets.length === 0) {
      return;
    }
    setPredictionEvaluation(null);
    setPredictionEvaluationError(null);
    setPredictionEvaluationLoading(true);
    try {
      const res = await evaluatePrediction(raceId, {
        prediction_version: prediction.prediction_version,
      });
      setPredictionEvaluation(res);
    } catch (e) {
      setPredictionEvaluationError(
        getErrorMessage(e, "評価の取得に失敗しました"),
      );
    } finally {
      setPredictionEvaluationLoading(false);
    }
  }, [raceId, prediction, predictionSyncedWithUrl]);

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-4">
        <Link href={backHref}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="mr-2 h-4 w-4" />
            レース一覧に戻る
          </Button>
        </Link>
        <div className="border-destructive/50 bg-destructive/10 text-destructive rounded-lg border p-4 text-sm">
          {error}
        </div>
      </div>
    );
  }

  if (!race) return null;

  return (
    <div className="space-y-6">
      <Link href={backHref} className="mb-4 inline-block">
        <Button variant="ghost" size="sm">
          <ArrowLeft className="mr-2 h-4 w-4" />
          レース一覧に戻る
        </Button>
      </Link>

      <Card>
        <CardHeader>
          <CardTitle className="flex flex-wrap items-center gap-3">
            <span className="bg-muted text-foreground inline-flex h-9 min-w-14 shrink-0 items-center justify-center rounded-md border px-2 text-sm font-semibold">
              {race.race_number}R
            </span>
            <span className="text-xl">{race.race_name}</span>
            {race.grade && (
              <Badge
                className={gradeColors[race.grade] ?? "bg-gray-500 text-white"}
              >
                {race.grade}
              </Badge>
            )}
          </CardTitle>
        </CardHeader>
        <CardContent className="text-muted-foreground flex flex-wrap gap-x-4 gap-y-1 text-sm">
          <span>{race.course_name}</span>
          <span>
            {race.track_type}
            {race.distance}m
          </span>
          <span>{race.track_condition}</span>
          <span>{race.weather}</span>
          <span>{race.starter_count}頭</span>
          <span>{race.race_date}</span>
          <span>
            最終更新: {formatLastUpdatedText(race)}
            {race.db_timestamp_source ? ` (${race.db_timestamp_source})` : ""}
          </span>
        </CardContent>
      </Card>

      <div>
        <h3 className="mb-3 text-lg font-semibold">出馬表</h3>
        <RaceCardTable entries={race.entries} />
      </div>

      {prediction && (
        <PredictionResultCard
          prediction={prediction}
          race={race}
          predictionEvaluation={
            predictionEvaluation?.prediction_version ===
            prediction.prediction_version
              ? predictionEvaluation
              : null
          }
          predictionEvaluationLoading={predictionEvaluationLoading}
          predictionEvaluationError={predictionEvaluationError}
        />
      )}

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">予測実行</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="space-y-1">
            <p className="text-muted-foreground text-xs font-medium">モード</p>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant={
                  strategyMode === "long_horizon" ? "default" : "outline"
                }
                size="sm"
                onClick={() => setStrategyMode("long_horizon")}
                disabled={predicting}
              >
                長期運用
              </Button>
              <Button
                type="button"
                variant={
                  strategyMode === "single_race_opt" ? "default" : "outline"
                }
                size="sm"
                onClick={() => setStrategyMode("single_race_opt")}
                disabled={predicting}
              >
                単体レース最適化
              </Button>
            </div>
          </div>
          {strategyMode === "single_race_opt" && (
            <Accordion
              type="single"
              collapsible
              value={
                singleRaceAccordionValue === ""
                  ? undefined
                  : singleRaceAccordionValue
              }
              onValueChange={(next) =>
                setSingleRaceAccordionValue(next === undefined ? "" : next)
              }
              disabled={predicting}
              className="rounded-md border px-3"
            >
              <AccordionItem
                value={SINGLE_RACE_OPT_ACCORDION_VALUE}
                className="border-none"
              >
                <AccordionTrigger className="hover:no-underline">
                  単体レース最適化オプション
                </AccordionTrigger>
                <AccordionContent className="space-y-2">
                  <div className="flex justify-end">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={predicting}
                      onClick={() => {
                        const key = singleRacePreset;
                        const defaults = {
                          ...singleRacePresetDefaultsRef.current[key],
                        };
                        setSingleRacePresetForms((prev) => ({
                          ...prev,
                          [key]: defaults,
                        }));
                        setSingleRaceOptions(defaults);
                      }}
                    >
                      デフォルトに戻す
                    </Button>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button
                      type="button"
                      size="sm"
                      variant={
                        singleRacePreset === "conservative"
                          ? "default"
                          : "outline"
                      }
                      disabled={predicting}
                      onClick={() => {
                        setSingleRacePreset("conservative");
                        setSingleRaceOptions({
                          ...singleRacePresetForms.conservative,
                        });
                      }}
                    >
                      保守
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant={
                        singleRacePreset === "standard" ? "default" : "outline"
                      }
                      disabled={predicting}
                      onClick={() => {
                        setSingleRacePreset("standard");
                        setSingleRaceOptions({
                          ...singleRacePresetForms.standard,
                        });
                      }}
                    >
                      標準
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant={
                        singleRacePreset === "diversify" ? "default" : "outline"
                      }
                      disabled={predicting}
                      onClick={() => {
                        setSingleRacePreset("diversify");
                        setSingleRaceOptions({
                          ...singleRacePresetForms.diversify,
                        });
                      }}
                    >
                      分散
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant={
                        singleRacePreset === "aggressive"
                          ? "default"
                          : "outline"
                      }
                      disabled={predicting}
                      onClick={() => {
                        setSingleRacePreset("aggressive");
                        setSingleRaceOptions({
                          ...singleRacePresetForms.aggressive,
                        });
                      }}
                    >
                      攻め
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant={
                        singleRacePreset === "gamble" ? "default" : "outline"
                      }
                      disabled={predicting}
                      onClick={() => {
                        setSingleRacePreset("gamble");
                        setSingleRaceOptions({
                          ...singleRacePresetForms.gamble,
                        });
                      }}
                    >
                      勝負
                    </Button>
                  </div>
                  <div className="grid gap-2 sm:grid-cols-2">
                    <label className="text-muted-foreground flex flex-col gap-1 text-xs">
                      レース予算(円)
                      <input
                        type="number"
                        min={100}
                        step={100}
                        value={singleRaceOptions.max_bet_per_race}
                        onChange={(event) => {
                          patchSingleRaceOptions({
                            max_bet_per_race: event.target.value,
                          });
                        }}
                        disabled={predicting}
                        className="rounded-md border px-2 py-1 text-sm"
                      />
                    </label>
                    <label className="text-muted-foreground flex flex-col gap-1 text-xs">
                      総点数上限
                      <input
                        type="number"
                        min={1}
                        step={1}
                        value={singleRaceOptions.max_tickets_total}
                        onChange={(event) => {
                          patchSingleRaceOptions({
                            max_tickets_total: event.target.value,
                          });
                        }}
                        disabled={predicting}
                        className="rounded-md border px-2 py-1 text-sm"
                      />
                    </label>
                    <label className="text-muted-foreground flex flex-col gap-1 text-xs">
                      券種別点数上限
                      <input
                        type="number"
                        min={1}
                        step={1}
                        value={singleRaceOptions.max_tickets_per_bet_type}
                        onChange={(event) => {
                          patchSingleRaceOptions({
                            max_tickets_per_bet_type: event.target.value,
                          });
                        }}
                        disabled={predicting}
                        className="rounded-md border px-2 py-1 text-sm"
                      />
                    </label>
                    <label className="text-muted-foreground flex flex-col gap-1 text-xs">
                      最低 ERI
                      <input
                        type="number"
                        min={0}
                        step={0.01}
                        value={singleRaceOptions.min_expected_return_index}
                        onChange={(event) => {
                          patchSingleRaceOptions({
                            min_expected_return_index: event.target.value,
                          });
                        }}
                        disabled={predicting}
                        className="rounded-md border px-2 py-1 text-sm"
                      />
                    </label>
                    <label className="text-muted-foreground flex flex-col gap-1 text-xs">
                      券種別比率上限(0-1)
                      <input
                        type="number"
                        min={0}
                        max={1}
                        step={0.01}
                        value={singleRaceOptions.max_share_per_bet_type}
                        onChange={(event) => {
                          patchSingleRaceOptions({
                            max_share_per_bet_type: event.target.value,
                          });
                        }}
                        disabled={predicting}
                        className="rounded-md border px-2 py-1 text-sm"
                      />
                    </label>
                    <label className="text-muted-foreground flex flex-col gap-1 text-xs">
                      最低期待利益(円)
                      <input
                        type="number"
                        min={0}
                        step={10}
                        value={singleRaceOptions.min_total_expected_profit_jpy}
                        onChange={(event) => {
                          patchSingleRaceOptions({
                            min_total_expected_profit_jpy: event.target.value,
                          });
                        }}
                        disabled={predicting}
                        className="rounded-md border px-2 py-1 text-sm"
                      />
                    </label>
                    <label className="text-muted-foreground flex flex-col gap-1 text-xs sm:col-span-2">
                      OR 目的重み(0=オフ)
                      <input
                        type="number"
                        min={0}
                        step={100}
                        value={singleRaceOptions.objective_or_hit_weight}
                        onChange={(event) => {
                          patchSingleRaceOptions({
                            objective_or_hit_weight: event.target.value,
                          });
                        }}
                        disabled={predicting}
                        className="rounded-md border px-2 py-1 text-sm"
                      />
                      <span className="text-muted-foreground font-normal">
                        正のとき「少なくとも1枚的中」確率(独立近似)を目的に含め貪欲選抜。大きいほど的中寄り
                      </span>
                    </label>
                    <label className="text-muted-foreground flex cursor-pointer items-center gap-2 text-xs sm:col-span-2">
                      <input
                        type="checkbox"
                        checked={singleRaceOptions.cover_pass_enabled}
                        onChange={(event) => {
                          patchSingleRaceOptions({
                            cover_pass_enabled: event.target.checked,
                          });
                        }}
                        disabled={predicting}
                        className="size-4 rounded border"
                      />
                      残予算でカバー通過
                      <span className="hidden sm:inline">
                        （複勝・ワイド等を優先。馬単の同一2着は原則抑止、高ERI時のみ追加し得る）
                      </span>
                    </label>
                    <label className="text-muted-foreground flex flex-col gap-1 text-xs sm:col-span-2">
                      カバー上乗せ予算(円)
                      <input
                        type="number"
                        min={0}
                        step={100}
                        value={singleRaceOptions.cover_pass_extra_budget_jpy}
                        onChange={(event) => {
                          patchSingleRaceOptions({
                            cover_pass_extra_budget_jpy: event.target.value,
                          });
                        }}
                        disabled={predicting}
                        className="rounded-md border px-2 py-1 text-sm"
                      />
                      <span className="text-muted-foreground font-normal">
                        カバー通過 ON
                        時のみ第1段のレース予算に加算され、第2段の買い足しに使う
                      </span>
                    </label>
                  </div>
                  {singleRaceOptionError && (
                    <p className="text-xs text-amber-700">
                      {singleRaceOptionError}
                    </p>
                  )}
                </AccordionContent>
              </AccordionItem>
            </Accordion>
          )}
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              onClick={onPredict}
              disabled={predicting}
              variant="default"
            >
              {predicting ? "データ更新・予測中..." : "予測実行"}
            </Button>
            {prediction?.decision === "BET" &&
              prediction.tickets.length > 0 && (
                <Button
                  type="button"
                  onClick={() => void onEvaluatePrediction()}
                  disabled={
                    predicting ||
                    predictionEvaluationLoading ||
                    !predictionSyncedWithUrl
                  }
                  variant="secondary"
                  title={
                    !predictionSyncedWithUrl
                      ? "表示中の予測が URL の版と一致するまで待つこと"
                      : undefined
                  }
                >
                  {predictionEvaluationLoading ? "評価中..." : "評価実行"}
                </Button>
              )}
          </div>

          {(predictionSnapshots.length > 0 || predictionVersionFromUrl) && (
            <div className="flex max-w-md flex-col gap-1 pt-1">
              <label
                htmlFor="prediction-snapshot-select"
                className="text-muted-foreground text-xs font-medium"
              >
                保存済みスナップショット
              </label>
              <select
                id="prediction-snapshot-select"
                className="border-input bg-background ring-offset-background focus-visible:ring-ring h-9 w-full rounded-md border px-3 text-sm shadow-sm focus-visible:ring-2 focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50"
                value={predictionVersionFromUrl ?? ""}
                onChange={(event) => {
                  const v = event.target.value;
                  replaceQueryParams({
                    pv: v.length > 0 ? v : null,
                  });
                }}
                disabled={predicting}
              >
                <option value="">
                  最新（保存済みのうち時刻が新しいものを表示）
                </option>
                {predictionVersionFromUrl != null &&
                  !predictionSnapshots.some(
                    (s) => s.prediction_version === predictionVersionFromUrl,
                  ) && (
                    <option value={predictionVersionFromUrl}>
                      {predictionVersionFromUrl}（一覧未取得・表示中）
                    </option>
                  )}
                {predictionSnapshots.map((row) => (
                  <option
                    key={row.prediction_version}
                    value={row.prediction_version}
                  >
                    {formatSnapshotSelectLabel(row)}
                  </option>
                ))}
              </select>
            </div>
          )}

          {refreshInfo && (
            <div className="bg-muted/40 rounded-md border p-3 text-sm">
              <p>最終更新: {formatJstTimestamp(refreshInfo.snapshot_at)}</p>
              <p className="hidden sm:block">
                データ世代:{" "}
                {formatDataVersionTimestamp(refreshInfo.data_version)}
              </p>
            </div>
          )}
          {refreshError && (
            <div className="border-destructive/50 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
              {refreshError}
            </div>
          )}
          {predictionError && (
            <div className="border-destructive/50 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
              {predictionError}
            </div>
          )}
          {jobNotice && (
            <div className="rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
              {jobNotice}
              {pendingJobId && (
                <p className="mt-1 text-xs break-all">job_id: {pendingJobId}</p>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
