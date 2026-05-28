import { createHmac } from "node:crypto";

import type { VanguardAuthPayload } from "@/lib/vanguard-auth";

function b64urlEncode(raw: string): string {
  return Buffer.from(raw, "utf8").toString("base64url").replace(/=+$/, "");
}

/** FastAPI 向け HMAC 署名付き identity ヘッダを生成する（Node.js runtime 専用）. */
export function signVanguardAuthHeader(
  payload: VanguardAuthPayload,
  secret: string,
): string {
  const payloadJson = JSON.stringify(payload);
  const payloadB64 = b64urlEncode(payloadJson);
  const signature = createHmac("sha256", secret)
    .update(payloadB64)
    .digest("hex");
  return `${payloadB64}.${signature}`;
}
