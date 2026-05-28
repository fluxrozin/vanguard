"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

import { DevNav } from "@/components/v2/dev-nav";
import { V2HeaderModeBadge } from "@/components/v2/v2-header-mode-badge";
import { TooltipProvider } from "@/components/ui/tooltip";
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
  const isRaceDetail = isRaceDetailPath(pathname);

  return (
    <TooltipProvider>
      <div className="bg-background flex min-h-screen min-w-0 flex-col">
        <header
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
          <div className="mx-auto w-full max-w-screen-xl px-4 py-4 text-xs text-white/70 md:px-8">
            DEVモード — 閲覧専用
          </div>
        </footer>
      </div>
    </TooltipProvider>
  );
}
