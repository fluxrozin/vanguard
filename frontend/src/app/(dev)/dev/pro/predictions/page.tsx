"use client";

import Link from "next/link";

import { V2ProPredictionsPage } from "@/components/v2/v2-pro-predictions-page";
import { Button } from "@/components/ui/button";

export default function DevProPredictionsPage() {
  return (
    <div className="space-y-4">
      <V2ProPredictionsPage readOnly raceDetailBasePath="/dev/pro/race" />
      <div className="flex flex-wrap gap-2 px-4 md:px-0">
        <Button variant="outline" size="sm" asChild>
          <Link href="/dev/pro">Dev ホームへ</Link>
        </Button>
        <Button variant="outline" size="sm" asChild>
          <Link href="/dev/pro/races">レース一覧へ</Link>
        </Button>
      </div>
    </div>
  );
}
