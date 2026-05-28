"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { V2ProPredictionsPage } from "@/components/v2/v2-pro-predictions-page";
import { Button } from "@/components/ui/button";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";

export default function V2ProPredictionsRoutePage() {
  const router = useRouter();

  useEffect(() => {
    syncProSessionForRoute(router);
  }, [router]);

  return (
    <div className="space-y-4">
      <V2ProPredictionsPage />
      <div className="flex flex-wrap gap-2 px-4 md:px-0">
        <Button variant="outline" size="sm" asChild>
          <Link href="/pro">ダッシュボードへ</Link>
        </Button>
        <Button variant="outline" size="sm" asChild>
          <Link href="/pro/races">レース一覧へ</Link>
        </Button>
      </div>
    </div>
  );
}
