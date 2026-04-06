"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  fetchWeeklyLatest,
  fetchWeeklyProgress,
  type BetTypeMetrics,
  type RollingStability,
  type WeeklyProgressSummary,
} from "@/lib/api-client";
import { BET_TYPE_LABELS } from "@/lib/bet-types";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

function formatRecommendation(action: string, reason?: string): string {
  const labels: Record<string, string> = {
    continue: "継続",
    stop: "停止",
    reduce: "減額",
  };
  const label = labels[action] ?? action;
  return reason ? `${label}（${reason}）` : label;
}

function nextWeekLabel(weekLabel: string): string {
  const m = weekLabel.match(/^(\d{4})w(\d{2})$/);
  if (!m) return "2026w12";
  const year = parseInt(m[1], 10);
  const week = parseInt(m[2], 10);
  if (week >= 52) return `${year + 1}w01`;
  return `${year}w${String(week + 1).padStart(2, "0")}`;
}

function CopyCommandButton({ command }: { command: string }) {
  const [copied, setCopied] = useState(false);
  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(command);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  }, [command]);
  return (
    <Button
      type="button"
      variant="outline"
      size="xs"
      onClick={handleCopy}
      className="shrink-0"
    >
      {copied ? "コピー済" : "コピー"}
    </Button>
  );
}

