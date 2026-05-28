"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/** 旧 /dev/pro/doctrine — Dev ダッシュボード統合後の互換リダイレクト */
export default function DevProDoctrineRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace("/dev/pro?section=weekly#doctrine-alignment");
  }, [router]);

  return null;
}
