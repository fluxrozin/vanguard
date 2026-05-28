"use client";

import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";
import { commitPlayPurchase, passPlayRace } from "@/lib/api-client";
import { formatYen, getErrorMessage } from "@/lib/format-utils";
import type { LatestPredictionResponse } from "@/lib/types";

interface V2PlayPurchaseActionsProps {
  playSessionId: string;
  prediction: LatestPredictionResponse;
  remainingJpy?: number | null;
  onResolved: () => void;
}

/** PLAY 購入確定 / 見送り確定ボタン（予測結果カード内に埋め込む） */
export function V2PlayPurchaseActions({
  playSessionId,
  prediction,
  remainingJpy = null,
  onResolved,
}: V2PlayPurchaseActionsProps) {
  const [submitting, setSubmitting] = useState<"purchase" | "pass" | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);

  const totalStake = prediction.tickets.reduce(
    (sum, ticket) => sum + ticket.recommended_bet_unit,
    0,
  );
  const raceBudgetCap = prediction.strategy_summary.budget_per_race;
  const isAllIn = prediction.play_race_stance === "all_in";

  const handlePurchase = useCallback(async () => {
    setSubmitting("purchase");
    setError(null);
    try {
      await commitPlayPurchase(playSessionId, {
        race_id: prediction.race_id,
        prediction_version: prediction.prediction_version,
      });
      onResolved();
    } catch (e) {
      setError(getErrorMessage(e, "購入確定に失敗しました"));
    } finally {
      setSubmitting(null);
    }
  }, [
    onResolved,
    playSessionId,
    prediction.prediction_version,
    prediction.race_id,
  ]);

  const handlePass = useCallback(async () => {
    setSubmitting("pass");
    setError(null);
    try {
      await passPlayRace(playSessionId, {
        race_id: prediction.race_id,
        prediction_version: prediction.prediction_version,
      });
      onResolved();
    } catch (e) {
      setError(getErrorMessage(e, "見送り確定に失敗しました"));
    } finally {
      setSubmitting(null);
    }
  }, [
    onResolved,
    playSessionId,
    prediction.prediction_version,
    prediction.race_id,
  ]);

  return (
    <div className="space-y-3 text-sm">
      <p>
        推奨合計:{" "}
        <span className="font-numeric font-semibold tabular-nums">
          {formatYen(totalStake)}
        </span>
      </p>
      {isAllIn && remainingJpy != null && (
        <p className="text-muted-foreground font-numeric text-xs tabular-nums">
          勝負モード — このレース上限 {formatYen(raceBudgetCap)} /
          確定後の残額目安 {formatYen(Math.max(0, remainingJpy - totalStake))}
        </p>
      )}
      <div className="flex w-full gap-2">
        <Button
          type="button"
          variant="play"
          className="min-w-0 flex-1"
          onClick={() => void handlePurchase()}
          disabled={submitting != null || totalStake <= 0}
        >
          {submitting === "purchase"
            ? "確定中..."
            : `推奨に従う（${formatYen(totalStake)}）`}
        </Button>
        <Button
          type="button"
          variant="outline"
          className="min-w-0 flex-1"
          onClick={() => void handlePass()}
          disabled={submitting != null}
        >
          {submitting === "pass" ? "記録中..." : "見送る（残額そのまま）"}
        </Button>
      </div>
      {error && (
        <div className="border-destructive/50 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
          {error}
        </div>
      )}
    </div>
  );
}
