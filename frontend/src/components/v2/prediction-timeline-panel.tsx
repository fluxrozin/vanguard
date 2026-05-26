"use client";

import { ChevronDown } from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  formatPredictionTimelineChip,
  formatPredictionTimelineMeta,
} from "@/lib/prediction-timeline-labels";
import type { PredictionSnapshotListItem } from "@/lib/types";
import { cn } from "@/lib/utils";

interface PredictionTimelinePanelProps {
  items: PredictionSnapshotListItem[];
  selectedVersion: string | null;
  onSelect: (predictionVersion: string | null) => void;
  disabled?: boolean;
  deleting?: boolean;
  deleteError?: string | null;
  onDeleteSelected?: () => Promise<void>;
  onDeleteAll?: () => Promise<void>;
  defaultVersion?: string | null;
  enableAdopt?: boolean;
  onAdopt?: (predictionVersion: string) => Promise<void>;
  adopting?: boolean;
  adoptError?: string | null;
}

function TimelineOptionLines({
  row,
  className,
}: {
  row: PredictionSnapshotListItem;
  className?: string;
}) {
  return (
    <div className={cn("min-w-0 flex-1 text-left", className)}>
      <p className="text-foreground text-xs leading-snug font-medium">
        {formatPredictionTimelineChip(row)}
      </p>
      <p className="text-muted-foreground mt-0.5 text-[11px] tabular-nums">
        {formatPredictionTimelineMeta(row)}
      </p>
    </div>
  );
}

