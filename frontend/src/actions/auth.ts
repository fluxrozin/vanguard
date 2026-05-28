"use server";

import { signOut } from "@/auth";

/** Google セッションを終了しログイン画面へ遷移する. */
export async function logoutAction(): Promise<void> {
  await signOut({ redirectTo: "/login" });
}
