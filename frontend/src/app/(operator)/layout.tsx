import type { Metadata } from "next";

import { auth } from "@/auth";
import { V2LayoutShell } from "@/components/v2/v2-layout-shell";
import { isDevUiEnabled } from "@/lib/dev-ui-config";

export const metadata: Metadata = {
  description: "本格運用と遊びモード",
};

/** セッション依存 UI のため静的生成しない（RSC ナビゲーション安定化） */
export const dynamic = "force-dynamic";

const authEnabled = Boolean(process.env.VANGUARD_INTERNAL_AUTH_SECRET?.trim());

export default async function V2Layout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const session = authEnabled ? await auth() : null;
  const isActiveAdmin =
    !authEnabled ||
    (session?.user?.role === "admin" && session.user.status === "active");
  const showAdminLink = isActiveAdmin;
  const showDevLink = isDevUiEnabled() && isActiveAdmin;

  return (
    <V2LayoutShell
      showLogout={authEnabled}
      showAdminLink={showAdminLink}
      showDevLink={showDevLink}
    >
      {children}
    </V2LayoutShell>
  );
}
