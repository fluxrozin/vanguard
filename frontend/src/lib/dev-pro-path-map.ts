import { DEV_UI_BASE_PATH } from "@/lib/dev-ui-config";

const OPERATOR_PRO_PREFIX = "/pro";

/**
 * Operator `/pro/*` を対称な Dev `/dev/pro/*` に写す（§9.11.3）。
 * admin 専用など Dev に無いパスはダッシュボードへフォールバックする。
 */
export function mapOperatorPathToDevPath(pathname: string): string {
  if (pathname.startsWith(DEV_UI_BASE_PATH)) {
    return pathname;
  }
  if (!pathname.startsWith(OPERATOR_PRO_PREFIX)) {
    return DEV_UI_BASE_PATH;
  }
  const suffix = pathname.slice(OPERATOR_PRO_PREFIX.length);
  if (suffix.startsWith("/admin")) {
    return DEV_UI_BASE_PATH;
  }
  return `${DEV_UI_BASE_PATH}${suffix}`;
}

/** Dev `/dev/pro/*` を対称な Operator `/pro/*` に写す。 */
export function mapDevPathToOperatorPath(pathname: string): string {
  if (!pathname.startsWith(DEV_UI_BASE_PATH)) {
    return OPERATOR_PRO_PREFIX;
  }
  const suffix = pathname.slice(DEV_UI_BASE_PATH.length);
  return `${OPERATOR_PRO_PREFIX}${suffix}`;
}

function normalizeSearch(search: string): string {
  if (!search) {
    return "";
  }
  return search.startsWith("?") ? search : `?${search}`;
}

function normalizeHash(hash: string): string {
  if (!hash) {
    return "";
  }
  return hash.startsWith("#") ? hash : `#${hash}`;
}

/** 開発者モード ↔ 本格運用の同等ページ URL（クエリ・ハッシュを維持）。 */
export function buildModeSwitchHref(
  pathname: string,
  search: string,
  hash: string,
  target: "dev" | "operator",
): string {
  const mapped =
    target === "dev"
      ? mapOperatorPathToDevPath(pathname)
      : mapDevPathToOperatorPath(pathname);
  return `${mapped}${normalizeSearch(search)}${normalizeHash(hash)}`;
}
