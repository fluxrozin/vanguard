"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { V2PortfolioSettings } from "@/components/v2/v2-portfolio-settings";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";

export default function V2ProSettingsPage() {
  const router = useRouter();

  useEffect(() => {
    syncProSessionForRoute(router);
  }, [router]);

  return <V2PortfolioSettings />;
}
