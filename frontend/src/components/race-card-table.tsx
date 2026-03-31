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

interface RaceCardTableProps {
  entries: RaceEntry[];
}

export function RaceCardTable({ entries }: RaceCardTableProps) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: "horse_number", desc: false },
  ]);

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
              <p className="text-muted-foreground text-xs">
                {entry.sex}
                {entry.age} {normalizeJockeyName(entry.jockey_name)}{" "}
                {entry.impost_weight.toFixed(1)}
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
            return <span className="text-muted-foreground text-sm">--</span>;
          }
          return (
            <div className="space-y-0.5">
              <p className="font-mono text-sm leading-tight font-semibold">
                {entry.odds.toFixed(1)}
              </p>
              <p className="text-muted-foreground text-xs">
                {entry.popularity ?? "--"}人気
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
            return <span className="text-muted-foreground text-sm">--</span>;
          }
          return (
            <div className="space-y-0.5">
              <p className="text-sm leading-tight font-semibold">
                {entry.body_weight}
              </p>
              <p className="text-muted-foreground text-xs">
                ({entry.weight_diff})
              </p>
            </div>
          );
        },
      },
    ],
    [sortIndicator],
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
    <div className="rounded-lg border">
      <Table>
        <TableHeader>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id} className="bg-muted/40">
              {headerGroup.headers.map((header) => {
                const id = header.column.id as SortKey | string;
                const alignClass =
                  id === "horse_number"
                    ? "w-14 p-0 text-center"
                    : id === "odds" || id === "body_weight"
                      ? "w-24 p-0 text-right"
                      : "text-xs font-medium";
                return (
                  <TableHead key={header.id} className={alignClass}>
                    {header.isPlaceholder ? null : (
                      <button
                        type="button"
                        className={
                          id === "horse_number"
                            ? "w-full"
                            : id === "odds" || id === "body_weight"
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
              <TableRow key={row.id} className="h-16">
                {row.getVisibleCells().map((cell) => {
                  const id = cell.column.id as SortKey | string;
                  const cellClass =
                    id === "horse_number"
                      ? "px-0"
                      : id === "odds" || id === "body_weight"
                        ? "text-right"
                        : "";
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
