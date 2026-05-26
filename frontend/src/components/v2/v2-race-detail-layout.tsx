import type { ReactNode } from "react";

/**
 * 1 レース画面の 2 カラム配置 (webui-guide §9.8.6) +
 * モバイル edge-to-edge (Stage 3b §3.3.3 / §5.1)。
 *
 * - モバイル: 縦積み + 出馬表セクションを画面端まで広げる（親 shell が px-0）。
 * - PC (lg+): 出馬表 / 予測パネルを 2 カラムにし、予測パネルは sticky で追従する。
 *   ページ全体を縦スクロールとし、出馬表セクション内のネスト scroll は設けない（ホイール捕捉防止）。
 */
interface V2RaceDetailLayoutProps {
  raceHeader: ReactNode;
  entryTable: ReactNode;
  predictionPanel: ReactNode;
}

export function V2RaceDetailLayout({
  raceHeader,
  entryTable,
  predictionPanel,
}: V2RaceDetailLayoutProps) {
  return (
    <div className="space-y-6">
      {raceHeader}

      <div className="flex flex-col gap-6 lg:grid lg:grid-cols-2 lg:items-start lg:gap-8">
        <section aria-label="出馬表" className="w-full min-w-0">
          <h3 className="mb-3 px-4 text-lg font-semibold md:px-0">出馬表</h3>
          {entryTable}
        </section>

        <section
          aria-label="予測"
          className="min-w-0 space-y-0 md:space-y-6 lg:sticky lg:top-[calc(var(--v2-site-header-height)+1rem)] lg:z-10"
        >
          {predictionPanel}
        </section>
      </div>
    </div>
  );
}
