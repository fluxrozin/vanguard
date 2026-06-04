"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { DevInternalMetricsPanel } from "@/components/v2/dev-internal-metrics-panel";
import { V2UserProfileSettings } from "@/components/v2/v2-user-profile-settings";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  commitPortfolioMutation,
  fetchPortfolioBudget,
  fetchWeeklyKellySync,
  previewPortfolioMutation,
} from "@/lib/api-client";
import { formatJstTimestamp } from "@/lib/format-utils";
import {
  summarizeAvgBetEstimate,
  summarizeMaxBetChange,
  summarizeOperationSafety,
  type OperationSafetyLevel,
} from "@/lib/portfolio-preview-copy";
import type {
  PortfolioBudgetSnapshot,
  PortfolioMutationPreviewRequest,
  PortfolioMutationPreviewResponse,
  WeeklyKellySyncInfo,
} from "@/lib/types";
import { cn } from "@/lib/utils";

const inputClassName =
  "border-input bg-background w-full rounded-md border px-3 py-2 text-sm";

function parseOptionalInt(raw: string): number | undefined {
  const trimmed = raw.trim();
  if (!trimmed) {
    return undefined;
  }
  const value = Number.parseInt(trimmed, 10);
  return Number.isFinite(value) ? value : undefined;
}

function formatYenPlain(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${value.toLocaleString("ja-JP")} 円`;
}

function formatYen(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toLocaleString("ja-JP")} 円`;
}

type MutationDetection =
  | { status: "ok"; request: PortfolioMutationPreviewRequest }
  | { status: "none" | "multiple" | "loading"; message: string };

function detectMutationRequest(
  budget: PortfolioBudgetSnapshot | null,
  fields: {
    maxBetPerRace: string;
    maxBetPerDay: string;
    kellyBankroll: string;
  },
): MutationDetection {
  if (!budget) {
    return { status: "loading", message: "設定を読み込み中である" };
  }

  const maxBetPerRace = parseOptionalInt(fields.maxBetPerRace);
  const maxBetPerDay = parseOptionalInt(fields.maxBetPerDay);
  const kellyBankroll = parseOptionalInt(fields.kellyBankroll);

  if (maxBetPerRace == null || maxBetPerDay == null || kellyBankroll == null) {
    return { status: "none", message: "数値を正しく入力すること" };
  }

  const paramsChanged =
    maxBetPerRace !== budget.max_bet_per_race_jpy ||
    maxBetPerDay !== budget.max_bet_per_day_jpy;
  const bankrollChanged = kellyBankroll !== budget.kelly_bankroll_jpy;

  const changeCount = Number(paramsChanged) + Number(bankrollChanged);

  if (changeCount === 0) {
    return { status: "none", message: "変更がありません" };
  }
  if (changeCount > 1) {
    return {
      status: "multiple",
      message:
        "購入上限と総資金は同時に変更できない。どちらか一方だけ編集すること",
    };
  }

  if (paramsChanged) {
    return {
      status: "ok",
      request: {
        mutation_kind: "parameter_change",
        max_bet_per_race: maxBetPerRace,
        max_bet_per_day: maxBetPerDay,
        apply_latest_weekly_kelly: false,
      },
    };
  }

  return {
    status: "ok",
    request: {
      mutation_kind: "bankroll_adjustment",
      kelly_bankroll: kellyBankroll,
      apply_latest_weekly_kelly: false,
    },
  };
}

function operationSafetyBadgeClass(level: OperationSafetyLevel): string {
  if (level === "ok") {
    return "border-emerald-300 bg-emerald-50 text-emerald-900";
  }
  if (level === "caution") {
    return "border-amber-300 bg-amber-50 text-amber-950";
  }
  return "border-muted bg-muted/40 text-muted-foreground";
}

