"use client";

import {
  API_FIELD_LABELS,
  resolveApiFieldLabel,
} from "@/constants/api-field-labels";
import { cn } from "@/lib/utils";

function formatPrimitive(value: unknown): string {
  if (value === null) {
    return "なし";
  }
  if (value === undefined) {
    return "—";
  }
  if (typeof value === "boolean") {
    return value ? "はい" : "いいえ";
  }
  if (typeof value === "number") {
    if (!Number.isFinite(value)) {
      return "—";
    }
    return Number.isInteger(value)
      ? value.toLocaleString("ja-JP")
      : value.toLocaleString("ja-JP", { maximumFractionDigits: 6 });
  }
  if (typeof value === "string") {
    return value.length > 0 ? value : "—";
  }
  return String(value);
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

const HIDDEN_JSON_KEYS = new Set(["active_approach", "preset_backtest_milp"]);

function shouldHideJsonEntry(key: string, value: unknown): boolean {
  if (HIDDEN_JSON_KEYS.has(key)) {
    return true;
  }
  if (
    key === "preset_backtest" &&
    isPlainObject(value) &&
    value.approach === "oof_replay"
  ) {
    return true;
  }
  return false;
}

function filterVisibleEntries(
  data: Record<string, unknown>,
): Record<string, unknown> {
  return Object.fromEntries(
    Object.entries(data).filter(
      ([key, value]) => !shouldHideJsonEntry(key, value),
    ),
  );
}

interface LabeledValueProps {
  value: unknown;
  depth?: number;
  label?: string;
}

function LabeledValue({ value, depth = 0, label }: LabeledValueProps) {
  if (value === null || value === undefined) {
    return (
      <span className="text-muted-foreground font-numeric tabular-nums">
        {formatPrimitive(value)}
      </span>
    );
  }

  if (Array.isArray(value)) {
    if (value.length === 0) {
      return <span className="text-muted-foreground">（空）</span>;
    }
    const allPrimitive = value.every(
      (item) => item === null || typeof item !== "object",
    );
    if (allPrimitive) {
      return (
        <span className="font-numeric break-all tabular-nums">
          {value.map((item) => formatPrimitive(item)).join("、")}
        </span>
      );
    }
    return (
      <ol className="mt-1 list-decimal space-y-2 pl-5">
        {value.map((item, index) => (
          <li key={`${label ?? "item"}-${index}`}>
            <LabeledValue value={item} depth={depth + 1} />
          </li>
        ))}
      </ol>
    );
  }

  if (isPlainObject(value)) {
    return <LabeledEntries data={value} depth={depth} />;
  }

  return (
    <span className="font-numeric break-all tabular-nums">
      {formatPrimitive(value)}
    </span>
  );
}

interface LabeledEntriesProps {
  data: Record<string, unknown>;
  depth?: number;
}

function LabeledEntries({ data, depth = 0 }: LabeledEntriesProps) {
  const entries = Object.entries(filterVisibleEntries(data));
  if (entries.length === 0) {
    return <span className="text-muted-foreground">（空）</span>;
  }

  return (
    <dl
      className={cn(
        "space-y-2 text-sm",
        depth > 0 && "border-border/60 mt-1 border-l pl-3",
      )}
    >
      {entries.map(([key, value]) => (
        <div key={key}>
          <dt className="text-muted-foreground text-xs font-medium">
            {resolveApiFieldLabel(key)}
            {key in API_FIELD_LABELS ? null : (
              <span className="text-muted-foreground/60 ml-1.5 font-normal">
                ({key})
              </span>
            )}
          </dt>
          <dd className="mt-0.5 pl-0">
            <LabeledValue value={value} depth={depth + 1} label={key} />
          </dd>
        </div>
      ))}
    </dl>
  );
}

export interface LabeledJsonBlockProps {
  value: unknown;
  /** 生 JSON を折りたたみで表示する（デフォルト: true） */
  showRawJson?: boolean;
  className?: string;
}

/** API レスポンスを日本語ラベル付きで表示し、必要なら生 JSON も開ける */
export function LabeledJsonBlock({
  value,
  showRawJson = true,
  className,
}: LabeledJsonBlockProps) {
  if (value === null || value === undefined) {
    return <p className="text-muted-foreground text-sm">データなし</p>;
  }

  const labeledContent = isPlainObject(value) ? (
    <LabeledEntries data={value} />
  ) : (
    <LabeledValue value={value} />
  );

  return (
    <div className={className}>
      <div className="bg-muted/40 max-h-96 overflow-auto rounded-md border p-3">
        {labeledContent}
      </div>
      {showRawJson ? (
        <details className="mt-2">
          <summary className="text-muted-foreground cursor-pointer text-xs">
            生 JSON（デバッグ用）
          </summary>
          <pre className="bg-muted/40 mt-2 max-h-64 overflow-auto rounded-md border p-3 text-xs break-all whitespace-pre-wrap">
            {JSON.stringify(value, null, 2)}
          </pre>
        </details>
      ) : null}
    </div>
  );
}
