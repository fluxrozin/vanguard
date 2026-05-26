"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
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
} from "@/lib/types";
import { PlayModeStartDialog } from "@/components/v2/play-mode-start-dialog";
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

function parseOptionalFloat(raw: string): number | undefined {
  const trimmed = raw.trim();
  if (!trimmed) {
    return undefined;
  }
  const value = Number.parseFloat(trimmed);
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
    betSizeScale: string;
    temporaryUntil: string;
  },
): MutationDetection {
  if (!budget) {
    return { status: "loading", message: "現在の設定を読み込み中である" };
  }

  const maxBetPerRace = parseOptionalInt(fields.maxBetPerRace);
  const maxBetPerDay = parseOptionalInt(fields.maxBetPerDay);
  const kellyBankroll = parseOptionalInt(fields.kellyBankroll);
  const betSizeScale = parseOptionalFloat(fields.betSizeScale);
  const currentUntil = budget.temporary_guardrail_until?.slice(0, 10) ?? "";
  const currentScale = budget.temporary_bet_size_scale ?? 1;

  if (
    maxBetPerRace == null ||
    maxBetPerDay == null ||
    kellyBankroll == null ||
    betSizeScale == null
  ) {
    return { status: "none", message: "数値を正しく入力すること" };
  }

  const paramsChanged =
    maxBetPerRace !== budget.max_bet_per_race_jpy ||
    maxBetPerDay !== budget.max_bet_per_day_jpy;
  const bankrollChanged = kellyBankroll !== budget.kelly_bankroll_jpy;
  const guardrailChanged =
    fields.temporaryUntil !== "" &&
    (fields.temporaryUntil !== currentUntil || betSizeScale !== currentScale);

  const changeCount =
    Number(paramsChanged) + Number(bankrollChanged) + Number(guardrailChanged);

  if (changeCount === 0) {
    return { status: "none", message: "変更がありません" };
  }
  if (changeCount > 1) {
    return {
      status: "multiple",
      message:
        "ベット上限・総資金・一時調整は同時に変更できない。1 種類ずつプレビューすること",
    };
  }

  if (paramsChanged) {
    return {
      status: "ok",
      request: {
        mutation_kind: "parameter_change",
        max_bet_per_race: maxBetPerRace,
        max_bet_per_day: maxBetPerDay,
      },
    };
  }

  if (bankrollChanged) {
    return {
      status: "ok",
      request: {
        mutation_kind: "bankroll_adjustment",
        kelly_bankroll: kellyBankroll,
      },
    };
  }

  if (!fields.temporaryUntil) {
    return {
      status: "none",
      message: "一時調整では期限日を指定すること",
    };
  }

  return {
    status: "ok",
    request: {
      mutation_kind: "temporary_guardrail",
      bet_size_scale: betSizeScale,
      temporary_until: fields.temporaryUntil,
    },
  };
}

function CurrentBudgetSummary({
  budget,
  loading,
}: {
  budget: PortfolioBudgetSnapshot | null;
  loading: boolean;
}) {
  if (loading) {
    return (
      <p className="text-muted-foreground text-sm">現在の設定を読み込み中…</p>
    );
  }
  if (!budget) {
    return (
      <p className="text-muted-foreground text-sm">現在の設定を取得できない</p>
    );
  }
  return (
    <div className="space-y-3 text-sm">
      {/* Stage 3b §5.2: プレビュー必須 3 項目を text-3xl + font-mono tabular-nums で強調 */}
      <dl className="grid gap-2 sm:grid-cols-3">
        <div className="rounded-md border p-3">
          <dt className="text-muted-foreground text-xs">総資金</dt>
          <dd className="text-vg-pro-primary mt-1 font-mono text-3xl font-semibold tabular-nums">
            {formatYenPlain(budget.kelly_bankroll_jpy)}
          </dd>
        </div>
        <div className="rounded-md border p-3">
          <dt className="text-muted-foreground text-xs">1 レース上限</dt>
          <dd className="text-vg-pro-primary mt-1 font-mono text-3xl font-semibold tabular-nums">
            {formatYenPlain(budget.max_bet_per_race_jpy)}
          </dd>
        </div>
        <div className="rounded-md border p-3">
          <dt className="text-muted-foreground text-xs">1 日上限</dt>
          <dd className="text-vg-pro-primary mt-1 font-mono text-3xl font-semibold tabular-nums">
            {formatYenPlain(budget.max_bet_per_day_jpy)}
          </dd>
        </div>
      </dl>
      {budget.pro_race_tactic_budget_caps &&
        Object.keys(budget.pro_race_tactic_budget_caps).length > 0 && (
          <p className="text-muted-foreground text-xs">
            1 レース上限は標準・分散・積極の絶対上限である。保守はその 60%
            目安（
            {formatYenPlain(budget.pro_race_tactic_budget_caps.conservative)}
            ）。
          </p>
        )}
      {budget.has_runtime_override && (
        <p className="text-muted-foreground text-xs">
          画面からの設定上書きが適用中
          {budget.temporary_guardrail_until
            ? `（一時調整期限: ${budget.temporary_guardrail_until.slice(0, 10)}）`
            : ""}
        </p>
      )}
    </div>
  );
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
          <p className="text-muted-foreground mt-1 tabular-nums">
            {formatYenPlain(preview.kelly_bankroll_before_jpy)} →{" "}
            {formatYenPlain(preview.kelly_bankroll_after_jpy)}（
            {formatYen(kellyDelta)}）
          </p>
        </div>
      )}

      <div className="rounded-md border p-3">
        <p className="font-medium">{maxBetChange.title}</p>
        <p className="text-muted-foreground mt-1 tabular-nums">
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
          <p className="text-muted-foreground mt-1 tabular-nums">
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
  description,
  children,
}: {
  title: string;
  description?: string;
  children: ReactNode;
}) {
  return (
    <section className="space-y-3 border-t pt-4 first:border-t-0 first:pt-0">
      <div className="space-y-1">
        <h3 className="text-sm font-medium">{title}</h3>
        {description && (
          <p className="text-muted-foreground text-xs">{description}</p>
        )}
      </div>
      {children}
    </section>
  );
}

