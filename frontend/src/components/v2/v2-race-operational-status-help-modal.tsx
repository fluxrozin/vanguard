"use client";

import { CircleHelpIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  getRaceOperationalStatusHelpItems,
  raceOperationalStatusToneClassName,
  type RaceOperationalStatusHelpItem,
} from "@/lib/race-operational-status-labels";
import { cn } from "@/lib/utils";

interface V2RaceOperationalStatusHelpModalProps {
  sessionMode: "pro" | "play";
}

function RaceOperationalStatusHelpSymbol({
  item,
}: {
  item: RaceOperationalStatusHelpItem;
}) {
  if (item.symbol === "—") {
    return (
      <span className="text-muted-foreground/40 inline-flex h-6 w-6 items-center justify-center text-sm">
        —
      </span>
    );
  }

  return (
    <span
      className={cn(
        "inline-flex h-6 w-6 items-center justify-center rounded-full border text-xs font-semibold tabular-nums",
        raceOperationalStatusToneClassName[item.tone],
      )}
      aria-hidden
    >
      {item.symbol}
    </span>
  );
}

function RaceOperationalStatusHelpRow({
  item,
}: {
  item: RaceOperationalStatusHelpItem;
}) {
  return (
    <li className="flex gap-3 border-b px-4 py-4 last:border-b-0">
      <span className="flex w-10 shrink-0 justify-center pt-0.5">
        <RaceOperationalStatusHelpSymbol item={item} />
      </span>
      <div className="min-w-0 flex-1 space-y-1">
        <p className="text-sm font-semibold">{item.label}</p>
        <p className="text-muted-foreground text-sm leading-relaxed">
          {item.description}
        </p>
      </div>
    </li>
  );
}

export function V2RaceOperationalStatusHelpModal({
  sessionMode,
}: V2RaceOperationalStatusHelpModalProps) {
  const helpItems = getRaceOperationalStatusHelpItems(sessionMode);

  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button
          type="button"
          variant="outline"
          size="icon"
          aria-label="記号の説明を表示"
        >
          <CircleHelpIcon />
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>記号の説明</DialogTitle>
          <DialogDescription>
            レース一覧の各行右端に表示される記号の意味
          </DialogDescription>
        </DialogHeader>

        <div className="flex-1 overflow-y-auto">
          <ul>
            {helpItems.map((item) => (
              <RaceOperationalStatusHelpRow
                key={`${item.symbol}-${item.label}`}
                item={item}
              />
            ))}
          </ul>

          <div className="text-muted-foreground space-y-2 px-4 py-6 text-xs leading-relaxed">
            <p>
              複数の状態がある場合、優先度の高い記号のみ表示される（評価 →
              購入状態 → 予測済み）。
            </p>
            <p>
              出馬表の「予想」列（◎○△）は馬単位の推奨印であり、本記号とは別体系である。
            </p>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
