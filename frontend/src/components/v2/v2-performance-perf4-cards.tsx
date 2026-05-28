import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type {
  PerformanceCalibrationBinRow,
  PerformanceConditionalSliceRow,
  PerformanceDashboardSnapshot,
  PerformanceForwardOpsCharts,
  PerformanceModelWindowRow,
} from "@/lib/v2-performance-dashboard";
import { formatPercent } from "@/lib/v2-weekly-performance";

function formatAuc(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(3);
}

function formatFloat(value: number | null | undefined, digits = 4): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(digits);
}

function dimensionLabel(dimension: string): string {
  const mapping: Record<string, string> = {
    odds_band: "オッズ帯",
    zone: "Zone",
    bet_type: "券種",
  };
  return mapping[dimension] ?? dimension;
}

interface V2PerformanceModelMetricsCardProps {
  snapshot: PerformanceDashboardSnapshot | null;
}

export function V2PerformanceModelMetricsCard({
  snapshot,
}: V2PerformanceModelMetricsCardProps) {
  const model = snapshot?.modelPerformance;
  if (!model?.available) {
    return (
      <Card variant="edge">
        <CardHeader>
          <CardTitle>モデル性能（OOF）</CardTitle>
          <CardDescription>
            {model?.reason === "oof_predictions_not_found"
              ? "OOF 予測 CSV が未配置である。artifacts/baseline/oof_predictions_*.csv を配置する。"
              : "モデル性能データがない。"}
          </CardDescription>
        </CardHeader>
      </Card>
    );
  }

  const windows = model.windows ?? [];
  const aggregate = model.aggregate;
  const calibration = model.calibrationBins ?? [];

  return (
    <div className="space-y-6">
      <Card variant="edge">
        <CardHeader>
          <CardTitle>モデル性能（OOF バックテスト）</CardTitle>
          <CardDescription>
            {model.dataKind ?? "oof_backtest"} — AUC / Log Loss / Brier（§9.12.2
            Dev のみ開示）
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 text-sm">
          {model.interpretation ? (
            <p className="text-muted-foreground">{model.interpretation}</p>
          ) : null}
          <div className="overflow-x-auto">
            <table className="w-full min-w-[480px] text-left">
              <thead>
                <tr className="border-b">
                  <th className="py-2 pr-4 font-medium">窓</th>
                  <th className="py-2 pr-4 font-medium">行数</th>
                  <th className="py-2 pr-4 font-medium">勝利 AUC</th>
                  <th className="py-2 pr-4 font-medium">複勝 AUC</th>
                  <th className="py-2 pr-4 font-medium">Log Loss</th>
                  <th className="py-2 font-medium">Brier</th>
                </tr>
              </thead>
              <tbody>
                {windows.map((row: PerformanceModelWindowRow) => (
                  <tr key={row.window} className="border-b last:border-0">
                    <td className="py-2 pr-4">{row.window}</td>
                    <td className="py-2 pr-4 tabular-nums">
                      {row.nRows ?? "—"}
                    </td>
                    <td className="py-2 pr-4 font-mono tabular-nums">
                      {formatAuc(row.winAuc)}
                    </td>
                    <td className="py-2 pr-4 font-mono tabular-nums">
                      {formatAuc(row.showAuc)}
                    </td>
                    <td className="py-2 pr-4 font-mono tabular-nums">
                      {formatFloat(row.logLoss)}
                    </td>
                    <td className="py-2 font-mono tabular-nums">
                      {formatFloat(row.brierScore)}
                    </td>
                  </tr>
                ))}
                {aggregate ? (
                  <tr className="bg-muted/40 font-medium">
                    <td className="py-2 pr-4">合算</td>
                    <td className="py-2 pr-4 tabular-nums">
                      {aggregate.nRows ?? "—"}
                    </td>
                    <td className="py-2 pr-4 font-mono tabular-nums">
                      {formatAuc(aggregate.winAuc)}
                    </td>
                    <td className="py-2 pr-4 font-mono tabular-nums">
                      {formatAuc(aggregate.showAuc)}
                    </td>
                    <td className="py-2 pr-4 font-mono tabular-nums">
                      {formatFloat(aggregate.logLoss)}
                    </td>
                    <td className="py-2 font-mono tabular-nums">
                      {formatFloat(aggregate.brierScore)}
                    </td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {calibration.length > 0 ? (
        <Card variant="edge">
          <CardHeader>
            <CardTitle>キャリブレーション（勝利・5 bin）</CardTitle>
            <CardDescription>予測確率 bin ごとの実際の勝率</CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full min-w-[360px] text-left text-sm">
              <thead>
                <tr className="border-b">
                  <th className="py-2 pr-4 font-medium">窓</th>
                  <th className="py-2 pr-4 font-medium">bin</th>
                  <th className="py-2 pr-4 font-medium">平均予測</th>
                  <th className="py-2 font-medium">実勝率</th>
                </tr>
              </thead>
              <tbody>
                {calibration.map((row: PerformanceCalibrationBinRow) => (
                  <tr
                    key={`${row.window}-${row.bin}`}
                    className="border-b last:border-0"
                  >
                    <td className="py-2 pr-4">{row.window}</td>
                    <td className="py-2 pr-4 tabular-nums">{row.bin}</td>
                    <td className="py-2 pr-4 font-mono tabular-nums">
                      {formatFloat(row.meanPred, 3)}
                    </td>
                    <td className="py-2 font-mono tabular-nums">
                      {formatFloat(row.actualRate, 3)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}

interface V2PerformanceConditionalCardProps {
  snapshot: PerformanceDashboardSnapshot | null;
  showExpandedMetrics?: boolean;
}

export function V2PerformanceConditionalCard({
  snapshot,
  showExpandedMetrics = false,
}: V2PerformanceConditionalCardProps) {
  const conditional = snapshot?.conditionalAnalysis;
  if (!conditional?.available) {
    return null;
  }

  const rows = (conditional.rows ?? []).filter(
    (row) => showExpandedMetrics || row.sufficientSample,
  );

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>条件別成績（Forward Ops）</CardTitle>
        <CardDescription>
          オッズ帯・Zone・券種（最小 n={conditional.minNBets ?? 30}）
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {conditional.interpretation ? (
          <p className="text-muted-foreground">{conditional.interpretation}</p>
        ) : null}
        <div className="overflow-x-auto">
          <table className="w-full min-w-[480px] text-left">
            <thead>
              <tr className="border-b">
                <th className="py-2 pr-4 font-medium">軸</th>
                <th className="py-2 pr-4 font-medium">区分</th>
                <th className="py-2 pr-4 font-medium">n</th>
                {showExpandedMetrics ? (
                  <>
                    <th className="py-2 pr-4 font-medium">ROI</th>
                    <th className="py-2 font-medium">的中率</th>
                  </>
                ) : (
                  <th className="py-2 font-medium">サンプル</th>
                )}
              </tr>
            </thead>
            <tbody>
              {rows.map((row: PerformanceConditionalSliceRow) => (
                <tr
                  key={`${row.dimension}-${row.bucket}`}
                  className="border-b last:border-0"
                >
                  <td className="py-2 pr-4">{dimensionLabel(row.dimension)}</td>
                  <td className="py-2 pr-4">{row.bucket}</td>
                  <td className="py-2 pr-4 tabular-nums">{row.nBets}</td>
                  {showExpandedMetrics ? (
                    <>
                      <td className="py-2 pr-4 font-mono tabular-nums">
                        {formatPercent(row.roi)}
                      </td>
                      <td className="py-2 font-mono tabular-nums">
                        {formatPercent(row.hitRate)}
                      </td>
                    </>
                  ) : (
                    <td className="py-2">
                      {row.sufficientSample ? "十分" : "不足"}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}

export function V2PerformanceRiskCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  const risk = snapshot?.riskAnalysis;
  if (!risk?.available) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>リスク簡易指標</CardTitle>
        <CardDescription>連敗・高配当依存・Profit Factor</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {risk.interpretation ? (
          <p className="text-muted-foreground">{risk.interpretation}</p>
        ) : null}
        <dl className="grid gap-2 md:grid-cols-3">
          <div className="flex justify-between gap-4 md:block">
            <dt className="text-muted-foreground">最大日次連敗</dt>
            <dd className="font-mono font-medium tabular-nums">
              {risk.maxLosingStreakDays ?? "—"} 日
            </dd>
          </div>
          <div className="flex justify-between gap-4 md:block">
            <dt className="text-muted-foreground">高配当依存（上位10%）</dt>
            <dd className="font-mono font-medium tabular-nums">
              {risk.highPayoutShareTopDecile != null
                ? formatPercent(risk.highPayoutShareTopDecile)
                : "—"}
            </dd>
          </div>
          <div className="flex justify-between gap-4 md:block">
            <dt className="text-muted-foreground">Profit Factor</dt>
            <dd className="font-mono font-medium tabular-nums">
              {formatFloat(risk.profitFactor, 2)}
            </dd>
          </div>
        </dl>
      </CardContent>
    </Card>
  );
}

function CumulativeEquityChart({
  charts,
}: {
  charts: PerformanceForwardOpsCharts;
}) {
  const points = charts.cumulativeEquity ?? [];
  if (points.length < 2) {
    return (
      <p className="text-muted-foreground text-sm">
        累積収支データが不足している。
      </p>
    );
  }

  const values = points.map((p) => p.cumulativeProfit);
  const minY = Math.min(...values, 0);
  const maxY = Math.max(...values, 0);
  const range = maxY - minY || 1;
  const width = 640;
  const height = 160;
  const padding = 8;

  const coords = points.map((point, index) => {
    const x = padding + (index / (points.length - 1)) * (width - padding * 2);
    const y =
      height -
      padding -
      ((point.cumulativeProfit - minY) / range) * (height - padding * 2);
    return `${x},${y}`;
  });

  const zeroY =
    height - padding - ((0 - minY) / range) * (height - padding * 2);

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="bg-muted/30 h-40 w-full rounded border"
      role="img"
      aria-label="累積収支推移"
    >
      <line
        x1={padding}
        y1={zeroY}
        x2={width - padding}
        y2={zeroY}
        className="stroke-border"
        strokeWidth={1}
        strokeDasharray="4 4"
      />
      <polyline
        fill="none"
        className="stroke-primary"
        strokeWidth={2}
        points={coords.join(" ")}
      />
    </svg>
  );
}

function MonthlyProfitChart({
  charts,
}: {
  charts: PerformanceForwardOpsCharts;
}) {
  const rows = charts.monthlyProfit ?? [];
  if (rows.length === 0) {
    return (
      <p className="text-muted-foreground text-sm">月次収支データがない。</p>
    );
  }

  const maxAbs = Math.max(...rows.map((r) => Math.abs(r.profit)), 1);

  return (
    <div className="space-y-2">
      {rows.map((row) => {
        const ratio = Math.abs(row.profit) / maxAbs;
        const positive = row.profit >= 0;
        return (
          <div
            key={row.month}
            className="grid grid-cols-[5rem_1fr_4rem] items-center gap-2 text-xs"
          >
            <span className="text-muted-foreground">{row.month}</span>
            <div className="bg-muted/40 relative h-4 rounded">
              <div
                className={`absolute top-0 h-4 rounded ${positive ? "bg-emerald-500/70" : "bg-rose-500/70"}`}
                style={{
                  width: `${Math.max(ratio * 100, 2)}%`,
                  left: positive ? "0" : undefined,
                  right: positive ? undefined : "0",
                }}
              />
            </div>
            <span className="text-right font-mono tabular-nums">
              {row.profit >= 0 ? "+" : ""}
              {row.profit.toLocaleString()}
            </span>
          </div>
        );
      })}
    </div>
  );
}

export function V2PerformanceForwardOpsChartsCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  const charts = snapshot?.forwardOpsCharts;
  if (!charts?.available) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>収支グラフ（Forward Ops）</CardTitle>
        <CardDescription>
          累積収支・月次収支（Dev のみ / CSS+SVG）
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <div>
          <p className="text-muted-foreground mb-2 text-xs">累積収支</p>
          <CumulativeEquityChart charts={charts} />
        </div>
        <div>
          <p className="text-muted-foreground mb-2 text-xs">月次収支</p>
          <MonthlyProfitChart charts={charts} />
        </div>
      </CardContent>
    </Card>
  );
}

export function V2PerformanceInterpretationCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  const interpretation = snapshot?.interpretation;
  if (!interpretation) {
    return null;
  }

  const entries = [
    { key: "model", label: "モデル" },
    { key: "conditional", label: "条件別" },
    { key: "risk", label: "リスク" },
  ] as const;

  const hasAny = entries.some((entry) => interpretation[entry.key]?.trim());
  if (!hasAny) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>解釈コメント</CardTitle>
        <CardDescription>§13.1 テンプレ判定文（Dev）</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        {entries.map((entry) =>
          interpretation[entry.key] ? (
            <p key={entry.key}>
              <span className="text-muted-foreground">{entry.label}: </span>
              {interpretation[entry.key]}
            </p>
          ) : null,
        )}
      </CardContent>
    </Card>
  );
}
