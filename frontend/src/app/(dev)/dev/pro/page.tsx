"use client";

import { V2ProDashboardView } from "@/components/v2/v2-pro-dashboard-view";

export default function DevProDashboardPage() {
  return (
    <V2ProDashboardView
      readOnly
      showInternalMetrics
      title="Dev ホーム"
      description="週次サマリ + 内部 KPI（生 JSON）"
    />
  );
}
