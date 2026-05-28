"use client";

import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";

import { cn } from "@/lib/utils";
import type { SortDirection } from "@/lib/sortable-table";

interface SortableTableHeaderProps {
  label: string;
  sortKey: string;
  activeSortKey: string | null;
  sortDirection: SortDirection;
  onSort: (key: string) => void;
  align?: "left" | "right";
  className?: string;
}

export function SortableTableHeader({
  label,
  sortKey,
  activeSortKey,
  sortDirection,
  onSort,
  align = "right",
  className,
}: SortableTableHeaderProps) {
  const active = activeSortKey === sortKey;
  const SortIcon = active
    ? sortDirection === "asc"
      ? ArrowUp
      : ArrowDown
    : ArrowUpDown;

  return (
    <th
      className={cn(
        "pr-4 pb-2 font-medium",
        align === "right" ? "text-right" : "text-left",
        className,
      )}
      aria-sort={
        active ? (sortDirection === "asc" ? "ascending" : "descending") : "none"
      }
    >
      <button
        type="button"
        onClick={() => onSort(sortKey)}
        className={cn(
          "hover:text-foreground inline-flex items-center gap-1 transition-colors",
          align === "right" && "ml-auto",
          active ? "text-foreground" : "text-muted-foreground",
        )}
        aria-label={`${label}で並べ替え`}
      >
        <span>{label}</span>
        <SortIcon className="size-3.5 shrink-0 opacity-70" aria-hidden />
      </button>
    </th>
  );
}
