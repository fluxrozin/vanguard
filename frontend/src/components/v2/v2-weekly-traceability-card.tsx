import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  formatRoiMultiplier,
  type WeeklyTraceabilitySnapshot,
} from "@/lib/v2-weekly-performance";

interface V2WeeklyTraceabilityCardProps {
  snapshot: WeeklyTraceabilitySnapshot;
  generatedAt?: string | null;
}

export function V2WeeklyTraceabilityCard({
  snapshot,
  generatedAt = null,
}: V2WeeklyTraceabilityCardProps) {
  const periodLabel =
    snapshot.weekStart && snapshot.weekEnd
      ? `${snapshot.weekStart} 〜 ${snapshot.weekEnd}`
      : "—";

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>週次サマリ（最新週）</CardTitle>
        <CardDescription>
          本番運用統計（mvp_weekly）。バックテスト結果とは区別する（§9.12.4）。
        </CardDescription>
      </CardHeader>
      <CardContent>
        <dl className="grid grid-cols-1 gap-x-6 gap-y-3 text-sm sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <dt className="text-muted-foreground">週ラベル</dt>
            <dd className="font-numeric font-medium tabular-nums">
              {snapshot.weekLabel ?? "—"}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">対象期間</dt>
            <dd className="font-numeric tabular-nums">{periodLabel}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">n_bets（週）</dt>
            <dd className="font-numeric font-medium tabular-nums">
              {snapshot.nBets?.toLocaleString("ja-JP") ?? "—"}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">ROI プロキシ（補正後）</dt>
            <dd className="font-numeric font-medium tabular-nums">
              {formatRoiMultiplier(snapshot.roiProxyCorrected)}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">max_drawdown</dt>
            <dd className="font-numeric font-medium tabular-nums">
              {snapshot.maxDrawdown?.toFixed(4) ?? "—"}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">データ日数</dt>
            <dd className="font-numeric tabular-nums">
              {snapshot.uniqueRaceDates ?? "—"}
              {snapshot.dataRangeStart && snapshot.dataRangeEnd
                ? `（${snapshot.dataRangeStart}〜${snapshot.dataRangeEnd}）`
                : ""}
            </dd>
          </div>
        </dl>
        {generatedAt ? (
          <p className="text-muted-foreground mt-4 text-xs tabular-nums">
            progress 更新: {generatedAt}
          </p>
        ) : null}
        <p className="text-muted-foreground mt-2 text-xs">
          的中率の戦術別 baseline は Doctrine パネル参照。全期間バックテストは
          Perf-2 以降。
        </p>
      </CardContent>
    </Card>
  );
}
