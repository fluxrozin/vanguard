"use client";

import { signOut } from "next-auth/react";

import { cn } from "@/lib/utils";

type LogoutLinkProps = {
  /** PRO ヘッダ（白文字） / PLAY ヘッダ（ダーク文字） */
  inPlay?: boolean;
  /** ヘッダ用テキストリンク / ページ内ボタン */
  variant?: "link" | "button";
  className?: string;
};

/** ログアウト（Auth.js セッション破棄 → /login）. Server Action を使わず CSRF 付き API 経由で行う. */
export function LogoutLink({
  inPlay = false,
  variant = "link",
  className,
}: LogoutLinkProps) {
  const linkClass = inPlay
    ? "text-neutral-900/70 hover:text-neutral-900"
    : "text-white/70 hover:text-white";

  const handleLogout = () => {
    void signOut({ redirectTo: "/login" });
  };

  if (variant === "button") {
    return (
      <button
        type="button"
        onClick={handleLogout}
        className={cn(
          "border-input hover:bg-accent w-full rounded-md border px-4 py-2 text-sm",
          className,
        )}
      >
        ログアウト
      </button>
    );
  }

  return (
    <button
      type="button"
      onClick={handleLogout}
      className={cn("text-sm transition-colors", linkClass, className)}
    >
      ログアウト
    </button>
  );
}
