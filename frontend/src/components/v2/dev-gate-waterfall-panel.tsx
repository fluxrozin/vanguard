"use client";

import { Badge } from "@/components/ui/badge";
import type { GateWaterfallItem } from "@/lib/dev-inspection-types";
import { cn } from "@/lib/utils";

const STATUS_CLASS: Record<string, string> = {
  pass: "bg-emerald-100 text-emerald-900 border-emerald-300",
  fail: "bg-red-100 text-red-900 border-red-300",
  skip: "bg-amber-100 text-amber-900 border-amber-300",
  not_evaluated: "bg-muted text-muted-foreground border-border",
};

const STATUS_LABEL: Record<string, string> = {
  pass: "通過",
  fail: "不通過",
  skip: "スキップ",
  not_evaluated: "未評価",
};

interface DevGateWaterfallPanelProps {
  title: string;
  items: GateWaterfallItem[];
}

export function DevGateWaterfallPanel({
  title,
  items,
}: DevGateWaterfallPanelProps) {
  if (items.length === 0) {
    return null;
  }

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-semibold">{title}</h4>
      <ul className="space-y-1.5">
        {items.map((item) => (
          <li
            key={`${item.source ?? "live"}-${item.gate_id}`}
            className="flex flex-wrap items-start gap-2 rounded-md border px-2 py-1.5 text-xs"
          >
            <Badge
              variant="outline"
              className={cn("shrink-0", STATUS_CLASS[item.status] ?? "")}
            >
              {STATUS_LABEL[item.status] ?? item.status}
            </Badge>
            <span className="font-medium">{item.label}</span>
            {item.detail ? (
              <span className="text-muted-foreground w-full">
                {item.detail}
              </span>
            ) : null}
          </li>
        ))}
      </ul>
    </div>
  );
}
