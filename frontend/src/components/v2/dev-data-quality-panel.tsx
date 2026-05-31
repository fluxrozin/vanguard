"use client";

import { Badge } from "@/components/ui/badge";
import type { PredictionDataQualityDebug } from "@/lib/dev-inspection-types";
import { cn } from "@/lib/utils";

const AUDIT_CLASS: Record<string, string> = {
  ok: "border-emerald-400 text-emerald-800",
  warn: "border-amber-400 text-amber-800",
  critical: "border-red-400 text-red-800",
};

function formatRate(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${(value * 100).toFixed(1)}%`;
}

interface DevDataQualityPanelProps {
  data: PredictionDataQualityDebug;
}

export function DevDataQualityPanel({ data }: DevDataQualityPanelProps) {
  const status = data.audit_status ?? "ok";

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <h4 className="text-sm font-semibold">データ品質監査</h4>
        <Badge variant="outline" className={cn(AUDIT_CLASS[status] ?? "")}>
          {status.toUpperCase()}
        </Badge>
      </div>
      {data.audit_message ? (
        <p className="text-muted-foreground text-xs">{data.audit_message}</p>
      ) : null}
      <dl className="grid grid-cols-1 gap-2 text-xs md:grid-cols-2">
        <div>
          <dt className="text-muted-foreground">特徴量欠損率</dt>
          <dd className="font-mono tabular-nums">
            {formatRate(data.feature_missing_rate)}
          </dd>
        </div>
        <div>
          <dt className="text-muted-foreground">特徴量列 (存在/全体)</dt>
          <dd className="font-mono tabular-nums">
            {data.feature_columns_present ?? 0} /{" "}
            {data.feature_columns_total ?? 0}
          </dd>
        </div>
        <div>
          <dt className="text-muted-foreground">entry_stats 結合率</dt>
          <dd className="font-mono tabular-nums">
            {formatRate(data.optional_join_entry_stats_rate)}
          </dd>
        </div>
        <div>
          <dt className="text-muted-foreground">前走結合率</dt>
          <dd className="font-mono tabular-nums">
            {formatRate(data.optional_join_previous_races_rate)}
          </dd>
        </div>
        <div>
          <dt className="text-muted-foreground">談話結合率</dt>
          <dd className="font-mono tabular-nums">
            {formatRate(data.optional_join_discourse_rate)}
          </dd>
        </div>
      </dl>
      {data.feature_columns_missing &&
      data.feature_columns_missing.length > 0 ? (
        <p className="text-muted-foreground text-xs">
          欠損列: {data.feature_columns_missing.slice(0, 8).join(", ")}
          {data.feature_columns_missing.length > 8 ? " …" : ""}
        </p>
      ) : null}
    </div>
  );
}
