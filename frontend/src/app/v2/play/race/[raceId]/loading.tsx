import { Skeleton } from "@/components/ui/skeleton";

export default function V2PlayRaceDetailLoading() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-48" />
      <Skeleton className="h-32 w-full" />
      <div className="flex flex-col gap-6 lg:grid lg:grid-cols-2 lg:gap-8">
        <Skeleton className="h-96 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    </div>
  );
}
