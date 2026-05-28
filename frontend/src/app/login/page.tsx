import { signIn } from "@/auth";

type LoginPageProps = {
  searchParams: Promise<{ callbackUrl?: string }>;
};

function resolveRedirectTo(callbackUrl: string | undefined): string {
  if (callbackUrl?.startsWith("/") && !callbackUrl.startsWith("//")) {
    return callbackUrl;
  }
  return "/pro";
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
      <form
        action={async () => {
          "use server";
          await signIn("google", { redirectTo });
        }}
      >
        <button
          type="submit"
          className="bg-primary text-primary-foreground hover:bg-primary/90 w-full rounded-md px-4 py-2 text-sm font-medium"
        >
          Googleアカウントでログイン
        </button>
      </form>
      <p className="text-muted-foreground text-center text-xs">
        初回ログイン後は管理者の承認が必要な場合がある
      </p>
    </main>
  );
}
