"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { V2_PLAY_HOME_PATH } from "@/lib/v2-route-guards";

/** `/v2/play` はレース選択へリダイレクトする（残額専用ハブは廃止）。 */
export default function V2PlayRootRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace(V2_PLAY_HOME_PATH);
  }, [router]);

  return <Skeleton className="h-40 w-full" />;
}
