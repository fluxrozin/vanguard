"use client";

import Link from "next/link";
import { V2Nav } from "@/components/v2/v2-nav";

/** v2 配下のクライアントレイアウト（Server Layout から分離し RSC 境界を安定化）。 */
export function V2LayoutShell({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <div className="min-h-[calc(100vh-3.5rem)]">
      <header className="bg-card border-b">
        <div className="container mx-auto space-y-2 px-4 py-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Link
              href="/v2"
              className="text-lg font-bold tracking-tight hover:opacity-80"
            >
              Vanguard <span className="text-primary">v3</span>
            </Link>
            <p className="text-muted-foreground text-xs">
              P17 Stage 2（並走: /v2/*）
            </p>
          </div>
          <V2Nav />
        </div>
      </header>
      <div className="container mx-auto px-4 py-6">{children}</div>
    </div>
  );
}
