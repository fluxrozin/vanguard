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
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  formatPredictionTimelineChip,
  formatPredictionTimelineMeta,
  formatPredictionTimelineUpdateInfo,
  PREDICTION_TIMELINE_RACE_CARD_ONLY_LABEL,
} from "@/lib/prediction-timeline-labels";
import type { PredictionSnapshotListItem } from "@/lib/types";
import { VG_STATE_ROW } from "@/lib/vg-state-badge";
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
  /** PRO: 先頭に「出馬表のみ」を置き、履歴 0 件でもプルダウンを表示する */
  showBlankOption?: boolean;
  /** PRO: 採用 run がある状態でも出馬表のみを明示選択している */
  preferRaceCardOnly?: boolean;
  enableAdopt?: boolean;
  onAdopt?: (predictionVersion: string) => Promise<void>;
  onClearAdoption?: () => Promise<void>;
  adopting?: boolean;
  adoptError?: string | null;
  /** Dev `/dev/pro` のみ: 各行に予測日時・データ世代を表示 */
  showDevDiagnostics?: boolean;
  /** Dev: 水平 padding を省略 */
  compactPadding?: boolean;
}

function TimelineOptionLines({
  row,
  className,
  showDevDiagnostics = false,
}: {
  row: PredictionSnapshotListItem;
  className?: string;
  showDevDiagnostics?: boolean;
}) {
  return (
    <div className={cn("min-w-0 flex-1 text-left", className)}>
      <p className="text-foreground text-xs leading-snug font-medium">
        {formatPredictionTimelineChip(row)}
      </p>
      <p className="text-muted-foreground font-numeric mt-0.5 text-[11px] tabular-nums">
        {formatPredictionTimelineMeta(row)}
      </p>
      {showDevDiagnostics ? (
        <p className="text-muted-foreground font-numeric mt-1 text-[11px] leading-snug whitespace-pre-line tabular-nums">
          {formatPredictionTimelineUpdateInfo(row)}
        </p>
      ) : null}
    </div>
  );
}

