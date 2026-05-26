"use client";

import { useCallback, useMemo, useState } from "react";
import {
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type SortingState,
} from "@tanstack/react-table";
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

/** 表セル内の数値欠損・未確定 (U+2015 HORIZONTAL BAR。ASCII の `--` より帳票・和文 UI で一般的) */
const CELL_NUM_MISSING = "\u2015";

/**
 * 枠番バッジ: 背景色は従来どおり。文字は各背景でコントラストと行ハイライト時の視認性を優先する。
 */
const bracketFrameCellClass: Record<number, string> = {
  1: "bg-white text-neutral-950 border border-gray-300",
  2: "bg-black text-white",
  3: "bg-red-500 text-white",
  4: "bg-blue-500 text-white",
  5: "bg-yellow-400 text-neutral-950",
  6: "bg-green-500 text-neutral-950",
  7: "bg-orange-500 text-neutral-950",
  8: "bg-pink-400 text-neutral-950",
};

function normalizeJockeyName(value: string): string {
  return value.replace(/\u3000/g, "").normalize("NFKC");
}

type SortKey =
  | "bracket_number"
  | "horse_number"
  | "odds"
  | "body_weight"
  | "finish_position";

interface RaceCardTableProps {
  entries: RaceEntry[];
}

export function RaceCardTable({ entries }: RaceCardTableProps) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: "horse_number", desc: false },
  ]);

  // 1 人気行強調 / 最低オッズ強調 (Stage 3b §5.1)
  const minOdds = useMemo<number | null>(() => {
    let v: number | null = null;
    for (const e of entries) {
      if (e.odds == null) continue;
      if (v == null || e.odds < v) v = e.odds;
    }
    return v;
  }, [entries]);

  const isTopFavorite = useCallback(
    (entry: RaceEntry): boolean => entry.popularity === 1,
    [],
  );
  const isMinOdds = useCallback(
    (entry: RaceEntry): boolean =>
      entry.odds != null && minOdds != null && entry.odds === minOdds,
    [minOdds],
  );

  const sortIndicator = useCallback(
    (key: SortKey): string => {
      const target = sorting.find((item) => item.id === key);
      if (!target) {
        return "";
      }
      return target.desc ? "▼" : "▲";
    },
    [sorting],
  );

  const columns = useMemo<ColumnDef<RaceEntry>[]>(
    () => [
      {
        accessorKey: "bracket_number",
        id: "bracket_number",
        header: () => (
          <span className="inline-block w-full px-0 py-2 text-center text-xs leading-tight font-medium">
            枠
            <br />
            {sortIndicator("bracket_number")}
          </span>
        ),
        cell: ({ row }) => {
          const entry = row.original;
          const b = entry.bracket_number;
          return (
            <div className="flex items-center justify-center">
              <span
                className={cn(
                  "inline-flex min-w-6 shrink-0 items-center justify-center rounded-md px-1 py-0.5 text-sm font-semibold tabular-nums",
                  bracketFrameCellClass[b] ?? "bg-neutral-300 text-neutral-950",
                )}
              >
                {b}
              </span>
            </div>
          );
        },
        sortingFn: "basic",
      },
      {
        accessorKey: "horse_number",
        id: "horse_number",
        header: () => (
          <span className="px-2 py-2 text-center text-xs font-medium">
            馬番 {sortIndicator("horse_number")}
          </span>
        ),
        cell: ({ row }) => {
          const entry = row.original;
          return (
            <div className="flex items-center justify-center text-base font-semibold tabular-nums">
              {entry.horse_number}
            </div>
          );
        },
        sortingFn: "basic",
      },
      {
        accessorKey: "horse_name",
        header: "馬名",
        cell: ({ row }) => {
          const entry = row.original;
          return (
            <div className="space-y-0.5">
              <p className="text-sm leading-tight font-semibold text-blue-900">
                {entry.horse_name}
              </p>
              {/* §2.4: モバイル時は性齢/騎手/斤量を改行 2 段で詰める。font-mono tabular-nums で桁揃え */}
              <p className="text-muted-foreground text-xs leading-snug">
                <span className="font-mono tabular-nums">
                  {entry.sex}
                  {entry.age}
                </span>{" "}
                {normalizeJockeyName(entry.jockey_name)}{" "}
                <span className="font-mono tabular-nums">
                  {entry.impost_weight.toFixed(1)}
                </span>
              </p>
            </div>
          );
        },
      },
      {
        id: "odds",
        accessorFn: (row) => row.odds ?? Number.POSITIVE_INFINITY,
        header: () => (
          <span className="inline-block px-2 py-2 text-right text-xs leading-tight font-medium">
            オッズ
            <br />
            {sortIndicator("odds")}
          </span>
        ),
        cell: ({ row }) => {
          const entry = row.original;
          if (entry.odds == null) {
            return (
              <span className="text-muted-foreground font-mono text-sm tabular-nums">
                {CELL_NUM_MISSING}
              </span>
            );
          }
          return (
            <div className="space-y-0.5">
              <p
                className={cn(
                  "font-mono text-sm leading-tight font-semibold tabular-nums",
                  isMinOdds(entry) && "text-rose-600",
                )}
              >
                {entry.odds.toFixed(1)}
              </p>
              <p className="text-muted-foreground font-mono text-xs tabular-nums">
                {entry.popularity ?? CELL_NUM_MISSING}人気
              </p>
            </div>
          );
        },
      },
      {
        id: "body_weight",
        accessorFn: (row) => row.body_weight ?? Number.POSITIVE_INFINITY,
        header: () => (
          <span className="inline-block px-2 py-2 text-right text-xs leading-tight font-medium">
            馬体重
            <br />
            (増減) {sortIndicator("body_weight")}
          </span>
        ),
        cell: ({ row }) => {
          const entry = row.original;
          if (entry.body_weight == null) {
            return (
              <span className="text-muted-foreground font-mono text-sm tabular-nums">
                {CELL_NUM_MISSING}
              </span>
            );
          }
          return (
            <div className="space-y-0.5">
              <p className="font-mono text-sm leading-tight font-semibold tabular-nums">
                {entry.body_weight}
              </p>
              <p className="text-muted-foreground font-mono text-xs tabular-nums">
                ({entry.weight_diff})
              </p>
            </div>
          );
        },
      },
      {
        id: "finish_position",
        accessorFn: (row) => row.finish_position ?? Number.POSITIVE_INFINITY,
        header: () => (
          <span className="inline-block w-full px-0 py-2 text-right text-xs leading-tight font-medium">
            着順
            <br />
            {sortIndicator("finish_position")}
          </span>
        ),
        cell: ({ row }) => {
          const v = row.original.finish_position;
          if (v == null) {
            return (
              <span className="text-muted-foreground font-mono text-sm tabular-nums">
                {CELL_NUM_MISSING}
              </span>
            );
          }
          return (
            <span className="font-mono text-sm font-semibold tabular-nums">
              {v}
            </span>
          );
        },
        sortingFn: "basic",
      },
    ],
    [sortIndicator, isMinOdds],
  );

  // eslint-disable-next-line react-hooks/incompatible-library -- TanStack Table の公式フック利用である
  const table = useReactTable({
    data: entries,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  return (
    // モバイルは画面端まで広げ、PC で角丸 + border をつける (Stage 3b §3.3.3)。
    <div className="overflow-hidden border-y md:rounded-lg md:border">
      <Table>
        <TableHeader>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id} className="bg-muted/40">
              {headerGroup.headers.map((header) => {
                const id = header.column.id as SortKey | string;
                const alignClass =
                  id === "bracket_number"
                    ? "w-7 max-w-7 p-0 text-center"
                    : id === "horse_number"
                      ? "w-14 p-0 text-center"
                      : id === "odds"
                        ? "w-24 p-1 pr-0.5 text-right"
                        : id === "body_weight"
                          ? "w-20 max-w-20 p-1 pl-0.5 text-right"
                          : id === "finish_position"
                            ? "w-14 p-1 text-right"
                            : id === "horse_name"
                              ? "p-1 text-left text-xs font-medium"
                              : "text-xs font-medium";
                return (
                  <TableHead key={header.id} className={alignClass}>
                    {header.isPlaceholder ? null : (
                      <button
                        type="button"
                        className={
                          id === "bracket_number"
                            ? "w-full min-w-0"
                            : id === "horse_number"
                              ? "w-full"
                              : id === "odds" ||
                                  id === "body_weight" ||
                                  id === "finish_position"
                                ? "w-full text-right"
                                : "w-full text-left"
                        }
                        onClick={header.column.getToggleSortingHandler()}
                      >
                        {flexRender(
                          header.column.columnDef.header,
                          header.getContext(),
                        )}
                      </button>
                    )}
                  </TableHead>
                );
              })}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {table.getRowModel().rows.length > 0 ? (
            table.getRowModel().rows.map((row) => (
              <TableRow
                key={row.id}
                className={cn(
                  "h-12",
                  isTopFavorite(row.original) && "bg-sky-50 hover:bg-sky-100",
                )}
              >
                {row.getVisibleCells().map((cell) => {
                  const id = cell.column.id as SortKey | string;
                  const cellClass =
                    id === "bracket_number"
                      ? "h-12 w-7 max-w-7 p-0 align-middle"
                      : id === "horse_number"
                        ? "h-12 p-0 align-middle"
                        : id === "horse_name"
                          ? "h-12 p-1 align-middle"
                          : id === "odds"
                            ? "h-12 p-1 pr-0.5 text-right align-middle"
                            : id === "body_weight"
                              ? "h-12 w-20 max-w-20 p-1 pl-0.5 text-right align-middle"
                              : id === "finish_position"
                                ? "h-12 p-1 text-right align-middle"
                                : "h-12 align-middle";
                  return (
                    <TableCell key={cell.id} className={cellClass}>
                      {flexRender(
                        cell.column.columnDef.cell,
                        cell.getContext(),
                      )}
                    </TableCell>
                  );
                })}
              </TableRow>
            ))
          ) : (
            <TableRow>
              <TableCell colSpan={6} className="h-12 text-center">
                出馬データがありません
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </div>
  );
}
