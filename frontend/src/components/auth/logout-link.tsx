"use client";

import { logoutAction } from "@/actions/auth";
import { cn } from "@/lib/utils";

type LogoutLinkProps = {
  /** PRO ヘッダ（白文字） / PLAY ヘッダ（ダーク文字） */
  inPlay?: boolean;
  /** ヘッダ用テキストリンク / ページ内ボタン */
  variant?: "link" | "button";
  className?: string;
};

/** ログアウト（Auth.js セッション破棄 → /login）. */
export function LogoutLink({
  inPlay = false,
  variant = "link",
  className,
}: LogoutLinkProps) {
  const linkClass = inPlay
    ? "text-neutral-900/70 hover:text-neutral-900"
    : "text-white/70 hover:text-white";

  if (variant === "button") {
    return (
      <form action={logoutAction} className={className}>
        <button
          type="submit"
          className="border-input hover:bg-accent w-full rounded-md border px-4 py-2 text-sm"
        >
          ログアウト
        </button>
      </form>
    );
  }

  return (
    <form action={logoutAction} className="inline">
      <button
        type="submit"
        className={cn("text-sm transition-colors", linkClass, className)}
      >
        ログアウト
      </button>
    </form>
  );
}
