import { randomUUID } from "node:crypto";

export const VANGUARD_AUTH_HEADER = "X-Vanguard-Auth";
export const VANGUARD_INTERNAL_SECRET_HEADER = "X-Vanguard-Internal-Secret";

export type VanguardAuthPayload = {
  user_id: string;
  email: string;
  role: "admin" | "member";
  status: "pending" | "active" | "disabled";
  exp: number;
  jti: string;
};

export function buildVanguardAuthPayload(input: {
  user_id: string;
  email: string;
  role: "admin" | "member";
  status: "pending" | "active" | "disabled";
  ttlSeconds?: number;
}): VanguardAuthPayload {
  const ttlSeconds = input.ttlSeconds ?? 300;
  return {
    user_id: input.user_id,
    email: input.email,
    role: input.role,
    status: input.status,
    exp: Math.floor(Date.now() / 1000) + ttlSeconds,
    jti: randomUUID().replace(/-/g, ""),
  };
}
