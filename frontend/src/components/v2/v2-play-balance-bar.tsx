import { Wallet } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

interface V2PlayBalanceBarProps {
  remainingJpy: number | null;
  initialBudgetJpy?: number | null;
  loading?: boolean;
  className?: string;
}

/** 遊びモードの残額帯。サイトヘッダ直下に常時表示する。 */
export function V2PlayBalanceBar({
  remainingJpy,
  initialBudgetJpy = null,
  loading = false,
  className,
}: V2PlayBalanceBarProps) {
  if (loading) {
    return (
      <div
        className={cn(
          "bg-vg-play-subtle-bg border-vg-play-primary/30 w-full border-t",
          className,
        )}
      >
        <div className="mx-auto flex w-full max-w-screen-xl items-center justify-between gap-3 px-4 py-2 md:px-8">
          <Skeleton className="h-4 w-16" />
          <Skeleton className="h-6 w-32" />
        </div>
      </div>
    );
  }

  if (remainingJpy == null) {
    return null;
  }

  const amountLabel =
    initialBudgetJpy != null
      ? `${remainingJpy.toLocaleString("ja-JP")} 円 / ${initialBudgetJpy.toLocaleString("ja-JP")} 円`
      : `${remainingJpy.toLocaleString("ja-JP")} 円`;

  return (
    <div
      className={cn(
        "bg-vg-play-subtle-bg border-vg-play-primary/30 w-full border-t",
        className,
      )}
    >
      <div className="mx-auto flex w-full max-w-screen-xl items-center justify-between gap-3 px-4 py-2 md:px-8">
        <span className="flex items-center gap-2 text-xs font-medium text-neutral-900">
          <Wallet aria-hidden="true" className="text-vg-play-accent size-4" />
          残額
        </span>
        <span
          className="font-numeric flex items-baseline gap-1 tabular-nums"
          aria-label={amountLabel}
        >
          <span className="text-vg-play-accent text-lg font-semibold">
            {remainingJpy.toLocaleString("ja-JP")} 円
          </span>
          {initialBudgetJpy != null ? (
            <>
              <span
                aria-hidden="true"
                className="text-muted-foreground/70 text-sm font-normal"
              >
                /
              </span>
              <span className="text-muted-foreground/60 text-sm font-normal">
                {initialBudgetJpy.toLocaleString("ja-JP")} 円
              </span>
            </>
          ) : null}
        </span>
      </div>
    </div>
  );
}
