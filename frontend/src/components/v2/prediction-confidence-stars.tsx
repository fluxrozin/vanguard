"use client";

import { Star } from "lucide-react";

import { cn } from "@/lib/utils";

interface PredictionConfidenceStarsProps {
  score: number;
  stars: number;
  /** コンパクト表示（監査バー向け） */
  compact?: boolean;
}

/** 分析信頼度（勝負度 `bet_recommendation_*` とは別軸） */
export function PredictionConfidenceStars({
  score,
  stars,
  compact = false,
}: PredictionConfidenceStarsProps) {
  const filled = Math.max(0, Math.min(5, Math.round(stars)));
  const displayScore = Math.max(0, Math.min(100, Math.round(score)));
  const label = `分析信頼度 ${displayScore} 点満点中、星 ${filled} / 5（ML成功・勝率差・特徴量品質から算出）`;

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
        分析信頼度
      </span>
      <div className="flex items-center gap-0.5">
        {Array.from({ length: 5 }, (_, i) => (
          <Star
            key={i}
            className={cn(
              "shrink-0",
              compact ? "h-3.5 w-3.5" : "h-4 w-4",
              i < filled
                ? "fill-sky-400 text-sky-500"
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
