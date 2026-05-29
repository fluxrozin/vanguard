import type { RaceOperationalStatusItem } from "@/lib/types";

export type RaceOperationalStatusTone =
  | "muted"
  | "info"
  | "success"
  | "warning"
  | "danger";

export interface RaceOperationalStatusDisplay {
  symbol: string;
  label: string;
  tone: RaceOperationalStatusTone;
}

export interface RaceOperationalStatusHelpItem {
  symbol: string;
  label: string;
  description: string;
  tone: RaceOperationalStatusTone;
}

export const raceOperationalStatusToneClassName: Record<
  RaceOperationalStatusTone,
  string
> = {
  muted: "text-muted-foreground",
  info: "text-blue-700 dark:text-blue-300",
  success: "text-emerald-700 dark:text-emerald-300",
  warning: "text-amber-700 dark:text-amber-300",
  danger: "text-red-700 dark:text-red-300",
};

export const RACE_OPERATIONAL_STATUS_HELP_BY_MODE: Record<
  "pro" | "play",
  RaceOperationalStatusHelpItem[]
> = {
  pro: [
    {
      symbol: "◎",
      label: "的中",
      description: "採用版の予測が的中と評価された",
      tone: "success",
    },
    {
      symbol: "×",
      label: "外れ",
      description: "採用版の予測が外れと評価された",
      tone: "danger",
    },
    {
      symbol: "予",
      label: "予測済み",
      description: "予測を実行済み（採用版なし）",
      tone: "muted",
    },
    {
      symbol: "予",
      label: "予測済み（採用あり）",
      description: "予測を実行済みで採用版を選定済み",
      tone: "info",
    },
    {
      symbol: "—",
      label: "記号なし",
      description: "予測・評価のいずれもない",
      tone: "muted",
    },
  ],
  play: [
    {
      symbol: "◎",
      label: "的中",
      description: "購入確定版の予測が的中と評価された",
      tone: "success",
    },
    {
      symbol: "×",
      label: "外れ",
      description: "購入確定版の予測が外れと評価された",
      tone: "danger",
    },
    {
      symbol: "購",
      label: "購入確定",
      description: "馬券購入を確定した",
      tone: "info",
    },
    {
      symbol: "待",
      label: "購入待ち",
      description: "購入判断が未確定",
      tone: "warning",
    },
    {
      symbol: "見",
      label: "見送り確定",
      description: "見送りを確定した",
      tone: "muted",
    },
    {
      symbol: "予",
      label: "予測済み",
      description: "予測を実行済み（購入判断前）",
      tone: "muted",
    },
    {
      symbol: "—",
      label: "記号なし",
      description: "予測・購入・評価のいずれもない",
      tone: "muted",
    },
  ],
};

export function getRaceOperationalStatusHelpItems(
  sessionMode: "pro" | "play",
): RaceOperationalStatusHelpItem[] {
  return RACE_OPERATIONAL_STATUS_HELP_BY_MODE[sessionMode];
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
