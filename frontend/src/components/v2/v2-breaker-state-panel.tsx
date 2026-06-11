"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { CIRCUIT_BREAKER_COPY } from "@/constants/circuit-breaker-labels";
import {
  formatChecklistLine,
  formatGaugeLine,
  formatJpy,
  type BreakerStateResponse,
} from "@/lib/v2-circuit-breaker-state";

interface V2BreakerStatePanelProps {
  snapshot: BreakerStateResponse;
}

export function V2BreakerStatePanel({ snapshot }: V2BreakerStatePanelProps) {
  const shadow = snapshot.shadow_comparison_summary;

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card variant="edge">
        <CardHeader>
          <CardTitle className="text-base">
            {CIRCUIT_BREAKER_COPY.watchGauges}
          </CardTitle>
          <CardDescription>発火線までの距離（淡々表示）</CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="space-y-2 text-sm">
            {snapshot.trigger_distance_gauges.map((gauge) => (
              <li key={gauge.trigger_id} className="text-muted-foreground">
                {formatGaugeLine(gauge)}
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>

      <Card variant="edge">
        <CardHeader>
          <CardTitle className="text-base">
            {CIRCUIT_BREAKER_COPY.recoveryChecklist}
          </CardTitle>
          <CardDescription>measured_on 付き復帰条件</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          {snapshot.recovery_checklist.map((item) => (
            <p key={item.id} className="text-muted-foreground">
              {formatChecklistLine(item)}
              <span className="text-xs"> · {item.measured_on}</span>
            </p>
          ))}
          <p className="text-muted-foreground border-t pt-2 text-xs">
            {CIRCUIT_BREAKER_COPY.ddRecoveryV3Todo}
          </p>
        </CardContent>
      </Card>

      <Card variant="edge" className="md:col-span-2">
        <CardHeader>
          <CardTitle className="text-base">
            {CIRCUIT_BREAKER_COPY.shadowComparison}
          </CardTitle>
        </CardHeader>
        <CardContent className="grid gap-1 text-sm">
          <p>実運用: {formatJpy(shadow.actual_jpy)}</p>
          <p>標準継続: {formatJpy(shadow.standard_continue_jpy)}</p>
          <p>差分: {formatJpy(shadow.delta_vs_standard_jpy)}</p>
          {shadow.candidates?.map((candidate) => (
            <p key={candidate.policy_key} className="text-muted-foreground">
              {candidate.policy_key}:{" "}
              {candidate.available
                ? formatJpy(candidate.profit_jpy)
                : `未計算（${candidate.reason ?? "利用不可"}）`}
            </p>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
