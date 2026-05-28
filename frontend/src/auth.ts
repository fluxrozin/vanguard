import NextAuth from "next-auth";
import Google from "next-auth/providers/google";

import { VANGUARD_INTERNAL_SECRET_HEADER } from "@/lib/vanguard-auth";

const INTERNAL_API_BASE =
  process.env.INTERNAL_API_BASE ?? "http://127.0.0.1:8000/api";

export type VanguardSessionUser = {
  id: string;
  email: string;
  name?: string | null;
  role: "admin" | "member";
  status: "pending" | "active" | "disabled";
};

declare module "next-auth" {
  interface Session {
    user: VanguardSessionUser;
  }

  interface User {
    role?: "admin" | "member";
    status?: "pending" | "active" | "disabled";
  }
}

declare module "@auth/core/jwt" {
  interface JWT {
    userId?: string;
    role?: "admin" | "member";
    status?: "pending" | "active" | "disabled";
  }
}

/** Google プロフィール未取得時の表示名（メールの @ より前）. */
function displayNameFromEmail(email: string): string {
  const local = email.split("@", 1)[0]?.trim();
  return local || email;
}

async function upsertOnLogin(email: string, displayName: string) {
  const secret = process.env.VANGUARD_INTERNAL_AUTH_SECRET ?? "";
  if (!secret) {
    throw new Error("VANGUARD_INTERNAL_AUTH_SECRET が未設定");
  }

  const res = await fetch(
    `${INTERNAL_API_BASE}/internal/auth/upsert-on-login`,
    {
      method: "POST",
      headers: {
        "content-type": "application/json",
        [VANGUARD_INTERNAL_SECRET_HEADER]: secret,
      },
      body: JSON.stringify({ email, display_name: displayName }),
      cache: "no-store",
    },
  );

  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    console.error(
      "[auth] upsert-on-login failed",
      res.status,
      detail.slice(0, 500),
    );
    return null;
  }

  return (await res.json()) as {
    user_id: string;
    email: string;
    display_name: string;
    role: "admin" | "member";
    status: "pending" | "active" | "disabled";
  };
}

export const { handlers, signIn, signOut, auth } = NextAuth({
  secret: process.env.AUTH_SECRET,
  trustHost: true,
  providers: [
    Google({
      clientId: process.env.GOOGLE_CLIENT_ID,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET,
      authorization: {
        params: {
          // profile スコープ（名前・写真）を要求しない — email のみ
          scope: "openid email",
        },
      },
      profile(profile) {
        return {
          id: profile.sub,
          email: profile.email,
        };
      },
    }),
  ],
  session: { strategy: "jwt" },
  pages: {
    signIn: "/login",
    error: "/auth/error",
  },
  callbacks: {
    async signIn({ user, account, profile }) {
      if (!user.email) {
        return false;
      }
      if (account?.provider === "google") {
        const googleProfile = profile as
          | { email_verified?: boolean }
          | undefined;
        if (googleProfile?.email_verified === false) {
          return false;
        }
      }
      const displayName = displayNameFromEmail(user.email);
      const body = await upsertOnLogin(user.email, displayName);
      if (!body) {
        return "/auth/error?error=UpsertFailed";
      }
      if (body.status === "disabled") {
        return false;
      }
      user.id = body.user_id;
      user.role = body.role;
      user.status = body.status;
      return true;
    },
    async jwt({ token, user }) {
      if (user) {
        token.userId = user.id;
        token.role = user.role ?? "member";
        token.status = user.status ?? "pending";
      }
      return token;
    },
    async session({ session, token }) {
      if (session.user && token.userId) {
        session.user.id = token.userId;
        session.user.role = token.role ?? "member";
        session.user.status = token.status ?? "pending";
      }
      return session;
    },
  },
});
