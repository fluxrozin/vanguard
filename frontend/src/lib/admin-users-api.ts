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

export interface AdminPredictionHistoryPurgeResponse {
  user_id: string | null;
  pro_race_dirs_removed: number;
  pro_snapshots_removed: number;
  legacy_pro_race_dirs_removed: number;
  legacy_pro_snapshots_removed: number;
  play_sessions_cleared: number;
  play_snapshots_removed: number;
  total_snapshots_removed: number;
  failed_paths: string[];
}

export function purgeUserPredictionHistory(
  userId: string,
): Promise<AdminPredictionHistoryPurgeResponse> {
  return fetchJson<AdminPredictionHistoryPurgeResponse>(
    `/admin/users/${encodeURIComponent(userId)}/prediction-history/delete`,
    { method: "POST" },
  );
}

export function purgeAllUsersPredictionHistory(): Promise<AdminPredictionHistoryPurgeResponse> {
  return fetchJson<AdminPredictionHistoryPurgeResponse>(
    "/admin/prediction-history/delete",
    { method: "POST" },
  );
}

export function formatPurgeResultMessage(
  result: AdminPredictionHistoryPurgeResponse,
): string {
  const parts: string[] = [];
  if (result.pro_snapshots_removed > 0) {
    parts.push(`PRO ${result.pro_snapshots_removed} 件`);
  }
  if (result.play_snapshots_removed > 0) {
    parts.push(`PLAY ${result.play_snapshots_removed} 件`);
  }
  if (result.legacy_pro_snapshots_removed > 0) {
    parts.push(`legacy PRO ${result.legacy_pro_snapshots_removed} 件`);
  }
  if (parts.length === 0) {
    return "削除対象の予測履歴はなかった。";
  }
  return `予測履歴を削除した（${parts.join("、")}）。`;
}
