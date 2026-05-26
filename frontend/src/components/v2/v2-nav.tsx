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
import { declareProSession, readV2Session } from "@/lib/v2-session";
import { useV2Session } from "@/lib/use-v2-session";
import { returnToProHome, V2_PLAY_HOME_PATH } from "@/lib/v2-route-guards";
import { getV2RaceListPath } from "@/lib/v2-race-list-href";
import { cn } from "@/lib/utils";

type Vessel = "pro" | "play";

interface V2NavProps {
  /** 親 page から明示指定する場合に使用する。省略時は pathname から自動判定する。 */
  vessel?: Vessel;
  /** レース一覧リンクの上書き（出馬表から date/course を引き継ぐ） */
  racesHref?: string;
}

function isActive(pathname: string, href: string, exact: boolean): boolean {
  const baseHref = href.split("?")[0] ?? href;
  return exact
    ? pathname === baseHref
    : pathname === baseHref || pathname.startsWith(`${baseHref}/`);
}

export function V2Nav({ vessel, racesHref }: V2NavProps = {}) {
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

  const proRacesHref = racesHref ?? getV2RaceListPath("pro");
  const playRacesHref = racesHref ?? V2_PLAY_HOME_PATH;

  const proItems = [
    { href: "/v2/pro", label: "ホーム", exact: true as const },
    { href: proRacesHref, label: "レース一覧", exact: false as const },
    { href: "/v2/pro/settings", label: "設定", exact: false as const },
  ];

  const playItems = [
    { href: playRacesHref, label: "レース選択", exact: false as const },
  ];

  return (
    <>
      <nav
        aria-label="v2 サブナビゲーション"
        className="flex flex-wrap items-center gap-3 text-sm"
      >
        {inPlay
          ? playItems.map((item) => (
              <Link
                key={item.label}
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
          : proItems.map((item) => (
              <Link
                key={item.label}
                href={item.href}
                onClick={
                  item.href.startsWith("/v2/pro")
                    ? handleProNavClick
                    : undefined
                }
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

        <div className="ml-auto flex flex-wrap items-center gap-3">
          {inPlay ? (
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
              本格運用モードに戻る
            </Button>
          ) : (
            <PlayModeStartDialog
              triggerLabel="遊びモード"
              triggerVariant="ghost"
              triggerSize="sm"
              triggerClassName={cn(
                "h-auto px-0 py-0 text-sm font-normal hover:bg-transparent",
                inactiveLinkClass,
              )}
            />
          )}

          <Link href="/" className={cn("transition-colors", inactiveLinkClass)}>
            従来 UI
          </Link>
        </div>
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
