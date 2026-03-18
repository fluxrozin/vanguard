"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import { fetchRaceDetail } from "@/lib/api-client";
import type { RaceDetail } from "@/lib/types";

const gradeColors: Record<string, string> = {
  G1: "bg-red-600 text-white",
  G2: "bg-blue-600 text-white",
  G3: "bg-green-600 text-white",
};

export default function RaceDetailPage() {
  const params = useParams<{ raceId: string }>();
  const searchParams = useSearchParams();
  const raceId = params.raceId;
  const backDate = searchParams.get("date") ?? "";
  const backCourse = searchParams.get("course") ?? "";
  const backHref = (() => {
    const params = new URLSearchParams();
    if (backDate) {
      params.set("date", backDate);
    }
    if (backCourse) {
      params.set("course", backCourse);
    }
    const query = params.toString();
    return query ? `/?${query}` : "/";
  })();

  const [race, setRace] = useState<RaceDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDetail = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchRaceDetail(id);
      setRace(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "データの取得に失敗しました");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (raceId) loadDetail(raceId);
  }, [raceId, loadDetail]);

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-4">
        <Link href={backHref}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="mr-2 h-4 w-4" />
            レース一覧に戻る
          </Button>
        </Link>
        <div className="border-destructive/50 bg-destructive/10 text-destructive rounded-lg border p-4 text-sm">
          {error}
        </div>
      </div>
    );
  }

  if (!race) return null;

  return (
    <div className="space-y-6">
      <Link href={backHref} className="mb-4 inline-block">
        <Button variant="ghost" size="sm">
          <ArrowLeft className="mr-2 h-4 w-4" />
          レース一覧に戻る
        </Button>
      </Link>

      <Card>
        <CardHeader>
          <CardTitle className="flex flex-wrap items-center gap-3">
            <span className="bg-muted text-foreground inline-flex h-9 min-w-14 shrink-0 items-center justify-center rounded-md border px-2 text-sm font-semibold">
              {race.race_number}R
            </span>
            <span className="text-xl">{race.race_name}</span>
            {race.grade && (
              <Badge
                className={gradeColors[race.grade] ?? "bg-gray-500 text-white"}
              >
                {race.grade}
              </Badge>
            )}
          </CardTitle>
        </CardHeader>
        <CardContent className="text-muted-foreground flex flex-wrap gap-x-4 gap-y-1 text-sm">
          <span>{race.course_name}</span>
          <span>
            {race.track_type}
            {race.distance}m
          </span>
          <span>{race.track_condition}</span>
          <span>{race.weather}</span>
          <span>{race.starter_count}頭</span>
          <span>{race.race_date}</span>
        </CardContent>
      </Card>

      <div>
        <h3 className="mb-3 text-lg font-semibold">出馬表</h3>
        <RaceCardTable entries={race.entries} />
      </div>
    </div>
  );
}
