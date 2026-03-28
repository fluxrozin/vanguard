"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiClientError,
  fetchWeeklyLatest,
  fetchWeeklyPipelineJobStatus,
  fetchWeeklyProgress,
  startWeeklyPipelineJob,
  type WeeklyPipelineMonitoringJobStatus,
  type WeeklyProgressSummary,
} from "@/lib/api-client";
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

export default function MonitoringPage() {
  const [progress, setProgress] = useState<WeeklyProgressSummary | null>(null);
  const [latest, setLatest] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [wpJobId, setWpJobId] = useState<string | null>(null);
  const [wpJobStatus, setWpJobStatus] =
    useState<WeeklyPipelineMonitoringJobStatus | null>(null);
  const [wpBusy, setWpBusy] = useState(false);
  const [wpUiError, setWpUiError] = useState<string | null>(null);
  const wpPollRef = useRef<ReturnType<typeof setInterval> | null>(null);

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

  useEffect(() => {
    if (!wpJobId) {
      return;
    }
    let cancelled = false;
    const tick = async () => {
      try {
        const s = await fetchWeeklyPipelineJobStatus(wpJobId);
        if (cancelled) return;
        setWpJobStatus(s);
        if (s.status !== "running" && wpPollRef.current != null) {
          clearInterval(wpPollRef.current);
          wpPollRef.current = null;
        }
      } catch {
        if (!cancelled) {
          setWpUiError("ジョブ状態の取得に失敗した");
        }
      }
    };
    wpPollRef.current = setInterval(() => void tick(), 2000);
    void tick();
    return () => {
      cancelled = true;
      if (wpPollRef.current != null) {
        clearInterval(wpPollRef.current);
        wpPollRef.current = null;
      }
    };
  }, [wpJobId]);

  const startWeeklyPipelineFromUi = useCallback(async () => {
    setWpUiError(null);
    setWpBusy(true);
    try {
      const acc = await startWeeklyPipelineJob({
        week_label: pipelineWeek,
        run_config_path:
          "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml",
        confirmed_odds_source: `artifacts/confirmed_odds/full_confirmed_odds_2023_${pipelineWeek}.csv`,
        count_for_cg1: true,
      });
      setWpJobId(acc.job_id);
      const initial = await fetchWeeklyPipelineJobStatus(acc.job_id);
      setWpJobStatus(initial);
    } catch (e) {
      if (e instanceof ApiClientError && e.status === 403) {
        setWpUiError(
          "API がホストジョブを拒否した。.env に VANGUARD_MONITORING_JOBS_ENABLED=true を設定し、API をリポジトリルートで起動すること。",
        );
      } else if (e instanceof ApiClientError && e.status === 422) {
        setWpUiError(e.message);
      } else {
        setWpUiError(
          e instanceof Error ? e.message : "週次パイプラインの起動に失敗した",
        );
      }
    } finally {
      setWpBusy(false);
    }
  }, [pipelineWeek]);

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

      <Card>
        <CardHeader>
          <CardTitle>週次パイプライン（UI から実行・任意）</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          <p className="text-muted-foreground">
            既定では無効である。バックエンドの{" "}
            <code className="bg-muted rounded px-1">
              VANGUARD_MONITORING_JOBS_ENABLED=true
            </code>{" "}
            かつ API の cwd がリポジトリルートのとき、ホスト上で{" "}
            <code className="bg-muted rounded px-1">uv run task</code>{" "}
            相当を起動する。
          </p>
          <Button
            type="button"
            disabled={wpBusy}
            onClick={() => void startWeeklyPipelineFromUi()}
          >
            {wpBusy
              ? "起動要求中…"
              : `週次パイプラインを起動（${pipelineWeek}）`}
          </Button>
          {wpUiError && <p className="text-destructive text-sm">{wpUiError}</p>}
          {wpJobStatus && (
            <div className="space-y-1">
              <p className="font-medium">
                状態: {wpJobStatus.status}
                {wpJobStatus.exit_code != null &&
                  `（exit ${wpJobStatus.exit_code}）`}
              </p>
              <p className="text-muted-foreground text-xs">
                job_id: {wpJobStatus.job_id}
              </p>
              {wpJobStatus.log_tail && (
                <pre className="bg-muted max-h-48 overflow-auto rounded p-2 text-xs">
                  {wpJobStatus.log_tail}
                </pre>
              )}
            </div>
          )}
        </CardContent>
      </Card>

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
            <p className="font-medium">多週 shadow 監査（2026w01〜w11）</p>
            <div className="flex flex-wrap items-start gap-2">
              <pre className="bg-muted overflow-x-auto rounded p-3 text-xs">
                {`uv run task analysis:run-weekly-shadow-batch -- \\
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml \\
  --shadow-config-path configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml \\
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv \\
  --iso-year 2026 --week-from 1 --week-to 11 \\
  --comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w01_w11`}
              </pre>
              <CopyCommandButton
                command={`uv run task analysis:run-weekly-shadow-batch -- \\
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml \\
  --shadow-config-path configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml \\
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv \\
  --iso-year 2026 --week-from 1 --week-to 11 \\
  --comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w01_w11`}
              />
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
