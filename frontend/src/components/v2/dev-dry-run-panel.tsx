"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { PRO_RACE_TACTIC_UI_CHOICES } from "@/constants/pro-race-tactic";
import { postRacePredictDryRun } from "@/lib/dev-api-client";
import type { DevPredictDryRunResponse } from "@/lib/dev-inspection-types";

const selectClassName =
  "border-input bg-background h-9 rounded-md border px-3 text-sm";

interface DevDryRunPanelProps {
  raceId: string;
  onResult: (result: DevPredictDryRunResponse) => void;
}

export function DevDryRunPanel({ raceId, onResult }: DevDryRunPanelProps) {
  const [mode, setMode] = useState<"realtime_first" | "pipeline_first">(
    "realtime_first",
  );
  const [tactic, setTactic] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await postRacePredictDryRun(raceId, {
        ui_prediction_mode: mode,
        pro_race_tactic: tactic || null,
        allow_fallback: true,
      });
      onResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "dry-run に失敗した");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-3 rounded-md border border-dashed border-neutral-400 p-3">
      <h4 className="text-sm font-semibold">
        dry-run 予測 (スナップショット未保存)
      </h4>
      <div className="flex flex-wrap gap-2">
        <select
          className={`${selectClassName} w-[160px]`}
          value={mode}
          onChange={(e) =>
            setMode(e.target.value as "realtime_first" | "pipeline_first")
          }
        >
          <option value="realtime_first">realtime_first</option>
          <option value="pipeline_first">pipeline_first</option>
        </select>
        <select
          className={`${selectClassName} w-[140px]`}
          value={tactic || "standard"}
          onChange={(e) => setTactic(e.target.value)}
        >
          <option value="standard">標準</option>
          {PRO_RACE_TACTIC_UI_CHOICES.filter((o) => o.value != null).map(
            (opt) => (
              <option key={opt.value!} value={opt.value!}>
                {opt.label}
              </option>
            ),
          )}
        </select>
        <Button
          type="button"
          size="sm"
          variant="secondary"
          disabled={loading}
          onClick={() => void run()}
        >
          {loading ? "実行中…" : "dry-run 実行"}
        </Button>
      </div>
      {error ? <p className="text-destructive text-xs">{error}</p> : null}
    </div>
  );
}
