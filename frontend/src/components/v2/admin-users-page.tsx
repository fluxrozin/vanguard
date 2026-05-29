"use client";

import { useCallback, useEffect, useState } from "react";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  DEFAULT_APPROVE_BUDGET,
  type AdminUserApproveRequest,
  type AdminUserItem,
  approveAdminUser,
  disableAdminUser,
  fetchAdminUsers,
  formatPurgeResultMessage,
  purgeAllUsersPredictionHistory,
  purgeUserPredictionHistory,
  rejectAdminUser,
} from "@/lib/admin-users-api";
import { ApiClientError } from "@/lib/api-client";

function formatDateTime(iso: string | null): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString("ja-JP");
  } catch {
    return iso;
  }
}

function roleLabel(role: AdminUserItem["role"]): string {
  return role === "admin" ? "管理者" : "メンバー";
}

interface ApproveDialogState {
  user: AdminUserItem;
  budget: AdminUserApproveRequest;
}

/** マルチユーザー台帳 — pending 承認・拒否、active 無効化 */
export function AdminUsersPage() {
  const [pendingUsers, setPendingUsers] = useState<AdminUserItem[]>([]);
  const [activeUsers, setActiveUsers] = useState<AdminUserItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [approveDialog, setApproveDialog] = useState<ApproveDialogState | null>(
    null,
  );
  const [rejectTarget, setRejectTarget] = useState<AdminUserItem | null>(null);
  const [disableTarget, setDisableTarget] = useState<AdminUserItem | null>(
    null,
  );
  const [purgeUserTarget, setPurgeUserTarget] = useState<AdminUserItem | null>(
    null,
  );
  const [purgeAllOpen, setPurgeAllOpen] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [acting, setActing] = useState(false);

  const applyUserLists = useCallback(
    (pending: AdminUserItem[], active: AdminUserItem[]) => {
      setPendingUsers(pending);
      setActiveUsers(active);
    },
    [],
  );

  const parseLoadError = useCallback((e: unknown): string => {
    if (e instanceof ApiClientError) {
      return e.detail?.message ?? e.message;
    }
    if (e instanceof Error) {
      return e.message;
    }
    return "読み込みに失敗した";
  }, []);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [pending, active] = await Promise.all([
        fetchAdminUsers("pending"),
        fetchAdminUsers("active"),
      ]);
      applyUserLists(pending.users, active.users);
    } catch (e) {
      setError(parseLoadError(e));
    } finally {
      setLoading(false);
    }
  }, [applyUserLists, parseLoadError]);

  useEffect(() => {
    let canceled = false;
    void Promise.all([fetchAdminUsers("pending"), fetchAdminUsers("active")])
      .then(([pending, active]) => {
        if (!canceled) {
          applyUserLists(pending.users, active.users);
        }
      })
      .catch((e) => {
        if (!canceled) {
          setError(parseLoadError(e));
        }
      })
      .finally(() => {
        if (!canceled) {
          setLoading(false);
        }
      });
    return () => {
      canceled = true;
    };
  }, [applyUserLists, parseLoadError]);

  const openApprove = (user: AdminUserItem) => {
    setApproveDialog({
      user,
      budget: {
        kelly_bankroll_jpy: user.kelly_bankroll_jpy,
        max_bet_per_race_jpy: user.max_bet_per_race_jpy,
        max_bet_per_day_jpy: user.max_bet_per_day_jpy,
        role: user.role === "admin" ? "admin" : DEFAULT_APPROVE_BUDGET.role,
      },
    });
  };

  const runApprove = async () => {
    if (!approveDialog) return;
    setActing(true);
    try {
      await approveAdminUser(approveDialog.user.user_id, approveDialog.budget);
      setApproveDialog(null);
      await reload();
    } catch (e) {
      setError(e instanceof Error ? e.message : "承認に失敗した");
    } finally {
      setActing(false);
    }
  };

  const runReject = async () => {
    if (!rejectTarget) return;
    setActing(true);
    try {
      await rejectAdminUser(rejectTarget.user_id);
      setRejectTarget(null);
      await reload();
    } catch (e) {
      setError(e instanceof Error ? e.message : "拒否に失敗した");
    } finally {
      setActing(false);
    }
  };

  const runDisable = async () => {
    if (!disableTarget) return;
    setActing(true);
    try {
      await disableAdminUser(disableTarget.user_id);
      setDisableTarget(null);
      await reload();
    } catch (e) {
      setError(e instanceof Error ? e.message : "無効化に失敗した");
    } finally {
      setActing(false);
    }
  };

  const runPurgeUser = async () => {
    if (!purgeUserTarget) return;
    const targetEmail = purgeUserTarget.email;
    const targetUserId = purgeUserTarget.user_id;
    setActing(true);
    setError(null);
    setSuccessMessage(null);
    try {
      const result = await purgeUserPredictionHistory(targetUserId);
      setPurgeUserTarget(null);
      setSuccessMessage(`${targetEmail}: ${formatPurgeResultMessage(result)}`);
    } catch (e) {
      setError(
        e instanceof ApiClientError
          ? (e.detail?.message ?? e.message)
          : e instanceof Error
            ? e.message
            : "予測履歴の削除に失敗した",
      );
    } finally {
      setActing(false);
    }
  };

  const runPurgeAll = async () => {
    setActing(true);
    setError(null);
    setSuccessMessage(null);
    try {
      const result = await purgeAllUsersPredictionHistory();
      setPurgeAllOpen(false);
      setSuccessMessage(formatPurgeResultMessage(result));
    } catch (e) {
      setError(
        e instanceof ApiClientError
          ? (e.detail?.message ?? e.message)
          : e instanceof Error
            ? e.message
            : "予測履歴の一括削除に失敗した",
      );
    } finally {
      setActing(false);
    }
  };

  const inputClassName =
    "border-input bg-background w-full rounded-md border px-3 py-2 text-sm";

  return (
    <div className="space-y-6 px-4 md:px-0">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">ユーザー管理</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          承認待ちアカウントの承認・拒否、有効ユーザーの無効化、予測履歴の一括削除を行う。
        </p>
      </div>

      {successMessage ? (
        <p
          className="text-sm text-emerald-700 dark:text-emerald-400"
          role="status"
        >
          {successMessage}
        </p>
      ) : null}

      {error ? (
        <p className="text-destructive text-sm" role="alert">
          {error}
        </p>
      ) : null}

      <Card variant="edge">
        <CardHeader>
          <CardTitle>予測履歴（全ユーザー）</CardTitle>
          <CardDescription>
            全ユーザーの PRO 予測・PLAY 予測・マルチユーザー化前の legacy PRO
            予測をディスクから削除する。PLAY セッションの残額・状態は残る。
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button
            type="button"
            variant="destructive"
            size="sm"
            disabled={acting}
            onClick={() => setPurgeAllOpen(true)}
          >
            全ユーザーの予測履歴を削除
          </Button>
        </CardContent>
      </Card>

      <Card variant="edge">
        <CardHeader>
          <CardTitle>承認待ち</CardTitle>
          <CardDescription>
            初回ログイン後、管理者の承認が必要なユーザー。
          </CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-muted-foreground text-sm">読み込み中…</p>
          ) : pendingUsers.length === 0 ? (
            <p className="text-muted-foreground text-sm">
              承認待ちのユーザーはいない。
            </p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>メール</TableHead>
                  <TableHead>表示名</TableHead>
                  <TableHead>登録日時</TableHead>
                  <TableHead className="text-right">操作</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {pendingUsers.map((user) => (
                  <TableRow key={user.user_id}>
                    <TableCell className="font-mono text-xs">
                      {user.email}
                    </TableCell>
                    <TableCell>{user.display_name}</TableCell>
                    <TableCell className="text-muted-foreground text-xs">
                      {formatDateTime(user.created_at)}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex flex-wrap justify-end gap-2">
                        <Button
                          type="button"
                          size="sm"
                          onClick={() => openApprove(user)}
                        >
                          承認
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => setRejectTarget(user)}
                        >
                          拒否
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <Card variant="edge">
        <CardHeader>
          <CardTitle>有効ユーザー</CardTitle>
          <CardDescription>承認済みで利用可能なアカウント。</CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-muted-foreground text-sm">読み込み中…</p>
          ) : activeUsers.length === 0 ? (
            <p className="text-muted-foreground text-sm">
              有効なユーザーはいない。
            </p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>メール</TableHead>
                  <TableHead>表示名</TableHead>
                  <TableHead>ロール</TableHead>
                  <TableHead>最終ログイン</TableHead>
                  <TableHead className="text-right">操作</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {activeUsers.map((user) => (
                  <TableRow key={user.user_id}>
                    <TableCell className="font-mono text-xs">
                      {user.email}
                    </TableCell>
                    <TableCell>{user.display_name}</TableCell>
                    <TableCell>{roleLabel(user.role)}</TableCell>
                    <TableCell className="text-muted-foreground text-xs">
                      {formatDateTime(user.last_login_at)}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex flex-wrap justify-end gap-2">
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => setPurgeUserTarget(user)}
                        >
                          予測履歴削除
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => setDisableTarget(user)}
                        >
                          無効化
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <AlertDialog
        open={approveDialog != null}
        onOpenChange={(open) => {
          if (!open) setApproveDialog(null);
        }}
      >
        <AlertDialogContent className="max-w-md">
          <AlertDialogHeader>
            <AlertDialogTitle>ユーザーを承認</AlertDialogTitle>
            <AlertDialogDescription>
              {approveDialog?.user.email} を有効化する。初期予算を設定する。
            </AlertDialogDescription>
          </AlertDialogHeader>
          {approveDialog ? (
            <div className="grid gap-3 py-2">
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  総資金（円）
                </span>
                <input
                  type="number"
                  min={1}
                  className={inputClassName}
                  value={approveDialog.budget.kelly_bankroll_jpy}
                  onChange={(e) =>
                    setApproveDialog({
                      ...approveDialog,
                      budget: {
                        ...approveDialog.budget,
                        kelly_bankroll_jpy: Number(e.target.value),
                      },
                    })
                  }
                />
              </label>
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  1 レース上限（円）
                </span>
                <input
                  type="number"
                  min={100}
                  className={inputClassName}
                  value={approveDialog.budget.max_bet_per_race_jpy}
                  onChange={(e) =>
                    setApproveDialog({
                      ...approveDialog,
                      budget: {
                        ...approveDialog.budget,
                        max_bet_per_race_jpy: Number(e.target.value),
                      },
                    })
                  }
                />
              </label>
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">
                  1 日上限（円）
                </span>
                <input
                  type="number"
                  min={100}
                  className={inputClassName}
                  value={approveDialog.budget.max_bet_per_day_jpy}
                  onChange={(e) =>
                    setApproveDialog({
                      ...approveDialog,
                      budget: {
                        ...approveDialog.budget,
                        max_bet_per_day_jpy: Number(e.target.value),
                      },
                    })
                  }
                />
              </label>
              <label className="block text-sm">
                <span className="text-muted-foreground mb-1 block">ロール</span>
                <select
                  className={inputClassName}
                  value={approveDialog.budget.role ?? "member"}
                  onChange={(e) =>
                    setApproveDialog({
                      ...approveDialog,
                      budget: {
                        ...approveDialog.budget,
                        role: e.target.value as "admin" | "member",
                      },
                    })
                  }
                >
                  <option value="member">メンバー</option>
                  <option value="admin">管理者</option>
                </select>
              </label>
            </div>
          ) : null}
          <AlertDialogFooter>
            <AlertDialogCancel disabled={acting}>キャンセル</AlertDialogCancel>
            <AlertDialogAction
              disabled={acting}
              onClick={() => void runApprove()}
            >
              承認する
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog
        open={rejectTarget != null}
        onOpenChange={(open) => {
          if (!open) setRejectTarget(null);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>申請を拒否</AlertDialogTitle>
            <AlertDialogDescription>
              {rejectTarget?.email}{" "}
              を無効化する。同一メールでの再ログインはできなくなる。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={acting}>キャンセル</AlertDialogCancel>
            <AlertDialogAction
              disabled={acting}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={() => void runReject()}
            >
              拒否する
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog
        open={purgeUserTarget != null}
        onOpenChange={(open) => {
          if (!open) setPurgeUserTarget(null);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>予測履歴を削除</AlertDialogTitle>
            <AlertDialogDescription>
              {purgeUserTarget?.email} の PRO / PLAY
              予測履歴をすべて削除する。元に戻せない。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={acting}>キャンセル</AlertDialogCancel>
            <AlertDialogAction
              disabled={acting}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={() => void runPurgeUser()}
            >
              削除する
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog
        open={purgeAllOpen}
        onOpenChange={(open) => {
          if (!open) setPurgeAllOpen(false);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>全ユーザーの予測履歴を削除</AlertDialogTitle>
            <AlertDialogDescription>
              すべてのユーザーの PRO / PLAY 予測履歴と legacy PRO
              予測を削除する。元に戻せない。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={acting}>キャンセル</AlertDialogCancel>
            <AlertDialogAction
              disabled={acting}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={() => void runPurgeAll()}
            >
              すべて削除する
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog
        open={disableTarget != null}
        onOpenChange={(open) => {
          if (!open) setDisableTarget(null);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>ユーザーを無効化</AlertDialogTitle>
            <AlertDialogDescription>
              {disableTarget?.email} を無効化する。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={acting}>キャンセル</AlertDialogCancel>
            <AlertDialogAction
              disabled={acting}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={() => void runDisable()}
            >
              無効化する
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
