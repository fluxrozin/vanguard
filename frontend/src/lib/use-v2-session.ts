"use client";

import { useSyncExternalStore } from "react";
import { readV2Session, type V2SessionState } from "@/lib/v2-session";

function subscribeV2Session(onStoreChange: () => void): () => void {
  const handler = () => onStoreChange();
  window.addEventListener("v2-session-change", handler);
  return () => window.removeEventListener("v2-session-change", handler);
}

function getV2SessionSnapshot(): V2SessionState | null {
  return readV2Session();
}

function getV2SessionServerSnapshot(): V2SessionState | null {
  return null;
}

/** SSR と hydration で sessionStorage を読まず、クライアント確定後に同期する。 */
export function useV2Session(): V2SessionState | null {
  return useSyncExternalStore(
    subscribeV2Session,
    getV2SessionSnapshot,
    getV2SessionServerSnapshot,
  );
}
