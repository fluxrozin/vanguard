import Link from "next/link";

type AuthErrorPageProps = {
  searchParams: Promise<{ error?: string }>;
};

export default async function AuthErrorPage({
  searchParams,
}: AuthErrorPageProps) {
  const params = await searchParams;
  const error = params.error ?? "unknown";

  return (
    <main className="mx-auto flex min-h-screen max-w-lg flex-col justify-center gap-6 px-6">
      <div className="space-y-2">
        <h1 className="text-2xl font-semibold tracking-tight">
          ログインエラー
        </h1>
        <p className="text-muted-foreground text-sm">
          {error === "UpsertFailed"
            ? "ユーザー登録 API（upsert-on-login）に失敗した。NAS の api ログと VANGUARD_INTERNAL_AUTH_SECRET の一致を確認する。"
            : `認証に失敗したか、アカウントが無効化されている（${error}）。`}
        </p>
      </div>
      <Link
        href="/login"
        className="bg-primary text-primary-foreground inline-flex justify-center rounded-md px-4 py-2 text-sm font-medium"
      >
        ログイン画面へ
      </Link>
    </main>
  );
}
