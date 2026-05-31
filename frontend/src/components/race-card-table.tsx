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
import type { LatestPredictionResponse, RaceEntry } from "@/lib/types";
import {
  buildVanguardPredictionMarksByHorse,
  getVanguardPredictionMark,
  shouldShowPredictionMarkColumn,
  vanguardPredictionMarkAriaLabel,
  type VanguardPredictionMark,
} from "@/lib/race-prediction-marks";
import {
  formatDevMetricValue,
  formatDevRankValue,
  formatDevThresholdLabel,
  getEntryMetricsByHorse,
} from "@/lib/race-entry-dev-metrics";
import { isRaceResultConfirmed } from "@/lib/race-number-badge";

/** 表セル内の数値欠損・未確定 (U+2015 HORIZONTAL BAR。ASCII の `--` より帳票・和文 UI で一般的) */
const CELL_NUM_MISSING = "\u2015";

/** JV センチネル: 馬体重・増減が計量不能のとき DB に 999 が入る */
const BODY_WEIGHT_UNMEASURABLE = 999;

function isBodyWeightMissing(bodyWeight: number | null | undefined): boolean {
  return bodyWeight == null || bodyWeight === BODY_WEIGHT_UNMEASURABLE;
}

function isWeightDiffUnmeasurable(weightDiff: string): boolean {
  if (!weightDiff) {
    return true;
  }
  const magnitude = weightDiff.replace(/^[+-]/, "");
  return magnitude === String(BODY_WEIGHT_UNMEASURABLE);
}

/** JRA 標準枠番 8 色 — 「枠」列セル全面背景（§3.1.4） */
const bracketFrameCellClass: Record<number, string> = {
  1: "bg-white text-neutral-950",
  2: "bg-black text-white",
  3: "bg-red-500 text-white",
  4: "bg-blue-500 text-white",
  5: "bg-yellow-400 text-neutral-950",
  6: "bg-green-500 text-neutral-950",
  7: "bg-orange-500 text-neutral-950",
  8: "bg-pink-400 text-neutral-950",
};

/** 1 枠白は行背景と同化しないよう border を付与する */
const bracketFrameEdgeClass: Record<number, string> = {
  1: "border-neutral-300 border-x",
};

function resolveBracketCellClass(bracketNumber: number): string {
  return (
    bracketFrameCellClass[bracketNumber] ?? "bg-neutral-300 text-neutral-950"
  );
}

function resolveBracketEdgeClass(bracketNumber: number): string {
  return bracketFrameEdgeClass[bracketNumber] ?? "";
}

/** 1 人気行は薄青、結果確定レースの 1 着行は薄赤（枠列は除く） */
function resolveEntryDataCellBgClass(
  entry: RaceEntry,
  isResultConfirmed: boolean,
): string {
  if (isResultConfirmed && entry.finish_position === 1) {
    return "bg-rose-50 hover:bg-rose-100";
  }
  if (entry.popularity === 1) {
    return "bg-sky-50 hover:bg-sky-100";
  }
  return "hover:bg-muted/50";
}

function normalizeJockeyName(value: string): string {
  return value.replace(/\u3000/g, "").normalize("NFKC");
}

type SortKey =
  | "bracket_number"
  | "horse_number"
  | "prediction_mark"
  | "dev_eri"
  | "dev_p_win"
  | "dev_ev"
  | "dev_threshold"
  | "dev_implied"
  | "dev_edge"
  | "dev_p_rank"
  | "dev_eri_rank"
  | "odds"
  | "body_weight"
  | "finish_position";

interface RaceCardTableProps {
  entries: RaceEntry[];
  /** 表示中の予測 run。指定時のみ「予想」列を出す */
  prediction?: LatestPredictionResponse | null;
  /** Dev `/dev/pro/race/*` のみ: 内部数値列を出す */
  showDevColumns?: boolean;
  /** 結果確定判定。1 着行の薄赤ハイライトに使用 */
  resultConfirmed?: boolean | null;
}

function predictionMarkClassName(mark: VanguardPredictionMark): string {
  switch (mark) {
    case "◎":
      return "text-emerald-700 text-3xl leading-none font-bold";
    case "○":
      return "text-foreground text-[1.75rem] leading-none font-semibold";
    case "△":
      return "text-muted-foreground text-[1.75rem] leading-none font-medium";
  }
}

