import type { NextConfig } from "next";
import path from "node:path";
import { fileURLToPath } from "node:url";

// frontend/ をトレース root に固定し、standalone を `.next/standalone/server.js` に統一する
// （monorepo 親 lockfile 検出時の `standalone/frontend/` ネストを避け、Docker COPY と一致させる）
const frontendDir = path.dirname(fileURLToPath(import.meta.url));

const nextConfig: NextConfig = {
  output: "standalone",
  outputFileTracingRoot: frontendDir,
  devIndicators: false,
  async redirects() {
    return [
      { source: "/v2", destination: "/pro", permanent: true },
      { source: "/v2/:path*", destination: "/:path*", permanent: true },
      // Stage 4 以前のブックマーク互換（本番正本は /legacy）
      {
        source: "/monitoring",
        destination: "/legacy/monitoring",
        permanent: true,
      },
      {
        source: "/race/:raceId",
        destination: "/legacy/race/:raceId",
        permanent: true,
      },
      {
        source: "/pro/predictions",
        destination: "/pro/races",
        permanent: true,
      },
      {
        source: "/dev/pro/predictions",
        destination: "/dev/pro/races",
        permanent: true,
      },
      { source: "/play", destination: "/pro", permanent: true },
      { source: "/play/:path*", destination: "/pro", permanent: true },
    ];
  },
  async headers() {
    return [
      {
        source: "/_next/static/:path*",
        headers: [
          { key: "Cache-Control", value: "public, max-age=0, must-revalidate" },
        ],
      },
    ];
  },
};

export default nextConfig;
