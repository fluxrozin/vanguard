import { fetchJson } from "@/lib/api-client";

export type AdminUserRole = "admin" | "member";
export type AdminUserStatus = "pending" | "active" | "disabled";

export interface AdminUserItem {
  user_id: string;
  email: string;
  display_name: string;
  role: AdminUserRole;
  status: AdminUserStatus;
  kelly_bankroll_jpy: number;
  max_bet_per_race_jpy: number;
  max_bet_per_day_jpy: number;
  created_at: string;
  last_login_at: string | null;
}

export interface AdminUserListResponse {
  users: AdminUserItem[];
}

export interface AdminUserApproveRequest {
  kelly_bankroll_jpy: number;
  max_bet_per_race_jpy: number;
  max_bet_per_day_jpy: number;
  role?: AdminUserRole;
}

/** 承認ダイアログの初期値（バックエンド既定と一致） */
export const DEFAULT_APPROVE_BUDGET: AdminUserApproveRequest = {
  kelly_bankroll_jpy: 857_000,
  max_bet_per_race_jpy: 5_000,
  max_bet_per_day_jpy: 180_000,
  role: "member",
};

export function fetchAdminUsers(
  status?: AdminUserStatus,
): Promise<AdminUserListResponse> {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return fetchJson<AdminUserListResponse>(`/admin/users${query}`);
}

export function approveAdminUser(
  userId: string,
  body: AdminUserApproveRequest,
): Promise<AdminUserItem> {
  return fetchJson<AdminUserItem>(`/admin/users/${userId}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export function rejectAdminUser(userId: string): Promise<AdminUserItem> {
  return fetchJson<AdminUserItem>(`/admin/users/${userId}/reject`, {
    method: "POST",
  });
}

export function disableAdminUser(userId: string): Promise<AdminUserItem> {
  return fetchJson<AdminUserItem>(`/admin/users/${userId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ disable: true }),
  });
}
