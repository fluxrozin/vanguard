"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { V2Nav } from "@/components/v2/v2-nav";
import { cn } from "@/lib/utils";

type Vessel = "pro" | "play";

function detectVesselFromPathname(pathname: string): Vessel {
  return pathname.startsWith("/v2/play") ? "play" : "pro";
}

/**
 * `/v2/*` 配下のクライアントレイアウト。Server Layout から分離し RSC 境界を安定化する。
 *
 * Stage 3b §5.1: ヘッダ帯背景を vessel 色に切り替え (PRO=ネイビー白文字 / PLAY=コーラル黒文字)、
 * 本体コンテナはモバイルで edge-to-edge (`w-full px-0`)、PC で `max-w-screen-xl mx-auto px-6 md:px-8`
 * を採用する。モバイル時はヘッダが `sticky top-0` で常時可視となる。
 */
export function V2LayoutShell({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const pathname = usePathname();
  const vessel = detectVesselFromPathname(pathname);
  const isPlay = vessel === "play";

  return (
    <div className="min-h-[calc(100vh-3.5rem)]">
      <header
        className={cn(
          "sticky top-0 z-40 border-b shadow-sm",
          isPlay
            ? "bg-vg-play-primary text-vg-play-on-primary border-transparent"
            : "bg-vg-pro-primary text-vg-pro-on-primary border-transparent",
        )}
      >
        <div className="mx-auto w-full max-w-screen-xl space-y-2 px-4 py-4 md:px-8">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Link
              href={isPlay ? "/v2/play" : "/v2/pro"}
              className="text-lg font-bold tracking-tight transition-opacity hover:opacity-80"
            >
              Vanguard
              {isPlay ? (
                <span className="ml-2 text-xs font-medium opacity-80">
                  遊びモード
                </span>
              ) : null}
            </Link>
          </div>
          <V2Nav vessel={vessel} />
        </div>
      </header>
      {/*
       * モバイルは `px-4` の最小余白を残しつつ、PC で `max-w-screen-xl mx-auto px-8` の中央寄せに切り替える。
       * リスト系コンポーネントはこのコンテナの内側で `.list-edge` または `-mx-4 md:mx-0` を使うことで
       * モバイル時のみ画面端まで広げる (Stage 3b §3.3.3)。
       */}
      <div className="mx-auto w-full max-w-screen-xl px-4 py-6 md:px-8">
        {children}
      </div>
    </div>
  );
}
