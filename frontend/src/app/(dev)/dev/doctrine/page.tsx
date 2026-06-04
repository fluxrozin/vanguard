"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/** 旧 /dev/doctrine — Dev ダッシュボード統合後の互換リダイレクト（/dev/pro/doctrine も 301 で到達） */
export default function DevProDoctrineRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace("/dev?section=weekly#doctrine-alignment");
  }, [router]);

  return null;
}
