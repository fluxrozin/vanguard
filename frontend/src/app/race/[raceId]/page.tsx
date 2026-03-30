"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import {
  ApiClientError,
  fetchJobStatus,
  fetchLatestPrediction,
  fetchPredictionByVersion,
  fetchRaceDetail,
  predictRace,
  refreshRaceData,
} from "@/lib/api-client";
import { getBetTypeLabel } from "@/lib/bet-types";
import type {
  LatestPredictionResponse,
  PredictionTicket,
  RaceDetail,
  RefreshRaceResponse,
} from "@/lib/types";

const gradeColors: Record<string, string> = {
  G1: "bg-red-600 text-white",
  G2: "bg-blue-600 text-white",
  G3: "bg-green-600 text-white",
};

type NoBetStatus = "warn" | "stop";

function getNoBetStatusLabel(status: NoBetStatus): string {
  return status === "stop" ? "STOP" : "WARN";
}

function getNoBetStatusClass(status: NoBetStatus): string {
  return status === "stop"
    ? "bg-red-100 text-red-800 border-red-300"
    : "bg-amber-100 text-amber-800 border-amber-300";
}

type ExtendedPredictionTicket = PredictionTicket & {
  horse_number_2?: number | null;
  horse_name_2?: string | null;
  horse_number_3?: number | null;
  horse_name_3?: string | null;
};

type ExtendedPredictionStrategySummary =
  LatestPredictionResponse["strategy_summary"] & {
    budget_per_race?: number;
    budget_per_day?: number;
  };

function formatYen(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "--";
  }
  return `${new Intl.NumberFormat("ja-JP").format(value)}円`;
}

function formatTicketSelection(ticket: PredictionTicket): string {
  const extended = ticket as ExtendedPredictionTicket;
  const isPairBet =
    ticket.bet_type === "wide" ||
    ticket.bet_type === "quinella" ||
    ticket.bet_type === "exacta";
  const isTripleBet =
    ticket.bet_type === "trio" || ticket.bet_type === "trifecta";

  if (isTripleBet && extended.horse_number_2 && extended.horse_number_3) {
    const n2 = `${extended.horse_number_2}番 ${extended.horse_name_2 ?? ""}`;
    const n3 = `${extended.horse_number_3}番 ${extended.horse_name_3 ?? ""}`;
    return `${ticket.horse_number}番 ${ticket.horse_name} - ${n2} - ${n3}`;
  }
  if (isPairBet && extended.horse_number_2 && extended.horse_name_2) {
    return `${ticket.horse_number}番 ${ticket.horse_name} - ${extended.horse_number_2}番 ${extended.horse_name_2}`;
  }
  return `${ticket.horse_number}番 ${ticket.horse_name}`;
}

function buildTicketKey(ticket: PredictionTicket): string {
  const extended = ticket as ExtendedPredictionTicket;
  const n2 = extended.horse_number_2 ?? 0;
  const n3 = extended.horse_number_3 ?? 0;
  return `${ticket.race_id}-${ticket.bet_type}-${ticket.horse_number}-${n2}-${n3}`;
}