export function V2PortfolioSettings() {
  const [budget, setBudget] = useState<PortfolioBudgetSnapshot | null>(null);
  const [budgetRefreshToken, setBudgetRefreshToken] = useState(0);
  const [budgetLoadedToken, setBudgetLoadedToken] = useState(-1);
  const budgetLoading = budgetLoadedToken !== budgetRefreshToken;
  const [maxBetPerRace, setMaxBetPerRace] = useState("");
  const [maxBetPerDay, setMaxBetPerDay] = useState("");
  const [kellyBankroll, setKellyBankroll] = useState("");
  const [betSizeScale, setBetSizeScale] = useState("1");
  const [temporaryUntil, setTemporaryUntil] = useState("");

  const [preview, setPreview] =
    useState<PortfolioMutationPreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [commitLoading, setCommitLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [commitOpen, setCommitOpen] = useState(false);
  const [commitSuccess, setCommitSuccess] = useState<string | null>(null);

  const minDate = useMemo(() => {
    const today = new Date();
    const y = today.getFullYear();
    const m = String(today.getMonth() + 1).padStart(2, "0");
    const d = String(today.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  }, []);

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
        setBetSizeScale(String(snapshot.temporary_bet_size_scale ?? 1));
        setTemporaryUntil(
          snapshot.temporary_guardrail_until?.slice(0, 10) ?? "",
        );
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

  const mutationDetection = useMemo(
    () =>
      detectMutationRequest(budget, {
        maxBetPerRace,
        maxBetPerDay,
        kellyBankroll,
        betSizeScale,
        temporaryUntil,
      }),
    [
      budget,
      maxBetPerRace,
      maxBetPerDay,
      kellyBankroll,
      betSizeScale,
      temporaryUntil,
    ],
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
      })
      .catch((e) => {
        setPreview(null);
        setError(e instanceof Error ? e.message : "プレビューに失敗した");
      })
      .finally(() => {
        setPreviewLoading(false);
      });
  }, [mutationDetection, validationHint]);

  const handleCommit = useCallback(() => {
    if (!preview) {
      return;
    }
    setCommitLoading(true);
    setError(null);
    void commitPortfolioMutation({
      preview_hash: preview.preview_hash,
      mutation_kind: preview.mutation_kind,
    })
      .then((response) => {
        setCommitSuccess(
          `適用済み（${response.applied_at}）。runtime: ${response.runtime_override_path}`,
        );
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
  }, [preview]);

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold tracking-tight">設定</h1>
        <p className="text-muted-foreground text-sm">
          変更内容を確認してから保存する。
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">現在の設定</CardTitle>
          <CardDescription>
            budget_profile と runtime override を反映した有効値
          </CardDescription>
        </CardHeader>
        <CardContent>
          <CurrentBudgetSummary budget={budget} loading={budgetLoading} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">1. 編集</CardTitle>
          <CardDescription>
            変更したい項目のみ編集する。一度に 1
            種類の変更のみプレビューできる。
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <SettingsSection
            title="ベット上限"
            description="1 レース・1 日あたりの購入上限"
          >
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
                  onChange={(e) => {
                    setMaxBetPerDay(e.target.value);
                    clearPreview();
                  }}
                  className={inputClassName}
                />
              </label>
            </div>
          </SettingsSection>

          <SettingsSection
            title="総資金"
            description="Kelly 計算の母数。月初の正規更新はスクリプト、ここは臨時調整用"
          >
            <label className="block text-sm">
              <span className="text-muted-foreground mb-1 block">
                総資金（円）
              </span>
              <input
                type="number"
                min={1}
                step={1000}
                value={kellyBankroll}
                onChange={(e) => {
                  setKellyBankroll(e.target.value);
                  clearPreview();
                }}
                className={inputClassName}
              />
            </label>
          </SettingsSection>

          <SettingsSection
            title="一時調整"
            description="縮小稼働時のベットサイズ乗数。期限を空にするとこの種別の変更には含めない"
          >
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  ベットサイズ乗数（0〜1）
                </span>
                <input
                  type="number"
                  min={0}
                  max={1}
                  step={0.05}
                  value={betSizeScale}
                  onChange={(e) => {
                    setBetSizeScale(e.target.value);
                    clearPreview();
                  }}
                  className={inputClassName}
                />
              </label>
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">期限日</span>
                <input
                  type="date"
                  min={minDate}
                  value={temporaryUntil}
                  onChange={(e) => {
                    setTemporaryUntil(e.target.value);
                    clearPreview();
                  }}
                  className={inputClassName}
                />
              </label>
            </div>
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
            {previewLoading ? "プレビュー中…" : "2. プレビューを表示"}
          </Button>
        </CardContent>
      </Card>

      {error && (
        <p className="text-destructive text-sm" role="alert">
          {error}
        </p>
      )}

      {commitSuccess && (
        <p className="text-sm text-emerald-700" role="status">
          {commitSuccess}
        </p>
      )}

      {preview && (
        <Card className="border-primary/40">
          <CardHeader>
            <CardTitle className="text-base">2. プレビュー</CardTitle>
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
              3. この変更を適用する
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

      <div className="flex flex-wrap gap-2 border-t pt-6">
        <PlayModeStartDialog triggerVariant="outline" />
      </div>
    </div>
  );
}
