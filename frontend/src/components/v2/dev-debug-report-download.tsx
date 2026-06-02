"use client";

import { useCallback, useState } from "react";

import { Button } from "@/components/ui/button";
import { fetchRaceDevInspection } from "@/lib/dev-api-client";
import type { RaceDevInspectionResponse } from "@/lib/dev-inspection-types";
import { downloadInvestigationMarkdown } from "@/lib/dev-debug-report";

interface DevDebugReportDownloadButtonProps {
  raceId: string;
  /** 既に取得済みの監査レスポンスがあれば再 fetch を省略する */
  inspection?: RaceDevInspectionResponse | null;
  disabled?: boolean;
  size?: "sm" | "default";
  variant?: "outline" | "default" | "secondary";
}

/** 予測+Dev監査を単一 Markdown でダウンロードする (Cursor 原因究明用). */
export function DevDebugReportDownloadButton({
  raceId,
  inspection: inspectionProp,
  disabled = false,
  size = "sm",
  variant = "outline",
}: DevDebugReportDownloadButtonProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDownload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = inspectionProp ?? (await fetchRaceDevInspection(raceId));
      const markdown = data.investigation_markdown?.trim();
      if (!markdown) {
        throw new Error("デバッグレポートが空である");
      }
      downloadInvestigationMarkdown(markdown, raceId);
    } catch (e) {
      setError(e instanceof Error ? e.message : "ダウンロードに失敗した");
    } finally {
      setLoading(false);
    }
  }, [inspectionProp, raceId]);

  return (
    <div className="flex flex-col items-start gap-1">
      <Button
        type="button"
        size={size}
        variant={variant}
        disabled={disabled || loading}
        onClick={() => void handleDownload()}
      >
        {loading ? "生成中…" : "デバッグレポート (.md)"}
      </Button>
      {error ? <p className="text-destructive text-xs">{error}</p> : null}
    </div>
  );
}