/** PAT（場外）で即入力しやすい買い方指示を生成する。軸馬→相手馬の形式。 */
function formatPatInstruction(ticket: PredictionTicket): {
  compact: string;
  label: string;
} {
  const extended = ticket as ExtendedPredictionTicket;
  const axis = ticket.horse_number;
  const partner = extended.horse_number_2;

  switch (ticket.bet_type) {
    case "win":
    case "show":
      return {
        compact: `${axis}番`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
    case "wide":
    case "quinella":
      if (partner != null) {
        return {
          compact: `${axis}番×${partner}番`,
          label: `${getBetTypeLabel(ticket.bet_type)} 軸${axis}番→相手${partner}番`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
    case "exacta":
      if (partner != null) {
        return {
          compact: `${axis}番→${partner}番`,
          label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番→${partner}番(1着→2着)`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
    case "trio": {
      const third = extended.horse_number_3;
      if (partner != null && third != null) {
        return {
          compact: `${axis}×${partner}×${third}`,
          label: `三連複 ${axis}-${partner}-${third}(順不同)`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `三連複 ${axis}番`,
      };
    }
    case "trifecta": {
      const third = extended.horse_number_3;
      if (partner != null && third != null) {
        return {
          compact: `${axis}→${partner}→${third}`,
          label: `三連単 ${axis}→${partner}→${third}(1着→2着→3着)`,
        };
      }
      return {
        compact: `${axis}番`,
        label: `三連単 ${axis}番`,
      };
    }
    default:
      return {
        compact: `${axis}番`,
        label: `${getBetTypeLabel(ticket.bet_type)} ${axis}番`,
      };
  }
}

function formatJstTimestamp(value: string | null | undefined): string {
  if (!value) {
    return "--";
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return "--";
  }
  const formatter = new Intl.DateTimeFormat("ja-JP", {
    timeZone: "Asia/Tokyo",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
  const parts = formatter.formatToParts(parsed);
  const map = new Map(parts.map((part) => [part.type, part.value]));
  const year = map.get("year") ?? "0000";
  const month = map.get("month") ?? "00";
  const day = map.get("day") ?? "00";
  const hour = map.get("hour") ?? "00";
  const minute = map.get("minute") ?? "00";
  const second = map.get("second") ?? "00";
  return `${year}-${month}-${day} ${hour}:${minute}:${second}`;
}

function formatDataVersionTimestamp(value: string | null | undefined): string {
  if (!value) {
    return "--";
  }
  const [timestamp] = value.split("#");
  return formatJstTimestamp(timestamp);
}

function formatJstDateAndTimeParts(
  value: string | null | undefined,
): { datePart: string; timePart: string } | null {
  if (!value) {
    return null;
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return null;
  }
  const formatter = new Intl.DateTimeFormat("ja-JP", {
    timeZone: "Asia/Tokyo",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
  const parts = formatter.formatToParts(parsed);
  const map = new Map(parts.map((part) => [part.type, part.value]));
  const year = map.get("year") ?? "0000";
  const month = map.get("month") ?? "00";
  const day = map.get("day") ?? "00";
  const hour = map.get("hour") ?? "00";
  const minute = map.get("minute") ?? "00";
  const second = map.get("second") ?? "00";
  return {
    datePart: `${year}-${month}-${day}`,
    timePart: `${hour}:${minute}:${second}`,
  };
}

function isSameTimestamp(
  lhs: string | null | undefined,
  rhs: string | null | undefined,
): boolean {
  if (!lhs || !rhs) {
    return false;
  }
  const l = new Date(lhs).getTime();
  const r = new Date(rhs).getTime();
  if (Number.isNaN(l) || Number.isNaN(r)) {
    return false;
  }
  return l === r;
}

function formatLastUpdatedText(race: RaceDetail): string {
  const maxTs = race.db_data_timestamp_max ?? race.db_data_timestamp;
  const minTs = race.db_data_timestamp_min;
  if (!maxTs) {
    return "--";
  }
  if (!minTs || isSameTimestamp(minTs, maxTs)) {
    return formatJstTimestamp(maxTs);
  }
  const minParts = formatJstDateAndTimeParts(minTs);
  const maxParts = formatJstDateAndTimeParts(maxTs);
  if (!minParts || !maxParts) {
    return `${formatJstTimestamp(minTs)} ～ ${formatJstTimestamp(maxTs)}`;
  }
  if (minParts.datePart === maxParts.datePart) {
    return `${minParts.datePart} ${minParts.timePart} ～ ${maxParts.timePart}`;
  }
  return `${minParts.datePart} ${minParts.timePart} ～ ${maxParts.datePart} ${maxParts.timePart}`;
}

function getErrorMessage(err: unknown, fallbackMessage: string): string {
  if (err instanceof ApiClientError && err.detail) {
    return `${err.detail.message} (${err.detail.code})`;
  }
  if (err instanceof Error) {
    return err.message;
  }
  return fallbackMessage;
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
    const params = new URLSearchParams();
    if (backDate) {
      params.set("date", backDate);
    }
    if (backCourse) {
      params.set("course", backCourse);
    }
    const query = params.toString();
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
    if (raceId) loadDetail(raceId);
  }, [raceId, loadDetail]);

  useEffect(() => {
    let canceled = false;
    async function loadPredictionByQuery(
      id: string,
      predictionVersion: string | null,
    ): Promise<void> {
      try {
        const loaded = predictionVersion
          ? await fetchPredictionByVersion(id, predictionVersion)
          : await fetchLatestPrediction(id);
        if (!canceled) {
          setPrediction(loaded);
          setPredictionError(null);
        }
      } catch (e) {
        if (predictionVersion) {
          try {
            const latest = await fetchLatestPrediction(id);
            if (!canceled) {
              setPrediction(latest);
              setPredictionError(
                `指定バージョン(${predictionVersion})が見つからないため最新予測を表示しました`,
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
      }
    }
    if (raceId) {
      loadPredictionByQuery(raceId, predictionVersionFromUrl);
    }
    return () => {
      canceled = true;
    };
  }, [raceId, predictionVersionFromUrl]);

  const onPredict = useCallback(async (): Promise<void> => {
    if (!raceId) {
      return;
    }
    setPredicting(true);
    setPredictionError(null);
    setRefreshError(null);
    try {
      try {
        const info = await refreshRaceData(raceId);
        setRefreshInfo(info);
        await loadDetail(raceId);
      } catch (e) {
        // データ更新失敗時も予測は継続し、フォールバックに委ねる。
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
      });
      let attempts = 0;
      while (attempts < 30) {
        const status = await fetchJobStatus(accepted.job_id);
        if (status.status === "succeeded" && status.result) {
          const nextParams = new URLSearchParams(searchParams.toString());
          nextParams.set("pv", status.result.prediction_version);
          router.replace(`/race/${raceId}?${nextParams.toString()}`);
          setPrediction({
            race_id: status.result.race_id,
            prediction_version: status.result.prediction_version,
            generated_at: status.result.generated_at,
            data_version: status.result.data_version,
            snapshot_at: status.result.snapshot_at,
            fallback_used: status.result.fallback_used,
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
            no_bet_status_by_bet_type: status.result.no_bet_status_by_bet_type,
            no_bet_reason: status.result.no_bet_reason,
            tickets: status.result.tickets,
            reference_tickets: status.result.reference_tickets,
            strategy_summary: status.result.strategy_summary,
          });
          return;
        }
        if (status.status === "failed" || status.status === "canceled") {
          throw new Error(status.error?.message ?? "予測ジョブが失敗しました");
        }
        attempts += 1;
        await new Promise((resolve) => setTimeout(resolve, 500));
      }
      throw new Error("予測ジョブがタイムアウトしました");
    } catch (e) {
      setPredictionError(getErrorMessage(e, "予測実行に失敗しました"));
    } finally {
      setPredicting(false);
    }
  }, [raceId, loadDetail, router, searchParams]);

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

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">予測実行</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              onClick={onPredict}
              disabled={predicting}
              variant="default"
            >
              {predicting ? "データ更新・予測中..." : "予測実行"}
            </Button>
          </div>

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
        </CardContent>
      </Card>

      {prediction && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-base">
              {prediction.decision === "NO_BET"
                ? "レース見送り"
                : "購入候補馬券"}
              {prediction.fallback_used && (
                <Badge variant="secondary">フォールバック実行</Badge>
              )}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {/* PAT（場外）買い方指示エリア：即入力しやすい形式 */}
            {(() => {
              const ticketsToShow =
                prediction.decision === "BET"
                  ? prediction.tickets
                  : (prediction.reference_tickets ?? []);
              if (ticketsToShow.length === 0) return null;
              const isReference = prediction.decision === "NO_BET";
              return (
                <div
                  className={
                    isReference
                      ? "rounded-md border border-amber-200 bg-amber-50/60 p-3"
                      : "rounded-md border-2 border-emerald-200 bg-emerald-50/80 p-3"
                  }
                >
                  <p className="text-muted-foreground mb-2 text-xs font-semibold tracking-wide uppercase">
                    {isReference
                      ? "PAT買い方（参考・購入非推奨）"
                      : "PAT買い方指示 ― 場外でそのまま入力"}
                  </p>
                  <div className="space-y-2 font-mono">
                    {ticketsToShow.map((ticket) => {
                      const { compact, label } = formatPatInstruction(ticket);
                      return (
                        <div
                          key={`pat-${buildTicketKey(ticket)}`}
                          className="flex flex-wrap items-baseline gap-2 rounded border bg-white/70 px-2 py-1.5"
                        >
                          <span className="text-foreground text-lg font-bold tracking-wide tabular-nums">
                            {compact}
                          </span>
                          <span className="text-muted-foreground text-xs">
                            {label}
                          </span>
                          <span className="ml-auto text-xs">
                            {ticket.recommended_bet_unit}円
                          </span>
                        </div>
                      );
                    })}
                  </div>
                  <p className="text-muted-foreground mt-1.5 text-[10px]">
                    軸馬→相手馬の形式。場外 PAT で馬番をそのまま入力できる。
                  </p>
                </div>
              );
            })()}
            <div className="text-muted-foreground hidden space-y-1 sm:block">
              <p>
                データ世代:{" "}
                {formatDataVersionTimestamp(prediction.data_version)}
              </p>
              <p>
                スナップショット: {formatJstTimestamp(prediction.snapshot_at)}
              </p>
            </div>
            <div className="space-y-2">
              {prediction.decision === "NO_BET" ? (
                <div className="space-y-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-900">
                  <div>
                    見送り理由: {prediction.no_bet_reason ?? "理由未設定"}
                    {prediction.no_bet_reason_code && (
                      <span className="ml-2 text-xs opacity-80">
                        (
                        {prediction.no_bet_reason_label ??
                          prediction.no_bet_reason_code}
                        )
                      </span>
                    )}
                  </div>
                  {prediction.no_bet_reason_code_by_bet_type && (
                    <div className="space-y-1 rounded border border-amber-200 bg-amber-100/60 p-2 text-xs">
                      <p className="font-medium">券種別見送り理由</p>
                      {Object.entries(
                        prediction.no_bet_reason_code_by_bet_type,
                      ).map(([betType, code]) => {
                        const statusMap =
                          prediction.no_bet_status_by_bet_type ?? {};
                        const labelMap =
                          prediction.no_bet_reason_label_by_bet_type ?? {};
                        const nextActionMap =
                          prediction.no_bet_next_action_by_bet_type ?? {};
                        const status =
                          statusMap[betType as keyof typeof statusMap] ??
                          "warn";
                        const nextAction =
                          nextActionMap[
                            betType as keyof typeof nextActionMap
                          ] ?? "再予測条件を確認すること";
                        return (
                          <div
                            key={betType}
                            className="space-y-1 rounded border border-amber-200 bg-white/70 px-2 py-1"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-medium">
                                {getBetTypeLabel(betType)}
                              </span>
                              <span className="text-right">
                                {labelMap[betType as keyof typeof labelMap] ??
                                  code}
                              </span>
                              <span
                                className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${getNoBetStatusClass(status)}`}
                              >
                                {getNoBetStatusLabel(status)}
                              </span>
                            </div>
                            <p className="text-[11px] text-amber-800">
                              次アクション: {nextAction}
                            </p>
                          </div>
                        );
                      })}
                    </div>
                  )}
                  {prediction.no_bet_next_action && (
                    <p className="text-xs">
                      全体アクション: {prediction.no_bet_next_action}
                    </p>
                  )}
                  {prediction.reference_tickets &&
                    prediction.reference_tickets.length > 0 && (
                      <div className="space-y-2 rounded border border-amber-300 bg-white/70 p-2">
                        <div className="flex items-center gap-2">
                          <p className="text-xs font-semibold">
                            参考候補（見送り中）
                          </p>
                          <Badge variant="destructive" className="text-[10px]">
                            購入非推奨
                          </Badge>
                        </div>
                        {prediction.reference_tickets.map((ticket) => (
                          <div
                            key={`ref-${buildTicketKey(ticket)}`}
                            className="rounded border border-amber-200 bg-amber-50/40 p-2"
                          >
                            <p className="flex items-center gap-2 font-medium">
                              <span>{formatTicketSelection(ticket)}</span>
                              <Badge variant="secondary">
                                {getBetTypeLabel(ticket.bet_type)}
                              </Badge>
                            </p>
                            <p className="text-xs text-amber-900">
                              参考指標: 信頼度{" "}
                              {(ticket.confidence * 100).toFixed(1)}% /
                              期待値指数{" "}
                              {ticket.expected_return_index.toFixed(2)} /
                              想定投資 {ticket.recommended_bet_unit}円
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                </div>
              ) : (
                prediction.tickets.map((ticket) => (
                  <div
                    key={buildTicketKey(ticket)}
                    className="rounded-md border p-3"
                  >
                    <p className="flex items-center gap-2 font-medium">
                      <span>{formatTicketSelection(ticket)}</span>
                      <Badge variant="secondary">
                        {getBetTypeLabel(ticket.bet_type)}
                      </Badge>
                    </p>
                    <p className="text-muted-foreground">
                      推奨投資: {ticket.recommended_bet_unit}円 / 信頼度:{" "}
                      {(ticket.confidence * 100).toFixed(1)}% / 期待値指数:{" "}
                      {ticket.expected_return_index.toFixed(2)}
                    </p>
                  </div>
                ))
              )}
            </div>
            <div className="bg-muted/40 rounded-md border p-3">
              <p className="font-medium">
                {prediction.strategy_summary.strategy_name}
              </p>
              {prediction.strategy_summary.source_path && (
                <p className="text-muted-foreground break-all">
                  参照元: {prediction.strategy_summary.source_path}
                </p>
              )}
              {(() => {
                const summary =
                  prediction.strategy_summary as ExtendedPredictionStrategySummary;
                if (
                  summary.budget_per_race === undefined &&
                  summary.budget_per_day === undefined
                ) {
                  return null;
                }
                return (
                  <p className="text-muted-foreground">
                    予算上限: レース {formatYen(summary.budget_per_race)} / 日次{" "}
                    {formatYen(summary.budget_per_day)}
                  </p>
                );
              })()}
              <p className="text-muted-foreground">
                点数: {prediction.strategy_summary.n_tickets} / 合計投資:{" "}
                {formatYen(prediction.strategy_summary.total_recommended_bet)}
              </p>
              <p className="text-muted-foreground">
                {prediction.strategy_summary.caution_message}
              </p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
