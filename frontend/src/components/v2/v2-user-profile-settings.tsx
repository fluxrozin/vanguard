"use client";

import { useCallback, useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { fetchMeProfile, patchMeDisplayName } from "@/lib/me-api";
import { ApiClientError } from "@/lib/api-client";
import { cn } from "@/lib/utils";

const inputClassName =
  "border-input bg-background w-full rounded-md border px-3 py-2 text-sm";

function parseProfileError(e: unknown): string {
  if (e instanceof ApiClientError) {
    return e.detail?.message ?? e.message;
  }
  if (e instanceof Error) {
    return e.message;
  }
  return "プロフィールの取得に失敗した";
}

interface V2UserProfileSettingsProps {
  readOnly?: boolean;
}

/** アカウント（メール・表示名）の表示と表示名の編集 */
export function V2UserProfileSettings({
  readOnly = false,
}: V2UserProfileSettingsProps) {
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [savedDisplayName, setSavedDisplayName] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [available, setAvailable] = useState(false);

  useEffect(() => {
    let canceled = false;
    void fetchMeProfile()
      .then((profile) => {
        if (canceled) {
          return;
        }
        setEmail(profile.email);
        setDisplayName(profile.display_name);
        setSavedDisplayName(profile.display_name);
        setAvailable(true);
      })
      .catch((e) => {
        if (!canceled) {
          setAvailable(false);
          setError(parseProfileError(e));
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
  }, []);

  const handleSave = useCallback(() => {
    const trimmed = displayName.trim();
    if (!trimmed) {
      setError("表示名を入力すること");
      setSuccess(null);
      return;
    }
    if (trimmed === savedDisplayName) {
      setError("変更がありません");
      setSuccess(null);
      return;
    }
    setSaving(true);
    setError(null);
    setSuccess(null);
    void patchMeDisplayName(trimmed)
      .then((profile) => {
        setDisplayName(profile.display_name);
        setSavedDisplayName(profile.display_name);
        setSuccess("表示名を保存した");
      })
      .catch((e) => {
        setError(parseProfileError(e));
      })
      .finally(() => {
        setSaving(false);
      });
  }, [displayName, savedDisplayName]);

  if (!available && !loading) {
    return null;
  }

  const canEdit = !readOnly && !loading;
  const dirty = displayName.trim() !== savedDisplayName;

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle className="text-base">アカウント</CardTitle>
        <CardDescription>
          ログインに使うメールアドレスと、管理画面で表示する名前。
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {loading ? (
          <p className="text-muted-foreground text-sm">読み込み中…</p>
        ) : (
          <>
            <label className="block text-sm">
              <span className="text-muted-foreground mb-1 block">
                メールアドレス
              </span>
              <input
                type="email"
                value={email}
                readOnly
                disabled
                className={cn(inputClassName, "text-muted-foreground")}
                aria-readonly="true"
              />
            </label>
            <label className="block text-sm">
              <span className="text-muted-foreground mb-1 block">表示名</span>
              <input
                type="text"
                maxLength={200}
                value={displayName}
                readOnly={readOnly}
                disabled={!canEdit || saving}
                onChange={(e) => {
                  setDisplayName(e.target.value);
                  setSuccess(null);
                  setError(null);
                }}
                className={inputClassName}
              />
            </label>
            {canEdit ? (
              <Button
                type="button"
                size="sm"
                disabled={saving || !dirty}
                onClick={() => void handleSave()}
              >
                {saving ? "保存中…" : "表示名を保存"}
              </Button>
            ) : null}
          </>
        )}
        {error ? (
          <p className="text-destructive text-sm" role="alert">
            {error}
          </p>
        ) : null}
        {success ? (
          <p className="text-sm text-emerald-700" role="status">
            {success}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