function PreviewMandatoryItems({
  preview,
}: {
  preview: PortfolioMutationPreviewResponse;
}) {
  const kellyDelta =
    preview.kelly_bankroll_after_jpy - preview.kelly_bankroll_before_jpy;
  const maxBetChange = summarizeMaxBetChange(preview);
  const avgBet = summarizeAvgBetEstimate(
    preview.past_4_week_avg_stake_before_jpy,
    preview.past_4_week_avg_stake_after_jpy,
  );
  const safety = summarizeOperationSafety(
    preview.adoption_gate,
    preview.max_bet_per_race_delta_jpy,
  );

  return (
    <div className="space-y-4 text-sm">
      <div
        className={cn(
          "rounded-md border p-3",
          operationSafetyBadgeClass(safety.level),
        )}
      >
        <p className="font-medium">{safety.title}</p>
        <p className="mt-1 opacity-90">{safety.detail}</p>
      </div>

      {preview.mutation_kind === "bankroll_adjustment" && (
        <div className="rounded-md border p-3">
          <p className="font-medium">総資金</p>
          <p className="text-muted-foreground font-numeric mt-1 text-3xl tabular-nums">
            {formatYenPlain(preview.kelly_bankroll_before_jpy)} →{" "}
            {formatYenPlain(preview.kelly_bankroll_after_jpy)}（
            {formatYen(kellyDelta)}）
          </p>
        </div>
      )}

      {preview.weekly_kelly_sync != null && (
        <div className="rounded-md border border-dashed p-3 text-xs">
          <p className="font-medium">
            週次 Kelly 推奨（{preview.weekly_kelly_sync.week_label ?? "—"}）
          </p>
          <p className="text-muted-foreground mt-1">
            {preview.weekly_kelly_sync.available
              ? `推奨 ${formatYenPlain(preview.weekly_kelly_sync.recommended_kelly_bankroll_jpy)}（週次実現損益 ${formatYen(preview.weekly_kelly_sync.realized_profit_week_jpy ?? 0)}）`
              : `利用不可: ${preview.weekly_kelly_sync.reason}`}
          </p>
        </div>
      )}

      <div className="rounded-md border p-3">
        <p className="font-medium">{maxBetChange.title}</p>
        <p className="text-muted-foreground font-numeric mt-1 text-3xl tabular-nums">
          {maxBetChange.body}
        </p>
      </div>

      <div className="rounded-md border p-3">
        <div className="flex flex-wrap items-center gap-2">
          <p className="font-medium">1 レースあたりの平均購入額（目安）</p>
          {!avgBet.hasData && (
            <Badge variant="outline" className="text-xs font-normal">
              試算不可
            </Badge>
          )}
        </div>
        {avgBet.hasData ? (
          <p className="text-muted-foreground font-numeric mt-1 text-3xl tabular-nums">
            {avgBet.beforeLabel} → {avgBet.afterLabel}
          </p>
        ) : (
          <p className="text-muted-foreground mt-1">{avgBet.detail}</p>
        )}
        {avgBet.hasData && (
          <p className="text-muted-foreground mt-2 text-xs">{avgBet.detail}</p>
        )}
      </div>

      <p className="text-muted-foreground text-xs">
        プレビュー有効期限: {formatJstTimestamp(preview.expires_at)}
      </p>
    </div>
  );
}

function SettingsSection({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="space-y-3 border-t pt-4 first:border-t-0 first:pt-0">
      <h3 className="text-sm font-medium">{title}</h3>
      {children}
    </section>
  );
}

