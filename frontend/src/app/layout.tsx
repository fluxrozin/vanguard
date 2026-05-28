import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";

import { SITE_PAGE_TITLE } from "@/lib/site-metadata";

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
  title: SITE_PAGE_TITLE,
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
        {children}
      </body>
    </html>
  );
}
