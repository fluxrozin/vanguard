"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback } from "react";
import { declareProSession, readV2Session } from "@/lib/v2-session";
import { getV2RaceListPath } from "@/lib/v2-race-list-href";
import { warmRaceListCache } from "@/lib/race-list-prefetch";
import { cn } from "@/lib/utils";

interface V2NavProps {
  /** レース一覧リンクの上書き（出馬表から date/course を引き継ぐ） */
  racesHref?: string;
}

function isActive(pathname: string, href: string, exact: boolean): boolean {
  const baseHref = href.split("?")[0] ?? href;
  return exact
    ? pathname === baseHref
    : pathname === baseHref || pathname.startsWith(`${baseHref}/`);
}

export function V2Nav({ racesHref }: V2NavProps = {}) {
  const pathname = usePathname();

  const handleProNavClick = useCallback(() => {
    const current = readV2Session();
    if (!current) {
      declareProSession();
    }
  }, []);

  const inactiveLinkClass = "text-white/70 hover:text-white";
  const activeLinkClass = "text-white font-semibold";

  const proRacesHref = racesHref ?? getV2RaceListPath();

  const proItems = [
    { href: "/", label: "ダッシュボード", exact: true as const },
    { href: proRacesHref, label: "レース一覧", exact: false as const },
    { href: "/settings", label: "設定", exact: true as const },
  ];

  return (
    <nav
      aria-label="v2 サブナビゲーション"
      className="flex flex-wrap items-center gap-3 text-sm"
    >
      {proItems.map((item) => (
        <Link
          key={item.label}
          href={item.href}
          onMouseEnter={
            item.label === "レース一覧" ? warmRaceListCache : undefined
          }
          onClick={
            item.href === "/" || item.href.startsWith("/settings")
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
    </nav>
  );
}
