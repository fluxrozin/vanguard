/** 券種コード → 日本語表示ラベル。quinella=馬連, exacta=馬単 */
export const BET_TYPE_LABELS: Record<string, string> = {
  win: "単勝",
  show: "複勝",
  wide: "ワイド",
  quinella: "馬連",
  exacta: "馬単",
};

/** 大文字小文字を無視したキー検索用マップ */
const BET_TYPE_LABELS_LOWER = Object.fromEntries(
  Object.entries(BET_TYPE_LABELS).map(([k, v]) => [k.toLowerCase(), v]),
);

export function getBetTypeLabel(betType: string): string {
  const lower = betType.toLowerCase();
  return BET_TYPE_LABELS_LOWER[lower] ?? BET_TYPE_LABELS[betType] ?? betType;
}
