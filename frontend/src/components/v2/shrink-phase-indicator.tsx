import { Badge } from "@/components/ui/badge";
import {
  resolveShrinkPhaseLabel,
  type ShrinkPhaseInput,
} from "@/lib/v2-shrink";

interface ShrinkPhaseIndicatorProps {
  input: ShrinkPhaseInput;
  className?: string;
}

export function ShrinkPhaseIndicator({
  input,
  className,
}: ShrinkPhaseIndicatorProps) {
  const label = resolveShrinkPhaseLabel(input);
  const isShrink =
    label.includes("縮退") ||
    label.includes("停止") ||
    label.includes("ガードレール");

  return (
    <Badge
      variant={isShrink ? "destructive" : "secondary"}
      className={className}
    >
      {label}
    </Badge>
  );
}
