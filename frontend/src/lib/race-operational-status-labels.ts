import type { RaceOperationalStatusItem } from "@/lib/types";

export interface RaceOperationalStatusDisplay {
  symbol: string;
  label: string;
  tone: "muted" | "info" | "success" | "warning" | "danger";
}

export function resolveRaceOperationalStatusDisplay(
  status: RaceOperationalStatusItem | undefined,
): RaceOperationalStatusDisplay | null {
  if (!status) {
    return null;
  }
  if (status.evaluation_outcome === "hit") {
    return { symbol: "◎", label: "的中", tone: "success" };
  }
  if (status.evaluation_outcome === "miss") {
    return { symbol: "×", label: "外れ", tone: "danger" };
  }
  if (status.purchase_status === "committed") {
    return { symbol: "購", label: "購入確定", tone: "info" };
  }
  if (status.purchase_status === "pending") {
    return { symbol: "待", label: "購入待ち", tone: "warning" };
  }
  if (status.purchase_status === "passed") {
    return { symbol: "見", label: "見送り確定", tone: "muted" };
  }
  if (status.has_prediction) {
    if (status.adopted_prediction_version) {
      return { symbol: "予", label: "予測済み（採用あり）", tone: "info" };
    }
    return { symbol: "予", label: "予測済み", tone: "muted" };
  }
  return null;
}

export function formatRaceOperationalStatusTooltip(
  status: RaceOperationalStatusItem,
  display: RaceOperationalStatusDisplay,
): string {
  const parts = [display.label];
  if (status.snapshot_count > 0) {
    parts.push(`予測 ${status.snapshot_count} 件`);
  }
  if (status.adopted_prediction_version) {
    parts.push("採用版あり");
  }
  if (status.purchase_status === "pending") {
    parts.push("購入判断待ち");
  }
  return parts.join(" · ");
}
