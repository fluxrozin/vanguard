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
import { declareProSession, readV2Session } from "@/lib/v2-session";
import { useV2Session } from "@/lib/use-v2-session";
import { returnToProHome } from "@/lib/v2-route-guards";
import { cn } from "@/lib/utils";

const PRO_SUB_ITEMS = [
  { href: "/v2/pro", label: "ホーム", exact: true },
  { href: "/v2/pro/races", label: "レース一覧", exact: false },
  { href: "/v2/pro/settings", label: "設定", exact: false },
] as const;

const PLAY_SUB_ITEMS = [
  { href: "/v2/play", label: "残額", exact: true },
  { href: "/v2/play/races", label: "レース選択", exact: false },
] as const;

type Vessel = "pro" | "play";

interface V2NavProps {
  /** 親 page から明示指定する場合に使用する。省略時は pathname から自動判定する。 */
  vessel?: Vessel;
}

function isActive(pathname: string, href: string, exact: boolean): boolean {
  return exact
    ? pathname === href
    : pathname === href || pathname.startsWith(`${href}/`);
}

export function V2Nav({ vessel }: V2NavProps = {}) {
  const pathname = usePathname();
  const router = useRouter();
  const session = useV2Session();
  const [returnToProOpen, setReturnToProOpen] = useState(false);

  // 親から明示指定がない場合は pathname / session から推定する
  const resolvedVessel: Vessel =
    vessel ??
    (pathname.startsWith("/v2/play") ||
    (session?.vessel === "play" && pathname.startsWith("/v2/play"))
      ? "play"
      : "pro");
  const inPlay = resolvedVessel === "play";

  const handleProNavClick = useCallback((event: React.MouseEvent) => {
    const current = readV2Session();
    if (current?.vessel === "play") {
      event.preventDefault();
      setReturnToProOpen(true);
      return;
    }
    if (!current || current.vessel !== "pro") {
      declareProSession();
    }
  }, []);

  const confirmReturnToPro = useCallback(() => {
    setReturnToProOpen(false);
    returnToProHome(router);
  }, [router]);

  const inactiveLinkClass = inPlay
    ? "text-neutral-900/70 hover:text-neutral-900"
    : "text-white/70 hover:text-white";
  const activeLinkClass = inPlay
    ? "text-neutral-900 font-semibold"
    : "text-white font-semibold";

  return (
    <>
      <nav
        aria-label="v2 サブナビゲーション"
        className="flex flex-wrap items-center gap-3 text-sm"
      >
        {inPlay
          ? PLAY_SUB_ITEMS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "transition-colors",
                  isActive(pathname, item.href, item.exact)
                    ? activeLinkClass
                    : inactiveLinkClass,
                )}
              >
                {item.label}
              </Link>
            ))
          : PRO_SUB_ITEMS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={handleProNavClick}
                className={cn(
                  "transition-colors",
                  isActive(pathname, item.href, item.exact)
                    ? activeLinkClass
                    : inactiveLinkClass,
                )}
              >
                {item.label}
              </Link>
            ))}

        {inPlay && (
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className={cn(
              "h-auto px-0 py-0 text-sm font-normal hover:bg-transparent",
              inactiveLinkClass,
            )}
            onClick={() => setReturnToProOpen(true)}
          >
            本格に戻る
          </Button>
        )}

        <Link
          href="/"
          className={cn("ml-auto transition-colors", inactiveLinkClass)}
        >
          従来 UI
        </Link>
      </nav>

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
