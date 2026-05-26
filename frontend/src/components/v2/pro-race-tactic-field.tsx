"use client";

import {
  PRO_RACE_TACTIC_KEYS,
  PRO_RACE_TACTIC_LABELS,
  type ProRaceTacticKey,
} from "@/constants/pro-race-tactic";
import { cn } from "@/lib/utils";

interface ProRaceTacticFieldProps {
  value: ProRaceTacticKey | null;
  onChange: (value: ProRaceTacticKey | null) => void;
  disabled?: boolean;
}

const selectClassName = cn(
  "border-input bg-background ring-offset-background focus-visible:ring-ring",
  "flex h-9 w-full max-w-xs rounded-md border px-3 py-1 text-sm shadow-xs",
  "focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:outline-none",
  "disabled:cursor-not-allowed disabled:opacity-50",
);

export function ProRaceTacticField({
  value,
  onChange,
  disabled = false,
}: ProRaceTacticFieldProps) {
  return (
    <div
      className="space-y-3 rounded-md border px-3 py-3"
      data-testid="pro-race-tactic-field"
    >
      <div className="space-y-1">
        <p className="text-xs font-medium">正本戦略</p>
        <p className="text-sm font-medium">長期運用</p>
        <p className="text-muted-foreground text-xs">
          採用ゲートと同じポートフォリオ経路。PRO 設定の予算・Kelly
          が適用される。
        </p>
      </div>
      <div className="space-y-2 border-t pt-3">
        <label htmlFor="pro-race-tactic" className="text-xs font-medium">
          このレースのみ（任意）
        </label>
        <select
          id="pro-race-tactic"
          className={selectClassName}
          value={value ?? ""}
          disabled={disabled}
          onChange={(event) => {
            const next = event.target.value;
            onChange(next === "" ? null : (next as ProRaceTacticKey));
          }}
        >
          <option value="">正本どおり（戦術なし）</option>
          {PRO_RACE_TACTIC_KEYS.map((key) => (
            <option key={key} value={key}>
              {PRO_RACE_TACTIC_LABELS[key]}
            </option>
          ))}
        </select>
        {value ? (
          <p className="text-muted-foreground text-xs">
            戦術「{PRO_RACE_TACTIC_LABELS[value]}
            」で単体レース最適化に切り替える。正本統計とは別経路である。
          </p>
        ) : (
          <p className="text-muted-foreground text-xs">
            戦術を選ばない場合は長期運用のまま予測する。
          </p>
        )}
      </div>
    </div>
  );
}
