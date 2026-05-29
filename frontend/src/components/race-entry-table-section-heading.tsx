import { cn } from "@/lib/utils";

type RaceEntryTableSectionHeadingProps = {
  headingParenthetical?: string;
  className?: string;
};

export function RaceEntryTableSectionHeading({
  headingParenthetical = "",
  className,
}: RaceEntryTableSectionHeadingProps) {
  return (
    <h3
      className={cn("mb-3 text-lg font-semibold", className)}
      data-testid="race-entry-table-heading"
    >
      出馬表
      {headingParenthetical ? (
        <span className="text-muted-foreground ml-1 text-sm font-normal tabular-nums">
          {headingParenthetical}
        </span>
      ) : null}
    </h3>
  );
}
