"use client";

import { V2ProPerformanceDashboardView } from "@/components/v2/v2-pro-performance-dashboard-view";

export default function DevProPerformancePage() {
  return (
    <V2ProPerformanceDashboardView
      showExpandedMetrics
      title="性能ダッシュボード"
      description="Perf-1: 週次運用統計 + 券種別生値 + ローリング 8 週（Dev フル）"
    />
  );
}
