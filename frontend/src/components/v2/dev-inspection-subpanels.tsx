"use client";

import type {
  BetRecommendationDecomposition,
  PredictionModelHealthDebug,
  SourceDivergenceDebug,
} from "@/lib/dev-inspection-types";

function formatNum(value: number | null | undefined, digits = 2): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(digits);
}

interface DevModelHealthPanelProps {
  data: PredictionModelHealthDebug;
}

export function DevModelHealthPanel({ data }: DevModelHealthPanelProps) {
  const rows: Array<{ label: string; ok: boolean; detail?: string }> = [
    { label: "stage1_model", ok: data.stage1_model_available },
    { label: "meta live", ok: data.meta_model_live_available },
    { label: "pipeline CSV", ok: data.pipeline_predictions_available },
    {
      label: "pipeline 当該 race_id",
      ok: data.pipeline_race_row_available,
    },
    { label: "rank 補助", ok: data.ranking_aux_enabled },
  ];

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-semibold">モデル成果物ヘルス</h4>
      <p className="text-muted-foreground text-xs">
        mode: {data.ui_prediction_mode} / dir: {data.models_dir}
      </p>
      <ul className="space-y-1 text-xs">
        {rows.map((row) => (
          <li key={row.label} className="flex items-center gap-2">
            <span>{row.ok ? "✓" : "✗"}</span>
            <span>{row.label}</span>
          </li>
        ))}
      </ul>
      {data.pipeline_predictions_path ? (
        <p className="text-muted-foreground text-xs break-all">
          CSV: {data.pipeline_predictions_path}
        </p>
      ) : null}
    </div>
  );
}

interface DevBetRatingDecompositionPanelProps {
  data: BetRecommendationDecomposition | null | undefined;
}

export function DevBetRatingDecompositionPanel({
  data,
}: DevBetRatingDecompositionPanelProps) {
  if (!data) {
    return null;
  }

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-semibold">BET 推奨スコア内訳</h4>
      <dl className="grid grid-cols-2 gap-2 text-xs">
        <div>
          <dt className="text-muted-foreground">score / stars</dt>
          <dd className="font-mono">
            {data.score ?? "—"} / {data.stars ?? "—"}
          </dd>
        </div>
        <div>
          <dt className="text-muted-foreground">EV 合計 (円)</dt>
          <dd className="font-mono">{formatNum(data.ev_total_jpy)}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">std (円)</dt>
          <dd className="font-mono">{formatNum(data.std_total_jpy)}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">P(≥1 的中)</dt>
          <dd className="font-mono">{formatNum(data.p_any_hit, 4)}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">composite</dt>
          <dd className="font-mono">{formatNum(data.composite_0_1, 4)}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Plackett-Luce</dt>
          <dd>{data.plackett_luce_used ? "使用" : "近似"}</dd>
        </div>
      </dl>
    </div>
  );
}

interface DevSourceDivergencePanelProps {
  data: SourceDivergenceDebug | null | undefined;
}

export function DevSourceDivergencePanel({
  data,
}: DevSourceDivergencePanelProps) {
  if (!data) {
    return null;
  }

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-semibold">
        ソース乖離 (realtime vs pipeline)
      </h4>
      <dl className="grid grid-cols-2 gap-2 text-xs">
        <div>
          <dt className="text-muted-foreground">L1 距離</dt>
          <dd className="font-mono">{formatNum(data.l1_win_prob, 4)}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">1位馬一致</dt>
          <dd>
            {data.top_horse_match == null
              ? "—"
              : data.top_horse_match
                ? "一致"
                : "不一致"}
          </dd>
        </div>
        <div>
          <dt className="text-muted-foreground">pipeline 1位</dt>
          <dd className="font-mono">{data.pipeline_top_horse ?? "—"}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">realtime 1位</dt>
          <dd className="font-mono">{data.realtime_top_horse ?? "—"}</dd>
        </div>
      </dl>
    </div>
  );
}
