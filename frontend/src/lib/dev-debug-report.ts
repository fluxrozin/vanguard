/** Dev デバッグ Markdown のダウンロードユーティリティ. */

export function downloadInvestigationMarkdown(
  markdown: string,
  raceId: string,
): void {
  const stamp = new Date()
    .toISOString()
    .replace(/[-:]/g, "")
    .replace(/\..+/, "")
    .slice(0, 15);
  const blob = new Blob([markdown], {
    type: "text/markdown;charset=utf-8",
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `vanguard-debug-${raceId}-${stamp}.md`;
  anchor.click();
  URL.revokeObjectURL(url);
}
