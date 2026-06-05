/** Release B admin-only experimental 表示ラベル (本番推奨とは分離). */

export const RELEASE_B_EXPERIMENTAL_LABELS = {
  title: "Release B Experimental",
  subtitle: "管理者限定・研究運用中",
  disclaimer: "正式本番モデルではありません",
  budgetNote: "予算上限内でのみ表示・記録されます",
  signalAllowed: [
    "experimental candidate",
    "research signal",
    "admin-only signal",
  ],
  signalForbidden: [
    "自信あり",
    "本番推奨",
    "正式採用モデル",
    "production candidate",
    "勝てる",
  ],
} as const;

export function isReleaseBExperimentalEnabled(): boolean {
  return process.env.NEXT_PUBLIC_RELEASE_B_EXPERIMENTAL_ENABLED === "1";
}
