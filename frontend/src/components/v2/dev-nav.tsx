"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { cn } from "@/lib/utils";

function isActive(pathname: string, href: string, exact: boolean): boolean {
  const baseHref = href.split("?")[0] ?? href;
  return exact
    ? pathname === baseHref
    : pathname === baseHref || pathname.startsWith(`${baseHref}/`);
}

const DEV_NAV_ITEMS = [
  { href: "/dev/pro", label: "ホーム", exact: true as const },
  { href: "/dev/pro/performance", label: "性能", exact: true as const },
  { href: "/dev/pro/races", label: "レース一覧", exact: false as const },
  { href: "/dev/pro/predictions", label: "予測履歴", exact: false as const },
  { href: "/dev/pro/doctrine", label: "Doctrine", exact: true as const },
  { href: "/dev/pro/settings", label: "設定", exact: true as const },
];

export function DevNav() {
  const pathname = usePathname();

  return (
    <nav
      aria-label="Dev UI サブナビゲーション"
      className="flex flex-wrap items-center gap-3 text-sm"
    >
      {DEV_NAV_ITEMS.map((item) => (
        <Link
          key={item.href}
          href={item.href}
          className={cn(
            "transition-colors",
            isActive(pathname, item.href, item.exact)
              ? "font-semibold text-white"
              : "text-white/70 hover:text-white",
          )}
        >
          {item.label}
        </Link>
      ))}
    </nav>
  );
}
