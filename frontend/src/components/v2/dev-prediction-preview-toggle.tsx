"use client";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export type DevPredictionPreviewSource = "production" | "dry_run";

interface DevPredictionPreviewToggleProps {
  source: DevPredictionPreviewSource;
  onSourceChange: (source: DevPredictionPreviewSource) => void;
  savedVersion?: string | null;
  dryRunVersion?: string | null;
  className?: string;
}

/** 本番（保存済み）と dry-run（未保存）の表示をワンクリックで切り替える。 */
export function DevPredictionPreviewToggle({
  source,
  onSourceChange,
  savedVersion,
  dryRunVersion,
  className,
}: DevPredictionPreviewToggleProps) {
  return (
    <div
      className={cn(
        "bg-muted/40 flex flex-wrap items-center gap-2 rounded-md border px-3 py-2",
        className,
      )}
      role="group"
      aria-label="予測表示ソース"
    >
      <span className="text-muted-foreground text-xs font-medium">
        表示データ:
      </span>
      <Button
        type="button"
        size="sm"
        variant={source === "production" ? "default" : "outline"}
        onClick={() => onSourceChange("production")}
      >
        本番（保存済み）
      </Button>
      <Button
        type="button"
        size="sm"
        variant={source === "dry_run" ? "default" : "outline"}
        onClick={() => onSourceChange("dry_run")}
      >
        dry-run（試算・未保存）
      </Button>
      <span className="text-muted-foreground text-xs">
        {source === "production"
          ? (savedVersion ?? "保存済み予測なし")
          : (dryRunVersion ?? "—")}
      </span>
    </div>
  );
}
