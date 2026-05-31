"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { fetchWeeklyNoBetDrilldown } from "@/lib/dev-api-client";
import type { WeeklyNoBetRaceItem } from "@/lib/dev-inspection-types";

interface DevWeeklyNoBetDrilldownProps {
  weekLabel: string | null;
}

export function DevWeeklyNoBetDrilldown({
  weekLabel,
}: DevWeeklyNoBetDrilldownProps) {
  const [items, setItems] = useState<WeeklyNoBetRaceItem[]>([]);
  const [path, setPath] = useState<string | null>(null);

  useEffect(() => {
    if (!weekLabel) {
      return;
    }
    let cancelled = false;
    void fetchWeeklyNoBetDrilldown(weekLabel)
      .then((res) => {
        if (!cancelled) {
          setItems(res.items);
          setPath(res.race_decision_path ?? null);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setItems([]);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [weekLabel]);

  if (!weekLabel) {
    return null;
  }

  return (
    <Card variant="edge" className="border-neutral-300">
      <CardHeader>
        <CardTitle className="text-base">週次 NO_BET ドリルダウン</CardTitle>
        <CardDescription>
          {weekLabel} / {items.length} レース
          {path ? ` (${path})` : ""}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {items.length === 0 ? (
          <p className="text-muted-foreground text-sm">
            NO_BET レースが無いか race_decision.csv が未配置
          </p>
        ) : (
          <ul className="max-h-64 space-y-1 overflow-y-auto text-xs">
            {items.slice(0, 50).map((item) => (
              <li
                key={item.race_id}
                className="flex flex-wrap gap-2 border-b py-1"
              >
                <Link
                  href={`/dev/pro/race/${item.race_id}?date=${item.race_date.slice(0, 10)}`}
                  className="text-vg-pro-primary font-mono underline"
                >
                  {item.race_id}
                </Link>
                <span className="text-muted-foreground">
                  {item.no_bet_reason}
                </span>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
