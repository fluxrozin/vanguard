import { NextResponse } from "next/server";

import { auth } from "@/auth";
import { DEV_DEBUG_HEADER } from "@/lib/api-client";
import { signVanguardAuthHeader } from "@/lib/vanguard-auth-hmac";
import {
  VANGUARD_AUTH_HEADER,
  buildVanguardAuthPayload,
} from "@/lib/vanguard-auth";

const BACKEND_BASE =
  process.env.INTERNAL_API_BASE ?? "http://127.0.0.1:8000/api";

type RouteContext = {
  params: Promise<{ path?: string[] }>;
};

export const dynamic = "force-dynamic";

async function buildAuthHeaders(): Promise<Record<string, string>> {
  const secret = process.env.VANGUARD_INTERNAL_AUTH_SECRET?.trim() ?? "";
  if (!secret) {
    return {};
  }

  const session = await auth();
  const user = session?.user;
  if (!user?.id || !user.email) {
    return {};
  }

  const payload = buildVanguardAuthPayload({
    user_id: user.id,
    email: user.email,
    role: user.role ?? "member",
    status: user.status ?? "pending",
  });

  return {
    [VANGUARD_AUTH_HEADER]: signVanguardAuthHeader(payload, secret),
  };
}

async function forwardRequest(
  request: Request,
  context: RouteContext,
  method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE",
): Promise<Response> {
  const { path } = await context.params;
  if (!path || path.length === 0) {
    return NextResponse.json({ detail: "Not Found" }, { status: 404 });
  }

  const query = new URL(request.url).search;
  const targetUrl = `${BACKEND_BASE}/${path.join("/")}${query}`;
  const hasJsonBody =
    method === "POST" || method === "PUT" || method === "PATCH";
  const body = hasJsonBody ? await request.text() : undefined;

  try {
    const authHeaders = await buildAuthHeaders();
    const forwardHeaders: Record<string, string> = {
      accept: "application/json",
      ...authHeaders,
      ...(hasJsonBody ? { "content-type": "application/json" } : {}),
    };
    const devDebug = request.headers.get(DEV_DEBUG_HEADER);
    if (devDebug) {
      forwardHeaders[DEV_DEBUG_HEADER] = devDebug;
    }

    const upstream = await fetch(targetUrl, {
      method,
      cache: "no-store",
      headers: forwardHeaders,
      body,
    });

    const data = await upstream.arrayBuffer();
    return new Response(data, {
      status: upstream.status,
      headers: {
        "content-type":
          upstream.headers.get("content-type") ?? "application/json",
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "Backend unreachable" },
      { status: 502 },
    );
  }
}

export async function GET(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return forwardRequest(request, context, "GET");
}

export async function POST(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return forwardRequest(request, context, "POST");
}

export async function PUT(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return forwardRequest(request, context, "PUT");
}

export async function PATCH(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return forwardRequest(request, context, "PATCH");
}

export async function DELETE(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return forwardRequest(request, context, "DELETE");
}
