"use client";

import { createContext, useContext, type ReactNode } from "react";
import { usePlaySessionRecord } from "@/lib/use-v2-race-predict";
import { useV2Session } from "@/lib/use-v2-session";
import type { PlaySessionRecord } from "@/lib/types";

interface V2PlaySessionContextValue {
  record: PlaySessionRecord | null;
  remaining: number | null;
  loading: boolean;
  reload: () => void;
}

const V2PlaySessionContext = createContext<V2PlaySessionContextValue | null>(
  null,
);

/** 遊びモードのセッション状態を layout 配下で共有する。 */
export function V2PlaySessionProvider({ children }: { children: ReactNode }) {
  const session = useV2Session();
  const playSessionId = session?.playSessionId;
  const value = usePlaySessionRecord(playSessionId);

  return (
    <V2PlaySessionContext.Provider value={value}>
      {children}
    </V2PlaySessionContext.Provider>
  );
}

export function useV2PlaySession(): V2PlaySessionContextValue {
  const context = useContext(V2PlaySessionContext);
  if (context == null) {
    throw new Error(
      "useV2PlaySession は V2PlaySessionProvider 配下でのみ利用できる",
    );
  }
  return context;
}