function RollingStabilityCard({
  stability,
}: {
  stability: RollingStability | null;
}) {
  if (!stability) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>ローリング安定性（8 週）</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground text-sm">
            データなし（次回の週次パイプライン実行後に表示される）
          </p>
        </CardContent>
      </Card>
    );
  }

  if (!stability.rolling_8w_available) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>ローリング安定性（8 週）</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground text-sm">
            有効データが 3 件未満のため算出不可
          </p>
        </CardContent>
      </Card>
    );
  }

  const isWarn = stability.rolling_8w_warn === true;

  return (
    <Card className={isWarn ? "border-amber-500" : ""}>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          ローリング安定性（8 週）
          {isWarn && (
            <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800">
              警告
            </span>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-2">
        <div className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-3">
          <div>
            <p className="text-muted-foreground">Sharpe Ratio</p>
            <p className="text-lg font-semibold">
              {stability.rolling_8w_sharpe?.toFixed(4) ?? "-"}
            </p>
          </div>
          <div>
            <p className="text-muted-foreground">平均 ROI</p>
            <p className="text-lg font-semibold">
              {stability.rolling_8w_mean_roi?.toFixed(4) ?? "-"}
            </p>
          </div>
          <div>
            <p className="text-muted-foreground">対象週数</p>
            <p className="text-lg font-semibold">
              {stability.rolling_8w_n_weeks ?? "-"}
            </p>
          </div>
        </div>
        {isWarn && stability.rolling_8w_warn_reasons && (
          <div className="mt-2 rounded bg-amber-50 p-2 text-xs text-amber-800">
            {stability.rolling_8w_warn_reasons.map((reason) => (
              <p key={reason}>{reason}</p>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

const BET_TYPE_ORDER = [
  "win",
  "show",
  "wide",
  "quinella",
  "exacta",
  "trio",
  "trifecta",
] as const;

function BetTypeMetricsCard({
  metrics,
}: {
  metrics: Record<string, BetTypeMetrics> | null | undefined;
}) {
  if (!metrics || Object.keys(metrics).length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>券種別指標（直近週）</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground text-sm">
            データなし（券種別監査が実行されると表示される）
          </p>
        </CardContent>
      </Card>
    );
  }

  const sortedKeys = BET_TYPE_ORDER.filter((k) => k in metrics);
  const remaining = Object.keys(metrics)
    .filter((k) => !sortedKeys.includes(k as (typeof BET_TYPE_ORDER)[number]))
    .sort();

  return (
    <Card>
      <CardHeader>
        <CardTitle>券種別指標（直近週）</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left">
                <th className="pr-4 pb-2 font-medium">券種</th>
                <th className="pr-4 pb-2 text-right font-medium">件数</th>
                <th className="pr-4 pb-2 text-right font-medium">ROI</th>
                <th className="pb-2 text-right font-medium">的中率</th>
              </tr>
            </thead>
            <tbody>
              {[...sortedKeys, ...remaining].map((key) => {
                const m = metrics[key];
                if (!m) return null;
                const label =
                  BET_TYPE_LABELS[key as keyof typeof BET_TYPE_LABELS] ?? key;
                const roiColor =
                  m.roi >= 1.0
                    ? "text-emerald-600"
                    : m.roi >= 0.8
                      ? "text-amber-600"
                      : "text-red-600";
                return (
                  <tr key={key} className="border-b last:border-0">
                    <td className="py-1.5 pr-4">{label}</td>
                    <td className="py-1.5 pr-4 text-right tabular-nums">
                      {m.n_bets}
                    </td>
                    <td
                      className={`py-1.5 pr-4 text-right font-medium tabular-nums ${roiColor}`}
                    >
                      {m.roi.toFixed(4)}
                    </td>
                    <td className="py-1.5 text-right tabular-nums">
                      {(m.hit_rate * 100).toFixed(1)}%
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}

export default function MonitoringPage() {
  const [progress, setProgress] = useState<WeeklyProgressSummary | null>(null);
  const [latest, setLatest] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [p, l] = await Promise.all([
        fetchWeeklyProgress(),
        fetchWeeklyLatest(),
      ]);
      setProgress(p);
      setLatest(l);
    } catch (e) {
      setError(e instanceof Error ? e.message : "データの取得に失敗した");
      setProgress(null);
      setLatest(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const pipelineWeek =
    latest && "week_label" in latest && typeof latest.week_label === "string"
      ? nextWeekLabel(latest.week_label as string)
      : "2026w12";

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Link
            href="/"
            className="text-muted-foreground hover:text-foreground transition-colors"
          >
            ← トップ
          </Link>
        </div>
        <h1 className="text-2xl font-bold">週次運用状況</h1>
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-32 w-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Link
            href="/"
            className="text-muted-foreground hover:text-foreground transition-colors"
          >
            ← トップ
          </Link>
        </div>
        <h1 className="text-2xl font-bold">週次運用状況</h1>
        <Card className="border-destructive">
          <CardContent className="pt-6">
            <p className="text-destructive">{error}</p>
            <p className="text-muted-foreground mt-2 text-sm">
              週次パイプラインは CLI（
              <code className="bg-muted rounded px-1">
                uv run task analysis:run-weekly-pipeline
              </code>
              ）で実行する。本ページは artifacts/monitoring/mvp_weekly
              の内容を表示する。
            </p>
            <button
              type="button"
              onClick={load}
              className="text-primary mt-4 text-sm hover:underline"
            >
              再読み込み
            </button>
          </CardContent>
        </Card>
      </div>
    );
  }

  const opRec =
    latest && "operation_recommendation" in latest
      ? (latest.operation_recommendation as {
          action?: string;
          reason?: string;
          recommended_bet_size_scale?: number;
        })
      : null;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link
          href="/"
          className="text-muted-foreground hover:text-foreground transition-colors"
        >
          ← トップ
        </Link>
      </div>
      <h1 className="text-2xl font-bold">週次運用状況</h1>

      <Card>
        <CardHeader>
          <CardTitle>CG1 進捗</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <p className="text-muted-foreground text-sm">
            累積件数: {progress?.cg1_cumulative_n_bets ?? "-"} /{" "}
            {progress?.cg1_target_n_bets ?? "-"}（目標）
          </p>
          {progress?.cg1_progress_rate != null && (
            <p className="text-sm">
              達成率: {(progress.cg1_progress_rate * 100).toFixed(1)}%
            </p>
          )}
          {progress?.generated_at && (
            <p className="text-muted-foreground text-xs">
              更新: {progress.generated_at}
            </p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>直近の推奨アクション</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {opRec ? (
            <>
              <p>
                {formatRecommendation(
                  opRec.action ?? "",
                  opRec.reason ?? undefined,
                )}
              </p>
              {opRec.recommended_bet_size_scale != null && (
                <p className="text-muted-foreground text-sm">
                  推奨 bet_size_scale: {opRec.recommended_bet_size_scale}
                </p>
              )}
            </>
          ) : progress ? (
            <>
              <p>
                {formatRecommendation(
                  progress.latest_rollback_status ?? "不明",
                  progress.latest_rollback_reason ?? undefined,
                )}
              </p>
              {progress.latest_guardrail_triggered && (
                <p className="text-sm text-amber-600">
                  ガードレール発動: {progress.latest_guardrail_reasons ?? ""}
                </p>
              )}
            </>
          ) : (
            <p className="text-muted-foreground">データなし</p>
          )}
          {latest &&
            "week_label" in latest &&
            latest.week_label != null &&
            typeof latest.week_label === "string" && (
              <p className="text-muted-foreground text-xs">
                対象週: {latest.week_label}
              </p>
            )}
        </CardContent>
      </Card>

      <RollingStabilityCard stability={progress?.rolling_stability ?? null} />

      <BetTypeMetricsCard
        metrics={progress?.latest_metrics_by_bet_type ?? null}
      />

      <Card>
        <CardHeader>
          <CardTitle>実行コマンド</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4 text-sm">
          <p className="text-muted-foreground">
            ホスト上で実行するコマンド。正本は
            <code className="bg-muted rounded px-1">
              docs/analysis/operations-guide.md
            </code>
            。
          </p>
          <div className="space-y-2">
            <p className="font-medium">週次パイプライン（単週）</p>
            <div className="flex flex-wrap items-start gap-2">
              <pre className="bg-muted overflow-x-auto rounded p-3 text-xs">
                {`uv run task analysis:run-weekly-pipeline -- \\
  --week-label "${pipelineWeek}" \\
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml \\
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_${pipelineWeek}.csv \\
  --count-for-cg1`}
              </pre>
              <CopyCommandButton
                command={`uv run task analysis:run-weekly-pipeline -- \\
  --week-label "${pipelineWeek}" \\
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml \\
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_${pipelineWeek}.csv \\
  --count-for-cg1`}
              />
            </div>
          </div>
          <div className="space-y-2">
            <p className="font-medium">
              多週 shadow 監査（判定評価: 2026w06〜w14）
            </p>
            <div className="flex flex-wrap items-start gap-2">
              <pre className="bg-muted overflow-x-auto rounded p-3 text-xs">
                {`uv run task analysis:run-weekly-shadow-batch -- \\
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \\
  --shadow-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml \\
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \\
  --comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w06_w14_<実行ID>`}
              </pre>
              <CopyCommandButton
                command={`uv run task analysis:run-weekly-shadow-batch -- \\
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \\
  --shadow-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml \\
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \\
  --comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w06_w14_<実行ID>`}
              />
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
