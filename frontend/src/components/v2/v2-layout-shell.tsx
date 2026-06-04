"use client";

import Link from "next/link";
import { Suspense, useEffect, useRef } from "react";
import { V2NavWithRaceContext } from "@/components/v2/v2-nav-with-race-context";
import { V2Nav } from "@/components/v2/v2-nav";
import { LogoutLink } from "@/components/auth/logout-link";
import { V2HeaderModeBadge } from "@/components/v2/v2-header-mode-badge";
import { V2SiteFooter } from "@/components/v2/v2-site-footer";
import { TooltipProvider } from "@/components/ui/tooltip";
import { useV2SiteHeaderHeight } from "@/lib/use-v2-site-header-height";
import { warmRaceListCache } from "@/lib/race-list-prefetch";
import { cn } from "@/lib/utils";
import { usePathname } from "next/navigation";

function isRaceDetailPath(pathname: string): boolean {
  return /^\/pro\/race\/[^/]+/.test(pathname);
}

/**
 * PRO 本体のクライアントレイアウト。Server Layout から分離し RSC 境界を安定化する。
 *
 * Stage 3b §3.3.3: ヘッダ帯は viewport 全幅、本体はモバイル `px-0`（edge-to-edge）、
 * PC で `max-w-screen-xl mx-auto px-8` の中央寄せカード型に切り替える。
 */
export function V2LayoutShell({
  children,
  showLogout = false,
  showAdminLink = false,
  showDevLink = false,
}: Readonly<{
  children: React.ReactNode;
  showLogout?: boolean;
  showAdminLink?: boolean;
  showDevLink?: boolean;
}>) {
  const pathname = usePathname();
  const isRaceDetail = isRaceDetailPath(pathname);
  const siteHeaderRef = useRef<HTMLElement>(null);
  useV2SiteHeaderHeight(siteHeaderRef);

  useEffect(() => {
    warmRaceListCache();
  }, []);

  return (
    <TooltipProvider>
      <div className="bg-background flex min-h-screen min-w-0 flex-col">
        <header
          ref={siteHeaderRef}
          className={cn(
            "bg-vg-pro-primary text-vg-pro-on-primary sticky top-0 z-40 w-full border-b border-transparent",
            !isRaceDetail && "shadow-sm",
          )}
        >
          <div className="mx-auto w-full max-w-screen-xl space-y-2 px-4 py-3 md:px-8 md:py-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <Link
                  href="/pro"
                  className="text-lg font-bold tracking-tight transition-opacity hover:opacity-80"
                >
                  Vanguard
                </Link>
                <V2HeaderModeBadge mode="pro" />
              </div>
              {showLogout ? <LogoutLink /> : null}
            </div>
            <Suspense fallback={<V2Nav />}>
              <V2NavWithRaceContext />
            </Suspense>
          </div>
        </header>
        <main
          className={cn(
            "mx-auto w-full max-w-screen-xl min-w-0 flex-1 px-0 md:px-8",
            isRaceDetail ? "pb-12 md:pb-16" : "pt-4 pb-12 md:pt-6 md:pb-16",
          )}
        >
          {children}
        </main>
        <V2SiteFooter showAdminLink={showAdminLink} showDevLink={showDevLink} />
      </div>
    </TooltipProvider>
  );
}
