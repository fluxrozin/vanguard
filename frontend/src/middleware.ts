import type { NextRequest } from "next/server";
import { NextResponse } from "next/server";

import { isDevUiEnabled, isMobileUserAgent } from "@/lib/dev-ui-config";

export function middleware(request: NextRequest): NextResponse {
  if (!isDevUiEnabled()) {
    return new NextResponse(null, { status: 404 });
  }

  const userAgent = request.headers.get("user-agent");
  const mobileClientHint = request.headers.get("sec-ch-ua-mobile");
  if (isMobileUserAgent(userAgent) || mobileClientHint === "?1") {
    return new NextResponse("Dev UI はモバイル端末では利用できない。", {
      status: 403,
      headers: { "Content-Type": "text/plain; charset=utf-8" },
    });
  }

  return NextResponse.next();
}

export const config = {
  matcher: "/dev/:path*",
};
