"use client";

import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { ToggleGroup as ToggleGroupPrimitive } from "radix-ui";

import { cn } from "@/lib/utils";

const segmentedControlItemVariants = cva(
  "group inline-flex min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-md px-2 py-1 text-sm font-normal transition-all outline-none focus-visible:border-ring focus-visible:ring-ring/50 focus-visible:ring-[3px] disabled:pointer-events-none disabled:opacity-50 text-muted-foreground/70 hover:text-muted-foreground data-[state=on]:bg-primary data-[state=on]:text-primary-foreground data-[state=on]:font-semibold data-[state=on]:shadow-sm data-[state=on]:hover:text-primary-foreground",
  {
    variants: {
      size: {
        sm: "min-h-8 text-sm",
        default: "min-h-9",
      },
    },
    defaultVariants: {
      size: "sm",
    },
  },
);

function SegmentedControl({
  className,
  ...props
}: React.ComponentProps<typeof ToggleGroupPrimitive.Root>) {
  return (
    <ToggleGroupPrimitive.Root
      data-slot="segmented-control"
      className={cn(
        "bg-muted text-muted-foreground flex w-full items-stretch rounded-lg p-1",
        className,
      )}
      {...props}
    />
  );
}

function SegmentedControlItem({
  className,
  size,
  ...props
}: React.ComponentProps<typeof ToggleGroupPrimitive.Item> &
  VariantProps<typeof segmentedControlItemVariants>) {
  return (
    <ToggleGroupPrimitive.Item
      data-slot="segmented-control-item"
      className={cn(segmentedControlItemVariants({ size, className }))}
      {...props}
    />
  );
}

export { SegmentedControl, SegmentedControlItem, segmentedControlItemVariants };
