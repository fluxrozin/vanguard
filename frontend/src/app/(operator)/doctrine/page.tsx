"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/** 旧 /doctrine — ダッシュボード統合後の互換リダイレクト（/pro/doctrine も 301 で到達） */
export default function ProDoctrineRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace("/#doctrine-alignment");
  }, [router]);

  return null;
}
