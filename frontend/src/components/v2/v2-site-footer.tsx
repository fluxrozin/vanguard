"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { PlayModeStartDialog } from "@/components/v2/play-mode-start-dialog";
import { DEV_UI_BASE_PATH } from "@/lib/dev-ui-config";
import { returnToProHome } from "@/lib/v2-route-guards";
import { cn } from "@/lib/utils";

type Vessel = "pro" | "play";

interface V2SiteFooterProps {
  vessel: Vessel;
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

/** ページ末尾の二次導線（設定・モード切替）。固定配置は行わない。 */
export function V2SiteFooter({
  vessel,
  showAdminLink = false,
  showDevLink = false,
}: V2SiteFooterProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [returnToProOpen, setReturnToProOpen] = useState(false);
  const inPlay = vessel === "play";

  const inactiveLinkClass = inPlay
    ? "text-neutral-900/70 hover:text-neutral-900"
    : "text-white/70 hover:text-white";
  const activeLinkClass = inPlay
    ? "text-neutral-900 font-semibold"
    : "text-white font-semibold";

  const confirmReturnToPro = useCallback(() => {
    setReturnToProOpen(false);
    returnToProHome(router);
  }, [router]);

  return (
    <>
      <footer
        className={cn(
          "mt-auto w-full border-t border-transparent",
          inPlay
            ? "bg-vg-play-primary text-vg-play-on-primary"
            : "bg-vg-pro-primary text-vg-pro-on-primary",
        )}
      >
        <nav
          aria-label="v2 フッターナビ"
          className="mx-auto flex w-full max-w-screen-xl flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 py-4 text-sm md:px-8"
        >
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            {inPlay ? (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className={cn(
                  "h-auto px-0 py-0 font-normal hover:bg-transparent",
                  inactiveLinkClass,
                )}
                onClick={() => setReturnToProOpen(true)}
              >
                本格運用モードに戻る
              </Button>
            ) : (
              <>
                <Link
                  href="/pro/settings"
                  className={cn(
                    "transition-colors",
                    isActive(pathname, "/pro/settings", false)
                      ? activeLinkClass
                      : inactiveLinkClass,
                  )}
                >
                  設定
                </Link>
                {showDevLink ? (
                  <Link
                    href={DEV_UI_BASE_PATH}
                    className={cn(
                      "transition-colors",
                      isActive(pathname, "/dev", false)
                        ? activeLinkClass
                        : inactiveLinkClass,
                    )}
                  >
                    開発者モード
                  </Link>
                ) : null}
                <PlayModeStartDialog
                  triggerLabel="遊びモード"
                  triggerVariant="ghost"
                  triggerSize="sm"
                  triggerClassName={cn(
                    "h-auto px-0 py-0 font-normal hover:bg-transparent",
                    inactiveLinkClass,
                  )}
                />
              </>
            )}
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

      <AlertDialog open={returnToProOpen} onOpenChange={setReturnToProOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>本格運用に戻りますか？</AlertDialogTitle>
            <AlertDialogDescription>
              遊びモードの記録は本格運用の成績には含まれない。本格運用を続ける場合、いまの遊びセッションは終了する。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>キャンセル</AlertDialogCancel>
            <AlertDialogAction onClick={confirmReturnToPro}>
              本格運用に戻る
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
