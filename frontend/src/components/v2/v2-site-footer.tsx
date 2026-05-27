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
import { returnToProHome } from "@/lib/v2-route-guards";
import { cn } from "@/lib/utils";

type Vessel = "pro" | "play";

interface V2SiteFooterProps {
  vessel: Vessel;
}

function isActive(pathname: string, href: string, exact: boolean): boolean {
  const baseHref = href.split("?")[0] ?? href;
  return exact
    ? pathname === baseHref
    : pathname === baseHref || pathname.startsWith(`${baseHref}/`);
}

const footerLinkClass =
  "text-muted-foreground transition-colors hover:text-foreground";

/** ページ末尾の二次導線（設定・モード切替）。固定配置は行わない。 */
export function V2SiteFooter({ vessel }: V2SiteFooterProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [returnToProOpen, setReturnToProOpen] = useState(false);
  const inPlay = vessel === "play";

  const confirmReturnToPro = useCallback(() => {
    setReturnToProOpen(false);
    returnToProHome(router);
  }, [router]);

  return (
    <>
      <footer className="border-border mt-auto border-t">
        <nav
          aria-label="v2 フッターナビ"
          className="mx-auto flex w-full max-w-screen-xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-4 text-sm md:px-8"
        >
          {inPlay ? (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className={cn(
                "text-muted-foreground hover:text-foreground h-auto px-0 py-0 font-normal hover:bg-transparent",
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
                  footerLinkClass,
                  isActive(pathname, "/pro/settings", false) &&
                    "text-foreground font-medium",
                )}
              >
                設定
              </Link>
              <PlayModeStartDialog
                triggerLabel="遊びモード"
                triggerVariant="ghost"
                triggerSize="sm"
                triggerClassName={cn(
                  footerLinkClass,
                  "h-auto px-0 py-0 font-normal hover:bg-transparent",
                )}
              />
            </>
          )}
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
