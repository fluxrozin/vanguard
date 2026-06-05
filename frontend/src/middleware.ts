import type { NextRequest } from "next/server";
import { NextResponse } from "next/server";

import { auth } from "@/auth";
import { isDevUiEnabled, isMobileUserAgent } from "@/lib/dev-ui-config";

function getRequestHostname(request: NextRequest): string {
  const hostHeader = request.headers.get("host");
  if (hostHeader) {
    return hostHeader.split(":")[0]?.toLowerCase() ?? request.nextUrl.hostname;
  }
  return request.nextUrl.hostname.toLowerCase();
}

/** OAuth Cookie（PKCE）と Google redirect_uri はホスト名単位。AUTH_URL の host へ揃える。 */
function maybeRedirectToAuthUrlHost(request: NextRequest): NextResponse | null {
  const authUrlRaw = process.env.AUTH_URL?.trim();
  if (!authUrlRaw) {
    return null;
  }

  let authUrl: URL;
  try {
    authUrl = new URL(authUrlRaw);
  } catch {
    return null;
  }

  const requestHostname = getRequestHostname(request);
  const authHostname = authUrl.hostname.toLowerCase();
  if (requestHostname === authHostname) {
    return null;
  }

  const redirectUrl = new URL(
    `${request.nextUrl.pathname}${request.nextUrl.search}`,
    authUrl.origin,
  );

  return NextResponse.redirect(redirectUrl);
}

function redirectToLogin(request: NextRequest): NextResponse {
  const loginUrl = new URL("/login", request.url);
  loginUrl.searchParams.set("callbackUrl", request.nextUrl.pathname);
  return NextResponse.redirect(loginUrl);
}

function forbidden(message: string): NextResponse {
  return new NextResponse(message, {
    status: 403,
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}

function unauthorizedApi(): NextResponse {
  return NextResponse.json(
    { detail: { code: "AUTH_REQUIRED", detail: "認証が必要" } },
    { status: 401 },
  );
}

function isOperatorProtectedPath(path: string): boolean {
  if (path === "/") {
    return true;
  }
  if (
    path.startsWith("/races") ||
    path.startsWith("/race/") ||
    path.startsWith("/settings") ||
    path.startsWith("/doctrine")
  ) {
    return true;
  }
  return path.startsWith("/pro");
}

async function handleDevRoute(request: NextRequest): Promise<NextResponse> {
  if (!isDevUiEnabled()) {
    return new NextResponse(null, { status: 404 });
  }

  const userAgent = request.headers.get("user-agent");
  const mobileClientHint = request.headers.get("sec-ch-ua-mobile");
  if (isMobileUserAgent(userAgent) || mobileClientHint === "?1") {
    return forbidden("Dev UI はモバイル端末では利用できない。");
  }

  const session = await auth();
  if (!session?.user) {
    return redirectToLogin(request);
  }
  if (session.user.role !== "admin") {
    return forbidden("Dev UI は admin のみ利用できる。");
  }

  return NextResponse.next();
}

async function handleProtectedRoute(
  request: NextRequest,
  options?: { apiProxy?: boolean },
): Promise<NextResponse> {
  const session = await auth();
  if (!session?.user) {
    if (options?.apiProxy) {
      return unauthorizedApi();
    }
    return redirectToLogin(request);
  }

  const { status, role } = session.user;
  const path = request.nextUrl.pathname;

  if (status === "disabled") {
    return forbidden("アカウントは無効化されている。");
  }

  const pendingAllowed =
    path.startsWith("/pending") ||
    path === "/api/me" ||
    path.startsWith("/api/me/");
  if (status === "pending" && !pendingAllowed) {
    return NextResponse.redirect(new URL("/pending", request.url));
  }

  if (
    path.startsWith("/monitoring") &&
    (status !== "active" || role !== "admin")
  ) {
    return forbidden("monitoring は admin のみ利用できる。");
  }

  if (path.startsWith("/admin") && (status !== "active" || role !== "admin")) {
    return forbidden("管理者ページは admin のみ利用できる。");
  }

  return NextResponse.next();
}

async function handleLoginRoute(request: NextRequest): Promise<NextResponse> {
  const session = await auth();
  if (!session?.user) {
    return NextResponse.next();
  }

  const { status } = session.user;
  if (status === "pending") {
    return NextResponse.redirect(new URL("/pending", request.url));
  }
  if (status === "disabled") {
    return forbidden("アカウントは無効化されている。");
  }

  const callbackUrl = request.nextUrl.searchParams.get("callbackUrl");
  if (callbackUrl?.startsWith("/") && !callbackUrl.startsWith("//")) {
    return NextResponse.redirect(new URL(callbackUrl, request.url));
  }
  return NextResponse.redirect(new URL("/", request.url));
}

export async function middleware(request: NextRequest): Promise<NextResponse> {
  const authHostRedirect = maybeRedirectToAuthUrlHost(request);
  if (authHostRedirect) {
    return authHostRedirect;
  }

  const path = request.nextUrl.pathname;

  if (path.startsWith("/dev")) {
    return handleDevRoute(request);
  }

  const authEnabled = Boolean(
    process.env.VANGUARD_INTERNAL_AUTH_SECRET?.trim(),
  );
  if (!authEnabled) {
    return NextResponse.next();
  }

  if (
    path.startsWith("/auth") ||
    path.startsWith("/pending") ||
    path.startsWith("/api/auth")
  ) {
    return NextResponse.next();
  }

  if (path.startsWith("/login")) {
    return handleLoginRoute(request);
  }

  const protectedPrefixes = ["/monitoring", "/admin"];
  const isProtectedPage =
    isOperatorProtectedPath(path) ||
    protectedPrefixes.some((prefix) => path.startsWith(prefix));
  const isApiProxy = path.startsWith("/api/") && !path.startsWith("/api/auth");

  if (isApiProxy) {
    return handleProtectedRoute(request, { apiProxy: true });
  }
  if (isProtectedPage) {
    return handleProtectedRoute(request);
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/",
    "/dev/:path*",
    "/pro/:path*",
    "/races/:path*",
    "/race/:path*",
    "/settings",
    "/admin/:path*",
    "/doctrine",
    "/monitoring",
    "/api/:path*",
    "/login",
    "/pending",
    "/auth/:path*",
  ],
};