function TimelineActionLink({
  children,
  disabled,
  onClick,
}: {
  children: ReactNode;
  disabled?: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      className="text-muted-foreground hover:text-foreground text-xs underline-offset-2 hover:underline disabled:cursor-not-allowed disabled:opacity-50"
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

export function PredictionTimelinePanel({
  items,
  selectedVersion,
  onSelect,
  disabled = false,
  deleting = false,
  deleteError = null,
  onDeleteSelected,
  onDeleteAll,
  defaultVersion = null,
  enableAdopt = false,
  onAdopt,
  adopting = false,
  adoptError = null,
}: PredictionTimelinePanelProps) {
  const [open, setOpen] = useState(false);
  const [deleteSelectedOpen, setDeleteSelectedOpen] = useState(false);
  const [deleteAllOpen, setDeleteAllOpen] = useState(false);

  const effectiveDefaultVersion =
    defaultVersion ?? items[0]?.prediction_version ?? null;

  const effectiveSelection = selectedVersion ?? effectiveDefaultVersion;

  const selectedRow = useMemo(
    () =>
      items.find((row) => row.prediction_version === effectiveSelection) ??
      items[0] ??
      null,
    [effectiveSelection, items],
  );

  if (items.length === 0 && selectedVersion == null) {
    return (
      <div className="space-y-2">
        <p className="text-muted-foreground text-xs font-medium">
          予測履歴（0 件）
        </p>
      </div>
    );
  }

  const latestVersion = items[0]?.prediction_version ?? null;
  const onDefaultView =
    selectedVersion == null ||
    (effectiveDefaultVersion != null &&
      effectiveSelection === effectiveDefaultVersion);
  const defaultViewLabel =
    enableAdopt && effectiveDefaultVersion !== latestVersion
      ? "採用を表示"
      : "最新を表示";
  const actionsDisabled = disabled || deleting || adopting;
  const canDelete = Boolean(onDeleteSelected ?? onDeleteAll);
  const canAdoptSelected =
    enableAdopt &&
    Boolean(onAdopt) &&
    selectedRow != null &&
    !selectedRow.is_adopted;

  const handleSelect = (predictionVersion: string): void => {
    if (
      effectiveDefaultVersion != null &&
      predictionVersion === effectiveDefaultVersion
    ) {
      onSelect(null);
    } else {
      onSelect(predictionVersion);
    }
    setOpen(false);
  };

  const confirmDeleteSelected = async (): Promise<void> => {
    if (!onDeleteSelected) {
      return;
    }
    await onDeleteSelected();
    setDeleteSelectedOpen(false);
  };

  const confirmDeleteAll = async (): Promise<void> => {
    if (!onDeleteAll) {
      return;
    }
    await onDeleteAll();
    setDeleteAllOpen(false);
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-muted-foreground text-xs font-medium">
          予測履歴
          {items.length > 0 ? `（${items.length} 件）` : ""}
        </p>
        <div className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1">
          {items.length > 1 && (
            <TimelineActionLink
              disabled={actionsDisabled || onDefaultView}
              onClick={() => onSelect(null)}
            >
              {defaultViewLabel}
            </TimelineActionLink>
          )}
          {canAdoptSelected && selectedRow && onAdopt && (
            <TimelineActionLink
              disabled={actionsDisabled}
              onClick={() => {
                void onAdopt(selectedRow.prediction_version);
              }}
            >
              {adopting ? "採用中..." : "この run を採用"}
            </TimelineActionLink>
          )}
          {canDelete && selectedRow && onDeleteSelected && (
            <TimelineActionLink
              disabled={actionsDisabled}
              onClick={() => setDeleteSelectedOpen(true)}
            >
              この履歴を削除
            </TimelineActionLink>
          )}
          {canDelete && items.length > 0 && onDeleteAll && (
            <TimelineActionLink
              disabled={actionsDisabled}
              onClick={() => setDeleteAllOpen(true)}
            >
              履歴をすべて削除
            </TimelineActionLink>
          )}
        </div>
      </div>

      {items.length > 1 && selectedRow ? (
        <Popover open={open} onOpenChange={setOpen}>
          <PopoverTrigger asChild>
            <Button
              type="button"
              variant="outline"
              disabled={actionsDisabled}
              className="h-auto w-full justify-between gap-2 px-3 py-2 text-left font-normal"
              aria-label="予測履歴を選択"
            >
              <TimelineOptionLines row={selectedRow} />
              <ChevronDown
                className={cn(
                  "text-muted-foreground size-4 shrink-0 transition-transform",
                  open && "rotate-180",
                )}
              />
            </Button>
          </PopoverTrigger>
          <PopoverContent
            align="start"
            className="max-h-72 w-[var(--radix-popover-trigger-width)] overflow-y-auto p-1"
          >
            <ul className="space-y-0.5" role="listbox" aria-label="予測履歴">
              {items.map((row) => {
                const isSelected =
                  row.prediction_version === effectiveSelection;
                return (
                  <li key={row.prediction_version}>
                    <button
                      type="button"
                      role="option"
                      aria-selected={isSelected}
                      disabled={actionsDisabled}
                      onClick={() => handleSelect(row.prediction_version)}
                      className={cn(
                        "hover:bg-muted/60 w-full rounded-md px-2 py-2 text-left transition-colors",
                        isSelected && "bg-primary/5 ring-primary/30 ring-1",
                        actionsDisabled && "cursor-not-allowed opacity-60",
                      )}
                    >
                      <TimelineOptionLines row={row} />
                    </button>
                  </li>
                );
              })}
            </ul>
          </PopoverContent>
        </Popover>
      ) : selectedRow ? (
        <div className="border-border bg-background rounded-md border px-3 py-2">
          <TimelineOptionLines row={selectedRow} />
        </div>
      ) : null}

      {deleteError && <p className="text-destructive text-xs">{deleteError}</p>}
      {adoptError && <p className="text-destructive text-xs">{adoptError}</p>}

      {selectedVersion != null &&
        !items.some((row) => row.prediction_version === selectedVersion) && (
          <div className="rounded-md border border-amber-300 bg-amber-50/80 px-3 py-2 text-left">
            <p className="text-xs font-medium text-amber-900">
              選択中の履歴は一覧にない（表示のみ）
            </p>
          </div>
        )}

      <AlertDialog
        open={deleteSelectedOpen}
        onOpenChange={setDeleteSelectedOpen}
      >
        <AlertDialogContent
          onCloseAutoFocus={(event) => event.preventDefault()}
        >
          <AlertDialogHeader>
            <AlertDialogTitle>予測履歴を削除</AlertDialogTitle>
            <AlertDialogDescription>
              表示中の予測履歴 1 件を削除する。ディスクに保存された JSON
              から復元できなくなる。
            </AlertDialogDescription>
          </AlertDialogHeader>
          {selectedRow && (
            <div className="rounded-md border px-3 py-2">
              <TimelineOptionLines row={selectedRow} />
            </div>
          )}
          <AlertDialogFooter>
            <AlertDialogCancel disabled={deleting}>
              キャンセル
            </AlertDialogCancel>
            <AlertDialogAction
              disabled={deleting}
              onClick={(event) => {
                event.preventDefault();
                void confirmDeleteSelected();
              }}
            >
              {deleting ? "削除中..." : "削除する"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog open={deleteAllOpen} onOpenChange={setDeleteAllOpen}>
        <AlertDialogContent
          onCloseAutoFocus={(event) => event.preventDefault()}
        >
          <AlertDialogHeader>
            <AlertDialogTitle>予測履歴をすべて削除</AlertDialogTitle>
            <AlertDialogDescription>
              このレースの予測履歴 {items.length}{" "}
              件をすべて削除する。取り消せない。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={deleting}>
              キャンセル
            </AlertDialogCancel>
            <AlertDialogAction
              disabled={deleting}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={(event) => {
                event.preventDefault();
                void confirmDeleteAll();
              }}
            >
              {deleting ? "削除中..." : "すべて削除する"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
