import { Badge } from "@/components/ui/badge";
import {
  vanguardHeaderModeLabel,
  type VanguardUiMode,
} from "@/lib/v2-mode-labels";
import { cn } from "@/lib/utils";

/** 暗いヘッダー（PRO / Dev）用 */
const headerBadgeClassByMode: Record<VanguardUiMode, string> = {
  pro: "border-white/35 bg-white/15 text-inherit",
  dev: "border-white/35 bg-white/15 text-white",
};

/** サイトヘッダー「Vanguard」右のモード表示バッジ */
export function V2HeaderModeBadge({
  mode,
  className,
}: Readonly<{
  mode: VanguardUiMode;
  className?: string;
}>) {
  return (
    <Badge
      variant="outline"
      className={cn(
        "shrink-0 font-medium",
        headerBadgeClassByMode[mode],
        className,
      )}
    >
      {vanguardHeaderModeLabel(mode)}
    </Badge>
  );
}
