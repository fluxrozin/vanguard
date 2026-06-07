import { fetchJson } from "@/lib/api-client";

export type ReleaseBStatus = {
  enabled: boolean;
  release_scope: string;
  candidate_id: string;
  policy_id: string;
  activation_mode: string | null;
  admin_only_experimental_runtime: string;
  manual_purchase_logging: boolean;
  production_activation: boolean;
  rollback_active: boolean;
  halted_reason: string | null;
  equity_jpy: number;
  drawdown_ratio: number;
  consecutive_loss_races: number;
  ui_labels: {
    title: string;
    subtitle: string;
    disclaimer: string;
    budget_note: string;
    signal_labels_allowed: string[];
    signal_labels_forbidden: string[];
  };
};

export function fetchReleaseBStatus(): Promise<ReleaseBStatus> {
  return fetchJson<ReleaseBStatus>("/release-b/experimental/status");
}

export function activateReleaseBLiveMicro(): Promise<{
  active: boolean;
  activation_mode: string;
  manual_purchase_logging: boolean;
  real_betting: boolean;
}> {
  return fetchJson("/release-b/experimental/activate-live-micro", {
    method: "POST",
  });
}

export function setReleaseBRollback(active: boolean): Promise<{
  rollback_active: boolean;
  halted_reason: string | null;
}> {
  return fetchJson("/release-b/experimental/rollback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ active }),
  });
}
