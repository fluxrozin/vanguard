"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { V2PortfolioSettings } from "@/components/v2/v2-portfolio-settings";
import { readV2Session } from "@/lib/v2-session";

export default function V2ProSettingsPage() {
  const router = useRouter();

  useEffect(() => {
    const session = readV2Session();
    if (!session || session.vessel !== "pro") {
      router.replace("/v2");
    }
  }, [router]);

  return <V2PortfolioSettings />;
}
