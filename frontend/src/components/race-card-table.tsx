"use client";

import { useMemo, useState } from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";
import type { RaceEntry } from "@/lib/types";

const bracketColors: Record<number, string> = {
  1: "bg-white text-black border border-gray-300",
  2: "bg-black text-white",
  3: "bg-red-500 text-white",
  4: "bg-blue-500 text-white",
  5: "bg-yellow-400 text-black",
  6: "bg-green-500 text-white",
  7: "bg-orange-500 text-white",
  8: "bg-pink-400 text-white",
};

function normalizeJockeyName(value: string): string {
  return value.replace(/\u3000/g, "").normalize("NFKC");
}

type SortKey = "horse_number" | "odds" | "body_weight";
type SortDirection = "asc" | "desc";

interface RaceCardTableProps {
  entries: RaceEntry[];
}

export function RaceCardTable({ entries }: RaceCardTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>("horse_number");
  const [sortDirection, setSortDirection] = useState<SortDirection>("asc");

  const sortedEntries = useMemo(() => {
    const rows = entries.slice();
    rows.sort((a, b) => {
      let lhs: number;
      let rhs: number;

      if (sortKey === "odds") {
        lhs = a.odds ?? Number.POSITIVE_INFINITY;
        rhs = b.odds ?? Number.POSITIVE_INFINITY;
      } else if (sortKey === "body_weight") {
        lhs = a.body_weight ?? Number.POSITIVE_INFINITY;
        rhs = b.body_weight ?? Number.POSITIVE_INFINITY;
      } else {
        lhs = a.horse_number;
        rhs = b.horse_number;
      }

      if (lhs < rhs) {
        return sortDirection === "asc" ? -1 : 1;
      }
      if (lhs > rhs) {
        return sortDirection === "asc" ? 1 : -1;
      }
      return 0;
    });
    return rows;
  }, [entries, sortDirection, sortKey]);

  const toggleSort = (nextKey: SortKey): void => {
    if (sortKey === nextKey) {
      setSortDirection((prev) => (prev === "asc" ? "desc" : "asc"));
      return;
    }
    setSortKey(nextKey);
    setSortDirection("asc");
  };

  const sortIndicator = (key: SortKey): string => {
    if (sortKey !== key) {
      return "";
    }
    return sortDirection === "asc" ? "▲" : "▼";
  };

  return (
    <div className="rounded-lg border">
      <Table>
        <TableHeader>
          <TableRow className="bg-muted/40">
            <TableHead className="w-14 p-0 text-center">
              <button
                type="button"
                className="w-full px-2 py-2 text-center text-xs font-medium"
                onClick={() => toggleSort("horse_number")}
              >
                馬番 {sortIndicator("horse_number")}
              </button>
            </TableHead>
            <TableHead className="text-xs font-medium">馬名</TableHead>
            <TableHead className="w-24 p-0 text-right">
              <button
                type="button"
                className="w-full px-2 py-2 text-right text-xs font-medium"
                onClick={() => toggleSort("odds")}
              >
                <span className="inline-block leading-tight">
                  オッズ
                  <br />
                  {sortIndicator("odds")}
                </span>
              </button>
            </TableHead>
            <TableHead className="w-24 p-0 text-right">
              <button
                type="button"
                className="w-full px-2 py-2 text-right text-xs font-medium"
                onClick={() => toggleSort("body_weight")}
              >
                <span className="inline-block leading-tight">
                  馬体重
                  <br />
                  (増減) {sortIndicator("body_weight")}
                </span>
              </button>
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {sortedEntries.length ? (
            sortedEntries.map((entry) => (
              <TableRow
                key={`${entry.horse_number}-${entry.horse_name}`}
                className="h-16"
              >
                <TableCell className="px-0">
                  <div className="flex items-stretch">
                    <div
                      className={cn(
                        "w-2",
                        bracketColors[entry.bracket_number] ?? "bg-gray-300",
                      )}
                    />
                    <div className="flex flex-1 items-center justify-center text-base font-semibold">
                      {entry.horse_number}
                    </div>
                  </div>
                </TableCell>
                <TableCell>
                  <div className="space-y-0.5">
                    <p className="text-sm leading-tight font-semibold text-blue-900">
                      {entry.horse_name}
                    </p>
                    <p className="text-muted-foreground text-xs">
                      {entry.sex}
                      {entry.age} {normalizeJockeyName(entry.jockey_name)}{" "}
                      {entry.impost_weight.toFixed(1)}
                    </p>
                  </div>
                </TableCell>
                <TableCell className="text-right">
                  {entry.odds == null ? (
                    <span className="text-muted-foreground text-sm">--</span>
                  ) : (
                    <div className="space-y-0.5">
                      <p className="font-mono text-sm leading-tight font-semibold">
                        {entry.odds.toFixed(1)}
                      </p>
                      <p className="text-muted-foreground text-xs">
                        {entry.popularity ?? "--"}人気
                      </p>
                    </div>
                  )}
                </TableCell>
                <TableCell className="text-right">
                  {entry.body_weight == null ? (
                    <span className="text-muted-foreground text-sm">--</span>
                  ) : (
                    <div className="space-y-0.5">
                      <p className="text-sm leading-tight font-semibold">
                        {entry.body_weight}
                      </p>
                      <p className="text-muted-foreground text-xs">
                        ({entry.weight_diff})
                      </p>
                    </div>
                  )}
                </TableCell>
              </TableRow>
            ))
          ) : (
            <TableRow>
              <TableCell colSpan={4} className="h-24 text-center">
                出馬データがありません
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </div>
  );
}
