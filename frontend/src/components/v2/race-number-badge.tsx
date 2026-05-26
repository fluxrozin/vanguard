import { cn } from "@/lib/utils";

export type RaceNumberBadgeVessel = "pro" | "play";
export type RaceNumberBadgeSize = "sm" | "md" | "lg";

interface RaceNumberBadgeProps {
  /** PRO=ネイビー白文字 / PLAY=コーラル黒文字 (§3.1.1 / §3.1.1a) */
  vessel?: RaceNumberBadgeVessel;
  /** バッジ寸法。リスト行=md, レースヘッダ大型=lg, テーブル内小=sm */
  size?: RaceNumberBadgeSize;
  /** 表示ラベル。数値時は内部で "{n}R" として描画する */
  label: string | number;
  /** スクリーンリーダー向けラベル。省略時は "第N R" 等を自動生成する */
  ariaLabel?: string;
  className?: string;
}

const SIZE_CLASS: Record<RaceNumberBadgeSize, string> = {
  sm: "h-6 min-w-6 px-1.5 text-xs",
  md: "h-9 min-w-9 px-2 text-sm",
  lg: "h-14 min-w-14 px-3 text-2xl",
};

const VESSEL_CLASS: Record<RaceNumberBadgeVessel, string> = {
  pro: "bg-vg-pro-primary text-vg-pro-on-primary",
  play: "bg-vg-play-primary text-vg-play-on-primary",
};

function formatLabel(label: string | number): string {
  if (typeof label === "number") {
    return `${label}R`;
  }
  return label;
}

function buildDefaultAriaLabel(label: string | number): string {
  if (typeof label === "number") {
    return `第${label} R`;
  }
  const trimmed = label.trim();
  const match = /^(\d+)\s*R$/i.exec(trimmed);
  if (match) {
    return `第${match[1]} R`;
  }
  return trimmed || "レース番号";
}

/**
 * R バッジ (Stage 3b §5.1 P0)。レース一覧/レースヘッダ/テーブル内の小バッジで共通利用する。
 * モード視覚差を担保するため `vessel` で配色を切り替える。
 */
export function RaceNumberBadge({
  vessel = "pro",
  size = "md",
  label,
  ariaLabel,
  className,
}: RaceNumberBadgeProps) {
  const display = formatLabel(label);
  const a11yLabel = ariaLabel ?? buildDefaultAriaLabel(label);

  return (
    <span
      role="img"
      aria-label={a11yLabel}
      className={cn(
        "inline-flex shrink-0 items-center justify-center rounded-md font-semibold tabular-nums",
        SIZE_CLASS[size],
        VESSEL_CLASS[vessel],
        className,
      )}
    >
      {display}
    </span>
  );
}
