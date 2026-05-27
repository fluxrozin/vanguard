"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { V2DoctrineAlignmentPanel } from "@/components/v2/v2-doctrine-alignment-panel";
import { V2AutoHaltCard } from "@/components/v2/v2-auto-halt-card";
import { V2HitRateContextCard } from "@/components/v2/v2-hit-rate-context-card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchWeeklyLatest } from "@/lib/api-client";
import { parseDoctrineAlignmentFromLatest } from "@/lib/v2-doctrine-alignment";
import {
  parseAutoHaltFromLatest,
  parseHitRateContextFromLatest,
} from "@/lib/v2-monitoring";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";

export default function ProDoctrineAlignmentPage() {
  const router = useRouter();
  const [latest, setLatest] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    syncProSessionForRoute(router);
  }, [router]);

  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    void fetchWeeklyLatest()
      .then((data) => {
        setLatest(data);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "読み込みに失敗した");
        setLatest(null);
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    let canceled = false;
    void fetchWeeklyLatest()
      .then((data) => {
        if (canceled) {
          return;
        }
        setLatest(data);
      })
      .catch((err) => {
        if (canceled) {
          return;
        }
        setError(err instanceof Error ? err.message : "読み込みに失敗した");
      })
      .finally(() => {
        if (!canceled) {
          setLoading(false);
        }
      });
    return () => {
      canceled = true;
    };
  }, []);

  const doctrine = parseDoctrineAlignmentFromLatest(latest);
  const autoHalt = parseAutoHaltFromLatest(latest);
  const hitRateContext = parseHitRateContextFromLatest(latest);

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-vg-pro-primary text-2xl font-semibold tracking-tight">
            Doctrine Alignment
          </h1>
          <p className="text-muted-foreground mt-1 text-sm">
            週次 JSON の doctrine_alignment ブロックを可視化する（P13
            専用画面）。
          </p>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={reload}>
          再読込
        </Button>
      </div>

      {loading ? (
        <div className="space-y-4">
          <Skeleton className="h-40 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      ) : null}

      {error ? (
        <p className="text-destructive text-sm" role="alert">
          {error}
        </p>
      ) : null}

      {!loading && !error ? (
        <>
          <div className="grid gap-4 md:grid-cols-2">
            <V2AutoHaltCard snapshot={autoHalt} />
            <V2HitRateContextCard snapshot={hitRateContext} />
          </div>
          <V2DoctrineAlignmentPanel snapshot={doctrine} latest={latest} />
        </>
      ) : null}
    </div>
  );
}
