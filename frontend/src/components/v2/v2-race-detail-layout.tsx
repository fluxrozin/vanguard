import type { ReactNode } from "react";
import { RaceEntryFallbackBanner } from "@/components/race-entry-fallback-banner";
import { RaceEntryTableSectionHeading } from "@/components/race-entry-table-section-heading";
import type { RaceEntryFallbackNotice } from "@/lib/race-entry-display";

/**
 * 1 レース画面の 2 カラム配置 (webui-guide §9.8.6) +
 * モバイル edge-to-edge (Stage 3b §3.3.3 / §5.1)。
 *
 * - モバイル: 縦積み + 出馬表セクションを画面端まで広げる（親 shell が px-0）。
 * - PC (lg+): 出馬表 / 予測パネルを 2 カラムにし、予測パネルは sticky で追従する。
 *   ページ全体を縦スクロールとし、出馬表セクション内のネスト scroll は設けない（ホイール捕捉防止）。
 * - Dev UI (`denseTwoColumn`): 最小マージン + `md+` で 2 カラム（§9.11 デスクトップ専用）。
 */
interface V2RaceDetailLayoutProps {
  raceHeader: ReactNode;
  entryTable: ReactNode;
  predictionPanel: ReactNode;
  /** 出馬表見出しの括弧書き（表示中 run の snapshot_at 等） */
  entryTableHeadingParenthetical?: string;
  /** 旧スナップショット向けフォールバック注意 */
  entryTableFallbackNotice?: RaceEntryFallbackNotice;
  /** 2 カラムにせず出馬表→予測を縦積み */
  singleColumn?: boolean;
  /** Dev: 左右マージン最小 + md から 2 カラム */
  denseTwoColumn?: boolean;
  /** 出馬表・予測の上に横断表示するツールバー（Dev dry-run 切替等） */
  topToolbar?: ReactNode;
}

export function V2RaceDetailLayout({
  raceHeader,
  entryTable,
  predictionPanel,
  entryTableHeadingParenthetical = "",
  entryTableFallbackNotice = "none",
  singleColumn = false,
  denseTwoColumn = false,
  topToolbar,
}: V2RaceDetailLayoutProps) {
  const bodyGridClass = denseTwoColumn
    ? "flex flex-col gap-3 md:grid md:grid-cols-2 md:items-start md:gap-3"
    : singleColumn
      ? "flex flex-col gap-6"
      : "flex flex-col gap-6 lg:grid lg:grid-cols-2 lg:items-start lg:gap-8";

  const predictionSectionClass = denseTwoColumn
    ? "min-w-0 space-y-4 md:sticky md:top-[calc(var(--v2-site-header-height)+0.5rem)] md:z-10 md:max-h-[calc(100vh-var(--v2-site-header-height)-1rem)] md:overflow-y-auto"
    : singleColumn
      ? "min-w-0 space-y-5 md:space-y-6"
      : "min-w-0 space-y-5 md:space-y-6 lg:sticky lg:top-[calc(var(--v2-site-header-height)+1rem)] lg:z-10";

  const headingPadding = denseTwoColumn ? "px-0" : "px-4 md:px-0";

  return (
    <div className={denseTwoColumn ? "space-y-3" : "space-y-6"}>
      {raceHeader}

      {topToolbar}

      <div className={bodyGridClass}>
        <section
          aria-label="出馬表"
          className={singleColumn ? "w-full" : "w-full min-w-0"}
        >
          <RaceEntryTableSectionHeading
            headingParenthetical={entryTableHeadingParenthetical}
            className={headingPadding}
          />
          <RaceEntryFallbackBanner notice={entryTableFallbackNotice} />
          {entryTable}
        </section>

        <section aria-label="予測" className={predictionSectionClass}>
          {predictionPanel}
        </section>
      </div>
    </div>
  );
}
