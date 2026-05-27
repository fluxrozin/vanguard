/** §9.8.8.2 ステート色トークンを Badge / 行ハイライトで共有する。 */

export const VG_STATE_BADGE = {
  success: "bg-vg-success-bg text-vg-success-fg border-vg-success-border",
  warning: "bg-vg-warning-bg text-vg-warning-fg border-vg-warning-border",
  destructive:
    "bg-vg-destructive-bg text-vg-destructive-fg border-vg-destructive-border",
} as const;

export const VG_STATE_ROW = {
  success: "bg-vg-success-bg",
  warning: "bg-vg-warning-bg",
  destructive: "bg-vg-destructive-bg",
} as const;