function TimelineRaceCardOnlyLines({ className }: { className?: string }) {
  return (
    <div className={cn("min-w-0 flex-1 text-left", className)}>
      <p className="text-foreground text-xs leading-snug font-medium">
        {PREDICTION_TIMELINE_RACE_CARD_ONLY_LABEL}
      </p>
      <p className="text-muted-foreground mt-0.5 text-[11px] leading-snug">
        予測結果・予想列は表示しない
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

function PredictionTimelineDropdown({
  items,
  selectedRow,
  isRaceCardOnlySelected,
  effectiveSelection,
  disabled,
  showBlankOption,
  onSelectVersion,
  showDevDiagnostics = false,
}: {
  items: PredictionSnapshotListItem[];
  selectedRow: PredictionSnapshotListItem | null;
  isRaceCardOnlySelected: boolean;
  effectiveSelection: string | null;
  disabled: boolean;
  showBlankOption: boolean;
  onSelectVersion: (predictionVersion: string | null) => void;
  showDevDiagnostics?: boolean;
}) {
  const [open, setOpen] = useState(false);

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button
          type="button"
          id="prediction-timeline-select"
          disabled={disabled}
          aria-label="予測履歴"
          aria-haspopup="listbox"
          aria-expanded={open}
          className={cn(
            "border-border bg-background relative flex w-full rounded-md border px-3 py-2 pr-10 text-left",
            disabled && "cursor-not-allowed opacity-60",
          )}
        >
          {isRaceCardOnlySelected ? (
            <TimelineRaceCardOnlyLines />
          ) : selectedRow ? (
            <TimelineOptionLines
              row={selectedRow}
              showDevDiagnostics={showDevDiagnostics}
            />
          ) : null}
          <ChevronDown
            className={cn(
              "text-muted-foreground pointer-events-none absolute top-1/2 right-3 size-4 -translate-y-1/2 transition-transform",
              open && "rotate-180",
            )}
            aria-hidden
          />
        </button>
      </PopoverTrigger>
      <PopoverContent
        align="start"
        className="w-[var(--radix-popover-trigger-width)] p-0"
      >
        <ul
          role="listbox"
          aria-label="予測履歴"
          className="divide-border max-h-64 divide-y overflow-y-auto"
        >
          {showBlankOption ? (
            <li role="presentation">
              <button
                type="button"
                role="option"
                aria-selected={isRaceCardOnlySelected}
                disabled={disabled}
                className={cn(
                  "hover:bg-muted/60 w-full px-3 py-2 text-left transition-colors",
                  isRaceCardOnlySelected &&
                    "bg-primary/5 ring-primary/30 ring-1 ring-inset",
                  disabled && "cursor-not-allowed opacity-60",
                )}
                onClick={() => {
                  onSelectVersion(null);
                  setOpen(false);
                }}
              >
                <TimelineRaceCardOnlyLines />
              </button>
            </li>
          ) : null}
          {items.map((row) => {
            const isSelected = row.prediction_version === effectiveSelection;
            return (
              <li key={row.prediction_version} role="presentation">
                <button
                  type="button"
                  role="option"
                  aria-selected={isSelected}
                  disabled={disabled}
                  className={cn(
                    "hover:bg-muted/60 w-full px-3 py-2 text-left transition-colors",
                    row.is_adopted && VG_STATE_ROW.success,
                    isSelected &&
                      "bg-primary/5 ring-primary/30 ring-1 ring-inset",
                    disabled && "cursor-not-allowed opacity-60",
                  )}
                  onClick={() => {
                    onSelectVersion(row.prediction_version);
                    setOpen(false);
                  }}
                >
                  <TimelineOptionLines
                    row={row}
                    showDevDiagnostics={showDevDiagnostics}
                  />
                </button>
              </li>
            );
          })}
        </ul>
      </PopoverContent>
    </Popover>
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
  showBlankOption = false,
  preferRaceCardOnly = false,
  enableAdopt = false,
  onAdopt,
  onClearAdoption,
  adopting = false,
  adoptError = null,
  showDevDiagnostics = false,
  compactPadding = false,
}: PredictionTimelinePanelProps) {
  const [deleteSelectedOpen, setDeleteSelectedOpen] = useState(false);
  const [deleteAllOpen, setDeleteAllOpen] = useState(false);

  const effectiveDefaultVersion = showBlankOption
    ? (defaultVersion ?? null)
    : (defaultVersion ?? items[0]?.prediction_version ?? null);

  const effectiveSelection = preferRaceCardOnly
    ? null
    : (selectedVersion ?? effectiveDefaultVersion);

  const isRaceCardOnlySelected =
    showBlankOption && (preferRaceCardOnly || effectiveSelection == null);

  const selectedRow = useMemo(() => {
    if (isRaceCardOnlySelected || effectiveSelection == null) {
      return null;
    }
    return (
      items.find((row) => row.prediction_version === effectiveSelection) ?? null
    );
  }, [effectiveSelection, isRaceCardOnlySelected, items]);

  if (!showBlankOption && items.length === 0 && selectedVersion == null) {
    return null;
  }

  const actionsDisabled = disabled || deleting || adopting;
  const canDelete = Boolean(onDeleteSelected ?? onDeleteAll);
  const canAdoptSelected =
    enableAdopt &&
    Boolean(onAdopt) &&
    selectedRow != null &&
    !selectedRow.is_adopted;
  const canClearAdoption =
    enableAdopt &&
    Boolean(onClearAdoption) &&
    selectedRow != null &&
    selectedRow.is_adopted;

  const handleSelect = (predictionVersion: string | null): void => {
    if (predictionVersion === null) {
      onSelect(null);
      return;
    }
    // PRO（showBlankOption）では pv 省略＝出馬表のみのため、採用 run を選んでも版 ID を渡す
    if (
      !showBlankOption &&
      effectiveDefaultVersion != null &&
      predictionVersion === effectiveDefaultVersion
    ) {
      onSelect(null);
    } else {
      onSelect(predictionVersion);
    }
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

  const orphanedSelection =
    selectedVersion != null &&
    !items.some((row) => row.prediction_version === selectedVersion);

  const useDropdown = showBlankOption || items.length > 1;

  return (
    <div className={cn("space-y-2", compactPadding ? "px-0" : "px-4 md:px-0")}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <label
          htmlFor="prediction-timeline-select"
          className="text-muted-foreground text-xs font-medium"
        >
          予測履歴
          {items.length > 0 ? `（${items.length} 件）` : ""}
        </label>
        <div className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1">
          {canAdoptSelected && selectedRow && onAdopt && (
            <TimelineActionLink
              disabled={actionsDisabled}
              onClick={() => {
                void onAdopt(selectedRow.prediction_version);
              }}
            >
              {adopting ? "採用中..." : "この予測を採用"}
            </TimelineActionLink>
          )}
          {canClearAdoption && onClearAdoption && (
            <TimelineActionLink
              disabled={actionsDisabled}
              onClick={() => {
                void onClearAdoption();
              }}
            >
              {adopting ? "解除中..." : "採用から外す"}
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
              履歴を全削除
            </TimelineActionLink>
          )}
        </div>
      </div>

      {useDropdown ? (
        <PredictionTimelineDropdown
          items={items}
          selectedRow={selectedRow}
          isRaceCardOnlySelected={isRaceCardOnlySelected}
          effectiveSelection={effectiveSelection}
          disabled={actionsDisabled}
          showBlankOption={showBlankOption}
          onSelectVersion={handleSelect}
          showDevDiagnostics={showDevDiagnostics}
        />
      ) : selectedRow ? (
        <div className="border-border bg-background rounded-md border px-3 py-2">
          <TimelineOptionLines
            row={selectedRow}
            showDevDiagnostics={showDevDiagnostics}
          />
        </div>
      ) : null}

      {deleteError && <p className="text-destructive text-xs">{deleteError}</p>}
      {adoptError && <p className="text-destructive text-xs">{adoptError}</p>}

      {orphanedSelection && (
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
              表示中の予測履歴 1 件を削除する。削除後は元に戻せない。
            </AlertDialogDescription>
          </AlertDialogHeader>
          {selectedRow && (
            <div className="rounded-md border px-3 py-2">
              <TimelineOptionLines
                row={selectedRow}
                showDevDiagnostics={showDevDiagnostics}
              />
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
              件をすべて削除する。削除後は元に戻せない。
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
