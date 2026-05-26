"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { redirectV2Root } from "@/lib/v2-route-guards";

/** §9.2.1: 起動時は本格ホームへ。遊びセッション中のみ PLAY へ。 */
export default function V2RootRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    redirectV2Root(router);
  }, [router]);

  return <Skeleton className="h-40 w-full max-w-lg" />;
}
