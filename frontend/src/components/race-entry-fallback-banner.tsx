import type { RaceEntryFallbackNotice } from "@/lib/race-entry-display";

const NOTICE_COPY: Record<Exclude<RaceEntryFallbackNotice, "none">, string> = {
  partial_odds:
    "当時の出馬表の一部のみ復元している。オッズは参照時点に合わせたが、馬体重・着順等は最新データである。",
  unavailable:
    "当時の出馬表は復元できない。最新データを表示している（見出しの時刻は予測実行時刻）。",
};

type RaceEntryFallbackBannerProps = {
  notice: RaceEntryFallbackNotice;
};

export function RaceEntryFallbackBanner({
  notice,
}: RaceEntryFallbackBannerProps) {
  if (notice === "none") {
    return null;
  }
  return (
    <p
      className="text-muted-foreground mb-2 px-4 text-xs md:px-0"
      role="status"
      data-testid="race-entry-fallback-banner"
    >
      {NOTICE_COPY[notice]}
    </p>
  );
}
