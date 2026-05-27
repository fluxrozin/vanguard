"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { V2_PLAY_HOME_PATH } from "@/lib/v2-route-guards";

/** `/v2/play/settings` は廃止。レース選択へリダイレクトする。 */
export default function V2PlaySettingsRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace(V2_PLAY_HOME_PATH);
  }, [router]);

  return <Skeleton className="h-40 w-full" />;
}
