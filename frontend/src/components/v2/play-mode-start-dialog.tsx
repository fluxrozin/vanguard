"use client";

import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { startPlaySession } from "@/lib/api-client";
import { declarePlaySession } from "@/lib/v2-session";
import { V2_PLAY_HOME_PATH } from "@/lib/v2-route-guards";
import { cn } from "@/lib/utils";

type PlayModeStartDialogProps = {
  triggerLabel?: string;
  triggerVariant?: "default" | "outline" | "secondary" | "ghost";
  triggerSize?: "default" | "sm" | "lg";
  triggerClassName?: string;
};

/** 本格画面から遊びモードを開始する（予算入力 + 確認）。 */
export function PlayModeStartDialog({
  triggerLabel = "遊びモードで試す",
  triggerVariant = "outline",
  triggerSize = "sm",
  triggerClassName,
}: PlayModeStartDialogProps) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [playBudget, setPlayBudget] = useState("5000");
  const [playLoading, setPlayLoading] = useState(false);
  const [playError, setPlayError] = useState<string | null>(null);

  const handleOpenChange = useCallback((next: boolean) => {
    setOpen(next);
    if (!next) {
      setPlayError(null);
    }
  }, []);

  const handleStart = useCallback(() => {
    const budget = Number.parseInt(playBudget, 10);
    if (!Number.isFinite(budget) || budget < 100) {
      setPlayError("100 円以上の整数で入力してください");
      return;
    }
    setPlayLoading(true);
    setPlayError(null);
    void startPlaySession({ initial_budget_jpy: budget })
      .then((record) => {
        declarePlaySession(record.session_id);
        setOpen(false);
        router.push(V2_PLAY_HOME_PATH);
      })
      .catch(() => {
        setPlayError("開始に失敗しました。時間をおいて再度お試しください");
      })
      .finally(() => {
        setPlayLoading(false);
      });
  }, [playBudget, router]);

  return (
    <AlertDialog open={open} onOpenChange={handleOpenChange}>
      <AlertDialogTrigger asChild>
        <Button
          variant={triggerVariant}
          size={triggerSize}
          className={cn(triggerClassName)}
        >
          {triggerLabel}
        </Button>
      </AlertDialogTrigger>
      {/* Stage 3b §5.3: コーラル基調 + rounded-2xl + 確認文を強調 */}
      <AlertDialogContent className="border-vg-play-primary/30 rounded-2xl shadow-lg">
        <AlertDialogHeader>
          <AlertDialogTitle>遊びモードを始めますか？</AlertDialogTitle>
          <AlertDialogDescription asChild>
            <div className="space-y-3 text-sm">
              <p className="bg-vg-play-subtle-bg border-vg-play-primary/30 rounded-md border px-3 py-2 text-sm font-medium text-neutral-900">
                遊びモードの記録は本格運用の成績に含まれない。
              </p>
              <p>今日使う予算だけを入力する。</p>
              <label className="block">
                <span className="text-muted-foreground mb-1 block">
                  今日の予算（円）
                </span>
                <input
                  type="number"
                  min={100}
                  step={100}
                  value={playBudget}
                  onChange={(e) => setPlayBudget(e.target.value)}
                  className="border-input bg-background font-numeric w-full rounded-md border px-3 py-2 tabular-nums"
                />
              </label>
              {playError && (
                <p className="text-destructive text-sm">{playError}</p>
              )}
            </div>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={playLoading}>
            キャンセル
          </AlertDialogCancel>
          <Button variant="play" disabled={playLoading} onClick={handleStart}>
            {playLoading ? "開始中…" : "遊びモードを始める"}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
