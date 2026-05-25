"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useState, useSyncExternalStore } from "react";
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
import {
  clearV2Session,
  declareProSession,
  readV2Session,
  type V2Vessel,
} from "@/lib/v2-session";
import { cn } from "@/lib/utils";

const ROOT_ITEMS = [
  { href: "/v2", label: "モード選択", exact: true },
  { href: "/v2/pro", label: "PRO", vessel: "pro" as const },
  { href: "/v2/play", label: "PLAY", vessel: "play" as const },
] as const;

const PRO_SUB_ITEMS = [
  { href: "/v2/pro", label: "ダッシュボード", exact: true },
  { href: "/v2/pro/races", label: "レース一覧", exact: false },
  { href: "/v2/pro/settings", label: "設定", exact: false },
] as const;

const PLAY_SUB_ITEMS = [
  { href: "/v2/play", label: "セッション", exact: true },
  { href: "/v2/play/races", label: "レース選択", exact: false },
] as const;

function subscribeV2Session(onStoreChange: () => void): () => void {
  const handler = () => onStoreChange();
  window.addEventListener("v2-session-change", handler);
  return () => window.removeEventListener("v2-session-change", handler);
}

function getV2SessionSnapshot() {
  return readV2Session();
}

function getV2SessionServerSnapshot() {
  return null;
}

function isActive(pathname: string, href: string, exact: boolean): boolean {
  return exact
    ? pathname === href
    : pathname === href || pathname.startsWith(`${href}/`);
}

export function V2Nav() {
  const pathname = usePathname();
  const router = useRouter();
  const session = useSyncExternalStore(
    subscribeV2Session,
    getV2SessionSnapshot,
    getV2SessionServerSnapshot,
  );
  const [pendingVesselSwitch, setPendingVesselSwitch] = useState<{
    target: V2Vessel;
    href: string;
  } | null>(null);

  const handleVesselNav = useCallback(
    (target: V2Vessel, href: string, event: React.MouseEvent) => {
      const current = readV2Session();
      if (current && current.vessel !== target) {
        event.preventDefault();
        setPendingVesselSwitch({ target, href });
        return;
      }
      if (!current && target === "pro") {
        declareProSession();
      }
    },
    [],
  );

  const confirmVesselSwitch = useCallback(() => {
    if (!pendingVesselSwitch) return;
    clearV2Session();
    if (pendingVesselSwitch.target === "pro") {
      declareProSession();
    }
    router.push(pendingVesselSwitch.href);
    setPendingVesselSwitch(null);
  }, [pendingVesselSwitch, router]);

  const inPro = pathname.startsWith("/v2/pro");
  const inPlay = pathname.startsWith("/v2/play");

  return (
    <>
      <nav className="flex flex-wrap gap-3 text-sm">
        {ROOT_ITEMS.map((item) => {
          if ("vessel" in item) {
            const active =
              item.vessel === "pro"
                ? inPro
                : item.vessel === "play"
                  ? inPlay
                  : false;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={(e) => handleVesselNav(item.vessel, item.href, e)}
                className={cn(
                  "transition-colors",
                  active
                    ? "text-foreground font-medium"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                {item.label}
              </Link>
            );
          }
          const active = isActive(pathname, item.href, item.exact);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "transition-colors",
                active
                  ? "text-foreground font-medium"
                  : "text-muted-foreground hover:text-foreground",
              )}
            >
              {item.label}
            </Link>
          );
        })}

        {inPro &&
          PRO_SUB_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "transition-colors",
                isActive(pathname, item.href, item.exact)
                  ? "text-primary font-medium"
                  : "text-muted-foreground hover:text-foreground",
              )}
            >
              {item.label}
            </Link>
          ))}

        {inPlay &&
          PLAY_SUB_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "transition-colors",
                isActive(pathname, item.href, item.exact)
                  ? "text-primary font-medium"
                  : "text-muted-foreground hover:text-foreground",
              )}
            >
              {item.label}
            </Link>
          ))}

        <Link
          href="/"
          className="text-muted-foreground hover:text-foreground ml-auto transition-colors"
        >
          従来 UI
        </Link>
      </nav>

      {session && (
        <p className="text-muted-foreground text-xs">
          宣言中: {session.vessel === "pro" ? "PRO 本格" : "PLAY 使い切り"}
        </p>
      )}

      <AlertDialog
        open={pendingVesselSwitch != null}
        onOpenChange={(open) => {
          if (!open) {
            setPendingVesselSwitch(null);
          }
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>vessel 切替の確認</AlertDialogTitle>
            <AlertDialogDescription>
              セッション中の vessel
              切替は原則禁止である。切替すると現在のセッション宣言は解除される。PLAY
              の記録は PRO 統計に含まれない。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>キャンセル</AlertDialogCancel>
            <AlertDialogAction onClick={confirmVesselSwitch}>
              切替して続行
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
