"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback } from "react";
import { Button } from "@/components/ui/button";
import { buildModeSwitchHref } from "@/lib/dev-pro-path-map";
import { cn } from "@/lib/utils";

interface V2SiteFooterProps {
  showAdminLink?: boolean;
  /** admin かつ Dev UI 有効時 */
  showDevLink?: boolean;
}

function isActive(pathname: string, href: string, exact: boolean): boolean {
  const baseHref = href.split("?")[0] ?? href;
  return exact
    ? pathname === baseHref
    : pathname === baseHref || pathname.startsWith(`${baseHref}/`);
}

/** ページ末尾の二次導線（開発者モード・管理者）。設定はヘッダ nav（V2Nav）に配置。 */
export function V2SiteFooter({
  showAdminLink = false,
  showDevLink = false,
}: V2SiteFooterProps) {
  const pathname = usePathname();
  const router = useRouter();

  const openDevMode = useCallback(() => {
    router.push(
      buildModeSwitchHref(
        pathname,
        window.location.search,
        window.location.hash,
        "dev",
      ),
    );
  }, [pathname, router]);

  const inactiveLinkClass = "text-white/70 hover:text-white";
  const activeLinkClass = "text-white font-semibold";

  return (
    <footer className="bg-vg-pro-primary text-vg-pro-on-primary mt-auto w-full border-t border-transparent">
      <nav
        aria-label="v2 フッターナビ"
        className="mx-auto flex w-full max-w-screen-xl flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 py-4 text-sm md:px-8"
      >
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          {showDevLink ? (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className={cn(
                "hidden h-auto px-0 py-0 font-normal hover:bg-transparent md:inline",
                isActive(pathname, "/dev", false)
                  ? activeLinkClass
                  : inactiveLinkClass,
              )}
              onClick={openDevMode}
            >
              開発者モード
            </Button>
          ) : null}
        </div>
        {showAdminLink ? (
          <Link
            href="/pro/admin/users"
            className={cn(
              "transition-colors",
              isActive(pathname, "/pro/admin/users", true)
                ? activeLinkClass
                : inactiveLinkClass,
            )}
          >
            管理者ページ
          </Link>
        ) : null}
      </nav>
    </footer>
  );
}
