import { Skeleton } from "@/components/ui/skeleton";

export default function V2PlayRaceDetailLoading() {
  return (
    <div className="space-y-6">
      <div className="space-y-2 border-b px-4 py-3 md:px-0">
        <Skeleton className="h-4 w-full max-w-md" />
        <Skeleton className="h-10 w-full" />
      </div>
      <div className="flex flex-col gap-6 lg:grid lg:grid-cols-2 lg:gap-8">
        <Skeleton className="h-96 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    </div>
  );
}
