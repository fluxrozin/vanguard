import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { DevLayoutShell } from "@/components/v2/dev-layout-shell";
import { isDevUiEnabled } from "@/lib/dev-ui-config";

export const metadata: Metadata = {
  title: "Vanguard — Dev UI",
  description: "開発・障害調査用の閲覧専用 UI",
  robots: { index: false, follow: false },
};

export const dynamic = "force-dynamic";

export default function DevRootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  if (!isDevUiEnabled()) {
    notFound();
  }

  return <DevLayoutShell>{children}</DevLayoutShell>;
}
