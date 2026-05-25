"use client";

import { useCallback, useMemo, useState } from "react";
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
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  commitPortfolioMutation,
  previewPortfolioMutation,
} from "@/lib/api-client";
import type {
  PortfolioMutationKind,
  PortfolioMutationPreviewRequest,
  PortfolioMutationPreviewResponse,
} from "@/lib/types";
import { cn } from "@/lib/utils";

const MUTATION_KIND_OPTIONS: {
  value: PortfolioMutationKind;
  label: string;
  description: string;
}[] = [
  {
    value: "parameter_change",
    label: "パラメータ変更",
    description: "1 レース上限・日次上限（total_bankroll 連動は kelly 側）",
  },
  {
    value: "bankroll_adjustment",
    label: "資金調整",
    description: "kelly_bankroll の直接指定または入出金差分",
  },
  {
    value: "temporary_guardrail",
    label: "一時調整（ガードレール乗数）",
    description: "bet_size_scale を期限付きで適用（期限必須）",
  },
];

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

function formatYen(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toLocaleString("ja-JP")} 円`;
}

function PreviewMandatoryItems({
  preview,
}: {
  preview: PortfolioMutationPreviewResponse;
}) {
  const gate = preview.adoption_gate;
  return (
    <div className="space-y-4 text-sm">
      <div className="rounded-md border p-3">
        <p className="font-medium">1. 1 レース上限の変更</p>
        <p className="text-muted-foreground mt-1 tabular-nums">
          {preview.max_bet_per_race_before_jpy.toLocaleString("ja-JP")} 円 →{" "}
          {preview.max_bet_per_race_after_jpy.toLocaleString("ja-JP")} 円（
          {formatYen(preview.max_bet_per_race_delta_jpy)} /{" "}
          {preview.max_bet_per_race_delta_pct > 0 ? "+" : ""}
          {preview.max_bet_per_race_delta_pct.toFixed(1)}%)
        </p>
      </div>
      <div className="rounded-md border p-3">
        <p className="font-medium">2. 過去 4 週の 1 レース平均 stake 再計算</p>
        <p className="text-muted-foreground mt-1 tabular-nums">
          {preview.past_4_week_avg_stake_before_jpy != null
            ? `${Math.round(preview.past_4_week_avg_stake_before_jpy).toLocaleString("ja-JP")} 円`
            : "—"}{" "}
          →{" "}
          {preview.past_4_week_avg_stake_after_jpy != null
            ? `${Math.round(preview.past_4_week_avg_stake_after_jpy).toLocaleString("ja-JP")} 円`
            : "—"}
        </p>
      </div>
      <div className="rounded-md border p-3">
        <p className="font-medium">3. 採用ゲート閾値との関係（DD 余地）</p>
        <ul className="text-muted-foreground mt-2 list-inside list-disc space-y-1">
          <li>
            直近 max_drawdown:{" "}
            {gate.current_max_drawdown != null
              ? `${(gate.current_max_drawdown * 100).toFixed(1)}%`
              : "—"}
          </li>
          <li>DD 余地（参考）: {formatYen(gate.dd_headroom_jpy)}</li>
          <li>
            採用ゲート PASS:{" "}
            {gate.within_adoption_gate == null
              ? "—"
              : gate.within_adoption_gate
                ? "はい"
                : "いいえ"}
          </li>
        </ul>
      </div>
      <p className="text-muted-foreground text-xs">
        プレビュー有効期限: {preview.expires_at}
      </p>
    </div>
  );
}

export function V2PortfolioSettings() {
  const [mutationKind, setMutationKind] =
    useState<PortfolioMutationKind>("parameter_change");
  const [maxBetPerRace, setMaxBetPerRace] = useState("");
  const [maxBetPerDay, setMaxBetPerDay] = useState("");
  const [kellyBankroll, setKellyBankroll] = useState("");
  const [bankrollDelta, setBankrollDelta] = useState("");
  const [betSizeScale, setBetSizeScale] = useState("0.5");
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

  const buildPreviewRequest =
    useCallback((): PortfolioMutationPreviewRequest | null => {
      const base = { mutation_kind: mutationKind };
      if (mutationKind === "parameter_change") {
        const max_bet_per_race = parseOptionalInt(maxBetPerRace);
        const max_bet_per_day = parseOptionalInt(maxBetPerDay);
        if (max_bet_per_race == null && max_bet_per_day == null) {
          return null;
        }
        return { ...base, max_bet_per_race, max_bet_per_day };
      }
      if (mutationKind === "bankroll_adjustment") {
        const kelly_bankroll = parseOptionalInt(kellyBankroll);
        const bankroll_delta_jpy = parseOptionalInt(bankrollDelta);
        if (kelly_bankroll == null && bankroll_delta_jpy == null) {
          return null;
        }
        return { ...base, kelly_bankroll, bankroll_delta_jpy };
      }
      const scale = parseOptionalFloat(betSizeScale);
      if (scale == null || !temporaryUntil) {
        return null;
      }
      return {
        ...base,
        bet_size_scale: scale,
        temporary_until: temporaryUntil,
      };
    }, [
      mutationKind,
      maxBetPerRace,
      maxBetPerDay,
      kellyBankroll,
      bankrollDelta,
      betSizeScale,
      temporaryUntil,
    ]);

  const validationHint = useMemo(() => {
    if (mutationKind === "temporary_guardrail") {
      if (!temporaryUntil) {
        return "一時調整では期限日を指定すること（未指定は API が拒否する）";
      }
      if (parseOptionalFloat(betSizeScale) == null) {
        return "bet_size_scale（0〜1）を入力すること";
      }
    }
    if (buildPreviewRequest() == null) {
      return "プレビューするには、変更する項目を 1 つ以上入力すること";
    }
    return null;
  }, [mutationKind, temporaryUntil, betSizeScale, buildPreviewRequest]);

  const handlePreview = useCallback(() => {
    const body = buildPreviewRequest();
    if (!body) {
      setError(validationHint ?? "入力が不足している");
      return;
    }
    setPreviewLoading(true);
    setError(null);
    setCommitSuccess(null);
    void previewPortfolioMutation(body)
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
  }, [buildPreviewRequest, validationHint]);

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
        <h1 className="text-2xl font-bold tracking-tight">PRO 設定</h1>
        <p className="text-muted-foreground text-sm">
          影響プレビュー 2 段階ガード（編集 → プレビュー必須 3 項目 → 確定）。
          PLAY mode では利用不可。
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">1. 編集</CardTitle>
          <CardDescription>変更種別を選び、値を入力する</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {MUTATION_KIND_OPTIONS.map((opt) => (
              <Button
                key={opt.value}
                type="button"
                size="sm"
                variant={mutationKind === opt.value ? "default" : "outline"}
                onClick={() => {
                  setMutationKind(opt.value);
                  clearPreview();
                }}
              >
                {opt.label}
              </Button>
            ))}
          </div>
          <p className="text-muted-foreground text-xs">
            {
              MUTATION_KIND_OPTIONS.find((o) => o.value === mutationKind)
                ?.description
            }
          </p>

          {mutationKind === "parameter_change" && (
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  max_bet_per_race（円）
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
                  max_bet_per_day（円）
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
          )}

          {mutationKind === "bankroll_adjustment" && (
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  kelly_bankroll（円・直接指定）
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
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  入出金差分（円・+入金 / -出金）
                </span>
                <input
                  type="number"
                  step={1000}
                  value={bankrollDelta}
                  onChange={(e) => {
                    setBankrollDelta(e.target.value);
                    clearPreview();
                  }}
                  className={inputClassName}
                />
              </label>
            </div>
          )}

          {mutationKind === "temporary_guardrail" && (
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  bet_size_scale（0〜1）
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
                <span className="text-muted-foreground mb-1 block">
                  期限日（必須）
                </span>
                <input
                  type="date"
                  min={minDate}
                  value={temporaryUntil}
                  onChange={(e) => {
                    setTemporaryUntil(e.target.value);
                    clearPreview();
                  }}
                  className={inputClassName}
                  required
                />
              </label>
            </div>
          )}

          {validationHint && (
            <p className="text-muted-foreground text-xs">{validationHint}</p>
          )}

          <Button
            type="button"
            onClick={handlePreview}
            disabled={previewLoading || validationHint != null}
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
              必須 3 項目。確定には preview_hash が必要である。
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
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>変更の確定</AlertDialogTitle>
            <AlertDialogDescription>
              プレビュー内容（必須 3 項目）を確認した上で runtime override
              に書き込む。取消不可の運用変更である。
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
