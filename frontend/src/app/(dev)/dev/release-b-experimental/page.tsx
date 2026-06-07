"use client";

import { useCallback, useState } from "react";

import { ReleaseBExperimentalBanner } from "@/components/release-b/ReleaseBExperimentalBanner";
import { Button } from "@/components/ui/button";
import { isReleaseBExperimentalEnabled } from "@/constants/release-b-experimental-labels";
import {
  activateReleaseBLiveMicro,
  fetchReleaseBStatus,
  setReleaseBRollback,
  type ReleaseBStatus,
} from "@/lib/release-b-api";

export default function ReleaseBExperimentalPage() {
  const [status, setStatus] = useState<ReleaseBStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const enabled = isReleaseBExperimentalEnabled();

  const load = useCallback(async () => {
    try {
      setError(null);
      const data = await fetchReleaseBStatus();
      setStatus(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "status load failed");
    }
  }, []);

  if (!enabled) {
    return (
      <div className="space-y-4 px-4 md:px-0">
        <ReleaseBExperimentalBanner />
        <p className="text-muted-foreground text-sm">
          Release B experimental API は無効です (
          NEXT_PUBLIC_RELEASE_B_EXPERIMENTAL_ENABLED=1 が必要)。
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6 px-4 md:px-0">
      <ReleaseBExperimentalBanner />
      <Button type="button" variant="secondary" onClick={() => void load()}>
        ガード状態を読み込む
      </Button>
      {error ? <p className="text-destructive text-sm">{error}</p> : null}
      {status ? (
        <div className="space-y-3 text-sm">
          <p>
            <span className="font-medium">candidate:</span>{" "}
            {status.candidate_id}
          </p>
          <p>
            <span className="font-medium">policy:</span> {status.policy_id}
          </p>
          <p>
            <span className="font-medium">mode:</span>{" "}
            {status.activation_mode ?? "inactive"} · manual log{" "}
            {status.manual_purchase_logging ? "ON" : "OFF"}
          </p>
          <p>
            <span className="font-medium">equity:</span> {status.equity_jpy} 円
          </p>
          <p>
            <span className="font-medium">drawdown:</span>{" "}
            {(status.drawdown_ratio * 100).toFixed(2)}%
          </p>
          <p>
            <span className="font-medium">rollback:</span>{" "}
            {status.rollback_active ? "ON" : "OFF"}
          </p>
          <Button
            type="button"
            variant="outline"
            onClick={() =>
              void setReleaseBRollback(!status.rollback_active).then(load)
            }
          >
            rollback を {status.rollback_active ? "解除" : "有効化"}
          </Button>
          {status.activation_mode !== "live_micro" ? (
            <Button
              type="button"
              variant="default"
              onClick={() => void activateReleaseBLiveMicro().then(load)}
            >
              live micro 実験を有効化
            </Button>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
