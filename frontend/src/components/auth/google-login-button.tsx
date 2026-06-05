"use client";

import { signIn } from "next-auth/react";

import { cn } from "@/lib/utils";

type GoogleLoginButtonProps = {
  redirectTo: string;
  className?: string;
};

/** Google ログイン（Auth.js · CSRF 付き API 経由）。Server Action だと PKCE Cookie がブラウザに付かず Configuration になる。 */
export function GoogleLoginButton({
  redirectTo,
  className,
}: GoogleLoginButtonProps) {
  const handleLogin = () => {
    void signIn("google", { callbackUrl: redirectTo });
  };

  return (
    <button
      type="button"
      onClick={handleLogin}
      className={cn(
        "bg-primary text-primary-foreground hover:bg-primary/90 w-full rounded-md px-4 py-2 text-sm font-medium",
        className,
      )}
    >
      Googleアカウントでログイン
    </button>
  );
}
