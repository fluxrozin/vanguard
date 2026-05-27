"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { redirectAppRoot } from "@/lib/v2-route-guards";

/** §9.2.1: 起動時は本格ホームへ。遊びセッション中のみ PLAY へ。 */
export default function AppRootRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    redirectAppRoot(router);
  }, [router]);

  return <Skeleton className="h-40 w-full max-w-lg" />;
}