export function V2PortfolioSettings({
  readOnly = false,
}: { readOnly?: boolean } = {}) {
  const [budget, setBudget] = useState<PortfolioBudgetSnapshot | null>(null);
  const [budgetRefreshToken, setBudgetRefreshToken] = useState(0);
  const [budgetLoadedToken, setBudgetLoadedToken] = useState(-1);
  const budgetLoading = budgetLoadedToken !== budgetRefreshToken;
  const [maxBetPerRace, setMaxBetPerRace] = useState("");
  const [maxBetPerDay, setMaxBetPerDay] = useState("");
  const [kellyBankroll, setKellyBankroll] = useState("");

  const [preview, setPreview] =
    useState<PortfolioMutationPreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [commitLoading, setCommitLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [commitOpen, setCommitOpen] = useState(false);
  const [commitSuccess, setCommitSuccess] = useState<string | null>(null);
  const [weeklyKellySync, setWeeklyKellySync] =
    useState<WeeklyKellySyncInfo | null>(null);
  const [weeklyKellyLoading, setWeeklyKellyLoading] = useState(false);

  const clearPreview = useCallback(() => {
    setPreview(null);
    setCommitSuccess(null);
  }, []);

  useEffect(() => {
    let cancelled = false;
    void fetchPortfolioBudget()
      .then((snapshot) => {
        if (cancelled) {
          return;
        }
        setBudget(snapshot);
        setMaxBetPerRace(String(snapshot.max_bet_per_race_jpy));
        setMaxBetPerDay(String(snapshot.max_bet_per_day_jpy));
        setKellyBankroll(String(snapshot.kelly_bankroll_jpy));
      })
      .catch((e) => {
        if (cancelled) {
          return;
        }
        setBudget(null);
        setError(e instanceof Error ? e.message : "現在値の取得に失敗した");
      })
      .finally(() => {
        if (!cancelled) {
          setBudgetLoadedToken(budgetRefreshToken);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [budgetRefreshToken]);

  useEffect(() => {
    let cancelled = false;
    void fetchWeeklyKellySync()
      .then((sync) => {
        if (!cancelled) {
          setWeeklyKellySync(sync);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setWeeklyKellySync(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [budgetRefreshToken]);

  const mutationDetection = useMemo(
    () =>
      detectMutationRequest(budget, {
        maxBetPerRace,
        maxBetPerDay,
        kellyBankroll,
      }),
    [budget, maxBetPerRace, maxBetPerDay, kellyBankroll],
  );

  const validationHint =
    mutationDetection.status === "ok" ? null : mutationDetection.message;

  const handlePreview = useCallback(() => {
    if (mutationDetection.status !== "ok") {
      setError(validationHint ?? "入力が不足している");
      return;
    }
    setPreviewLoading(true);
    setError(null);
    setCommitSuccess(null);
    void previewPortfolioMutation(mutationDetection.request)
      .then((response) => {
        setPreview(response);
        if (response.mutation_kind === "bankroll_adjustment") {
          setKellyBankroll(String(response.kelly_bankroll_after_jpy));
        }
      })
      .catch((e) => {
        setPreview(null);
        setError(e instanceof Error ? e.message : "プレビューに失敗した");
      })
      .finally(() => {
        setPreviewLoading(false);
      });
  }, [mutationDetection, validationHint]);

  const handleWeeklyKellyPreview = useCallback(() => {
    setPreviewLoading(true);
    setWeeklyKellyLoading(true);
    setError(null);
    setCommitSuccess(null);
    void previewPortfolioMutation({
      mutation_kind: "bankroll_adjustment",
      apply_latest_weekly_kelly: true,
    })
      .then((response) => {
        setPreview(response);
        setKellyBankroll(String(response.kelly_bankroll_after_jpy));
      })
      .catch((e) => {
        setPreview(null);
        setError(
          e instanceof Error ? e.message : "週次推奨のプレビューに失敗した",
        );
      })
      .finally(() => {
        setPreviewLoading(false);
        setWeeklyKellyLoading(false);
      });
  }, []);

  const handleCommit = useCallback(() => {
    if (!preview) {
      return;
    }
    const committedPreview = preview;
    setCommitLoading(true);
    setError(null);
    void commitPortfolioMutation({
      preview_hash: committedPreview.preview_hash,
      mutation_kind: committedPreview.mutation_kind,
    })
      .then(() => {
        setBudget((prev) => {
          if (!prev) {
            return prev;
          }
          if (committedPreview.mutation_kind === "parameter_change") {
            const race = parseOptionalInt(maxBetPerRace);
            const day = parseOptionalInt(maxBetPerDay);
            if (race == null || day == null) {
              return prev;
            }
            return {
              ...prev,
              max_bet_per_race_jpy: race,
              max_bet_per_day_jpy: day,
              has_runtime_override: true,
            };
          }
          return {
            ...prev,
            kelly_bankroll_jpy: committedPreview.kelly_bankroll_after_jpy,
            has_runtime_override: true,
          };
        });
        setKellyBankroll(String(committedPreview.kelly_bankroll_after_jpy));
        setCommitSuccess("設定を反映した");
        setPreview(null);
        setCommitOpen(false);
        setBudgetRefreshToken((token) => token + 1);
      })
      .catch((e) => {
        setError(e instanceof Error ? e.message : "確定に失敗した");
      })
      .finally(() => {
        setCommitLoading(false);
      });
  }, [preview, maxBetPerRace, maxBetPerDay]);

  if (readOnly) {
    return (
      <div className="mx-auto max-w-2xl min-w-0 space-y-6 px-4 md:px-0">
        <h1 className="text-2xl font-bold tracking-tight">設定（閲覧のみ）</h1>
        <V2UserProfileSettings readOnly />
        <Card variant="edge">
          <CardHeader>
            <CardTitle className="text-base">資金</CardTitle>
            <CardDescription>
              本格運用の購入上限と総資金。閲覧のみで変更はできない。
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            {budgetLoading ? (
              <p className="text-muted-foreground">設定を読み込み中…</p>
            ) : budget ? (
              <>
                <p>
                  1 レース上限: {formatYenPlain(budget.max_bet_per_race_jpy)}
                </p>
                <p>1 日上限: {formatYenPlain(budget.max_bet_per_day_jpy)}</p>
                <p>総資金: {formatYenPlain(budget.kelly_bankroll_jpy)}</p>
                <p>
                  Kelly 分数:{" "}
                  {budget.kelly_fraction != null
                    ? String(budget.kelly_fraction)
                    : "—"}
                </p>
                <p>
                  staking_mode: {budget.staking_mode ?? "—"}
                  {budget.has_runtime_override
                    ? "（runtime override 適用中）"
                    : ""}
                </p>
                {budget.temporary_bet_size_scale != null ? (
                  <p>一時 bet_size_scale: {budget.temporary_bet_size_scale}</p>
                ) : null}
              </>
            ) : (
              <p className="text-destructive">{error ?? "取得に失敗した"}</p>
            )}
          </CardContent>
        </Card>
        <DevInternalMetricsPanel portfolioBudget={budget} />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl min-w-0 space-y-6 px-4 md:px-0">
      <h1 className="text-2xl font-bold tracking-tight">設定</h1>

      <V2UserProfileSettings />

      <Card variant="edge">
        <CardHeader>
          <CardTitle className="text-base">資金</CardTitle>
          <CardDescription>
            本格運用の購入上限と総資金。変更はプレビュー後に確定する。
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {budgetLoading && (
            <p className="text-muted-foreground text-sm">設定を読み込み中…</p>
          )}

          <SettingsSection title="購入上限">
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  1 レース上限（円）
                </span>
                <input
                  type="number"
                  min={100}
                  step={100}
                  value={maxBetPerRace}
                  disabled={budgetLoading}
                  onChange={(e) => {
                    setMaxBetPerRace(e.target.value);
                    clearPreview();
                  }}
                  className={inputClassName}
                />
              </label>
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  1 日上限（円）
                </span>
                <input
                  type="number"
                  min={100}
                  step={1000}
                  value={maxBetPerDay}
                  disabled={budgetLoading}
                  onChange={(e) => {
                    setMaxBetPerDay(e.target.value);
                    clearPreview();
                  }}
                  className={inputClassName}
                />
              </label>
            </div>
          </SettingsSection>

          <SettingsSection title="総資金">
            <label className="block text-sm">
              <span className="text-muted-foreground mb-1 block">
                総資金（円）
              </span>
              <input
                type="number"
                min={1}
                step={1000}
                value={kellyBankroll}
                disabled={budgetLoading}
                onChange={(e) => {
                  setKellyBankroll(e.target.value);
                  clearPreview();
                }}
                className={inputClassName}
              />
            </label>
            {weeklyKellySync != null && (
              <div className="text-muted-foreground mt-2 space-y-2 text-xs">
                <p>
                  週次サマリー推奨（{weeklyKellySync.week_label ?? "—"}）:{" "}
                  {weeklyKellySync.available
                    ? formatYenPlain(
                        weeklyKellySync.recommended_kelly_bankroll_jpy,
                      )
                    : `利用不可 (${weeklyKellySync.reason})`}
                </p>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={
                    previewLoading ||
                    weeklyKellyLoading ||
                    !weeklyKellySync.available
                  }
                  onClick={handleWeeklyKellyPreview}
                >
                  {weeklyKellyLoading
                    ? "週次推奨を読込中…"
                    : "週次推奨でプレビュー"}
                </Button>
              </div>
            )}
          </SettingsSection>

          {validationHint && (
            <p className="text-muted-foreground text-xs">{validationHint}</p>
          )}

          <Button
            type="button"
            onClick={handlePreview}
            disabled={
              previewLoading ||
              budgetLoading ||
              mutationDetection.status !== "ok"
            }
          >
            {previewLoading ? "プレビュー中…" : "プレビューを表示"}
          </Button>

          {error ? (
            <p className="text-destructive text-sm" role="alert">
              {error}
            </p>
          ) : null}
          {commitSuccess ? (
            <p className="text-sm text-emerald-700" role="status">
              {commitSuccess}
            </p>
          ) : null}
        </CardContent>
      </Card>

      {preview && (
        <Card variant="edge" className="border-primary/40">
          <CardHeader>
            <CardTitle className="text-base">プレビュー</CardTitle>
            <CardDescription>
              変更内容と運用上の目安を確認する。問題なければ確定する。
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <PreviewMandatoryItems preview={preview} />
            <Button
              type="button"
              variant="destructive"
              disabled={commitLoading}
              onClick={() => setCommitOpen(true)}
            >
              この変更を適用する
            </Button>
          </CardContent>
        </Card>
      )}

      <AlertDialog open={commitOpen} onOpenChange={setCommitOpen}>
        {/* Stage 3b §5.2: 確定ダイアログを rounded-2xl + shadow-lg で強調 */}
        <AlertDialogContent className="rounded-2xl shadow-lg">
          <AlertDialogHeader>
            <AlertDialogTitle>変更の確定</AlertDialogTitle>
            <AlertDialogDescription>
              プレビュー内容を確認した上で設定を反映する。確定後の取り消しはできない。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={commitLoading}>
              キャンセル
            </AlertDialogCancel>
            <AlertDialogAction
              className={cn(commitLoading && "pointer-events-none opacity-70")}
              onClick={(e) => {
                e.preventDefault();
                handleCommit();
              }}
            >
              {commitLoading ? "適用中…" : "適用する"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
