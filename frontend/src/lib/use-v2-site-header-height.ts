"use client";

import { useEffect, type RefObject } from "react";

const CSS_VAR = "--v2-site-header-height";

/**
 * グローバルナビ（`V2LayoutShell` / `DevLayoutShell` header）の実高を CSS 変数へ同期する。
 * レース詳細 sticky ヘッダの `top` ずれ・モバイル振動の原因となる固定 `top-16` を避ける。
 */
export function useV2SiteHeaderHeight(
  headerRef: RefObject<HTMLElement | null>,
): void {
  useEffect(() => {
    const el = headerRef.current;
    if (!el) return;

    const sync = (): void => {
      // offsetHeight: 整数 px・border 込み。ceil による過大計測で sticky 下に隙間が出るのを避ける。
      document.documentElement.style.setProperty(
        CSS_VAR,
        `${el.offsetHeight}px`,
      );
    };

    sync();
    const ro = new ResizeObserver(sync);
    ro.observe(el);
    window.addEventListener("resize", sync);

    return () => {
      ro.disconnect();
      window.removeEventListener("resize", sync);
    };
  }, [headerRef]);
}
