import { useMemo, useState } from "react";

export type SortDirection = "asc" | "desc";

export function compareNullableNumbers(
  a: number | null | undefined,
  b: number | null | undefined,
  direction: SortDirection,
): number {
  const aMissing = a == null || !Number.isFinite(a);
  const bMissing = b == null || !Number.isFinite(b);
  if (aMissing && bMissing) {
    return 0;
  }
  if (aMissing) {
    return 1;
  }
  if (bMissing) {
    return -1;
  }
  const diff = a - b;
  return direction === "asc" ? diff : -diff;
}

export function sortRowsByNumber<T>(
  rows: readonly T[],
  direction: SortDirection,
  getValue: (row: T) => number | null | undefined,
): T[] {
  return [...rows].sort((left, right) =>
    compareNullableNumbers(getValue(left), getValue(right), direction),
  );
}

export function useSortableTable<T>(
  rows: readonly T[],
  getValue: (row: T, sortKey: string) => number | null | undefined,
  defaultSort?: { key: string; direction: SortDirection },
) {
  const [sortKey, setSortKey] = useState<string | null>(
    defaultSort?.key ?? null,
  );
  const [sortDirection, setSortDirection] = useState<SortDirection>(
    defaultSort?.direction ?? "desc",
  );

  const requestSort = (key: string) => {
    if (sortKey === key) {
      setSortDirection((direction) => (direction === "asc" ? "desc" : "asc"));
      return;
    }
    setSortKey(key);
    setSortDirection("desc");
  };

  const sortedRows = useMemo(() => {
    if (!sortKey) {
      return [...rows];
    }
    return sortRowsByNumber(rows, sortDirection, (row) =>
      getValue(row, sortKey),
    );
  }, [rows, sortKey, sortDirection, getValue]);

  return { sortedRows, sortKey, sortDirection, requestSort };
}
