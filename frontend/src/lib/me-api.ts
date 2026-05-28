import { fetchJson } from "@/lib/api-client";

export type MeProfile = {
  user_id: string;
  email: string;
  display_name: string;
  role: "admin" | "member";
  status: "pending" | "active" | "disabled";
  kelly_bankroll_jpy: number;
  max_bet_per_race_jpy: number;
  max_bet_per_day_jpy: number;
};

export function fetchMeProfile(): Promise<MeProfile> {
  return fetchJson<MeProfile>("/me");
}

export function patchMeDisplayName(displayName: string): Promise<MeProfile> {
  return fetchJson<MeProfile>("/me", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ display_name: displayName }),
  });
}