export function RaceCardTable({
  entries,
  prediction,
  showDevColumns = false,
  resultConfirmed,
}: RaceCardTableProps) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const isResultConfirmed = isRaceResultConfirmed(resultConfirmed);

  // 1 人気行強調 / 最低オッズ強調 (Stage 3b §5.1)
  const minOdds = useMemo<number | null>(() => {
    let v: number | null = null;
    for (const e of entries) {
      if (e.odds == null) continue;
      if (v == null || e.odds < v) v = e.odds;
    }
    return v;
  }, [entries]);

  const isMinOdds = useCallback(
    (entry: RaceEntry): boolean =>
      entry.odds != null && minOdds != null && entry.odds === minOdds,
    [minOdds],
  );

  const showPredictionColumn = shouldShowPredictionMarkColumn(prediction);
  const marksByHorse = useMemo(
    () =>
      prediction != null
        ? buildVanguardPredictionMarksByHorse(prediction)
        : new Map<number, VanguardPredictionMark>(),
    [prediction],
  );
  const metricsByHorse = useMemo(
    () => (showDevColumns ? getEntryMetricsByHorse(prediction) : new Map()),
    [prediction, showDevColumns],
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
          const b = row.original.bracket_number;
          return (
            <span className="font-numeric text-base font-semibold tabular-nums">
              {b}
            </span>
          );
        },
        sortingFn: "basic",
      },
      {
        accessorKey: "horse_number",
        id: "horse_number",
        header: () => (
          <span className="inline-block w-full px-0 py-2 text-center text-xs leading-tight font-medium">
            馬番
            <br />
            {sortIndicator("horse_number")}
          </span>
        ),
        cell: ({ row }) => {
          const n = row.original.horse_number;
          return (
            <span className="font-numeric text-base font-semibold tabular-nums">
              {n}
            </span>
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
              {/* §2.4: モバイル時は性齢/騎手/斤量を改行 2 段で詰める。font-numeric tabular-nums で桁揃え */}
              <p className="text-muted-foreground text-xs leading-snug">
                <span className="font-numeric tabular-nums">
                  {entry.sex}
                  {entry.age}
                </span>{" "}
                {normalizeJockeyName(entry.jockey_name)}{" "}
                <span className="font-numeric tabular-nums">
                  {entry.impost_weight.toFixed(1)}
                </span>
              </p>
            </div>
          );
        },
      },
      ...(showPredictionColumn
        ? [
            {
              id: "prediction_mark",
              header: () => (
                <span className="inline-block w-full px-0 py-2 text-center font-mono text-xs leading-tight font-medium">
                  予想
                </span>
              ),
              cell: ({ row }: { row: { original: RaceEntry } }) => {
                const mark = getVanguardPredictionMark(
                  marksByHorse,
                  row.original.horse_number,
                );
                if (mark == null) {
                  return (
                    <span className="text-muted-foreground font-mono text-sm tabular-nums">
                      {CELL_NUM_MISSING}
                    </span>
                  );
                }
                return (
                  <span
                    className={cn(
                      "font-mono tabular-nums",
                      predictionMarkClassName(mark),
                    )}
                    aria-label={vanguardPredictionMarkAriaLabel(mark)}
                  >
                    {mark}
                  </span>
                );
              },
            } satisfies ColumnDef<RaceEntry>,
          ]
        : []),
      ...(showDevColumns
        ? ([
            {
              id: "dev_eri",
              accessorFn: (row) =>
                metricsByHorse.get(row.horse_number)?.win_eri ??
                Number.NEGATIVE_INFINITY,
              header: () => (
                <span className="inline-block px-1 py-2 text-right font-mono text-xs leading-tight font-medium">
                  ERI
                  <br />
                  {sortIndicator("dev_eri")}
                </span>
              ),
              cell: ({ row }: { row: { original: RaceEntry } }) => (
                <span className="font-mono text-xs tabular-nums">
                  {formatDevMetricValue(
                    metricsByHorse.get(row.original.horse_number)?.win_eri,
                  )}
                </span>
              ),
            },
            {
              id: "dev_p_win",
              accessorFn: (row) =>
                metricsByHorse.get(row.horse_number)?.win_probability ??
                Number.NEGATIVE_INFINITY,
              header: () => (
                <span className="inline-block px-1 py-2 text-right font-mono text-xs leading-tight font-medium">
                  P(勝)
                  <br />
                  {sortIndicator("dev_p_win")}
                </span>
              ),
              cell: ({ row }: { row: { original: RaceEntry } }) => (
                <span className="font-mono text-xs tabular-nums">
                  {formatDevMetricValue(
                    metricsByHorse.get(row.original.horse_number)
                      ?.win_probability,
                  )}
                </span>
              ),
            },
            {
              id: "dev_ev",
              accessorFn: (row) =>
                metricsByHorse.get(row.horse_number)?.ev ??
                Number.NEGATIVE_INFINITY,
              header: () => (
                <span className="inline-block px-1 py-2 text-right font-mono text-xs leading-tight font-medium">
                  EV
                  <br />
                  {sortIndicator("dev_ev")}
                </span>
              ),
              cell: ({ row }: { row: { original: RaceEntry } }) => (
                <span className="font-mono text-xs tabular-nums">
                  {formatDevMetricValue(
                    metricsByHorse.get(row.original.horse_number)?.ev,
                  )}
                </span>
              ),
            },
            {
              id: "dev_threshold",
              accessorFn: (row) => {
                const meets = metricsByHorse.get(
                  row.horse_number,
                )?.meets_ev_threshold;
                if (meets === true) return 2;
                if (meets === false) return 1;
                return 0;
              },
              header: () => (
                <span className="inline-block w-full px-0 py-2 text-center font-mono text-xs leading-tight font-medium">
                  閾値
                </span>
              ),
              cell: ({ row }: { row: { original: RaceEntry } }) => {
                const label = formatDevThresholdLabel(
                  metricsByHorse.get(row.original.horse_number)
                    ?.meets_ev_threshold,
                );
                return (
                  <span
                    className="font-mono text-xs tabular-nums"
                    aria-label={label.ariaLabel}
                  >
                    {label.text}
                  </span>
                );
              },
            },
            {
              id: "dev_implied",
              accessorFn: (row) =>
                metricsByHorse.get(row.horse_number)?.implied_probability ??
                Number.NEGATIVE_INFINITY,
              header: () => (
                <span className="inline-block px-1 py-2 text-right font-mono text-xs leading-tight font-medium">
                  暗示
                  <br />
                  {sortIndicator("dev_implied")}
                </span>
              ),
              cell: ({ row }: { row: { original: RaceEntry } }) => (
                <span className="font-mono text-xs tabular-nums">
                  {formatDevMetricValue(
                    metricsByHorse.get(row.original.horse_number)
                      ?.implied_probability,
                  )}
                </span>
              ),
            },
            {
              id: "dev_edge",
              accessorFn: (row) =>
                metricsByHorse.get(row.horse_number)?.model_edge ??
                Number.NEGATIVE_INFINITY,
              header: () => (
                <span className="inline-block px-1 py-2 text-right font-mono text-xs leading-tight font-medium">
                  エッジ
                  <br />
                  {sortIndicator("dev_edge")}
                </span>
              ),
              cell: ({ row }: { row: { original: RaceEntry } }) => {
                const edge = metricsByHorse.get(
                  row.original.horse_number,
                )?.model_edge;
                const heat =
                  edge == null
                    ? ""
                    : edge > 0.02
                      ? "bg-emerald-100/80"
                      : edge < -0.02
                        ? "bg-red-100/60"
                        : "";
                return (
                  <span className={cn("font-mono text-xs tabular-nums", heat)}>
                    {formatDevMetricValue(edge)}
                  </span>
                );
              },
            },
            {
              id: "dev_p_rank",
              accessorFn: (row) =>
                metricsByHorse.get(row.horse_number)?.win_probability_rank ??
                Number.POSITIVE_INFINITY,
              header: () => (
                <span className="inline-block w-full px-0 py-2 text-center font-mono text-xs leading-tight font-medium">
                  P順
                  <br />
                  {sortIndicator("dev_p_rank")}
                </span>
              ),
              cell: ({ row }: { row: { original: RaceEntry } }) => (
                <span className="font-mono text-xs tabular-nums">
                  {formatDevRankValue(
                    metricsByHorse.get(row.original.horse_number)
                      ?.win_probability_rank,
                  )}
                </span>
              ),
              sortingFn: "basic",
            },
            {
              id: "dev_eri_rank",
              accessorFn: (row) =>
                metricsByHorse.get(row.horse_number)?.win_eri_rank ??
                Number.POSITIVE_INFINITY,
              header: () => (
                <span className="inline-block w-full px-0 py-2 text-center font-mono text-xs leading-tight font-medium">
                  ERI順
                  <br />
                  {sortIndicator("dev_eri_rank")}
                </span>
              ),
              cell: ({ row }: { row: { original: RaceEntry } }) => (
                <span className="font-mono text-xs tabular-nums">
                  {formatDevRankValue(
                    metricsByHorse.get(row.original.horse_number)?.win_eri_rank,
                  )}
                </span>
              ),
              sortingFn: "basic",
            },
          ] satisfies ColumnDef<RaceEntry>[])
        : []),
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
              <span className="text-muted-foreground font-numeric text-sm tabular-nums">
                {CELL_NUM_MISSING}
              </span>
            );
          }
          return (
            <div className="space-y-0.5">
              <p
                className={cn(
                  "font-numeric text-sm leading-tight font-semibold tabular-nums",
                  isMinOdds(entry) && "text-rose-600",
                )}
              >
                {entry.odds.toFixed(1)}
              </p>
              <p className="text-muted-foreground font-numeric text-xs tabular-nums">
                {entry.popularity ?? CELL_NUM_MISSING}人気
              </p>
            </div>
          );
        },
      },
      {
        id: "body_weight",
        accessorFn: (row) =>
          isBodyWeightMissing(row.body_weight)
            ? Number.POSITIVE_INFINITY
            : row.body_weight!,
        header: () => (
          <span className="inline-block px-2 py-2 text-right text-xs leading-tight font-medium">
            馬体重
            <br />
            (増減) {sortIndicator("body_weight")}
          </span>
        ),
        cell: ({ row }) => {
          const entry = row.original;
          if (isBodyWeightMissing(entry.body_weight)) {
            return (
              <span className="text-muted-foreground font-numeric text-sm tabular-nums">
                {CELL_NUM_MISSING}
              </span>
            );
          }
          const weightDiffDisplay = isWeightDiffUnmeasurable(entry.weight_diff)
            ? CELL_NUM_MISSING
            : entry.weight_diff;
          return (
            <div className="space-y-0.5">
              <p className="font-numeric text-sm leading-tight font-semibold tabular-nums">
                {entry.body_weight}
              </p>
              <p className="text-muted-foreground font-numeric text-xs tabular-nums">
                ({weightDiffDisplay})
              </p>
            </div>
          );
        },
      },
      {
        id: "finish_position",
        accessorFn: (row) => row.finish_position ?? Number.POSITIVE_INFINITY,
        header: () => (
          <span className="inline-block w-full px-0 py-2 text-center text-xs leading-tight font-medium">
            着順
            <br />
            {sortIndicator("finish_position")}
          </span>
        ),
        cell: ({ row }) => {
          const v = row.original.finish_position;
          if (v == null) {
            return (
              <span className="text-muted-foreground font-numeric text-sm tabular-nums">
                {CELL_NUM_MISSING}
              </span>
            );
          }
          return (
            <span className="font-numeric text-sm font-semibold tabular-nums">
              {v}
            </span>
          );
        },
        sortingFn: "basic",
      },
    ],
    [
      sortIndicator,
      isMinOdds,
      showPredictionColumn,
      marksByHorse,
      showDevColumns,
      metricsByHorse,
    ],
  );

  const columnCount =
    6 + (showPredictionColumn ? 1 : 0) + (showDevColumns ? 8 : 0);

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
    // Dev 内部数値列は全幅 1 カラム内で横スクロールする。
    <div
      className={cn(
        "w-full md:rounded-lg md:border",
        showDevColumns ? "overflow-x-auto" : "md:overflow-hidden",
      )}
    >
      <Table
        scrollable={false}
        className={showDevColumns ? "w-full min-w-max" : undefined}
      >
        <TableHeader>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id} className="bg-muted/40">
              {headerGroup.headers.map((header) => {
                const id = header.column.id as SortKey | string;
                const isDevMetricCol = id.startsWith("dev_");
                const alignClass =
                  id === "bracket_number"
                    ? "w-9 max-w-9 p-0 text-center md:w-10"
                    : id === "horse_number"
                      ? "w-9 max-w-9 p-0 text-center md:w-10"
                      : id === "prediction_mark"
                        ? "w-9 max-w-9 p-0 text-center md:w-10"
                        : isDevMetricCol
                          ? id === "dev_threshold" ||
                            id === "dev_p_rank" ||
                            id === "dev_eri_rank"
                            ? "w-10 max-w-10 p-0 text-center"
                            : "w-14 max-w-14 p-1 pr-0.5 text-right"
                          : id === "odds"
                            ? "w-16 max-w-16 p-1 pr-0.5 text-right"
                            : id === "body_weight"
                              ? "w-16 max-w-16 p-1 pr-0.5 text-right"
                              : id === "finish_position"
                                ? "w-9 max-w-9 p-0 text-center md:w-10"
                                : id === "horse_name"
                                  ? cn("p-1 text-left text-xs font-medium")
                                  : "text-xs font-medium";
                return (
                  <TableHead key={header.id} className={alignClass}>
                    {header.isPlaceholder ? null : (
                      <button
                        type="button"
                        className={
                          id === "bracket_number" ||
                          id === "horse_number" ||
                          id === "finish_position" ||
                          id === "dev_threshold" ||
                          id === "dev_p_rank" ||
                          id === "dev_eri_rank"
                            ? "w-full min-w-0"
                            : id === "odds" ||
                                id === "body_weight" ||
                                id.startsWith("dev_")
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
            table.getRowModel().rows.map((row) => {
              const entry = row.original;
              const bracket = entry.bracket_number;
              const dataCellBg = resolveEntryDataCellBgClass(
                entry,
                isResultConfirmed,
              );

              return (
                <TableRow
                  key={row.id}
                  className="h-14 min-h-14 hover:bg-transparent"
                >
                  {row.getVisibleCells().map((cell) => {
                    const id = cell.column.id as SortKey | string;
                    const isBracketCol = id === "bracket_number";
                    const isHorseCol = id === "horse_number";
                    const bracketCellClass = cn(
                      resolveBracketCellClass(bracket),
                      resolveBracketEdgeClass(bracket),
                    );
                    const isDevMetricCol = id.startsWith("dev_");
                    const cellClass = isBracketCol
                      ? cn(
                          "h-14 w-9 max-w-9 p-0 text-center align-middle md:w-10 md:max-w-10",
                          bracketCellClass,
                        )
                      : isHorseCol
                        ? cn(
                            "h-14 w-9 max-w-9 p-0 text-center align-middle md:w-10 md:max-w-10",
                            dataCellBg,
                          )
                        : id === "prediction_mark"
                          ? cn(
                              "h-14 w-9 max-w-9 p-0 text-center align-middle md:w-10 md:max-w-10",
                              dataCellBg,
                            )
                          : isDevMetricCol
                            ? cn(
                                id === "dev_threshold" ||
                                  id === "dev_p_rank" ||
                                  id === "dev_eri_rank"
                                  ? "h-14 w-10 max-w-10 p-0 text-center align-middle"
                                  : "h-14 w-14 max-w-14 p-1 pr-0.5 text-right align-middle",
                                dataCellBg,
                              )
                            : id === "horse_name"
                              ? cn("h-14 p-2 align-middle", dataCellBg)
                              : id === "odds"
                                ? cn(
                                    "h-14 w-16 max-w-16 p-1 pr-0.5 text-right align-middle",
                                    dataCellBg,
                                  )
                                : id === "body_weight"
                                  ? cn(
                                      "h-14 w-16 max-w-16 p-1 pr-0.5 text-right align-middle",
                                      dataCellBg,
                                    )
                                  : id === "finish_position"
                                    ? cn(
                                        "h-14 w-9 max-w-9 p-0 text-center align-middle md:w-10 md:max-w-10",
                                        dataCellBg,
                                      )
                                    : cn("h-14 align-middle", dataCellBg);
                    const ariaLabel = isBracketCol
                      ? `枠${bracket}番`
                      : isHorseCol
                        ? `馬番${entry.horse_number}`
                        : undefined;
                    return (
                      <TableCell
                        key={cell.id}
                        className={cellClass}
                        aria-label={ariaLabel}
                      >
                        {flexRender(
                          cell.column.columnDef.cell,
                          cell.getContext(),
                        )}
                      </TableCell>
                    );
                  })}
                </TableRow>
              );
            })
          ) : (
            <TableRow>
              <TableCell colSpan={columnCount} className="h-12 text-center">
                出馬データがありません
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </div>
  );
}
