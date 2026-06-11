"use client";

import { Badge } from "@/components/ui/badge";
import {
  CIRCUIT_BREAKER_COPY,
  CIRCUIT_BREAKER_SEVERITY_CLASS,
} from "@/constants/circuit-breaker-labels";
import type { BreakerStateResponse } from "@/lib/v2-circuit-breaker-state";
import { cn } from "@/lib/utils";

interface V2BreakerStateBannerProps {
  snapshot: BreakerStateResponse;
  className?: string;
}

export function V2BreakerStateBanner({
  snapshot,
  className,
}: V2BreakerStateBannerProps) {
  const severityClass =
    CIRCUIT_BREAKER_SEVERITY_CLASS[snapshot.severity] ??
    CIRCUIT_BREAKER_SEVERITY_CLASS.info;

  return (
    <section
      className={cn("rounded-lg border px-4 py-3", severityClass, className)}
      aria-label="サーキットブレーカー運用状態"
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm font-medium">
          {CIRCUIT_BREAKER_COPY.bannerTitle}
        </span>
        <Badge variant="outline">{snapshot.state_label_ja}</Badge>
        <Badge variant="secondary">{CIRCUIT_BREAKER_COPY.monitorOnly}</Badge>
        <Badge variant="secondary">{CIRCUIT_BREAKER_COPY.autoSwitchOff}</Badge>
        {snapshot.manual_override_status?.active ? (
          <Badge variant="outline">
            {CIRCUIT_BREAKER_COPY.manualOverride}中
          </Badge>
        ) : null}
      </div>
      <p className="text-muted-foreground mt-2 text-sm">
        {snapshot.reason_summary}
      </p>
      <p className="text-muted-foreground mt-1 text-xs">
        {CIRCUIT_BREAKER_COPY.effectivePresetNote}
        {snapshot.original_requested_preset
          ? `（選択: ${snapshot.original_requested_preset}）`
          : null}
      </p>
    </section>
  );
}
