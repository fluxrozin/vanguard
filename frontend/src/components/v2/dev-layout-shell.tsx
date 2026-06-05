"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef } from "react";

import { ReleaseBExperimentalBanner } from "@/components/release-b/ReleaseBExperimentalBanner";
import { DevNav } from "@/components/v2/dev-nav";
import { isReleaseBExperimentalEnabled } from "@/constants/release-b-experimental-labels";
import { V2HeaderModeBadge } from "@/components/v2/v2-header-mode-badge";
import { Button } from "@/components/ui/button";
import { TooltipProvider } from "@/components/ui/tooltip";
import { navigateToProEquivalent } from "@/lib/v2-route-guards";
import { warmRaceListCache } from "@/lib/race-list-prefetch";
import { useV2SiteHeaderHeight } from "@/lib/use-v2-site-header-height";
import { cn } from "@/lib/utils";

function isRaceDetailPath(pathname: string): boolean {
  return /^\/dev\/race\/[^/]+/.test(pathname);
}

/**
 * Dev UI 専用レイアウト（§9.11.2）。黒ヘッダー/フッター + ライト本文。
 */
export function DevLayoutShell({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const pathname = usePathname();
  const router = useRouter();
  const siteHeaderRef = useRef<HTMLElement>(null);
  const isRaceDetail = isRaceDetailPath(pathname);
  useV2SiteHeaderHeight(siteHeaderRef);

  const handleReturnToPro = useCallback(() => {
    navigateToProEquivalent(
      router,
      pathname,
      typeof window !== "undefined" ? window.location.search : "",
      typeof window !== "undefined" ? window.location.hash : "",
    );
  }, [router, pathname]);

  useEffect(() => {
    warmRaceListCache();
  }, []);

  return (
    <TooltipProvider>
      <div className="bg-background flex min-h-screen min-w-0 flex-col">
        <header
          ref={siteHeaderRef}
          className={cn(
            "sticky top-0 z-40 w-full border-b border-transparent bg-neutral-900 text-white",
            !isRaceDetail && "shadow-sm",
          )}
        >
          <div
            className={cn(
              "mx-auto w-full space-y-2 py-3 md:py-4",
              isRaceDetail
                ? "max-w-none px-2 sm:px-3"
                : "max-w-screen-xl px-4 md:px-8",
            )}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <Link
                  href="/dev"
                  className="text-lg font-bold tracking-tight transition-opacity hover:opacity-80"
                >
                  Vanguard
                </Link>
                <V2HeaderModeBadge mode="dev" />
              </div>
            </div>
            <Suspense fallback={<DevNav />}>
              <DevNav />
            </Suspense>
          </div>
        </header>
        <main
          className={cn(
            "mx-auto w-full min-w-0 flex-1",
            isRaceDetail
              ? "max-w-none px-1 pb-12 sm:px-2 md:pb-16"
              : "max-w-screen-xl px-2 pt-4 pb-12 md:px-4 md:pt-6 md:pb-16",
          )}
        >
          {isReleaseBExperimentalEnabled() &&
          !pathname.startsWith("/dev/release-b-experimental") ? (
            <div className="mb-4">
              <ReleaseBExperimentalBanner />
            </div>
          ) : null}
          {children}
        </main>
        <footer className="mt-auto w-full border-t border-transparent bg-neutral-900 text-white">
          <nav
            aria-label="Dev フッターナビ"
            className="mx-auto flex w-full max-w-screen-xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-4 text-sm md:px-8"
          >
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="h-auto px-0 py-0 font-normal text-white/70 hover:bg-transparent hover:text-white"
              onClick={handleReturnToPro}
            >
              本格運用モードに戻る
            </Button>
          </nav>
        </footer>
      </div>
    </TooltipProvider>
  );
}
