"use client";

import { Star } from "lucide-react";

import { cn } from "@/lib/utils";

interface BetStrengthStarsProps {
  score: number;
  stars: number;
  /** コンパクト表示（監査バー向け） */
  compact?: boolean;
}

/** 勝負度（`bet_recommendation_*` — 分析信頼度とは別軸） */
export function BetStrengthStars({
  score,
  stars,
  compact = false,
}: BetStrengthStarsProps) {
  const filled = Math.max(0, Math.min(5, Math.round(stars)));
  const displayScore = Math.max(0, Math.min(100, Math.round(score)));
  const label = `勝負度 ${displayScore} 点満点中、星 ${filled} / 5（期待利益・MLまたはオッズ由来の勝率で着順シミュレーションした的中確率とばらつきから算出）`;

  return (
    <div
      className={cn("flex flex-wrap items-center gap-2", compact && "gap-1.5")}
      role="img"
      aria-label={label}
    >
      <span
        className={cn(
          "text-muted-foreground font-medium whitespace-nowrap",
          compact ? "text-[11px]" : "text-xs",
        )}
      >
        勝負度
      </span>
      <div className="flex items-center gap-0.5">
        {Array.from({ length: 5 }, (_, i) => (
          <Star
            key={i}
            className={cn(
              "shrink-0",
              compact ? "h-3.5 w-3.5" : "h-4 w-4",
              i < filled
                ? "fill-amber-400 text-amber-500"
                : "text-muted-foreground/35",
            )}
            aria-hidden
          />
        ))}
      </div>
      {!compact && displayScore > 0 ? (
        <span className="text-foreground text-sm font-bold tabular-nums">
          ({displayScore}/100)
        </span>
      ) : null}
    </div>
  );
}
