import { redirect } from "next/navigation";

interface DevPerformanceRedirectPageProps {
  searchParams: Promise<{ section?: string }>;
}

/** 旧 /dev/performance — ダッシュボード統合後の互換リダイレクト（/dev/pro/performance も 301 で到達） */
export default async function DevPerformanceRedirectPage({
  searchParams,
}: DevPerformanceRedirectPageProps) {
  const params = await searchParams;
  const section = params.section?.trim();
  const query =
    section != null && section.length > 0
      ? `?section=${encodeURIComponent(section)}`
      : "";
  redirect(`/dev${query}`);
}
