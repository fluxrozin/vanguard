import Link from "next/link";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

/** 遊びモードではポートフォリオ設定は利用しない */
export default function V2PlaySettingsPage() {
  return (
    <div className="mx-auto max-w-lg space-y-6">
      <h1 className="text-2xl font-bold tracking-tight">設定</h1>
      <Card>
        <CardHeader>
          <CardTitle>利用できない</CardTitle>
          <CardDescription>
            ポートフォリオ設定は本格運用専用である。遊びモードでは今日の予算だけを使う。
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" asChild>
            <Link href="/v2/play">残額へ戻る</Link>
          </Button>
          <Button variant="ghost" size="sm" asChild>
            <Link href="/v2/pro">本格ホームへ</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
