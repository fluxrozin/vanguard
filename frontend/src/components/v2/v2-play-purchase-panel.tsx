"use client";

import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { commitPlayPurchase, passPlayRace } from "@/lib/api-client";
import { formatYen, getErrorMessage } from "@/lib/format-utils";
import type { LatestPredictionResponse } from "@/lib/types";

interface V2PlayPurchasePanelProps {
  playSessionId: string;
  prediction: LatestPredictionResponse;
  onResolved: () => void;
}

export function V2PlayPurchasePanel({
  playSessionId,
  prediction,
  onResolved,
}: V2PlayPurchasePanelProps) {
  const [submitting, setSubmitting] = useState<"purchase" | "pass" | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);

  const totalStake = prediction.tickets.reduce(
    (sum, ticket) => sum + ticket.recommended_bet_unit,
    0,
  );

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
    <Card className="border-primary/30">
      <CardHeader className="pb-3">
        <CardTitle className="text-base">購入判断（PLAY）</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <p className="text-muted-foreground text-xs">
          予測は分析のみである。残額の控除は購入確定時のみ行う。
        </p>
        <p>
          推奨合計:{" "}
          <span className="font-semibold tabular-nums">
            {formatYen(totalStake)}
          </span>
        </p>
        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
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
      </CardContent>
    </Card>
  );
}
