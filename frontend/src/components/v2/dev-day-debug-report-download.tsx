"use client";

import { useCallback, useState } from "react";

import { Button } from "@/components/ui/button";
import { fetchDayDevInvestigationReport } from "@/lib/dev-api-client";
import { downloadDayInvestigationMarkdown } from "@/lib/dev-debug-report";

interface DevDayDebugReportDownloadButtonProps {
  raceDate: string;
  disabled?: boolean;
  size?: "sm" | "default";
  variant?: "outline" | "default" | "secondary";
}

/** 指定日の全レースを1つのコンパクト Markdown でダウンロードする. */
export function DevDayDebugReportDownloadButton({
  raceDate,
  disabled = false,
  size = "sm",
  variant = "outline",
}: DevDayDebugReportDownloadButtonProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDownload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchDayDevInvestigationReport(raceDate);
      const markdown = data.investigation_markdown?.trim();
      if (!markdown) {
        throw new Error("日次デバッグレポートが空である");
      }
      downloadDayInvestigationMarkdown(markdown, raceDate);
    } catch (e) {
      setError(e instanceof Error ? e.message : "ダウンロードに失敗した");
    } finally {
      setLoading(false);
    }
  }, [raceDate]);

  return (
    <div className="flex flex-col items-start gap-1">
      <Button
        type="button"
        size={size}
        variant={variant}
        disabled={disabled || loading}
        onClick={() => void handleDownload()}
      >
        {loading ? "生成中…" : "日次デバッグレポート (.md)"}
      </Button>
      {error ? <p className="text-destructive text-xs">{error}</p> : null}
    </div>
  );
}
