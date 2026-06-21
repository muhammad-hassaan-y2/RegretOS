import { NextRequest, NextResponse } from "next/server";
import { getBackendApiUrl } from "@/lib/server-api";

const AUTH_COOKIE_NAME = "regret_os_access_token";

export async function POST(request: NextRequest) {
  const payload = await request.json();
  const backendResponse = await fetch(`${getBackendApiUrl(request)}/auth/password-reset/confirm`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(payload),
    cache: "no-store",
  });

  const body = await backendResponse.json().catch(() => null);
  if (!backendResponse.ok) {
    return NextResponse.json(body || { detail: "Password could not be reset." }, { status: backendResponse.status });
  }

  const response = NextResponse.json({ ok: true, user: body.user });
  response.cookies.set(AUTH_COOKIE_NAME, body.access_token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    maxAge: 60 * 60 * 24,
    path: "/",
  });
  return response;
}
