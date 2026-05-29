"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef } from "react";

import { DevNav } from "@/components/v2/dev-nav";
import { V2HeaderModeBadge } from "@/components/v2/v2-header-mode-badge";
import { Button } from "@/components/ui/button";
import { TooltipProvider } from "@/components/ui/tooltip";
import { navigateToProEquivalent } from "@/lib/v2-route-guards";
import { warmRaceListCache } from "@/lib/race-list-prefetch";
import { useV2SiteHeaderHeight } from "@/lib/use-v2-site-header-height";
import { cn } from "@/lib/utils";

function isRaceDetailPath(pathname: string): boolean {
  return /^\/dev\/pro\/race\/[^/]+/.test(pathname);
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
          <div className="mx-auto w-full max-w-screen-xl space-y-2 px-4 py-3 md:px-8 md:py-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <Link
                  href="/dev/pro"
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
            "mx-auto w-full max-w-screen-xl min-w-0 flex-1 px-0 md:px-8",
            isRaceDetail ? "pb-12 md:pb-16" : "pt-4 pb-12 md:pt-6 md:pb-16",
          )}
        >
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
