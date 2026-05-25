import type { Metadata } from "next";
import Link from "next/link";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Vanguard - 競馬予測システム",
  description: "ML と LLM による競馬予測・馬券購入戦略立案システム",
  robots: {
    index: false,
    follow: false,
    googleBot: {
      index: false,
      follow: false,
    },
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ja">
      <body
        className={`${geistSans.variable} ${geistMono.variable} bg-background antialiased`}
      >
        <header className="bg-card border-b">
          <div className="container mx-auto flex h-14 items-center justify-between px-4">
            <Link
              href="/"
              className="text-lg font-bold tracking-tight hover:opacity-80"
            >
              🏇 Vanguard
            </Link>
            <nav className="flex gap-4 text-sm">
              <Link
                href="/"
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                予測
              </Link>
              <Link
                href="/monitoring"
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                週次状況
              </Link>
              <Link
                href="/v2"
                className="text-muted-foreground hover:text-foreground transition-colors"
              >
                v2 UI（試用）
              </Link>
            </nav>
          </div>
        </header>
        <main className="container mx-auto px-4 py-6">{children}</main>
      </body>
    </html>
  );
}
