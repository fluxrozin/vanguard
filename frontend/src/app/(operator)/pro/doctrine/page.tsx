"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/** 旧 /pro/doctrine — ダッシュボード統合後の互換リダイレクト */
export default function ProDoctrineRedirectPage() {
  const router = useRouter();

  useEffect(() => {
    router.replace("/pro#doctrine-alignment");
  }, [router]);

  return null;
}
