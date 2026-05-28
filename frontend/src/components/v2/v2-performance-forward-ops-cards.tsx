import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  formatDrawdown,
  type PerformanceDashboardSnapshot,
  type PerformancePresetRow,
} from "@/lib/v2-performance-dashboard";
import { formatPercent } from "@/lib/v2-weekly-performance";

interface V2PerformanceSummaryCardProps {
  snapshot: PerformanceDashboardSnapshot | null;
}

export function V2PerformanceSummaryCard({
  snapshot,
}: V2PerformanceSummaryCardProps) {
  if (!snapshot) {
    return null;
  }

  const period = snapshot.validationPeriod;
  const backtest = snapshot.backtestConditions;

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>検証期間・バックテスト条件</CardTitle>
        <CardDescription>{DASHBOARD_COPY.forwardOps}</CardDescription>
      </CardHeader>
      <CardContent className="grid gap-4 text-sm md:grid-cols-2">
        <dl className="space-y-2">
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">検証期間</dt>
            <dd className="text-right font-medium">
              {period.start && period.end
                ? `${period.start} 〜 ${period.end}`
                : "—"}
            </dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">対象週数</dt>
            <dd className="text-right font-medium">{period.nWeeks ?? "—"}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">対象レース数</dt>
            <dd className="text-right font-medium">{period.nRaces ?? "—"}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">購入件数</dt>
            <dd className="text-right font-medium">{period.nBets ?? "—"}</dd>
          </div>
        </dl>
        <dl className="space-y-2">
          <div>
            <dt className="text-muted-foreground">データ源</dt>
            <dd className="mt-1 font-medium">{backtest.source ?? "—"}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">条件</dt>
            <dd className="mt-1">{backtest.description ?? "—"}</dd>
          </div>
          {backtest.note ? (
            <p className="text-muted-foreground text-xs">{backtest.note}</p>
          ) : null}
        </dl>
      </CardContent>
    </Card>
  );
}

function PresetComparisonMetricsCells({
  preset,
}: {
  preset: PerformancePresetRow;
}) {
  return (
    <>
      <td className="py-2 pr-4 text-right">
        {preset.available ? "利用可" : (preset.reason ?? "未整備")}
      </td>
      <td className="py-2 pr-4 text-right">
        {preset.available && preset.roi != null
          ? formatPercent(preset.roi)
          : "—"}
      </td>
      <td className="py-2 pr-4 text-right">
        {preset.available && preset.hitRate != null
          ? formatPercent(preset.hitRate)
          : "—"}
      </td>
      <td className="py-2 pr-4 text-right">
        {preset.available ? formatDrawdown(preset.maxDrawdown) : "—"}
      </td>
      <td className="py-2 text-right">
        {preset.available && preset.monthlyPositiveRate != null
          ? formatPercent(preset.monthlyPositiveRate)
          : "—"}
      </td>
    </>
  );
}

function PresetComparisonRow({
  preset,
  labelClassName,
}: {
  preset: PerformancePresetRow;
  labelClassName?: string;
}) {
  return (
    <tr className="border-b last:border-0">
      <td className={`py-2 pr-4 ${labelClassName ?? ""}`}>{preset.label}</td>
      <PresetComparisonMetricsCells preset={preset} />
    </tr>
  );
}

export function V2PerformancePresetComparisonCard({
  snapshot,
  showExpandedMetrics = false,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
  showExpandedMetrics?: boolean;
}) {
  if (!snapshot) {
    return null;
  }

  const standardPreset = snapshot.presets.find(
    (preset) => preset.key === "standard",
  );
  const forwardOps = standardPreset?.forwardOps;

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>プリセット別成績</CardTitle>
        <CardDescription>{DASHBOARD_COPY.presetComparisonHint}</CardDescription>
      </CardHeader>
      <CardContent className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left">
              <th className="pr-4 pb-2 font-medium">プリセット</th>
              <th className="pr-4 pb-2 text-right font-medium">状態</th>
              <th className="pr-4 pb-2 text-right font-medium">回収率</th>
              <th className="pr-4 pb-2 text-right font-medium">的中率</th>
              <th className="pr-4 pb-2 text-right font-medium">
                {DASHBOARD_COPY.maxDd}
              </th>
              <th className="pb-2 text-right font-medium">月次プラス率</th>
            </tr>
          </thead>
          <tbody>
            {snapshot.presets.map((preset) => {
              const rows = [
                <PresetComparisonRow key={preset.key} preset={preset} />,
              ];
              if (preset.key === "standard" && preset.forwardOps) {
                rows.push(
                  <PresetComparisonRow
                    key={`${preset.key}-forward-ops`}
                    preset={preset.forwardOps}
                    labelClassName="text-muted-foreground pl-4"
                  />,
                );
              }
              return rows;
            })}
          </tbody>
        </table>
        {showExpandedMetrics && forwardOps ? (
          <p className="text-muted-foreground mt-3 text-xs">
            本番: 購入 {forwardOps.nBets ?? "—"} 件 / レース{" "}
            {forwardOps.nRaces ?? "—"}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
