"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";

import {
  isPerformanceSection,
  V2ProPerformanceDashboardView,
} from "@/components/v2/v2-pro-performance-dashboard-view";
import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import type { DashboardSectionId } from "@/constants/dashboard-ui-labels";
import { Skeleton } from "@/components/ui/skeleton";

function DevDashboardContent() {
  const searchParams = useSearchParams();
  const sectionParam = searchParams.get("section");
  const initialSection: DashboardSectionId = isPerformanceSection(sectionParam)
    ? sectionParam
    : "weekly";

  return (
    <V2ProPerformanceDashboardView
      key={initialSection}
      showExpandedMetrics
      showDevOpsPanels
      initialSection={initialSection}
      title={DASHBOARD_COPY.pageTitle}
      description={DASHBOARD_COPY.devPageDescription}
    />
  );
}

export default function DevProDashboardPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-6 px-4 md:px-0">
          <Skeleton className="h-10 w-64" />
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-48 w-full" />
        </div>
      }
    >
      <DevDashboardContent />
    </Suspense>
  );
}
