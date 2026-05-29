"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback } from "react";
import { declareProSession, readV2Session } from "@/lib/v2-session";
import { useV2Session } from "@/lib/use-v2-session";
import { V2_PLAY_HOME_PATH } from "@/lib/v2-route-guards";
import { getV2RaceListPath } from "@/lib/v2-race-list-href";
import { prefetchRaceListData } from "@/lib/race-list-prefetch";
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
  const session = useV2Session();

  // 親から明示指定がない場合は pathname / session から推定する
  const resolvedVessel: Vessel =
    vessel ??
    (pathname.startsWith("/play") ||
    (session?.vessel === "play" && pathname.startsWith("/play"))
      ? "play"
      : "pro");
  const inPlay = resolvedVessel === "play";

  const handleProNavClick = useCallback(() => {
    const current = readV2Session();
    if (!current || current.vessel !== "pro") {
      declareProSession();
    }
  }, []);

  const inactiveLinkClass = inPlay
    ? "text-neutral-900/70 hover:text-neutral-900"
    : "text-white/70 hover:text-white";
  const activeLinkClass = inPlay
    ? "text-neutral-900 font-semibold"
    : "text-white font-semibold";

  const proRacesHref = racesHref ?? getV2RaceListPath("pro");
  const playRacesHref = racesHref ?? V2_PLAY_HOME_PATH;

  const proItems = [
    { href: "/pro", label: "ダッシュボード", exact: true as const },
    { href: proRacesHref, label: "レース一覧", exact: false as const },
    { href: "/pro/settings", label: "設定", exact: true as const },
  ];

  const playItems = [
    { href: playRacesHref, label: "レース選択", exact: false as const },
  ];

  return (
    <nav
      aria-label="v2 サブナビゲーション"
      className="flex flex-wrap items-center gap-3 text-sm"
    >
      {inPlay
        ? playItems.map((item) => (
            <Link
              key={item.label}
              href={item.href}
              onMouseEnter={prefetchRaceListData}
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
              onMouseEnter={
                item.label === "レース一覧" ? prefetchRaceListData : undefined
              }
              onClick={
                item.href.startsWith("/pro") ? handleProNavClick : undefined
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
    </nav>
  );
}
