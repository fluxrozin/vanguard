/** Dev デバッグ Markdown のダウンロードユーティリティ. */

function investigationDownloadStamp(): string {
  return new Date()
    .toISOString()
    .replace(/[-:]/g, "")
    .replace(/\..+/, "")
    .slice(0, 15);
}

function triggerMarkdownDownload(markdown: string, filename: string): void {
  const blob = new Blob([markdown], {
    type: "text/markdown;charset=utf-8",
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function downloadInvestigationMarkdown(
  markdown: string,
  raceId: string,
): void {
  triggerMarkdownDownload(
    markdown,
    `vanguard-debug-${raceId}-${investigationDownloadStamp()}.md`,
  );
}

export function downloadDayInvestigationMarkdown(
  markdown: string,
  raceDate: string,
): void {
  const dateSlug = raceDate.replace(/-/g, "");
  triggerMarkdownDownload(
    markdown,
    `vanguard-debug-day-${dateSlug}-${investigationDownloadStamp()}.md`,
  );
}
