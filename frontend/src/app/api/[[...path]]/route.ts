import { NextResponse } from "next/server";

const BACKEND_BASE =
  process.env.INTERNAL_API_BASE ?? "http://127.0.0.1:8000/api";

type RouteContext = {
  params: Promise<{ path?: string[] }>;
};

export const dynamic = "force-dynamic";

async function forwardRequest(
  request: Request,
  context: RouteContext,
  method: "GET" | "POST" | "PUT" | "DELETE",
): Promise<Response> {
  const { path } = await context.params;
  if (!path || path.length === 0) {
    return NextResponse.json({ detail: "Not Found" }, { status: 404 });
  }

  const query = new URL(request.url).search;
  const targetUrl = `${BACKEND_BASE}/${path.join("/")}${query}`;
  const hasJsonBody = method === "POST" || method === "PUT";
  const body = hasJsonBody ? await request.text() : undefined;

  try {
    const upstream = await fetch(targetUrl, {
      method,
      cache: "no-store",
      headers: {
        accept: "application/json",
        ...(hasJsonBody ? { "content-type": "application/json" } : {}),
      },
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

export async function DELETE(
  request: Request,
  context: RouteContext,
): Promise<Response> {
  return forwardRequest(request, context, "DELETE");
}
