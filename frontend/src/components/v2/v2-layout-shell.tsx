"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense, useEffect, useRef } from "react";
import { V2NavWithRaceContext } from "@/components/v2/v2-nav-with-race-context";
import { V2Nav } from "@/components/v2/v2-nav";
import { LogoutLink } from "@/components/auth/logout-link";
import { V2HeaderModeBadge } from "@/components/v2/v2-header-mode-badge";
import { V2PlayBalanceBar } from "@/components/v2/v2-play-balance-bar";
import { V2SiteFooter } from "@/components/v2/v2-site-footer";
import { TooltipProvider } from "@/components/ui/tooltip";
import { useV2SiteHeaderHeight } from "@/lib/use-v2-site-header-height";
import { V2_PLAY_HOME_PATH } from "@/lib/v2-route-guards";
import { warmRaceListCache } from "@/lib/race-list-prefetch";
import {
  useV2PlaySession,
  V2PlaySessionProvider,
} from "@/lib/v2-play-session-context";
import { cn } from "@/lib/utils";

type Vessel = "pro" | "play";

function detectVesselFromPathname(pathname: string): Vessel {
  return pathname.startsWith("/play") ? "play" : "pro";
}

function isRaceDetailPath(pathname: string): boolean {
  return /^\/(?:pro|play)\/race\/[^/]+/.test(pathname);
}

function V2PlayBalanceBarSlot() {
  const { record, remaining, loading } = useV2PlaySession();
  return (
    <V2PlayBalanceBar
      remainingJpy={remaining}
      initialBudgetJpy={record?.initial_budget_jpy ?? null}
      loading={loading}
    />
  );
}

function V2LayoutShellInner({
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
  const vessel = detectVesselFromPathname(pathname);
  const isPlay = vessel === "play";
  const siteHeaderRef = useRef<HTMLElement>(null);
  const isRaceDetail = isRaceDetailPath(pathname);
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
            "sticky top-0 z-40 w-full border-b",
            !isRaceDetail && "shadow-sm",
            isPlay
              ? "bg-vg-play-primary text-vg-play-on-primary border-transparent"
              : "bg-vg-pro-primary text-vg-pro-on-primary border-transparent",
          )}
        >
          <div className="mx-auto w-full max-w-screen-xl space-y-2 px-4 py-3 md:px-8 md:py-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <Link
                  href={isPlay ? V2_PLAY_HOME_PATH : "/pro"}
                  className="text-lg font-bold tracking-tight transition-opacity hover:opacity-80"
                >
                  Vanguard
                </Link>
                <V2HeaderModeBadge mode={vessel} />
              </div>
              {showLogout ? <LogoutLink inPlay={isPlay} /> : null}
            </div>
            <Suspense fallback={<V2Nav vessel={vessel} />}>
              <V2NavWithRaceContext vessel={vessel} />
            </Suspense>
          </div>
          {isPlay ? <V2PlayBalanceBarSlot /> : null}
        </header>
        <main
          className={cn(
            "mx-auto w-full max-w-screen-xl min-w-0 flex-1 px-0 md:px-8",
            isRaceDetail ? "pb-12 md:pb-16" : "pt-4 pb-12 md:pt-6 md:pb-16",
          )}
        >
          {children}
        </main>
        <V2SiteFooter
          vessel={vessel}
          showAdminLink={showAdminLink}
          showDevLink={showDevLink}
        />
      </div>
    </TooltipProvider>
  );
}

/**
 * PRO/PLAY 本体のクライアントレイアウト。Server Layout から分離し RSC 境界を安定化する。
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
  const isPlay = detectVesselFromPathname(pathname) === "play";

  if (isPlay) {
    return (
      <V2PlaySessionProvider>
        <V2LayoutShellInner
          showLogout={showLogout}
          showAdminLink={showAdminLink}
          showDevLink={showDevLink}
        >
          {children}
        </V2LayoutShellInner>
      </V2PlaySessionProvider>
    );
  }

  return (
    <V2LayoutShellInner
      showLogout={showLogout}
      showAdminLink={showAdminLink}
      showDevLink={showDevLink}
    >
      {children}
    </V2LayoutShellInner>
  );
}
