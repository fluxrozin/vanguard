import type { ReactNode } from "react";

/** webui-guide §9.8.6 — モバイル縦積み / PC 2 カラム（出馬表 | 予測パネル） */
interface V2RaceDetailLayoutProps {
  toolbar?: ReactNode;
  raceHeader: ReactNode;
  entryTable: ReactNode;
  predictionPanel: ReactNode;
}

export function V2RaceDetailLayout({
  toolbar,
  raceHeader,
  entryTable,
  predictionPanel,
}: V2RaceDetailLayoutProps) {
  return (
    <div className="space-y-6">
      {toolbar}

      {raceHeader}

      <div className="flex flex-col gap-6 lg:grid lg:grid-cols-2 lg:items-start lg:gap-8">
        <section
          aria-label="出馬表"
          className="min-w-0 lg:max-h-[calc(100vh-12rem)] lg:overflow-y-auto lg:overscroll-contain lg:pr-1"
        >
          <h3 className="mb-3 text-lg font-semibold">出馬表</h3>
          {entryTable}
        </section>

        <section
          aria-label="予測"
          className="min-w-0 space-y-6 lg:sticky lg:top-4"
        >
          {predictionPanel}
        </section>
      </div>
    </div>
  );
}
