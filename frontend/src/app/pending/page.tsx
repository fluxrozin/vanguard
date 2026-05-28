import { auth } from "@/auth";
import { LogoutLink } from "@/components/auth/logout-link";

import { PendingProfileSection } from "@/app/pending/pending-profile";

export default async function PendingPage() {
  const session = await auth();

  return (
    <main className="mx-auto flex min-h-screen max-w-lg flex-col justify-center gap-6 px-6">
      <div className="space-y-2">
        <h1 className="text-2xl font-semibold tracking-tight">承認待ち</h1>
        <p className="text-muted-foreground text-sm">
          {session?.user?.email ?? "ログイン済み"}
          のアカウントは管理者の承認待ちである。
        </p>
      </div>
      <PendingProfileSection />
      <LogoutLink variant="button" />
    </main>
  );
}
