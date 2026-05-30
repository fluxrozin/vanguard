import {
  raceNumberBadgeOperationalClassName,
  resolveRaceNumberBadgeOperationalState,
} from "@/lib/race-number-badge";
import { cn } from "@/lib/utils";

export type RaceNumberBadgeVessel = "pro" | "play";
export type RaceNumberBadgeSize = "sm" | "md" | "lg";
export type RaceNumberBadgeColorMode = "vessel" | "operational";

interface RaceNumberBadgeProps {
  /** PRO=ネイビー / PLAY=コーラル。`colorMode='operational'` 時は未使用 */
  vessel?: RaceNumberBadgeVessel;
  /** バッジ寸法。リスト行=md, レースヘッダ大型=lg, テーブル内小=sm */
  size?: RaceNumberBadgeSize;
  /** 表示ラベル。数値時は内部で "{n}R" として描画する */
  label: string | number;
  /** スクリーンリーダー向けラベル。省略時は "第N R" 等を自動生成する */
  ariaLabel?: string;
  className?: string;
  /**
   * operational: 従来 UI 同型の 3 色（次走 / 結果確定 / 未確定）。
   * vessel: PRO/PLAY モード色。
   */
  colorMode?: RaceNumberBadgeColorMode;
  /** colorMode='operational' 時: 当日の次走レースか */
  isNextRace?: boolean;
  /** colorMode='operational' 時: 一覧 API の data_division */
  dataDivision?: string | null;
  /** colorMode='operational' 時: API の result_confirmed */
  resultConfirmed?: boolean | null;
}

const SIZE_CLASS: Record<RaceNumberBadgeSize, string> = {
  sm: "h-6 w-8 px-1 text-xs",
  md: "h-9 w-11 px-1.5 text-sm",
  lg: "h-14 w-16 px-2 text-2xl",
};

const VESSEL_CLASS: Record<RaceNumberBadgeVessel, string> = {
  pro: "bg-vg-pro-primary text-vg-pro-on-primary border-transparent",
  play: "bg-vg-play-primary text-vg-play-on-primary border-transparent",
};

function formatLabel(label: string | number): string {
  if (typeof label === "number") {
    return `${label}R`;
  }
  return label;
}

function buildDefaultAriaLabel(
  label: string | number,
  colorMode: RaceNumberBadgeColorMode,
  isNextRace: boolean,
  dataDivision: string | null | undefined,
  resultConfirmed?: boolean | null,
): string {
  const base = (() => {
    if (typeof label === "number") {
      return `第${label} R`;
    }
    const trimmed = label.trim();
    const match = /^(\d+)\s*R$/i.exec(trimmed);
    if (match) {
      return `第${match[1]} R`;
    }
    return trimmed || "レース番号";
  })();

  if (colorMode !== "operational") {
    return base;
  }

  const state = resolveRaceNumberBadgeOperationalState(
    isNextRace,
    dataDivision,
    resultConfirmed,
  );
  const suffix =
    state === "next"
      ? "次走"
      : state === "confirmed"
        ? "結果確定"
        : state === "pending"
          ? "未確定"
          : null;
  return suffix ? `${base}（${suffix}）` : base;
}

/**
 * R バッジ。レース一覧は operational 3 色、モード強調が必要な箇所は vessel 色。
 */
export function RaceNumberBadge({
  vessel = "pro",
  size = "md",
  label,
  ariaLabel,
  className,
  colorMode = "vessel",
  isNextRace = false,
  dataDivision,
  resultConfirmed,
}: RaceNumberBadgeProps) {
  const display = formatLabel(label);
  const a11yLabel =
    ariaLabel ??
    buildDefaultAriaLabel(
      label,
      colorMode,
      isNextRace,
      dataDivision,
      resultConfirmed,
    );

  const colorClass =
    colorMode === "operational"
      ? cn(
          "border",
          raceNumberBadgeOperationalClassName(
            isNextRace,
            dataDivision,
            resultConfirmed,
          ),
        )
      : VESSEL_CLASS[vessel];

  return (
    <span
      role="img"
      aria-label={a11yLabel}
      className={cn(
        "inline-flex shrink-0 items-center justify-center rounded-md font-semibold tabular-nums",
        SIZE_CLASS[size],
        colorClass,
        className,
      )}
    >
      {display}
    </span>
  );
}
