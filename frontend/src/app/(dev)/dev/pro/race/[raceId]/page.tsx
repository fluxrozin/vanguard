"use client";

import { V2ProRaceDetailView } from "@/components/v2/v2-pro-race-detail-view";

export default function DevProRaceDetailPage() {
  return (
    <V2ProRaceDetailView
      raceBasePath="/dev/pro/race"
      readOnly
      showInternalMetrics
    />
  );
}
