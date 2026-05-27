import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { HitRateContextSnapshot } from "@/lib/v2-monitoring";
import { cn } from "@/lib/utils";

function verdictVariant(
  verdict: string | null,
): "default" | "secondary" | "destructive" | "outline" {
  if (verdict === "below_low") {
    return "destructive";
  }
  if (verdict === "above_high") {
    return "outline";
  }
  return "secondary";
}

interface V2HitRateContextCardProps {
  snapshot: HitRateContextSnapshot;
  className?: string;
}

export function V2HitRateContextCard({
  snapshot,
  className,
}: V2HitRateContextCardProps) {
  return (
    <Card variant="edge" className={cn(className)}>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2">
          的中率コンテキスト
          <Badge variant={verdictVariant(snapshot.verdict)}>
            {snapshot.verdictLabel}
          </Badge>
        </CardTitle>
        <CardDescription>
          週次監視のみ。生の的中率は通常 UI に出さない（Plan §5.13.4）。
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        {!snapshot.available ? (
          <p className="text-muted-foreground">データなし</p>
        ) : (
          <>
            <p>
              判定: {snapshot.verdictLabel}
              {snapshot.tacticBaselineKey
                ? `（基準: ${snapshot.tacticBaselineKey}）`
                : ""}
            </p>
            {snapshot.psychologicalFloorBreached && (
              <p className="text-destructive text-xs">
                心理的下限を 2
                週連続で下回っている可能性がある。四半期合議のレビュー対象。
              </p>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
