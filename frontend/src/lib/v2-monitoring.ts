export type AutoHaltSnapshot = {
  status: string | null;
  triggered: string[];
};

function isStringArray(value: unknown): value is string[] {
  return (
    Array.isArray(value) && value.every((item) => typeof item === "string")
  );
}

/** 週次 latest JSON の doctrine_alignment から auto-halt を抽出する */
export function parseAutoHaltFromLatest(
  latest: Record<string, unknown> | null,
): AutoHaltSnapshot {
  if (!latest) {
    return { status: null, triggered: [] };
  }
  const alignment = latest.doctrine_alignment;
  if (!alignment || typeof alignment !== "object") {
    return { status: null, triggered: [] };
  }
  const record = alignment as Record<string, unknown>;
  const status =
    typeof record.auto_halt_status === "string"
      ? record.auto_halt_status
      : null;
  const triggered = isStringArray(record.auto_halt_triggered)
    ? record.auto_halt_triggered
    : [];
  return { status, triggered };
}
