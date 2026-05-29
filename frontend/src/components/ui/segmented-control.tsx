"use client";

import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { ToggleGroup as ToggleGroupPrimitive } from "radix-ui";

import { cn } from "@/lib/utils";

const segmentedControlItemVariants = cva(
  "group relative z-10 inline-flex min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-md px-2 py-1 text-sm font-normal transition-colors outline-none focus-visible:border-ring focus-visible:ring-ring/50 focus-visible:ring-[3px] disabled:pointer-events-none disabled:opacity-50 text-muted-foreground/70 hover:text-muted-foreground data-[state=on]:bg-transparent data-[state=on]:text-primary-foreground data-[state=on]:font-semibold data-[state=on]:shadow-none data-[state=on]:hover:text-primary-foreground",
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

type SegmentedControlProps = React.ComponentProps<
  typeof ToggleGroupPrimitive.Root
>;

function SegmentedControl({
  className,
  children,
  ...props
}: SegmentedControlProps) {
  const rootRef = React.useRef<HTMLDivElement>(null);
  const [indicator, setIndicator] = React.useState<{
    left: number;
    width: number;
  } | null>(null);
  const selectionKey = Array.isArray(props.value)
    ? props.value.join("|")
    : props.value;

  const updateIndicator = React.useCallback(() => {
    const root = rootRef.current;
    if (!root) {
      return;
    }
    const selected = root.querySelector<HTMLElement>(
      '[data-slot="segmented-control-item"][data-state="on"]',
    );
    if (!selected) {
      setIndicator(null);
      return;
    }
    setIndicator({
      left: selected.offsetLeft,
      width: selected.offsetWidth,
    });
  }, []);

  React.useLayoutEffect(() => {
    updateIndicator();
  }, [selectionKey, updateIndicator]);

  React.useEffect(() => {
    const root = rootRef.current;
    if (!root) {
      return;
    }

    const resizeObserver = new ResizeObserver(() => {
      updateIndicator();
    });
    resizeObserver.observe(root);

    const observeItems = () => {
      root
        .querySelectorAll('[data-slot="segmented-control-item"]')
        .forEach((item) => {
          resizeObserver.observe(item);
        });
    };
    observeItems();

    window.addEventListener("resize", updateIndicator);
    return () => {
      resizeObserver.disconnect();
      window.removeEventListener("resize", updateIndicator);
    };
  }, [updateIndicator, selectionKey]);

  return (
    <ToggleGroupPrimitive.Root
      ref={rootRef}
      data-slot="segmented-control"
      className={cn(
        "bg-muted text-muted-foreground relative flex w-full items-stretch rounded-lg p-1",
        className,
      )}
      {...props}
    >
      {indicator ? (
        <span
          aria-hidden
          data-slot="segmented-control-indicator"
          className="bg-primary pointer-events-none absolute top-1 bottom-1 rounded-md shadow-sm transition-[left,width] duration-200 ease-out motion-reduce:transition-none"
          style={{
            left: indicator.left,
            width: indicator.width,
          }}
        />
      ) : null}
      {children}
    </ToggleGroupPrimitive.Root>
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
