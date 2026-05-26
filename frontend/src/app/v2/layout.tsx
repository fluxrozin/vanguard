import type { Metadata } from "next";
import { V2LayoutShell } from "@/components/v2/v2-layout-shell";

export const metadata: Metadata = {
  title: "Vanguard v3 — 運用 UI",
  description: "PRO / PLAY 2 vessel 運用 UI（P17 Stage 2）",
};

/** セッション依存 UI のため静的生成しない（RSC ナビゲーション安定化） */
export const dynamic = "force-dynamic";

export default function V2Layout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return <V2LayoutShell>{children}</V2LayoutShell>;
}
