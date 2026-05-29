import type { AppRouterInstance } from "next/dist/shared/lib/app-router-context.shared-runtime";

import { buildModeSwitchHref } from "@/lib/dev-pro-path-map";
import { declareProSession, readV2Session } from "@/lib/v2-session";

/** 遊びモードの既定着地（残額専用ハブは廃止しレース選択へ統合） */
export const V2_PLAY_HOME_PATH = "/play/races";

/** PRO 画面: 遊びセッション中なら PLAY へ。未宣言なら PRO を暗黙宣言する。 */
export function syncProSessionForRoute(router: AppRouterInstance): void {
  const session = readV2Session();
  if (session?.vessel === "play") {
    router.replace(V2_PLAY_HOME_PATH);
    return;
  }
  if (!session || session.vessel !== "pro") {
    declareProSession();
  }
}

/** PLAY 画面: 有効な遊びセッションがなければ本格ホームへ。 */
export function redirectUnlessPlaySession(router: AppRouterInstance): boolean {
  const session = readV2Session();
  if (!session || session.vessel !== "play" || !session.playSessionId) {
    router.replace("/pro");
    return false;
  }
  return true;
}

/** `/` ルート: 遊び中なら PLAY、それ以外は PRO へ。 */
export function redirectAppRoot(router: AppRouterInstance): void {
  const session = readV2Session();
  if (session?.vessel === "play" && session.playSessionId) {
    router.replace(V2_PLAY_HOME_PATH);
    return;
  }
  if (!session || session.vessel !== "pro") {
    declareProSession();
  }
  router.replace("/pro");
}

/** @deprecated Stage 4 以降は `redirectAppRoot` を使用する */
export const redirectV2Root = redirectAppRoot;

/** 遊び終了後など: 本格運用へ戻る。 */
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
