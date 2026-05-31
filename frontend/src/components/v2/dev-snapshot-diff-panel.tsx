"use client";

import { useCallback, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import type {
  LatestPredictionResponse,
  PredictionSnapshotListItem,
} from "@/lib/types";

const selectClassName =
  "border-input bg-background h-9 rounded-md border px-3 text-sm";

interface DevSnapshotDiffPanelProps {
  snapshots: PredictionSnapshotListItem[];
  getPredictionByVersion: (
    version: string,
  ) => Promise<LatestPredictionResponse | null>;
}

function summarize(pred: LatestPredictionResponse | null) {
  if (!pred) {
    return null;
  }
  return {
    version: pred.prediction_version,
    decision: pred.decision,
    fallback_used: pred.fallback_used,
    strategy: pred.strategy_summary.strategy_name,
    score: pred.bet_recommendation_score,
    stars: pred.bet_recommendation_stars,
    n_tickets: pred.tickets.length,
    no_bet: pred.no_bet_reason_code,
  };
}

export function DevSnapshotDiffPanel({
  snapshots,
  getPredictionByVersion,
}: DevSnapshotDiffPanelProps) {
  const versions = useMemo(
    () => snapshots.map((s) => s.prediction_version),
    [snapshots],
  );
  const [leftVersion, setLeftVersion] = useState<string>("");
  const [rightVersion, setRightVersion] = useState<string>("");
  const [left, setLeft] = useState<LatestPredictionResponse | null>(null);
  const [right, setRight] = useState<LatestPredictionResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const loadDiff = useCallback(async () => {
    if (!leftVersion || !rightVersion) {
      return;
    }
    setLoading(true);
    try {
      const [a, b] = await Promise.all([
        getPredictionByVersion(leftVersion),
        getPredictionByVersion(rightVersion),
      ]);
      setLeft(a);
      setRight(b);
    } finally {
      setLoading(false);
    }
  }, [getPredictionByVersion, leftVersion, rightVersion]);

  if (versions.length < 2) {
    return (
      <p className="text-muted-foreground text-xs">
        スナップショットが 2 件以上あると diff を表示できる
      </p>
    );
  }

  const leftSummary = summarize(left);
  const rightSummary = summarize(right);

  return (
    <div className="space-y-3">
      <h4 className="text-sm font-semibold">スナップショット diff</h4>
      <div className="flex flex-wrap items-end gap-2">
        <select
          className={`${selectClassName} w-[180px]`}
          value={leftVersion}
          onChange={(e) => setLeftVersion(e.target.value)}
        >
          <option value="">左 (旧)</option>
          {versions.map((v) => (
            <option key={`l-${v}`} value={v}>
              {v}
            </option>
          ))}
        </select>
        <select
          className={`${selectClassName} w-[180px]`}
          value={rightVersion}
          onChange={(e) => setRightVersion(e.target.value)}
        >
          <option value="">右 (新)</option>
          {versions.map((v) => (
            <option key={`r-${v}`} value={v}>
              {v}
            </option>
          ))}
        </select>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={loading || !leftVersion || !rightVersion}
          onClick={() => void loadDiff()}
        >
          {loading ? "読込中…" : "比較"}
        </Button>
      </div>
      {leftSummary && rightSummary ? (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <pre className="bg-muted/40 overflow-x-auto rounded-md p-2 text-xs">
            {JSON.stringify(leftSummary, null, 2)}
          </pre>
          <pre className="bg-muted/40 overflow-x-auto rounded-md p-2 text-xs">
            {JSON.stringify(rightSummary, null, 2)}
          </pre>
        </div>
      ) : null}
    </div>
  );
}
