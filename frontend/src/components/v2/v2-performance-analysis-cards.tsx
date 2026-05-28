import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type {
  PerformanceBaselineRow,
  PerformanceDashboardSnapshot,
  PerformanceRankByRow,
} from "@/lib/v2-performance-dashboard";
import { formatPercent } from "@/lib/v2-weekly-performance";

function RankByTable({ rows }: { rows: PerformanceRankByRow[] }) {
  if (rows.length === 0) {
    return (
      <p className="text-muted-foreground text-sm">予測順位別集計がない。</p>
    );
  }

  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-b text-left">
          <th className="pr-4 pb-2 font-medium">予測順位</th>
          <th className="pr-4 pb-2 text-right font-medium">対象レース</th>
          <th className="pb-2 text-right font-medium">勝率</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.rank} className="border-b last:border-0">
            <td className="py-2 pr-4">{row.rank} 位</td>
            <td className="py-2 pr-4 text-right">{row.nRaces}</td>
            <td className="py-2 text-right">{formatPercent(row.winRate)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function BaselineTable({ rows }: { rows: PerformanceBaselineRow[] }) {
  if (rows.length === 0) {
    return (
      <p className="text-muted-foreground text-sm">ベースライン比較がない。</p>
    );
  }

  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-b text-left">
          <th className="pr-4 pb-2 font-medium">ベースライン</th>
          <th className="pr-4 pb-2 text-right font-medium">1位勝率</th>
          <th className="pb-2 text-right font-medium">上位3内に勝ち馬</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.key} className="border-b last:border-0">
            <td className="py-2 pr-4">{row.label}</td>
            <td className="py-2 pr-4 text-right">
              {formatPercent(row.winRate)}
            </td>
            <td className="py-2 text-right">
              {formatPercent(row.top3ContainsWinnerRate)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function V2PerformanceRankByCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  if (!snapshot) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>予測順位別成績</CardTitle>
        <CardDescription>
          各レースでモデルが N 位と評価した馬の勝率（predictions 横断）
        </CardDescription>
      </CardHeader>
      <CardContent>
        {snapshot.rankByAvailable ? (
          <RankByTable rows={snapshot.rankByRows} />
        ) : (
          <p className="text-muted-foreground text-sm">
            {snapshot.rankByReason ?? "predictions が未整備"}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

export function V2PerformanceBaselineCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  if (!snapshot) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>人気順・オッズ順との比較</CardTitle>
        <CardDescription>
          モデル1位 vs 人気1位（低オッズ）の勝率・上位3内勝ち馬含有率
        </CardDescription>
      </CardHeader>
      <CardContent>
        {snapshot.baselineAvailable ? (
          <BaselineTable rows={snapshot.baselineRows} />
        ) : (
          <p className="text-muted-foreground text-sm">
            {snapshot.baselineReason ?? "predictions が未整備"}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

export function V2PerformanceAuditCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  if (!snapshot) {
    return null;
  }

  const audit = snapshot.audit;

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>監査・データ源</CardTitle>
        <CardDescription>
          生成: {snapshot.generatedAt ?? "—"} / progress:{" "}
          {audit.sourceProgressPath ?? "—"}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <p>
          portfolio_bets 読込: {audit.nPortfolioFilesLoaded ?? 0} ファイル（
          {audit.portfolioBetsPaths.length} パス）
        </p>
        <p>
          predictions 読込: {audit.nPredictionsFilesLoaded ?? 0} ファイル（
          {audit.predictionsPaths.length} パス）
        </p>
        {audit.portfolioBetsPaths.length > 0 ? (
          <details>
            <summary className="cursor-pointer">portfolio_bets パス</summary>
            <ul className="text-muted-foreground mt-2 list-inside list-disc text-xs">
              {audit.portfolioBetsPaths.map((path) => (
                <li key={path}>{path}</li>
              ))}
            </ul>
          </details>
        ) : null}
      </CardContent>
    </Card>
  );
}
