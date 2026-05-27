import { Skeleton } from "@/components/ui/skeleton";

export default function V2PlayRacesLoading() {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 px-4 sm:flex-row sm:items-center sm:justify-between md:px-0">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-10 w-full max-w-xs rounded-md" />
      </div>
      <div className="divide-y md:overflow-hidden md:rounded-lg md:border">
        {Array.from({ length: 6 }).map((_, i) => (
          <Skeleton key={i} className="h-20 w-full rounded-none" />
        ))}
      </div>
    </div>
  );
}
