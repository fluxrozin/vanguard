import { GoogleLoginButton } from "@/components/auth/google-login-button";

type LoginPageProps = {
  searchParams: Promise<{ callbackUrl?: string }>;
};

function resolveRedirectTo(callbackUrl: string | undefined): string {
  if (callbackUrl?.startsWith("/") && !callbackUrl.startsWith("//")) {
    return callbackUrl;
  }
  return "/";
}

export default async function LoginPage({ searchParams }: LoginPageProps) {
  const params = await searchParams;
  const redirectTo = resolveRedirectTo(params.callbackUrl);

  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-6 px-6">
      <div className="space-y-2 text-center">
        <h1 className="text-2xl font-semibold tracking-tight">Vanguard</h1>
        <p className="text-muted-foreground text-sm">
          競馬予測・投票判断支援システム
        </p>
      </div>
      <GoogleLoginButton redirectTo={redirectTo} />
      <p className="text-muted-foreground text-center text-xs">
        初回ログイン後は管理者の承認が必要な場合がある
      </p>
    </main>
  );
}
