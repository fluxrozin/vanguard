import type { AppRouterInstance } from "next/dist/shared/lib/app-router-context.shared-runtime";

import { buildModeSwitchHref } from "@/lib/dev-pro-path-map";
import { declareProSession, readV2Session } from "@/lib/v2-session";

/** PRO 画面: 未宣言なら PRO を暗黙宣言する。 */
export function syncProSessionForRoute(): void {
  const session = readV2Session();
  if (!session) {
    declareProSession();
  }
}

/** `/` ルート: PRO ホームへ。 */
export function redirectAppRoot(router: AppRouterInstance): void {
  const session = readV2Session();
  if (!session) {
    declareProSession();
  }
  router.replace("/pro");
}

/** @deprecated Stage 4 以降は `redirectAppRoot` を使用する */
export const redirectV2Root = redirectAppRoot;

/** 本格運用ホームへ戻る。 */
export function returnToProHome(router: AppRouterInstance): void {
  declareProSession();
  router.replace("/pro");
}

/** Dev UI から本格運用の同等ページへ遷移する（パス・クエリ・ハッシュを維持）。 */
export function navigateToProEquivalent(
  router: AppRouterInstance,
  pathname: string,
  search = "",
  hash = "",
): void {
  declareProSession();
  router.push(buildModeSwitchHref(pathname, search, hash, "operator"));
}
