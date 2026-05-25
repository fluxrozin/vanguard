"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

/** PLAY mode では影響プレビュー対象外（webui-guide §9.4） */
export default function V2PlaySettingsPage() {
  return (
    <div className="mx-auto max-w-lg space-y-6">
      <h1 className="text-2xl font-bold tracking-tight">設定</h1>
      <Card>
        <CardHeader>
          <CardTitle>対象外</CardTitle>
          <CardDescription>
            影響プレビューとポートフォリオ設定は PRO 本格モード専用である。PLAY
            は使い切りセッションのため total_bankroll 連動や永続 override
            は利用できない。
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" asChild>
            <Link href="/v2/play">PLAY セッションへ</Link>
          </Button>
          <Button variant="ghost" size="sm" asChild>
            <Link href="/v2">モード選択へ</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
