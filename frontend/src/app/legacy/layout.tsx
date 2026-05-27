import Link from "next/link";

/**
 * 従来 UI（/legacy /legacy/monitoring /legacy/race/*）専用レイアウト。
 * PRO/PLAY ルートは本 layout の対象外とし、edge-to-edge 全幅表示を妨げない。
 */
export default function LegacyLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <>
      <header className="bg-card border-b">
        <div className="container mx-auto flex h-14 items-center justify-between px-4">
          <Link
            href="/legacy"
            className="text-lg font-bold tracking-tight hover:opacity-80"
          >
            🏇 Vanguard（旧 UI）
          </Link>
          <nav className="flex gap-4 text-sm">
            <Link
              href="/legacy"
              className="text-muted-foreground hover:text-foreground transition-colors"
            >
              予測
            </Link>
            <Link
              href="/legacy/monitoring"
              className="text-muted-foreground hover:text-foreground transition-colors"
            >
              週次状況
            </Link>
            <Link
              href="/pro"
              className="text-muted-foreground hover:text-foreground transition-colors"
            >
              本格運用 UI
            </Link>
          </nav>
        </div>
      </header>
      <main className="container mx-auto px-4 py-6">{children}</main>
    </>
  );
}
