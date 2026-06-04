"use client";

import { useEffect } from "react";
import { V2PortfolioSettings } from "@/components/v2/v2-portfolio-settings";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";

export default function V2ProSettingsPage() {
  useEffect(() => {
    syncProSessionForRoute();
  }, []);

  return <V2PortfolioSettings />;
}
