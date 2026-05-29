"use client";

import { useState } from "react";
import { format, isSameDay, parseISO } from "date-fns";
import { ja } from "date-fns/locale";
import { CalendarIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { cn } from "@/lib/utils";

interface DateSelectorProps {
  date: Date;
  onDateChange: (date: Date) => void;
  availableDates: string[];
  className?: string;
}

export function DateSelector({
  date,
  onDateChange,
  availableDates,
  className,
}: DateSelectorProps) {
  const [open, setOpen] = useState(false);
  const isHydrated = typeof window !== "undefined";
  const availableDateObjects = availableDates.map((v) => parseISO(v));

  const isDateDisabled = (day: Date): boolean => {
    if (availableDateObjects.length === 0) {
      return false;
    }
    return !availableDateObjects.some((d) => isSameDay(d, day));
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          className={cn(
            "w-full justify-start text-left font-normal sm:w-[240px]",
            !date && "text-muted-foreground",
            className,
          )}
        >
          <CalendarIcon className="mr-2 h-4 w-4" />
          <span suppressHydrationWarning>
            {isHydrated
              ? format(date, "yyyy年M月d日 (EEE)", { locale: ja })
              : "日付を選択"}
          </span>
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-auto p-0" align="start">
        <Calendar
          mode="single"
          selected={date}
          defaultMonth={date}
          onSelect={(d) => {
            if (!d) {
              return;
            }
            onDateChange(d);
            setOpen(false);
          }}
          locale={ja}
          disabled={isDateDisabled}
        />
      </PopoverContent>
    </Popover>
  );
}
