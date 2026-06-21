import { NextRequest, NextResponse } from "next/server";
import { getBackendApiUrl } from "@/lib/server-api";

const AUTH_COOKIE_NAME = "regret_os_access_token";

export async function POST(request: NextRequest) {
  const wantsJson = request.headers.get("x-regret-auth-client") === "1";
  const formData = await request.formData();
  const name = String(formData.get("name") || "");
  const email = String(formData.get("email") || "");
  const password = String(formData.get("password") || "");

  const backendResponse = await fetch(`${getBackendApiUrl(request)}/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ name, email, password }),
    cache: "no-store",
  });

  if (!backendResponse.ok) {
    if (wantsJson) {
      const payload = await backendResponse.json().catch(() => null);
      return NextResponse.json(payload || { detail: "Could not create account." }, { status: backendResponse.status });
    }
    const url = new URL("/auth/sign-up", request.url);
    url.searchParams.set("error", "Could not create account.");
    return NextResponse.redirect(url, { status: 303 });
  }

  const payload = await backendResponse.json();
  const response = wantsJson ? NextResponse.json({ ok: true, user: payload.user }) : NextResponse.redirect(new URL("/dashboard", request.url), { status: 303 });
  response.cookies.set(AUTH_COOKIE_NAME, payload.access_token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    maxAge: 60 * 60 * 24,
    path: "/",
  });
  return response;
}
