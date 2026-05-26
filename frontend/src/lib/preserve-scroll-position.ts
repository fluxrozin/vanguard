/** 出馬表セクション（V2RaceDetailLayout）の aria-label */
export const V2_ENTRY_TABLE_SECTION_LABEL = "出馬表";

export interface ScrollPositionSnapshot {
  windowY: number;
  entryScrollTop: number | null;
}

export function captureScrollPosition(): ScrollPositionSnapshot {
  const entrySection = document.querySelector<HTMLElement>(
    `[aria-label="${V2_ENTRY_TABLE_SECTION_LABEL}"]`,
  );
  return {
    windowY: window.scrollY,
    entryScrollTop: entrySection?.scrollTop ?? null,
  };
}

export function restoreScrollPosition(snapshot: ScrollPositionSnapshot): void {
  window.scrollTo({ top: snapshot.windowY, left: 0, behavior: "auto" });
  if (snapshot.entryScrollTop == null) {
    return;
  }
  const entrySection = document.querySelector<HTMLElement>(
    `[aria-label="${V2_ENTRY_TABLE_SECTION_LABEL}"]`,
  );
  if (entrySection) {
    entrySection.scrollTop = snapshot.entryScrollTop;
  }
}

/** レイアウト更新後にスクロール位置を復元する（削除ダイアログ閉鎖後など） */
export function restoreScrollPositionAfterUpdate(
  snapshot: ScrollPositionSnapshot,
): void {
  requestAnimationFrame(() => {
    restoreScrollPosition(snapshot);
    requestAnimationFrame(() => restoreScrollPosition(snapshot));
  });
}
