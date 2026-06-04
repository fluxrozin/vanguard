import { DEV_UI_BASE_PATH } from "@/lib/dev-ui-config";

const OPERATOR_ROUTE_PREFIXES = [
  "/races",
  "/race",
  "/settings",
  "/doctrine",
] as const;

function isOperatorAppPath(pathname: string): boolean {
  if (pathname === "/") {
    return true;
  }
  return OPERATOR_ROUTE_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`),
  );
}

/**
 * Operator ルートを対称な Dev `/dev/*` に写す（§9.11.3）。
 * admin 専用など Dev に無いパスはダッシュボードへフォールバックする。
 */
export function mapOperatorPathToDevPath(pathname: string): string {
  if (pathname.startsWith(DEV_UI_BASE_PATH)) {
    return pathname;
  }
  if (!isOperatorAppPath(pathname)) {
    return DEV_UI_BASE_PATH;
  }
  if (pathname.startsWith("/admin")) {
    return DEV_UI_BASE_PATH;
  }
  const suffix = pathname === "/" ? "" : pathname;
  return `${DEV_UI_BASE_PATH}${suffix}`;
}

/** Dev `/dev/*` を対称な Operator ルートに写す。 */
export function mapDevPathToOperatorPath(pathname: string): string {
  if (!pathname.startsWith(DEV_UI_BASE_PATH)) {
    return "/";
  }
  const suffix = pathname.slice(DEV_UI_BASE_PATH.length);
  return suffix || "/";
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
